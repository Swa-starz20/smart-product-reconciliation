"""Audit tables and the batch-bound review form."""
from collections import Counter
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter as letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import CellIsRule
from engine import number


def table(wb,title,headers,rows,banner):
    ws=wb.create_sheet(title)
    ws.sheet_view.showGridLines=False
    ws.append([banner+'   /   '+title])
    headers=headers.split('|')
    ws.append(headers)
    for row in rows:
        ws.append(row)
    ws.merge_cells(start_row=1,start_column=1,end_row=1,end_column=len(headers))
    ws.freeze_panes='B3'
    ws.auto_filter.ref=f'A2:{letter(len(headers))}{ws.max_row}'
    ws.row_dimensions[1].height=32
    ws.row_dimensions[2].height=30
    widths=[]
    for j,h in enumerate(headers,1):
        width=min(55,max(14,len(h)+5,max([len(str(r[j-1] or ''))+3 for r in rows]+[0])))
        widths.append(width)
        ws.column_dimensions[letter(j)].width=width
        if h in ('Status','Result','Outcome','Decision'):
            for word,color in [('PASS','B9EAD9'),('Full','B9EAD9'),('Partial','FCE4AC'),('Pending','FCE4AC'),('FAIL','FFD1C9')]:
                col=letter(j)
                ws.conditional_formatting.add(f'{col}3:{col}{max(3,ws.max_row)}',CellIsRule(
                    operator='equal',formula=[f'"{word}"'],fill=PatternFill('solid',fgColor=color)))
    for i,line in enumerate(ws,1):
        if i>2:
            ws.row_dimensions[i].height=max(25,max(1+len(str(c.value or ''))//max(1,int(w*.86)) for c,w in zip(line,widths))*16+7)
        for c in line:
            if c.data_type=='f':
                c.data_type='s'
            c.font=Font(name='Calibri',size=14 if i==1 else 11,bold=i<=2,color='FFFFFF' if i<=2 else '193448')
            c.fill=PatternFill('solid',fgColor='14334B' if i==1 else '116C70' if i==2 else 'EFF6F8' if i%2 else 'FFFFFF')
            c.alignment=Alignment(vertical='center',wrap_text=i!=1)
            if c.data_type=='n' and any(t in headers[c.column-1].lower() for t in ('price','sale','mrp','score','stock','qty','difference')):
                c.number_format='#,##0.00##'
    return ws


def reports(folder,products,farm,updates,summary,checks,batch,issues,dry):
    wb=Workbook()
    wb.remove(wb.active)
    prefix='PREVIEW' if dry else 'SUDH DESI'
    def add(title,headers,rows):
        return table(wb,title,headers,rows,prefix)
    add('Executive Summary','Measure|Result|Interpretation',
        [(key,v,'Source coverage only' if 'rate' in key else 'By unit' if isinstance(v,dict) else '')
         if not isinstance(v,dict) else (key,', '.join(f'{x} {u}' for u,x in v.items()) or '0','By unit')
         for key,v in summary.items()])
    matched=[]; ambiguous=[]; unmatched=[]; review=[]; ledger=[]; held=set()
    for f in farm:
        r=f['row']; p=f['target']; name=f['name']; opts=f['options']
        suggestions=[f"Row {q['row']} | {q['name']} | {q['label']} | {s:g} | {why or 'compatible'}"
                     for q,s,why,_ in opts[:3]]
        suggestions+=['']*(3-len(suggestions))
        ledger.append((r,name,f['outcome'],f['status'],f['qty'],f['unit'],f['reason'],f.get('notes','')))
        if f['outcome']=='Matched':
            matched.append((r,name,p['row'],p.get('id'),p['name'],f['method'],f['score'],f['reason'],p['label'],f['status']))
        if f['outcome']=='Unmatched':
            unmatched.append((name,r,f['price'],f['mrp'],f['qty'],f['unit'],suggestions[0],opts[0][1] if opts else None,f['reason'],'Check for missing SKU or alias'))
        if f['outcome']=='Ambiguous':
            ambiguous.append((name,r,*suggestions,round(opts[0][1]-opts[1][1],2) if len(opts)>1 else None,f['reason'],'Pending'))
        if f['status']!='Full' and f['outcome'] not in ('Rejected','Skipped'):
            if f['outcome']!='Unmatched':
                held.update(q['row'] for q,s,_,_ in opts if s>=75)
            review.append((batch,r,name,f['label'],*suggestions,' / '.join(f.get('errors',{}).values()) or f['reason'],None,None,None))
    add('Matched Products','Source row|Farmer product|Catalogue row|Product ID|Catalogue name|Method|Score|Reason|Pack|Status',matched)
    audit=[]
    for row,(p,old,new,d,group) in updates.items():
        diff=lambda i:new[i]-old[i] if None not in (new[i],old[i]) else None
        audit.append((p.get('id'),p['name'],row,old[0],new[0],diff(0),old[1],new[1],diff(1),old[2],d,new[2],diff(2),
                      p['label'],', '.join(str(f['row']) for f in group),', '.join(sorted({f['method'] for f in group})),
                      'Partial' if any(f['status']=='Partial' for f in group) else 'Full'))
    add('Change Audit','Product ID|Name|Row|Old sale|New sale|Sale difference|Old MRP|New MRP|MRP difference|Old stock|Applied qty|New stock|Stock difference|Pack|Source rows|Method|Status',audit)
    add('Unmatched Products','Name|Row|Sale price|MRP|Qty|Unit|Closest suggestion|Score|Reason|Next step',unmatched)
    add('Ambiguous Matches','Name|Row|Candidate 1|Candidate 2|Candidate 3|Score gap|Reason|Status',ambiguous)
    add('Data Quality Issues','File|Sheet|Row|Column|Original value|Issue|Severity|Action|Resolution',issues)
    add('Unchanged Catalogue Products','Row|ID|Name|Pack|Reason',
        [(p['row'],p.get('id'),p['name'],p['label'],'Withheld' if p['row'] in held else 'No corresponding delivery')
         for p in products if p['row'] not in updates or updates[p['row']][1]==updates[p['row']][2]])
    add('Validation Results','Check|Expected|Actual|Result|Details',checks)
    add('Source Ledger','Row|Product|Outcome|Status|Qty|Unit|Reason|Review notes',ledger)
    wb.save(folder/'Reconciliation_Report.xlsx')
    form=Workbook()
    form.remove(form.active)
    ws=table(form,'Review','Batch key|Source row|Name|Source pack|Candidate 1|Candidate 2|Candidate 3|Reason|Selected row|Decision|Reviewer notes',review,prefix)
    ws.column_dimensions['A'].hidden=True
    ws.freeze_panes='D3'
    ws.column_dimensions['K'].width=40
    dv=DataValidation(type='list',formula1='"APPROVE,REJECT,SKIP"',allow_blank=True,showErrorMessage=True)
    ws.add_data_validation(dv)
    dv.add('J3:J1048576')
    form.save(folder/'Manual_Review_Template.xlsx')
