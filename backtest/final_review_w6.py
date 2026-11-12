"""Week 6 FINAL review (Tue Oct 20): all 13 Sun/Mon games incl. MNF, three versions, no model changes.
frozen = backtest/week6_published (Sat 11:42 PM); post = audit_bak/mnf_1550/week7_sun1305/THRESHOLDS.md (Sun 11:49 AM build, reformatted 1:05 PM;
MNF block = Sunday-built MNF) with would-be numbers from audit_bak/mnf_1550 pickles; mnf_final = week7/THRESHOLDS.md
(= MNF_PUBLISHED_LOCKED_1951.json, 7:14 PM build locked 7:51 PM) with current root pickles (19:13 build)."""
import sys,re,json,pickle,collections
sys.path.insert(0,'/workspace/football/backtest')
import full_review_w6 as fr
F=fr.F;B=fr.B
fr.STATS.append('longest completion');fr.SRE='|'.join(re.escape(s) for s in fr.STATS)
fr.PROV['longest completion']=10;fr.TOL['longest completion']=10
GAMES=fr.GAMES+[('WAS','SF','401873008','Mon 8:15 PM ET (MNF)')]
SRC={'frozen':(f'{B}/week6_published/THRESHOLDS.md',f'{B}/week6_published'),
     'post':(f'{F}/audit_bak/mnf_1550/week7_sun1305/THRESHOLDS.md',f'{F}/audit_bak/mnf_1550'),
     'mnf_final':(f'{F}/week7/THRESHOLDS.md',F)}
def loadW(d):
    VP=pickle.load(open(f'{d}/VP.pkl','rb'));US=pickle.load(open(f'{d}/US.pkl','rb'));W_={}
    for k,rows in VP.items():
        for t,nm,st,fl,md in rows: W_.setdefault((t,nm),{})[st]=md
    for (t,nm),v in US['fant'].items(): W_.setdefault((t,nm),{})['fantasy points']=v
    for (t,nm),(lr,lc) in US['long'].items():
        if lr: W_.setdefault((t,nm),{})['longest rush']=lr[1]
        if lc: W_.setdefault((t,nm),{})['longest reception']=lc[1]
    return W_
def box(eid):
    bx=fr.box(eid);d=json.load(open(f'{fr.W}/{eid}.json'));ab=lambda x:fr.E2T.get(x,x)
    lc=collections.defaultdict(int)
    for dr in d.get('drives',{}).get('previous',[]):
        t=ab(dr['team']['abbreviation'])
        for pl in dr.get('plays',[]):
            if pl['type']['text'] in ('Pass Reception','Passing Touchdown') and ' pass ' in pl['text'] and 'incomplete' not in pl['text'] and 'NO PLAY' not in pl['text'].upper():
                lc[t]=max(lc[t],pl.get('statYardage',0))
    for t in lc:
        qbs=[(v.get('pass att',0),k) for k,v in bx['P'].items() if k[0]==t and v.get('pass att',0)>0]
        if qbs: bx['P'][max(qbs)[1]]['longest completion']=lc[t]
    bx['lc']=dict(lc);return bx
QRE=re.compile(r'(2nd-half|2nd-quarter|3rd-quarter|4th-quarter) leader: (?:(.+) by ([\d.]+)|even \(projected margin ([\d.]+)\))$')
def score(lines,bx,W_):
    a,h=bx['a'],bx['h'];ls=bx['ls'];out=[]
    for team,b in lines:
        m=QRE.match(b) if team is None else None
        if m:
            sl={'2nd-half':slice(2,None),'2nd-quarter':slice(1,2),'3rd-quarter':slice(2,3),'4th-quarter':slice(3,4)}[m.group(1)]
            x,y=sum(ls[a][sl]),sum(ls[h][sl]);act='Tie' if x==y else (a if x>y else h);pk='Tie' if m.group(4) else fr.N2T[m.group(2)]
            out.append(dict(team=None,line=b,cat=f'{m.group(1)} leader',hit=int(pk==act),kind='pub',verdict='',actual=(f'{fr.T2FULL[act]} by {abs(x-y)} ({x}-{y})' if act!='Tie' else f'tied {x}-{y}')));continue
        out+=fr.score_game([(team,b)],bx,W_)
    return out
def run():
    Wc={k:loadW(v[1]) for k,v in SRC.items()};Gc={k:fr.parse(v[0]) for k,v in SRC.items()};R={}
    for a,h,eid,ko in GAMES:
        bx=box(eid)
        for ver in SRC:
            g=Gc[ver].get((a,h))
            if g is None: continue
            R[(ver,a,h)]=score(g,bx,Wc[ver])
        R[('box',a,h)]=bx
    return R
if __name__=='__main__':
    R=run();pickle.dump(R,open(f'{B}/w6final/res.pkl','wb'))
    for k,v in R.items():
        if k[0]=='box': continue
        un=[r['line'] for r in v if r['kind']=='unscored']
        n=sum(1 for r in v if r['kind']=='pub' and r['hit'] is not None);hh=sum(r['hit'] for r in v if r['kind']=='pub' and r['hit'] is not None)
        print(k,hh,n,'unscored:',un[:5])
