"""Run from the project directory. See README.md for the review workflow."""
import argparse, json, logging, hashlib, time
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from engine import reconcile, number, norm
from workbooks import read, digest, changes, patch, verify, review, book
from reports import reports

ROOT=Path(__file__).resolve().parent
UPDATED='Updated_Product_Details.xlsx'


def run(argv=None):
    start=time.perf_counter()
    parser=argparse.ArgumentParser(description=__doc__)
    for key,default in [('product','input/Product Details XL.xls'),('farmer','input/Farmer Extract XL.xls'),
                        ('output','output'),('config','config/settings.json'),('decisions',None)]:
        parser.add_argument('--'+key,type=Path,default=ROOT/default if default else None)
    for k in ('product','farmer'):
        parser.add_argument('--'+k+'-sheet')
        parser.add_argument('--'+k+'-columns',type=json.loads)
    for k in ('auto','review','margin'):
        parser.add_argument('--'+k,type=float)
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--verbose',action='store_true')
    a=parser.parse_args(argv)
    out=a.output/'preview' if a.dry_run else a.output
    out.mkdir(parents=True,exist_ok=True)
    files=[a.product,a.farmer]
    names=[UPDATED,'Manual_Review_Template.xlsx','Reconciliation_Report.xlsx','Processing_Manifest.json','Execution_Summary.json','execution.log']
    if any(x.resolve()==(out/n).resolve() for x in files+[a.decisions] if x for n in names):
        raise ValueError('Choose a separate output folder to protect inputs')
    log=logging.getLogger('reconcile')
    log.setLevel(logging.DEBUG if a.verbose else logging.INFO)
    for h in list(log.handlers):
        log.removeHandler(h)
        h.close()
    handler=logging.FileHandler(out/'execution.log',mode='a',encoding='utf8')
    handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
    log.addHandler(handler)
    log.addHandler(logging.StreamHandler())
    cfg=json.loads(a.config.read_text(encoding='utf-8-sig'))
    cfg['lookup']=json.loads((a.config.parent/cfg['aliases']).read_text(encoding='utf-8-sig'))
    for k in ('auto','review','margin'):
        if getattr(a,k) is not None:
            cfg[k]=getattr(a,k)
    if not 0<cfg['review']<=cfg['auto']<=100 or not 0<cfg['margin']<=100 or cfg['stock_basis'] not in ('single','packs'):
        raise ValueError('Invalid thresholds or stock basis')
    for k in ('product','farmer'):
        cfg[k].update(getattr(a,k+'_columns') or {})
    hashes=[digest(x) for x in files]
    _,ps,cols,products,ph=read(a.product,cfg['product'],a.product_sheet)
    _,fs,_,farm,fh=read(a.farmer,cfg['farmer'],a.farmer_sheet)
    if not products or not farm:
        raise ValueError('Empty input')
    batch=hashlib.sha256(json.dumps(sorted(json.dumps({k:v for k,v in r.items() if k!='row'},
             sort_keys=True,default=str) for r in farm)).encode()).hexdigest()
    with ZipFile(a.product) as z:
        if batch.encode() in z.comment:
            raise ValueError('Delivery batch already applied')
    binding=hashlib.sha256(''.join(hashes).encode()).hexdigest()
    notes={}
    decisions=review(a.decisions,binding,{r['row']:r['name'] for r in farm},notes)
    for f in farm:
        f['notes']=notes.get(f['row'],'')
    updates=reconcile(farm,products,cfg,decisions)
    edits=changes(ps,cols,updates)
    issues=[]
    def issue(i,ws,r,k,v,msg,action,fix):
        issues.append((files[i].name,ws.title,r,k,v,msg,'Warning',action,fix))
        log.warning('%s row %s %s %s',ws.title,r,k,msg)
    for p in products:
        if p.get('duplicate'):
            issue(0,ps,p['row'],cfg['product']['id'],p.get('id'),'Repeated ID or item code','Excluded from automatic updates','Confirm unique item code')
        if not p['size'] or not p['key']:
            issue(0,ps,p['row'],'Name / unit',p['label'],'Missing name or unsupported pack','Excluded','Correct catalogue')
    accepted=Counter(); held=Counter(); stock=Counter()
    for f in farm:
        log.info('Row %s %s | %s | %s',f['row'],f['name'],f['outcome'],f['status'])
        log.debug('Candidates %s',[(p['row'],s,b) for p,s,b,_ in f['options'][:3]])
        if f['outcome']!='Matched':
            issue(1,fs,f['row'],cfg['farmer']['name'],f['name'],f['reason'],'Withheld','Check catalogue and delivery')
        for k,msg in f.get('errors',{}).items():
            issue(1,fs,f['row'],cfg['farmer'][k],f[k],msg,'Field preserved','Confirm source values and stock basis')
        q=number(f['qty'])
        if q and q>0:
            (accepted if 'applied' in f else held)[str(f['unit'])]+=q
    checks=[]
    def check(label,expected,actual,detail):
        if expected!=actual:
            raise ValueError(f'{label}: expected {expected}, found {actual}')
        checks.append((label,expected,actual,'PASS',detail))
    check('Source accounting',len(farm),len({f['row'] for f in farm if f['outcome']}),'One primary outcome per row')
    for row,(p,old,new,d,group) in updates.items():
        expected=sum(number(f['qty'])/(number(f['pack']) if cfg['stock_basis']=='packs' else 1)
                     for f in group if 'applied' in f)
        if old[2] is not None:
            check(f'Stock row {row}',expected,new[2]-old[2],p['name'])
        if d:
            stock[p['label']]+=d
        for f in group:
            for i,k in enumerate(('price','mrp')):
                if k not in f['errors']:
                    check(f'{k} row {row}',number(f[k]),new[i],p['name'])
    counts=Counter(f['outcome'] for f in farm)
    methods=Counter(f['method'] for f in farm if f['outcome']=='Matched')
    with TemporaryDirectory(dir=out) as tmp:
        folder=Path(tmp)
        if not a.dry_run:
            patch(a.product,folder/UPDATED,ps.title,edits,batch)
            checked=verify(a.product,folder/UPDATED,ps,edits)
            check('Cells verified',sum(s.max_row*s.max_column for s in ps.parent),checked,'Values, formulas, styles, order and unchanged workbook parts')
        check('Original hashes',True,hashes==[digest(x) for x in files],'Both inputs verified by SHA-256')
        summary={'Mode':'Preview' if a.dry_run else 'Applied','Catalogue records':len(products),'Farmer records':len(farm),
                 **{k:counts[k] for k in ['Matched','Ambiguous','Unmatched','Invalid','Conflict','Rejected','Skipped']},
                 'Unique products changed':sum(u[1]!=u[2] for u in updates.values()),'Changed cells':len(edits),
                 **{k+' matches':methods[k] for k in ['Identifier','Exact','Normalized','Alias','Fuzzy','Manual']},
                 **{k+' updates':sum(f['status']==k for f in farm) for k in ('Full','Partial','Skipped')},
                 'Accepted delivery':dict(accepted),'Held delivery':dict(held),'Stock increase':dict(stock),
                 'Automatic match rate':f"{(counts['Matched']-methods['Manual'])/len(farm):.1%}",
                 'Validation checks passed':len(checks),'Processing seconds before reports':round(time.perf_counter()-start,3)}
        reports(folder,products,farm,updates,summary,checks,binding,issues,a.dry_run)
        for file in folder.glob('*.xlsx'):
            book(file)
        summary['Elapsed seconds through report verification']=round(time.perf_counter()-start,3)
        manifest={'product_sha256':hashes[0],'farmer_sha256':hashes[1],'batch':batch,'sheets':[ps.title,fs.title],
                  'headers':[ph,fh],'edited_cells':edits,'decisions':decisions,'notes':notes,'config':cfg,
                  'outputs':{i.name:digest(i) for i in folder.glob('*.xlsx')}}
        for file,data in [('Execution_Summary',summary),('Processing_Manifest',manifest)]:
            (folder/(file+'.json')).write_text(json.dumps(data,indent=2,default=str),encoding='utf8')
        for file in folder.iterdir():
            file.replace(out/file.name)
    log.info('Verified %s. %s',summary['Mode'],edits)
    print(json.dumps(summary,indent=2,default=str))
    return summary


if __name__=='__main__':
    try:
        run()
    except Exception as exc:
        logging.getLogger('reconcile').error('%s',exc)
        raise SystemExit(1)
