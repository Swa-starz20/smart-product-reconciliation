"""Independent checks for this supplied batch only. Run after main.py."""
from collections import Counter
from pathlib import Path
from io import BytesIO
import hashlib, warnings
from openpyxl import load_workbook
from zipfile import ZipFile
from decimal import Decimal

warnings.filterwarnings('ignore',message='Unknown extension is not supported.*')
inputs=sorted(Path('input').glob('*.xls'))
def load(file):
    return load_workbook(BytesIO(file.read_bytes()))
farmer,product=[load(i).active for i in inputs]
out=Path('output')
updated=load(out/'Updated_Product_Details.xlsx').active
report=load(out/'Reconciliation_Report.xlsx')
assert [hashlib.sha256(i.read_bytes()).hexdigest() for i in inputs]==[
    '00a7616fd30db8c7240fb41aa20d990511949f6ce1730878cb5e53ae349e1b87',
    'd64c1f3e4852119968ab7f14498a76d355ac279852916fce42055469f24a9880']
assert product.dimensions==updated.dimensions and product.title==updated.title
changed={}
for line in product:
    for c in line:
        b=updated[c.coordinate]
        assert c._style==b._style
        if c.value!=b.value:
            changed[c.coordinate]=(c.value,b.value)
assert changed=={'G89':(990,1035),'E517':(69,55),'F517':(70,55),'E527':(25,21),'G527':(1,5)}
for r,s in [(89,3),(517,4),(527,7)]:
    assert [updated.cell(r,k).value for k in (5,6)]==[farmer.cell(s,k).value for k in (9,10)]
    assert updated.cell(r,7).value-product.cell(r,7).value==(0 if r==517 else farmer.cell(s,4).value)
ledger=list(report['Source Ledger'].values)[2:]
assert [r[0] for r in ledger]==list(range(2,11))
assert [r[2] for r in ledger]==['Unmatched','Matched','Matched','Unmatched','Unmatched','Matched','Ambiguous','Unmatched','Ambiguous']
assert report['Unchanged Catalogue Products'].max_row==813
assert all(r[3]=='PASS' for r in list(report['Validation Results'].values)[2:])
assert load(out/'Manual_Review_Template.xlsx').active.max_row==9
with ZipFile(inputs[1]) as a, ZipFile(out/'Updated_Product_Details.xlsx') as b:
    assert a.namelist()==b.namelist()
    assert [name for name in a.namelist() if a.read(name)!=b.read(name)]==['xl/worksheets/sheet1.xml']
print('PASS',product.max_row*product.max_column,'cells checked',changed)
profile=['# Input profile','', 'Both files contain OOXML despite their .xls suffix. Both have one sheet, headers in row 1 and no merged cells. Counts below exclude empty rows. Types use Excel cell codes n (number), s (text) and f (formula).','']
for path,s in zip(inputs,[farmer,product]):
    data=[line for line in list(s.rows)[1:] if any(c.value is not None for c in line)]
    profile+=['## '+path.name+' / '+s.title,'',f'{len(data)} records, {s.max_row-1-len(data)} empty rows, {s.max_column} columns.','',
              '| Column | Types | Blank | Distinct populated | Outer spaces | Negative numbers |',
              '|---|---|---:|---:|---:|---:|']
    for h,cells in zip(s[1],zip(*data)):
        values=[c.value for c in cells if str(c.value or '').strip() or c.value==0]
        counts=Counter(c.data_type for c in cells if c.value is not None)
        profile.append(f'| {h.value} | {dict(counts)} | {len(data)-len(values)} | {len(set(values))} | {sum(str(v)!=str(v).strip() for v in values)} | {sum(isinstance(v,(int,float)) and v<0 for v in values)} |')
    profile+=['']
profile+=['## Matching implications','',
'The 814 records end at row 815. Rows 816–818 retain formatting only. The catalogue has 804 distinct product IDs and 813 distinct item codes. Ten IDs appear twice. Parent names recur across sizes and variants. One unit reads 250gm. No reliable identifier is shared with the delivery sheet.',
'','All nine delivery names are distinct. Sale price, MRP and delivered quantity are populated and numeric. No delivery is negative or duplicated. Count of Pack contains nine division formulas. Ordered quantity exceeds delivery for Palak and Raw Banana. Only delivered quantities enter stock.',
'','The catalogue mixes regional names, translated labels, extra spaces and pack descriptions. Category labels differ between sources, including Yellow Capsicum under Vegetables and Salads. Use the measured pack, name and variant together. Text such as Beetroot in a drink name or Flower in Banana Flower does not establish equivalence.',
'','## Independent verification','',f'{product.max_row*product.max_column:,} cells checked. Styles match throughout. The other ten workbook parts are byte-identical. Every source row appears once. Verified changes follow.','',
'| Cell | Before | After |','|---|---:|---:|']+[f'| {k} | {u} | {v} |' for k,(u,v) in changed.items()]
Path('docs/Data_Profiling_Report.md').write_text('\n'.join(profile),encoding='utf8')

