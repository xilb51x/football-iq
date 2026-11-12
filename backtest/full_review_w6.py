"""Week 6 full line-by-line review (no model changes). Scores EVERY published line of THRESHOLDS.md against ESPN box scores
(backtest/w6track/espn/<eid>.json). Post-inactives version = week7/THRESHOLDS.md (11:49 AM ET build, reformatted 1:05 PM); HOU@JAX from the
frozen snapshot backtest/week6_published/THRESHOLDS.md (it was dropped from the post-inactives file as already final).
Output: WEEK6_FULL_REVIEW.md, w6review/lines.csv, w6review/short.md."""
import json,re,pickle,unicodedata,csv,collections,numpy as np,sys
F='/workspace/football';B=f'{F}/backtest';W=f'{B}/w6track/espn'
LOGTOL={'pass yds':30,'rush yds':15,'rec yds':15,'pass att':4,'completions':3,'rush att':3,'receptions':1,'team sacks':1,'team total yards':40,'team points':4,'margin':7,'total':7}
PROV={'team FGs':1,'pass TD':1,'INT':1,'rush+rec yds':15,'longest reception':10,'longest rush':10,'fantasy points':5}  # provisional (not in LOG.md)
TOL={**LOGTOL,**PROV}
GAMES=[('HOU','JAX','401872996','9:30 AM ET'),('CAR','PHI','401872998','1:00 PM ET'),('NO','NYG','401873000','1:00 PM ET'),('CHI','ATL','401872999','1:00 PM ET'),('BAL','CLE','401872997','1:00 PM ET'),
       ('NYJ','NE','401873001','1:00 PM ET'),('PIT','TB','401873002','1:00 PM ET'),('TEN','IND','401873003','1:00 PM ET'),('ARI','LA','401873004','4:05 PM ET'),('LAC','KC','401873006','4:25 PM ET'),
       ('BUF','LV','401873005','4:25 PM ET'),('DAL','GB','401873007','8:20 PM ET (SNF)')]
E2T={'LAR':'LA','WSH':'WAS'}
TN={'ARI':'Arizona','ATL':'Atlanta','BAL':'Baltimore','BUF':'Buffalo','CAR':'Carolina','CHI':'Chicago','CLE':'Cleveland','DAL':'Dallas','GB':'Green Bay','HOU':'Houston','IND':'Indianapolis','JAX':'Jacksonville','KC':'Kansas City','LV':'Las Vegas','LAC':'LA Chargers','LA':'LA Rams','NE':'New England','NO':'New Orleans','NYG':'NY Giants','NYJ':'NY Jets','PHI':'Philadelphia','PIT':'Pittsburgh','SF':'San Francisco','TB':'Tampa Bay','TEN':'Tennessee','WAS':'Washington'}
N2T={v:k for k,v in TN.items()}
ORDJ=json.load(open(f'{F}/order.json'))['events'];FULL={e[k]:e[k[0]] for e in ORDJ for k in ('away','home')};T2FULL={v:k for k,v in FULL.items()}
def norm(n):
    n=unicodedata.normalize('NFKD',n).encode('ascii','ignore').decode().lower();n=re.sub(r"[.'’\-]",'',n);n=re.sub(r'\b(jr|sr|ii|iii|iv|v)\b','',n);return ' '.join(n.split())
def r5(x): return int(5*round(x/5))
# ---------------- box score
def box(eid):
    d=json.load(open(f'{W}/{eid}.json'));comp=d['header']['competitions'][0]
    ab=lambda x:E2T.get(x,x)
    sc={ab(c['team']['abbreviation']):int(c['score']) for c in comp['competitors']}
    ls={ab(c['team']['abbreviation']):[int(l.get('displayValue',0)) for l in c.get('linescores',[])] for c in comp['competitors']}
    ha={c['homeAway']:ab(c['team']['abbreviation']) for c in comp['competitors']}
    T={};P={}
    for t in d['boxscore']['teams']:
        s={x['name']:x['displayValue'] for x in t['statistics']};T[ab(t['team']['abbreviation'])]={'yds':int(s['totalYards']),'sacked':int(s['sacksYardsLost'].split('-')[0]),'fg':0}
    for t in d['boxscore']['players']:
        a=ab(t['team']['abbreviation'])
        for s in t['statistics']:
            for x in s['athletes']:
                st=dict(zip(s['labels'],x['stats']));q=P.setdefault((a,norm(x['athlete']['displayName'])),{'name':x['athlete']['displayName']})
                if s['name']=='passing':
                    c,at=st['C/ATT'].split('/');q['completions']=q.get('completions',0)+int(c);q['pass att']=q.get('pass att',0)+int(at);q['pass yds']=q.get('pass yds',0)+int(st['YDS']);q['pass TD']=q.get('pass TD',0)+int(st['TD']);q['INT']=q.get('INT',0)+int(st['INT'])
                elif s['name']=='rushing': q['rush att']=int(st['CAR']);q['rush yds']=int(st['YDS']);q['rush TD']=int(st['TD']);q['longest rush']=int(st['LONG'])
                elif s['name']=='receiving': q['receptions']=int(st['REC']);q['rec yds']=int(st['YDS']);q['rec TD']=int(st['TD']);q['longest reception']=int(st['LONG'])
                elif s['name']=='kicking': T[a]['fg']+=int(st['FG'].split('/')[0])
    for a in T: T[a]['sacks']=T[[x for x in T if x!=a][0]]['sacked']
    for q in P.values():
        if any(k in q for k in ('pass att','rush att','receptions')):
            q.setdefault('rush yds',0);q.setdefault('rec yds',0)
            q['rush+rec yds']=q['rush yds']+q['rec yds']
            q['fantasy points']=round(q.get('receptions',0)+0.1*(q['rush yds']+q['rec yds'])+0.04*q.get('pass yds',0)+4*q.get('pass TD',0)+6*(q.get('rush TD',0)+q.get('rec TD',0))-2*q.get('INT',0),1)
    sp=[]
    for s in d.get('scoringPlays',[]):
        sp.append(dict(team=ab(s['team']['abbreviation']),typ=s['type']['text'],kind=s.get('scoringType',{}).get('name'),text=s['text'],q=s['period']['number']))
    return dict(a=ha['away'],h=ha['home'],sc=sc,ls=ls,T=T,P=P,sp=sp)
# ---------------- parse THRESHOLDS
STATS=['pass att','completions','pass yds','pass TDs','pass TD','INTs','INT','rush att','rush yds','receptions','reception','rec yds','rush+rec yds','longest reception','longest rush','fantasy points (PPR)','fantasy points']
SN={'reception':'receptions','pass TDs':'pass TD','INTs':'INT','fantasy points (PPR)':'fantasy points'}
SRE='|'.join(re.escape(s) for s in STATS)
def parse(path):
    import grading as _gr
    G={};g=None;team=None
    for l in open(path):
        l=l.rstrip('\n')
        m=re.match(r'## (\w+) @ (\w+)\s*$',l) or re.match(r'## .*?\| (.+) at (.+)$',l)
        if m: g=tuple(FULL.get(x,x) for x in m.groups());G[g]=[];team=None;continue
        m=re.match(r'\*\*(.+)\*\*$',l.strip())
        if m and m.group(1) in N2T: team=N2T[m.group(1)];continue
        if g and l.startswith('- '): G[g].append((team,_gr.floor_form(l[2:])))  # LOWER PROBABILITY flag Oct 26 2026: strip ' \u25bd' tag; triplet line -> its graded floor-form line (no-op on floor-form files)
    return G
# ---------------- would-be (blank) values
def loadver(ver):
    if ver=='frozen': d=f'{B}/week6_published'
    else: d=F
    VP=pickle.load(open(f'{d}/VP.pkl','rb'));US=pickle.load(open(f'{d}/US.pkl','rb'))
    W_={}
    for k,rows in VP.items():
        for t,nm,st,fl,md in rows: W_.setdefault((t,nm),{})[st]=md
    for (t,nm),v in US['fant'].items(): W_.setdefault((t,nm),{})['fantasy points']=v
    for (t,nm),(lr,lc) in US['long'].items():
        if lr: W_.setdefault((t,nm),{})['longest rush']=lr[1]
        if lc: W_.setdefault((t,nm),{})['longest reception']=lc[1]
    return W_
def wkey(W_,t,fn):
    c=[nm for (tt,nm) in W_ if tt==t]
    if fn in c: return fn
    ln=norm(fn).split()[-1] if norm(fn).split() else '';ini=fn[0]
    m=[nm for nm in c if '.' in nm and ' ' not in nm and nm[0]==ini and norm(nm.split('.',1)[1])==ln]
    return m[0] if len(m)==1 else None
def rnd(st,v): return r5(v) if ('yds' in st or 'longest' in st) else (round(v,1) if st=='fantasy points' else int(round(v)))
def judge(st,pred,act):
    # Oct 23 2026: grading rule now selectable (backtest/grading.py). Default 'james': stat lines hit iff actual >= projected;
    # margin/total keep tolerance here and are re-graded vs the closing market line by grading.regrade(). GRADE_RULE=tolerance = old rule.
    import grading;return grading.judge(st,pred,act,tol=TOL)
# ---------------- score one game
def score_game(lines,bx,W_):
    a,h=bx['a'],bx['h'];sc=bx['sc'];am=sc[h]-sc[a];out=[]
    P=bx['P'];ls=bx['ls']
    def leader(x,y): return 'Tie' if x==y else (a if x>y else h)
    tds=[s for s in bx['sp'] if s['kind']=='touchdown']
    def scorer(s):
        m=re.match(r"^(.+?) \d+ Yd",s['text']);return m.group(1) if m else s['text'].split(' ')[0]
    def actual_name(t,fn): return P.get((t,norm(fn)))
    tm_lines={}
    for team,b in lines:
        R=dict(team=team,line=b,cat=None,hit=None,kind='pub',actual='',verdict='')
        if team is None:
            m=re.match(r'Winning margin: (.+) by ([\d.]+)$',b)
            if m:
                pk=N2T[m.group(1)];pm=float(m.group(2))*(1 if pk==h else -1)
                aw=T2FULL[h] if am>0 else T2FULL[a] if am<0 else 'tie'
                hw=None if am==0 else int((pm>0)==(am>0));hm=judge('margin',pm,am)
                out.append({**R,'cat':'winner','hit':hw,'actual':f'{aw} by {abs(am)}','pred':pk,'act':(h if am>0 else a)})
                out.append({**R,'line':b+' (margin ±7)','cat':'margin','hit':hm,'actual':f'{aw} by {abs(am)}','pred':pm,'act':am,'err':pm-am});continue
            m=re.match(r'(1st-half|1st-quarter) leader: (?:(.+) by ([\d.]+)|even \(projected margin ([\d.]+)\))$',b)
            if m:
                n=2 if m.group(1)=='1st-half' else 1
                x,y=sum(ls[a][:n]),sum(ls[h][:n]);act=leader(x,y);pk='Tie' if m.group(4) else N2T[m.group(2)]
                out.append({**R,'cat':f'{m.group(1)} leader','hit':int(pk==act),'actual':(f'{T2FULL[act]} by {abs(x-y)} ({x}-{y})' if act!='Tie' else f'tied {x}-{y}')});continue
            m=re.match(r'Total points: ([\d.]+)$',b)
            if m: t_=sc[a]+sc[h];out.append({**R,'cat':'total','hit':judge('total',float(m.group(1)),t_),'actual':str(t_),'pred':float(m.group(1)),'act':t_,'err':float(m.group(1))-t_});continue
            m=re.match(r'Half-time/full-time leader: (.+) / (.+)$',b)
            if m:
                p1=N2T.get(m.group(1),'Tie');p2=N2T[m.group(2)];a1=leader(sum(ls[a][:2]),sum(ls[h][:2]));a2=leader(sc[a],sc[h])
                out.append({**R,'cat':'HT/FT leader','hit':int(p1==a1 and p2==a2),'actual':f"{T2FULL.get(a1,'Tie')} / {T2FULL.get(a2,'Tie')}"});continue
            m=re.match(r'Both teams score points: (yes|no)',b)
            if m: y=sc[a]>0 and sc[h]>0;out.append({**R,'cat':'both teams score','hit':int((m.group(1)=='yes')==y),'actual':'yes' if y else 'no'});continue
            m=re.match(r'Both teams score in every quarter: (yes|no)',b)
            if m: y=all(v>0 for v in ls[a][:4]) and all(v>0 for v in ls[h][:4]);out.append({**R,'cat':'both score every quarter','hit':int((m.group(1)=='yes')==y),'actual':('yes' if y else 'no')+f" ({'-'.join(map(str,ls[a][:4]))} / {'-'.join(map(str,ls[h][:4]))})"});continue
            m=re.match(r'Overtime: (yes|no)',b)
            if m: y=len(ls[a])>4;out.append({**R,'cat':'overtime','hit':int((m.group(1)=='yes')==y),'actual':'yes' if y else 'no'});continue
            m=re.match(r'Defensive or special-teams TD: (yes|no)',b)
            if m:
                ds=[s for s in tds if s['typ'] not in ('Passing Touchdown','Rushing Touchdown')];y=bool(ds)
                out.append({**R,'cat':'def/ST TD','hit':int((m.group(1)=='yes')==y),'actual':('yes: '+'; '.join(f"{s['team']} {s['typ']}" for s in ds)) if y else 'no'});continue
            m=re.match(r'First team to score a TD: (.+) \(',b)
            if m: act=tds[0]['team'] if tds else None;out.append({**R,'cat':'first TD team','hit':int(N2T[m.group(1)]==act),'actual':T2FULL.get(act,'none')});continue
            m=re.match(r'First TD scorer: (.+) \(',b)
            if m: act=scorer(tds[0]) if tds else 'none';out.append({**R,'cat':'first TD scorer','hit':int(norm(m.group(1))==norm(act)),'actual':f"{act} ({tds[0]['typ'].lower()}, {T2FULL[tds[0]['team']]})" if tds else 'none'});continue
            m=re.match(r'Most (rushing|receiving) yards: (.+)$',b)
            if m:
                st='rush yds' if m.group(1)=='rushing' else 'rec yds'
                c=[(v.get(st,0),v['name']) for (t,k),v in P.items() if st in v];mx=max(c)[0];lead=[n for y,n in c if y==mx]
                actt=f"{' / '.join(lead)} {mx}"
                mm=re.match(r'(.+) \((\d+)%\)$',m.group(2))
                if mm: out.append({**R,'cat':f'most {m.group(1)} yds','hit':int(any(norm(mm.group(1))==norm(x) for x in lead)),'actual':actt})
                else:
                    mb=re.search(r'\(([^,()]+?)(?:,| at) (\d+)%\)',m.group(2));nm=mb.group(1) if mb else None
                    ok=bool(nm) and any(norm(nm)==norm(x) for x in lead)
                    out.append({**R,'cat':f'most {m.group(1)} yds','kind':'blank','actual':actt,'verdict':('missed opportunity (the likeliest leader, '+nm+', did lead)') if ok else ('justified ('+(nm or 'the likeliest pick')+' did not lead)')})
                continue
            out.append({**R,'cat':'other game line','kind':'unscored','actual':'not scored (unrecognized line)'});continue
        # ---- team lines
        m=re.match(rf"{re.escape(TN[team])} ([\d.]+) team (points|FGs?|sacks?|total yards)$",b)
        if m:
            st={'points':'team points','FG':'team FGs','FGs':'team FGs','sacks':'team sacks','sack':'team sacks','total yards':'team total yards'}[m.group(2)]
            av={'team points':sc[team],'team FGs':bx['T'][team]['fg'],'team sacks':bx['T'][team]['sacks'],'team total yards':bx['T'][team]['yds']}[st];p=float(m.group(1))
            out.append({**R,'cat':st,'hit':judge(st,p,av),'actual':str(av),'pred':p,'act':av,'err':p-av});continue
        m=re.match(rf"{re.escape(TN[team])} team (sacks): blank, (.+)$",b)
        if m: out.append({**R,'cat':'team sacks','kind':'blank','actual':str(bx['T'][team]['sacks']),'verdict':'no model number (blank by necessity)'});continue
        # ---- anytime TD
        m=re.match(r'(.+) anytime TD \((\d+)%\)$',b)
        if m:
            q=actual_name(team,m.group(1))
            if q is None: out.append({**R,'cat':'anytime TD','kind':'dnp','actual':'did not play'});continue
            n=q.get('rush TD',0)+q.get('rec TD',0);out.append({**R,'cat':'anytime TD','hit':int(n>0),'actual':f'{n} TD' if n else 'no TD'});continue
        # ---- player numeric
        m=re.match(rf"^(.+?) ([\d.]+) ({SRE})$",b)
        if m:
            fn,v,st=m.group(1),float(m.group(2)),SN.get(m.group(3),m.group(3));q=actual_name(team,fn)
            if q is None: out.append({**R,'cat':st,'kind':'dnp','actual':'did not play','who':fn});continue
            av=q.get(st,0);out.append({**R,'cat':st,'hit':judge(st,v,av),'actual':str(av),'pred':v,'act':av,'err':v-av,'who':fn});continue
        # ---- player blanks
        m=re.match(rf"^(.+?) ((?:{SRE})(?: / (?:{SRE}))*): blank, (.+)$",b) or re.match(r"^(.+?)(): blank, (.+)$",b)
        if m:
            fn,sts,rsn=m.group(1),m.group(2),m.group(3);q=actual_name(team,fn);wk=wkey(W_,team,fn);wv=W_.get((team,wk),{}) if wk else {}
            sl=[SN.get(s,s) for s in sts.split(' / ')] if sts else [s for s in ('pass att','completions','pass yds','rush att','rush yds','receptions','rec yds') if s in wv]
            if q is None: out.append({**R,'cat':'blank','kind':'blank','actual':'did not play','verdict':'justified (did not play)','who':fn});continue
            parts=[];hits=0;n=0
            for s in sl:
                av=q.get(s,0)
                if s in wv:
                    wb=rnd(s,wv[s]);hh=judge(s,wb,av);hits+=hh;n+=1;parts.append(f"{s} {av} (would-be {wb}, {'would hit' if hh else 'would miss'})")
                else: parts.append(f"{s} {av} (no model number)")
            if not sl: parts=[f"{k} {q[k]}" for k in ('pass yds','rush att','rush yds','receptions','rec yds') if k in q]
            vd=('no model number (blank by necessity)' if n==0 else ('missed opportunity' if hits*2>=n and hits>0 else 'justified (volatile result)'))
            out.append({**R,'cat':'blank','kind':'blank','actual':'; '.join(parts),'verdict':vd,'who':fn,'bh':hits,'bn':n});continue
        out.append({**R,'cat':'other','kind':'unscored','actual':'not scored (unrecognized line)'})
    return out
def fmt(r):
    b=r['line']
    if r['kind']=='dnp': return f"{b}, did not play"
    if r['kind']=='blank': return f"{b} — actual {r['actual']}; {r['verdict']}"
    if r['kind']=='unscored': return f"{b} — {r['actual']}"
    tag=' [provisional tolerance]' if r['cat'] in PROV else ''
    return f"{b}, actual {r['actual']}, {'hit' if r['hit'] else 'miss'}{tag}"
def run(ver_files):
    res={}
    for a,h,eid,ko in GAMES:
        ver='frozen' if (a,h)==('HOU','JAX') else ver_files
        path=f'{B}/week6_published/THRESHOLDS.md' if ver=='frozen' else f'{F}/week7/THRESHOLDS.md'
        G=parse(path);bx=box(eid);res[(a,h)]=(ver,ko,bx,score_game(G[(a,h)],bx,loadver(ver)))
    return res
if __name__=='__main__':
    RES=run('post')
    # frozen on all 12 for the comparison
    RESF={}
    for a,h,eid,ko in GAMES:
        G=parse(f'{B}/week6_published/THRESHOLDS.md');bx=box(eid);RESF[(a,h)]=score_game(G[(a,h)],bx,loadver('frozen'))
    pickle.dump((RES,RESF),open(f'{B}/w6review/res.pkl','wb'))
    with open(f'{B}/w6review/lines.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(['version','game','team','line','cat','kind','actual','hit','verdict'])
        for (a,h),(ver,ko,bx,rows) in RES.items():
            for r in rows: w.writerow([ver,f'{a}@{h}',r['team'] or '',r['line'],r['cat'],r['kind'],r['actual'],'' if r['hit'] is None else r['hit'],r['verdict']])
        for (a,h),rows in RESF.items():
            for r in rows: w.writerow(['frozen_all',f'{a}@{h}',r['team'] or '',r['line'],r['cat'],r['kind'],r['actual'],'' if r['hit'] is None else r['hit'],r['verdict']])
    print('ok')
