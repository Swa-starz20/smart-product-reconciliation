"""Read typed cells, patch only target values, compare every cell after save."""
from pathlib import Path
import hashlib, re, warnings
from io import BytesIO
from zipfile import ZipFile, is_zipfile
from xml.etree import ElementTree as ET
from posixpath import normpath,join
from openpyxl import load_workbook
from engine import norm,number


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def book(path):
    if not is_zipfile(path):
        raise ValueError('Expected OOXML workbook. Convert binary XLS to XLSX in Excel first.')
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore',message='Unknown extension is not supported.*')
        return load_workbook(BytesIO(Path(path).read_bytes()))


def read(path, mapping, sheet=None):
    wb=book(path)
    ws=wb[sheet] if sheet else wb.active
    for line in ws.iter_rows(max_row=min(50,ws.max_row)):
        names=[norm(c.value) for c in line]
        if all(names.count(norm(v))==1 for v in mapping.values()):
            cols={k:names.index(norm(v))+1 for k,v in mapping.items()}
            if len(set(cols.values()))!=len(cols):
                raise ValueError('Duplicate column mapping')
            header=line[0].row
            break
    else:
        raise ValueError(f'Missing or duplicate mandatory columns in {ws.title}')
    rows=[dict(row=line[0].row,**{k:line[i-1].value for k,i in cols.items()})
          for line in ws.iter_rows(min_row=header+1) if any(c.value is not None for c in line)]
    return wb,ws,cols,rows,header


def sheet_part(z,title):
    sheet=next(s for s in ET.fromstring(z.read('xl/workbook.xml')).findall('.//{*}sheet')
               if s.get('name')==title)
    rid=next(v for k,v in sheet.attrib.items() if k.endswith('}id'))
    target=next(r.get('Target') for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
                if r.get('Id')==rid)
    return normpath(join('xl',target)).lstrip('/')


def changes(ws,cols,updates):
    return {ws.cell(row,cols[k]).coordinate:v for row,(_,old,new,_,_) in updates.items()
            for k,u,v in zip(('price','mrp','stock'),old,new) if u!=v}


def patch(src,out,title,edits,batch):
    with ZipFile(src) as z, ZipFile(out,'w') as dest:
        part=sheet_part(z,title)
        for info in z.infolist():
            data=z.read(info)
            if info.filename==part:
                for ref,value in edits.items():
                    pattern=rb'(<c\b(?=[^>]*\br="'+ref.encode()+rb'")[^>]*>\s*<v>)[^<]*(</v>)'
                    data,n=re.subn(pattern,lambda m:m[1]+format(value,'f').encode()+m[2],data)
                    if n!=1:
                        raise ValueError(f'Unsupported target cell {ref}')
            dest.writestr(info,data)
        dest.comment=z.comment+b'\nDelivery:'+batch.encode()


def verify(src,out,ws,edits):
    new=book(out)
    wb=ws.parent
    if new.sheetnames!=wb.sheetnames:
        raise ValueError('Sheet order changed')
    checked=0
    for a,b in zip(wb,new):
        if a.dimensions!=b.dimensions:
            raise ValueError('Dimensions changed')
        for line in a:
            for cell in line:
                other=b[cell.coordinate]
                target=a==ws and cell.coordinate in edits
                ok=number(other.value)==edits[cell.coordinate] if target else cell.value==other.value
                if not ok or other._style!=cell._style:
                    raise ValueError(f'Unexpected value or style in {a.title} {cell.coordinate}')
                checked+=1
    with ZipFile(src) as z, ZipFile(out) as y:
        part=sheet_part(z,ws.title)
        if z.namelist()!=y.namelist() or any(z.read(k)!=y.read(k) for k in z.namelist() if k!=part):
            raise ValueError('Unexpected workbook part change')
    return checked


def review(path,batch,rows,notes_by_row):
    if not path:
        return {}
    decisions={}
    for line in book(path).active.iter_rows(min_row=3,values_only=True):
        key,row,name,*rest=line
        selected,action,notes=rest[-3:]
        if not action:
            continue
        if key!=batch or row not in rows or row in decisions or rows[row]!=name:
            raise ValueError('Stale or duplicate review record')
        notes_by_row[row]=notes
        decisions[row]=(str(action).strip().upper(),selected)
    return decisions
