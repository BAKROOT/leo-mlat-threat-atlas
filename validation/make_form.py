"""Build the form for the human raters from the blind cards (validation/cards/). The records and the rubric are those of the
model panel; only the layout and the wording for people differ. Run from the repository root:
  python validation/make_form.py   -> validation/Expert_rating_form.xlsx   (needs openpyxl)"""
import re,glob
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import FormulaRule
from openpyxl.utils import get_column_letter as L
C='validation/cards/'
txt=[open(f,encoding='utf-8').read() for f in sorted(glob.glob(C+'*.txt'))]
# the cards keep the British spelling shown to the models; the form for people uses American spelling (words only, titles of cited papers unchanged)
US={"Authorised": "Authorized", "Localisation": "Localization", "Synchronisation": "Synchronization", "Synchronisation-policy": "Synchronization-policy", "authorised": "authorized", "centre": "center", "defences": "defenses", "localisation": "localization", "modelling": "modeling", "organisational": "organizational", "organised": "organized", "prioritise": "prioritize", "realised": "realized", "synchronisation": "synchronization", "synchronised": "synchronized", "time-synchronised": "time-synchronized", "virtualisation": "virtualization"}
us=lambda s:re.sub(r'[A-Za-z-]+',lambda m:US.get(m[0],m[0]),s)
assets=re.findall(r'^(A\d\.\d) \| ([^|]+) \| (L\d) \| ([^|]+) \| TB: (.+)$',txt[0],re.M); assert len(assets)==27
assets=[tuple(us(x) for x in a) for a in assets]
an={a[0]:a[1].strip() for a in assets}
recs=[]
for t in txt:
    body=t.split('THREAT RECORDS (',1)[1].rsplit('\nNow produce',1)[0]
    for r in re.split(r'\n(?=\[T\d\.\d\d\] )',body)[1:]:
        m=re.match(r'\[(T\d\.\d\d)\] Layer (L\d) \| (.+)\n',r)
        g=lambda k:re.search(r'^'+re.escape(k)+r': (.+)$',r,re.M).group(1).strip()
        ass=g('Asset(s) named by the authors').split(', ')
        src=[re.sub(r'^\s+- #\d+ ','',s) for s in re.findall(r'^\s+- #.+$',r,re.M)]
        src=[s.replace('path evidence (non-malicious failure)','accidental failure, not an attack').replace('; attack evidence]',']') for s in src]
        recs.append((m[1],m[2],us(m[3].strip()),us(g('Mechanism')),us(g('Attack vector')),'\n'.join(f'{a} {an[a]}' for a in ass),'\n'.join('• '+s for s in src) or 'None cited'))
assert len(recs)==20
F='Arial'; navy='1F3A5F'
f=lambda **k:Font(name=F,size=k.pop('size',10),**k)
wrap=Alignment(wrap_text=True,vertical='top'); thin=Side(style='thin',color='BFC5CE'); box=Border(left=thin,right=thin,top=thin,bottom=thin)
hd=PatternFill('solid',fgColor=navy); inp=PatternFill('solid',fgColor='FFF9DB'); sec=PatternFill('solid',fgColor='E6ECF4'); gray=PatternFill('solid',fgColor='EFEFEF')
wb=Workbook()
def title(ws,s,n):
    ws.sheet_view.showGridLines=False
    ws['A1']=s; ws['A1'].font=f(size=15,bold=True,color=navy); ws.row_dimensions[1].height=24
def est(s,w): return sum(max(1,-(-len(p)//max(1,int(w*1.08)))) for p in str(s).split('\n'))
def fit(ws,r,cols,extra=4):
    ws.row_dimensions[r].height=min(400,max(est(ws.cell(r,c).value or '',ws.column_dimensions[L(c)].width) for c in cols)*13.2+extra)
def table(ws,r,head,rows,first_bold=True):
    for j,h in enumerate(head,1):
        c=ws.cell(r,j,h); c.font=f(bold=True,color='FFFFFF'); c.fill=hd; c.alignment=wrap; c.border=box
    for row in rows:
        r+=1
        for j,v in enumerate(row,1):
            c=ws.cell(r,j,v); c.font=f(bold=first_bold and j==1); c.alignment=wrap; c.border=box
        fit(ws,r,range(1,len(row)+1))
    return r+2
def head(ws,r,s): ws.cell(r,1,s).font=f(size=12,bold=True,color=navy); return r+1
# 1 start
ws=wb.active; ws.title='1 Start here'; ws.column_dimensions['A'].width=30; ws.column_dimensions['B'].width=95
title(ws,'Expert rating form: 20 threats to space-based multilateration',2)
ws['A2']='CISUC, University of Coimbra: Bilal Ahmad Kamal, Tiago Cruz, Naghmeh Ivaki'; ws['A2'].font=f(color='555555')
r=table(ws,4,['Step','What to do'],[
 ('1. Read','Sheet 2 (the system, about 5 minutes) and sheet 3 (the scales, about 10 minutes).'),
 ('2. Rate','Sheet 4: one row per threat. Fill in the yellow cells only; most have a drop-down list. A gray example row shows the format.'),
 ('3. Comment','Sheet 5: threats you miss, and places where the scales were unclear. This is optional but very useful to us.'),
 ('4. Return','Save the file and send it back by email to Bilal Ahmad Kamal (bilal@dei.uc.pt).'),
 ('Short of time?','Rate the layer closest to your field first (4 to 6 threats). A partly filled form is still useful.')])
r=head(ws,r,'Please')
r=table(ws,r,['Rule','Why'],[
 ('Use only this file and your own knowledge','Our own ratings are left out on purpose. Please do not look up our paper, catalog or repository before you send the form.'),
 ('Do not discuss the threats with other raters','We measure the agreement between independent experts.'),
 ('Disagree freely','A threat may be wrong, duplicated or out of scope. Finding this is the purpose of the study.'),
 ('Leave a cell empty if you cannot decide','Please say why in the comment. An empty cell is better than a guess.'),
 ('Stay at the level of classification and risk','Please do not add attack parameters, procedures or tools.')])
r=head(ws,r,'About you (yellow cells)')
start=r
for q in ['Name','Affiliation and position','Main field','Years of experience in this field','Date completed','May we thank you by name in the paper?','Any link with the authors or the SATERA project?']:
    ws.cell(r,1,q).font=f(bold=True); ws.cell(r,1).alignment=wrap; ws.cell(r,1).border=box
    c=ws.cell(r,2); c.fill=inp; c.border=box; c.font=f(color='0000FF'); c.alignment=wrap; ws.row_dimensions[r].height=28 if len(q)>30 else 18; r+=1
dv=DataValidation(type='list',formula1='"Satellite security,GNSS and timing,ADS-B and multilateration,Cyber-physical security,Other"',allow_blank=True); ws.add_data_validation(dv); dv.add(f'B{start+2}')
dv=DataValidation(type='list',formula1='"Yes,No"',allow_blank=True); ws.add_data_validation(dv); dv.add(f'B{start+5}')
r+=1; r=head(ws,r,'How we use your answers')
c=ws.cell(r,1,'We use the ratings only to measure the agreement between experts and with our catalog (Krippendorff\'s alpha). Results are reported in aggregate, and individual answers are not linked to a name. You may stop at any time or ask us to delete your answers before the results are published.')
ws.merge_cells(start_row=r,start_column=1,end_row=r,end_column=2); c.alignment=wrap; c.font=f(); ws.row_dimensions[r].height=44
r+=2; ws.cell(r,1,'Threats fully rated').font=f(bold=True); ws.cell(r,2,"=COUNTIF('4 Rating'!V7:V26,\"complete\")&\" of 20\"").font=f(bold=True)
# 2 system
ws=wb.create_sheet('2 System'); [ws.column_dimensions.__setitem__ for _ in ()]
for k,w in zip('ABCDE',[20,44,8,72,14]): ws.column_dimensions[k].width=w
title(ws,'The system',5)
SY=[('e_h ~ h*eps','e_h ≈ h·ε'),('eps = c*delta','ε = c·δ'),('eps >= eps_det(h, gamma)','ε ≥ ε_det(h, γ)'),('h* = e_req / (c * delta_cov)','h* = e_req / (c·δ_cov)'),('delta_cov','δ_cov'),('offset delta','offset δ'),('channel Phi','channel Φ'),(' iff ',' if and only if ')]
def sym(x):
    for a,b in SY:
        assert a in x,a; x=x.replace(a,b)
    assert 'eps' not in x and 'delta' not in x,x
    return x
t=txt[0]; para=lambda a,b:re.search(re.escape(a)+r'.*?\n(.*?)\n\n'+re.escape(b),t,re.S).group(1).strip()
def block(r,h,s):
    r=head(ws,r,h); c=ws.cell(r,1,s); ws.merge_cells(start_row=r,start_column=1,end_row=r,end_column=5); c.alignment=wrap; c.font=f(); ws.row_dimensions[r].height=est(s,158)*13.5+6; return r+2
r=block(3,'System under review',para('SYSTEM UNDER REVIEW','LAYERS').replace('Central Processing Station,','Central Processing Station (CPS),'))
r=block(r,'Layers',re.sub(r' (L[234]) ',r'\n\1 ',para('LAYERS\n'[:-1],'ASSET REGISTER')))
r=block(r,'Trust boundaries',re.sub(r' (TB[123]) (payload|links|processing)',r'\n\1 \2',para('TRUST BOUNDARIES','TIMING')))
r=block(r,'Timing dependency and how an effect travels',sym(para('TIMING DEPENDENCY','ASSUMPTIONS')))
r=block(r,'Assumptions of the analysis',re.sub(r' (W[234]) ',r'\n\1 ',para('ASSUMPTIONS OF THE ANALYSIS','DEFINITIONS')))
r=head(ws,r,'Assets (27)'); r=table(ws,r,['ID','Asset','Layer','Function','Trust boundary'],[(a,b.strip(),c,d.strip(),e.strip()) for a,b,c,d,e in assets])
# 3 scales
ws=wb.create_sheet('3 Scales')
for k,w in zip('ABC',[22,42,92]): ws.column_dimensions[k].width=w
title(ws,'The scales',3); r=head(ws,3,'STRIDE-τ category (choose one primary; a secondary one is optional)')
r=table(ws,r,['Code','Name','Meaning'],[
('S','Spoofing','Fabricating an emission or observation attributable to a source.'),
('T','Tampering','Biasing, modifying or replay-corrupting an existing observable, data store or configuration.'),
('R','Repudiation','Acting without reliable attribution.'),
('I','Information disclosure','Keys, configuration, precise ephemerides or non-public traffic revealed.'),
('D','Denial of service','Suppressing or degrading the measurements or the geometric observability.'),
('E','Elevation of privilege','Gaining control of a platform, host or command path.'),
('tau','Temporal integrity','The primary effect is an offset, drift or delay in the time reference of an asset on the timing dependency. Test: assume every message is authenticated with sound cryptography; if the threat still achieves a time offset, it is tau.')])
r=head(ws,r,'Evidence level (the strongest published support for the threat)')
r=table(ws,r,['Code','Name','Meaning'],[('E3','Observed','Observed in operation or documented incident.'),('E2','Demonstrated','Demonstrated on real hardware.'),('E1','Simulated','Simulated or proof of concept.'),('E0','Theoretical','Theoretical or survey.'),('P','Postulated','No published mechanism.')])
r=head(ws,r,'Adversary class (choose the main one)')
r=table(ws,r,['Code','Name','Usual tier'],[('AC1','Deceptive or deceived aircraft','T1'),('AC2','RF-local emitter','T1'),('AC3','Synchronized multi-emitter','T2'),('AC4','Timing adversary','T2 to T3'),('AC5','Link adversary','T2 to T3'),('AC6','Ground-segment intruder','T2'),('AC7','Insider or supplier with authorized access','T2')])
r=head(ws,r,'Tier (the capability the attack needs)')
r=table(ws,r,['Code','Name','Meaning'],[('T1p','Individual, public tools','Commercial software-defined radios and public tools.'),('T1c','Individual, custom software','Cost of the order of 1,000 EUR.'),('T2','Organized group','Several time-synchronized transmitters, published ephemerides, remote IT access.'),('T3','State-level actor','Tracks satellites, can place an insider, sustains operations.'),('T3x','T3 plus a second class','Tier T3 with an insider or with two adversary classes.')])
r=head(ws,r,'PA-DREAD scores (whole numbers from 1 to 5; 5 is the riskier end)')
r=table(ws,r,['Score','Question','Anchors'],[
('D  Damage','What is the worst consequence at air traffic management?','5 displacement: a real aircraft shown at a wrong position with a nominal integrity mark\n4 deception: a fabricated target or a wrong integrity verdict\n3 regional denial or flagged degradation (Affected users 3 or more)\n2 local denial (Affected users 2 or less)\n1 disclosure only\nn/a for an enabler: a threat with no consequence of its own, which only makes another threat easier or harder to detect'),
('R  Reproducibility','How strong is the published evidence?','5 for E3, 4 for E2, 3 for E1, 2 for E0, 1 for P\nSubtract 1 (minimum 1) if the evidence comes only from another kind of system, such as terrestrial multilateration, a ground GNSS receiver or another satellite network. Accidental failures do not raise the level.'),
('E  Exploitability','How capable must the attacker be?','5 for T1p, 4 for T1c, 3 for T2, 2 for T3, 1 for T3x'),
('A  Affected users','How far does the final effect reach?','5 whole constellation\n4 several footprints\n3 one footprint\n2 several aircraft\n1 one aircraft'),
('Di  Discoverability','Which layer is the first whose checks detect it?','1 at L1, 2 at L2, 3 at L3, 4 only at L4, 5 no check detects it\nGive it twice: for a strong pass (assumption W2) and for a weak pass (assumption W3), see sheet 2.'),
('Confidence','How sure are you of this row?','1 a guess to 5 certain')])
# 4 rating
ws=wb.create_sheet('4 Rating'); title(ws,'Rate the 20 threats',22)
ws['A2']='Fill in the yellow cells. Codes and anchors are on sheet 3. Leave a cell empty if you cannot decide, and say why in the comment.'; ws['A2'].font=f(color='555555')
heads=['ID','Layer','Threat','Mechanism','Attack vector','Assets','Published sources cited','Valid threat?','STRIDE-τ primary','STRIDE-τ secondary','Evidence level','Adversary class','Tier','D','R','E','A','Di strong','Di weak','Confidence','Comment','Status']
W=[8,7,22,46,27,27,60,13,10,11,10,11,8,6,6,6,6,8,8,11,44,13]
for j,(h,w) in enumerate(zip(heads,W),1):
    ws.column_dimensions[L(j)].width=w
    c=ws.cell(5,j,h); c.font=f(bold=True,color='FFFFFF'); c.fill=hd; c.border=box; c.alignment=Alignment(wrap_text=True,vertical='center',horizontal='center' if j>7 else 'left')
ws.row_dimensions[5].height=32
for a,b,s in [(1,7,'The threat (read only)'),(8,21,'Your rating'),(22,22,'')]:
    ws.merge_cells(start_row=4,start_column=a,end_row=4,end_column=b) if b>a else None
    c=ws.cell(4,a,s); c.font=f(bold=True,color=navy); c.fill=sec; c.alignment=Alignment(horizontal='left')
ex=['Example','L1','Dummy threat','Example only: these values belong to no threat in the list.','','','','valid','S','none','E1','AC2','T1p',4,3,5,2,3,3,3,'One or two short sentences are enough.','(example)']
for j,v in enumerate(ex,1):
    c=ws.cell(6,j,v); c.fill=gray; c.border=box; c.font=f(italic=True,color='666666'); c.alignment=Alignment(wrap_text=True,vertical='top',horizontal='center' if 8<=j<=20 or j==22 else 'left')
ws.row_dimensions[6].height=32
for i,rec in enumerate(recs):
    r=7+i
    for j,v in enumerate(rec,1):
        c=ws.cell(r,j,v); c.font=f(bold=j in(1,3)); c.alignment=wrap; c.border=box
    for j in range(8,22):
        c=ws.cell(r,j); c.fill=inp; c.border=box; c.font=f(color='0000FF'); c.alignment=Alignment(wrap_text=True,vertical='top',horizontal='left' if j==21 else 'center')
    n=f'COUNTBLANK(H{r}:I{r})+COUNTBLANK(K{r}:T{r})'
    c=ws.cell(r,22,f'=IF({n}=0,"complete",IF({n}=12,"to do",{n}&" empty"))'); c.font=f(); c.border=box; c.alignment=Alignment(vertical='top',horizontal='center')
    fit(ws,r,range(1,8),8)
def dvl(col,items,msg,strict=True):
    d=DataValidation(type='list',formula1='"'+','.join(items)+'"',allow_blank=True,showErrorMessage=strict,showInputMessage=True); d.prompt=msg; d.promptTitle='Choose'; d.error='Please choose a value from the list, or leave the cell empty.'; d.errorTitle='Not in the list'
    ws.add_data_validation(d); d.add(f'{col}7:{col}26')
st=['S','T','R','I','D','E','tau']; n5=['1','2','3','4','5']
dvl('H',['valid','duplicate','not a threat','out of scope'],'Is this a valid, distinct threat? If not, say why in the comment.')
dvl('I',st,'One primary category.'); dvl('J',['none']+st,'Optional. For two categories, type both, for example T, D.',False)
dvl('K',['P','E0','E1','E2','E3'],'Strongest published support.'); dvl('L',['AC%d'%i for i in range(1,8)],'The main adversary class.'); dvl('M',['T1p','T1c','T2','T3','T3x'],'Capability needed.')
dvl('N',n5+['n/a'],'Damage. n/a only for an enabler.')
for c,m in zip('OPQRST',['Reproducibility','Exploitability','Affected users','Discoverability, strong pass','Discoverability, weak pass','1 a guess, 5 certain']): dvl(c,n5,m)
ws.conditional_formatting.add('V7:V26',FormulaRule(formula=['$V7="complete"'],fill=PatternFill('solid',bgColor='CFE8D5')))
ws.freeze_panes='D6'
# 5 comments
ws=wb.create_sheet('5 Comments')
for k,w in zip('ABCD',[8,46,12,86]): ws.column_dimensions[k].width=w
title(ws,'Your comments (optional)',4)
def ask(r,h,hs,n):
    r=head(ws,r,h)
    for j,x in enumerate(hs,1):
        c=ws.cell(r,j,x); c.font=f(bold=True,color='FFFFFF'); c.fill=hd; c.border=box; c.alignment=wrap
    for i in range(1,n+1):
        for j in range(1,5):
            c=ws.cell(r+i,j,i if j==1 else None); c.border=box; c.font=f(color='0000FF' if j>1 else None); c.alignment=wrap
            if j>1: c.fill=inp
        ws.row_dimensions[r+i].height=30
    return r+n+2
r=ask(3,'Threats you expect for this system that are not among the 20 (the full list has more)',['No.','Threat','Layer','Why it matters'],5)
r=ask(r,'Places where the scales did not let you decide',['No.','Scale or threat','Layer','What was unclear'],5)
r=ask(r,'Your overall view of the threat model',['No.','Topic','Layer','Comment'],3)
for ws in wb:
    ws.page_setup.orientation='landscape'; ws.page_setup.paperSize=9 if ws.title!='4 Rating' else 8; ws.page_setup.fitToWidth=1; ws.page_setup.fitToHeight=0; ws.sheet_properties.pageSetUpPr.fitToPage=True
    ws.page_margins.left=ws.page_margins.right=0.4
wb['4 Rating'].print_title_rows='4:5'
wb.properties.creator='Bilal Ahmad Kamal'; wb.properties.title='Expert rating form: 20 threats to space-based multilateration'
for row in wb['2 System'].iter_rows():
    for c in row:
        if isinstance(c.value,str): c.value=us(c.value)
O='validation/Expert_rating_form.xlsx'; wb.save(O); print(O)
