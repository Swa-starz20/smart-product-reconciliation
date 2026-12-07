"""All fixtures are synthetic. No production files are opened by these tests."""
import json
import pytest
from openpyxl import Workbook,load_workbook
from engine import norm,number,reconcile
from main import ROOT,run,UPDATED

@pytest.fixture
def cfg():
    c=json.loads((ROOT/'config/settings.json').read_text())
    c['lookup']=json.loads((ROOT/'config/aliases.json').read_text())
    return c


def product(**kw):
    return dict(dict(name='Cucumber',row=2,unit='Piece',pack=1,price=10,mrp=12,stock=7,id='P',sku='X'),**kw)


def source(**kw):
    return dict(dict(name='Cucumber',row=2,unit='Piece',pack=1,price=11,mrp=13,qty=3),**kw)


@pytest.mark.parametrize('a,b,method',[
    ('Cucumber','Cucumber','Exact'),('CUCUMBER','Cucumber','Normalized'),
    ('  Fresh   fruit ','fresh fruit','Normalized'),('fruit fresh','Fresh fruit','Normalized'),
    ('Cauliflowr','Cauliflower','Fuzzy'),('Spinach','Palak','Alias'),('Bananas','Banana','Alias'),
    ('Cucumber 1 pc','Cucumber','Normalized'),('Ｃucumber','Cucumber','Normalized')])
def test_name(cfg,a,b,method):
    f=source(name=a)
    assert reconcile([f],[product(name=b)],cfg)
    assert f['method']==method


@pytest.mark.parametrize('a,b,kind',[
    ('Red capsicum','Yellow capsicum','Unmatched'),('Apricot','Soy milk','Unmatched'),
    ('Raw banana','Ripe banana','Unmatched')])
def test_rejection(cfg,a,b,kind):
    f=source(name=a)
    assert not reconcile([f],[product(name=b)],cfg)
    assert f['outcome']==kind


def test_units(cfg):
    f=source(unit='kg',pack=.25)
    assert reconcile([f],[product(unit='gm',pack=250)],cfg)[2][2]==[11,13,7]
    assert f['status']=='Partial'


def test_confirmed_pack_count(cfg):
    cfg['stock_basis']='packs'
    assert reconcile([source(unit='kg',pack=.25,qty=2)],[product(unit='gm',pack=250)],cfg)[2][3]==8


@pytest.mark.parametrize('attrs',[{'pack':2},{'unit':'kg'},{'pack':None},{'name':'Cucumber 2 pcs'}])
def test_pack_conflicts(cfg,attrs):
    assert not reconcile([source()],[product(**attrs)],cfg)


def test_ambiguity_and_approval(cfg):
    ps=[product(),product(row=3,id='Y',sku='Z')]
    f=source()
    assert not reconcile([f],ps,cfg) and f['outcome']=='Ambiguous'
    assert list(reconcile([source()],ps,cfg,{2:('APPROVE',3)}))==[3]


def test_duplicate_id(cfg):
    assert not reconcile([source()],[product(),product(row=3,name='Other',sku='B')],cfg)


def test_identifier(cfg):
    f=source(sku='X')
    assert reconcile([f],[product()],cfg) and f['method']=='Identifier'
    assert not reconcile([source(sku='Y')],[product()],cfg)


def test_deliveries(cfg):
    assert reconcile([source(),source(row=3,qty=4)],[product()],cfg)[2][2]==[11,13,14]


@pytest.mark.parametrize('kw',[{},dict(qty=8,price=9),dict(qty=4,mrp=16)])
def test_conflicts(cfg,kw):
    rows=[source(),source(row=3,**kw)]
    assert not reconcile(rows,[product()],cfg)
    assert all(r['outcome']=='Conflict' for r in rows)


@pytest.mark.parametrize('kw,expected',[
    ({'price':None},[10,13,10]),({'mrp':None},[11,12,10]),({'qty':None},[11,13,7]),
    ({'qty':'abc'},[11,13,7]),({'qty':0},[11,13,7]),({'price':0},[10,13,10]),
    ({'price':15},[10,12,10]),({'mrp':'bad'},[11,12,10]),({},[11,13,10])])
def test_fields(cfg,kw,expected):
    assert reconcile([source(**kw)],[product()],cfg)[2][2]==expected


def test_negative(cfg):
    assert not reconcile([source(qty=-1)],[product()],cfg)


def test_missing_stock(cfg):
    assert reconcile([source()],[product(stock=None)],cfg)[2][2][2] is None


def test_decimal():
    assert number('₹1,250.60')+number('0.40')==1251
    assert number('1,20') is None


def fixture(tmp,cfg,duplicate=False):
    paths=[]
    for role,records in [('product',[product(),product(row=3,sku='Z',id='Y')] if duplicate else [product()]),
                         ('farmer',[source()])]:
        wb=Workbook()
        ws=wb.active
        ws.append(list(cfg[role].values())+['Keep'])
        for rec in records:
            ws.append([rec.get(k) for k in cfg[role]]+['=1+1'])
        paths.append(tmp/(role+'.xlsx'))
        wb.save(paths[-1])
    return ['--product',str(paths[0]),'--farmer',str(paths[1]),'--output',str(tmp/'out')]


def test_end_to_end_and_repeat(tmp_path,cfg):
    args=fixture(tmp_path,cfg)
    original=load_workbook(args[1]).active
    out=tmp_path/'out'/UPDATED
    assert run(args)['Changed cells']==3
    ws=load_workbook(out).active
    assert list(ws.values)[0]==list(original.values)[0]
    assert ws.dimensions==original.dimensions
    assert [ws.cell(2,i).value for i in (4,5,6)]==[11,13,10]
    assert ws.cell(2,ws.max_column).value=='=1+1'
    assert run(args)['Changed cells']==3
    with pytest.raises(ValueError,match='already applied'):
        run(['--product',str(out),*args[2:4],'--output',str(tmp_path/'next')])


def test_preview(tmp_path,cfg):
    args=fixture(tmp_path,cfg)
    run(args+['--dry-run'])
    assert not list(tmp_path.rglob(UPDATED))
    assert (tmp_path/'out/preview/Reconciliation_Report.xlsx').exists()


def test_headers(tmp_path,cfg):
    args=fixture(tmp_path,cfg)
    with pytest.raises(ValueError,match='columns'):
        run(args+['--farmer-columns','{"qty":"Unknown"}'])


def test_manual_file(tmp_path,cfg):
    args=fixture(tmp_path,cfg,True)
    assert run(args)['Ambiguous']==1
    wb=load_workbook(tmp_path/'out/Manual_Review_Template.xlsx')
    wb.active['I3']=3
    wb.active['J3']='APPROVE'
    path=tmp_path/'decision.xlsx'
    wb.save(path)
    assert run(args+['--decisions',str(path)])['Manual matches']==1
    assert load_workbook(tmp_path/'out'/UPDATED).active['F3'].value==10
    wb.active['I3']=99
    wb.save(path)
    with pytest.raises(ValueError,match='selection'):
        run(args+['--decisions',str(path)])
