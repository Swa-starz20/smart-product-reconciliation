"""Conservative identity matching and independent price/stock validation."""
import re
import unicodedata
from decimal import Decimal as D
from collections import Counter, defaultdict
from rapidfuzz import fuzz

UNITS = {u:(base, D(scale)) for base,scale,words in [
    ('g',1000,'kg kgs kilogram kilograms'),('g',1,'g gm gms gram grams'),
    ('ml',1000,'l lt ltr liter litre litres liters'),('ml',1,'ml'),
    ('piece',1,'pc pcs piece pieces'),('bundle',1,'bundle bundles'),
    ('punnet',1,'punnet punnets')] for u in words.split()}


def number(v):
    s = re.sub(r'^(?:₹|rs\.?|inr)\s*', '', str(v).strip(), flags=re.I)
    if re.fullmatch(r'[+-]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?', s):
        return D(s.replace(',', ''))


def norm(s: str) -> str:
    s = unicodedata.normalize('NFKC', str(s or '')).casefold()
    return ' '.join(''.join(c if c.isalnum() or unicodedata.category(c)[0]=='M'
                            else ' ' for c in s).split())


def prepare(r: dict, cfg: dict):
    unit = UNITS.get(norm(r.get('unit')))
    pack = number(r.get('pack'))
    r['size'] = (unit[0], unit[1]*pack) if unit and pack and pack>0 else None
    r['label'] = f"{r.get('pack')} {r.get('unit')}"
    raw = unicodedata.normalize('NFKC',str(r.get('name') or '')).casefold()
    def strip_size(m):
        u = UNITS[m[2]]
        if (u[0],D(m[1])*u[1]) != r['size']:
            r['bad_size'] = True
        return ' '
    raw = re.sub(r'\b(\d+(?:\.\d+)?)\s*('+'|'.join(UNITS)+r')\b',strip_size,raw)
    r['normal'] = norm(raw)
    aliases = cfg['lookup']
    key = aliases.get(r['normal'],r['normal'])
    r['key'] = ' '.join(sorted(aliases.get(w,w) for w in key.split()))
    return r


def rank(f: dict, products: list, cfg: dict):
    a = f['key']
    options = []
    for p in products:
        b = p['key']
        if not b or not str(p['name'] or '').strip():
            continue
        ids = [str(f[k]).strip()==str(p.get(k)).strip() for k in ('sku','id') if f.get(k) is not None]
        score = 100 if a==b else round(.55*fuzz.ratio(a,b)+.30*fuzz.token_sort_ratio(a,b)
                                       +.15*fuzz.token_set_ratio(a,b),2)
        if score < 1 and not any(ids):
            continue
        reasons = []
        if ids and (not all(ids) or score<cfg['review']):
            reasons.append('Identifier or name conflict')
        if p.get('duplicate'):
            reasons.append('Repeated catalogue identifier')
        if not f['size'] or not p['size'] or f['size']!=p['size'] or f.get('bad_size') or p.get('bad_size'):
            reasons.append(f"Pack mismatch ({f['label']} vs {p['label']})")
        if (set(a.split()) ^ set(b.split())) & set(cfg['variants']):
            reasons.append('Different variant')
        if f.get('brand') and norm(f['brand'])!=norm(p.get('brand')):
            reasons.append('Brand mismatch')
        if re.findall(r'\d+',a)!=re.findall(r'\d+',b):
            reasons.append('Different numeric attributes')
        method = ('Identifier' if ids and all(ids) else 'Exact' if f['name']==p['name']
                  else 'Alias' if a==b and (a!=' '.join(sorted(f['normal'].split())) or
                  b!=' '.join(sorted(p['normal'].split()))) else 'Normalized' if a==b else 'Fuzzy')
        options.append((p,score,', '.join(reasons),method))
    return sorted(options,key=lambda x:(x[3]=='Identifier',x[1],not x[2]), reverse=True)


def decide(f, products, cfg, manual=None):
    f.update(status='Skipped',method='',reason='',options=[],target=None)
    if not f['key'] or not str(f['name'] or '').strip():
        f.update(outcome='Invalid',reason='Missing product name')
        return
    options = f['options'] = rank(f,products,cfg)
    good = [o for o in options if not o[2]]
    if manual:
        action,row = manual
        if action in ('REJECT','SKIP'):
            f.update(outcome='Rejected' if action=='REJECT' else 'Skipped',reason='Reviewer decision')
            return
        chosen = [o for o in good if o[0]['row']==row]
        if action!='APPROVE' or not chosen or chosen[0][1]<50:
            raise ValueError('Unsafe or unknown review selection')
        p,score,_,method = chosen[0]
        method='Manual'
    elif not options or (options[0][1]<cfg['review'] and options[0][3]!='Identifier'):
        f.update(outcome='Unmatched',reason='No sufficiently similar catalogue name')
        return
    else:
        p,score,block,method = options[0]
        if 'Different variant' in block and not good[:1] and method!='Identifier':
            f.update(outcome='Unmatched',reason='No compatible variant')
            return
        if 'Different variant' in block and method!='Identifier' and good[0][1]<cfg['review']:
            f.update(outcome='Unmatched',reason='Only similar names have incompatible variants')
            return
        if block or score<cfg['auto'] or (method=='Fuzzy' and len(f['key'].split())!=len(p['key'].split())):
            f.update(outcome='Ambiguous',reason=block or 'Insufficient name confidence')
            return
        if len(good)>1 and score-good[1][1]<cfg['margin']:
            f.update(outcome='Ambiguous',reason='Multiple compatible candidates within margin')
            return
    f.update(outcome='Matched',target=p,score=score,method=method,
             reason=f"{method} name or ID agreement, compatible {p['label']} pack")


def reconcile(farm, products, cfg, decisions=None):
    groups = defaultdict(list)
    for k in ('id','sku'):
        counts = Counter(str(p.get(k)) for p in products if p.get(k) is not None)
        for p in products:
            if counts[str(p.get(k))]>1:
                p['duplicate']=True
    for r in products+farm:
        prepare(r,cfg)
    for f in farm:
        decide(f,products,cfg,(decisions or {}).get(f['row']))
        if f['target']:
            groups[f['target']['row']].append(f)
    updates = {}
    for row,group in groups.items():
        p=group[0]['target']
        prices = [{number(f[k]) for f in group if number(f[k]) is not None} for k in ('price','mrp')]
        signatures = [(f['key'],f['size'],number(f['qty']),number(f['price']),number(f['mrp'])) for f in group]
        if len(set(signatures))<len(group) or any(len(s)>1 for s in prices):
            for f in group:
                f.update(outcome='Conflict',reason='Possible duplicate delivery or conflicting prices')
            continue
        old = [number(p[k]) for k in ('price','mrp','stock')]
        new = old.copy()
        delta = D(0)
        for f in group:
            errors = {}
            sale,mrp,qty = (number(f[k]) for k in ('price','mrp','qty'))
            if qty is not None and qty<0:
                f.update(outcome='Invalid',reason='Negative delivery held')
                continue
            for i,(k,v) in enumerate(zip(('price','mrp'),(sale,mrp))):
                if v is None or v<=0 or old[i] is None:
                    errors[k]='Missing, nonpositive or nonnumeric price, or protected target'
                else:
                    new[i]=v
            if qty is None or old[2] is None or old[2]<0:
                errors['qty']='Missing or invalid quantity or existing stock'
            elif qty:
                if cfg['stock_basis']=='packs':
                    count=qty/number(f['pack'])
                    if count==int(count):
                        delta+=count
                        f['applied']=count
                    else:
                        errors['qty']='Fractional packs require review'
                elif number(f['pack'])!=1 or number(p['pack'])!=1 or UNITS[norm(f['unit'])]!=UNITS[norm(p['unit'])]:
                    errors['qty']='Confirm stock basis before converting delivery to packs'
                else:
                    delta+=qty
                    f['applied']=qty
            f['errors']=errors
        if None in new[:2] or new[0]>new[1]:
            new[:2]=old[:2]
            for f in group:
                if 'errors' in f:
                    f['errors'].update(price='Unsafe price pair',mrp='Unsafe price pair')
        if delta:
            new[2]+=delta
        valid=[]
        for f in group:
            if 'errors' not in f:
                continue
            if len(f['errors'])==3:
                f.update(outcome='Invalid',reason='All updates withheld')
                continue
            f['status']='Partial' if f['errors'] else 'Full'
            valid.append(f)
        if valid:
            updates[row]=(p,old,new,delta,valid)
    return updates
