"""Week 6 projection tracker (no model changes). Scores both projection versions against ESPN box scores
(site.api.espn.com summary endpoint) for games that are Final. Usage: python3 track_week6.py [eid ...]  (default: all final games on ESPN scoreboard Oct 18-19 except MNF)
Writes w6track/lines.csv (all scored lines, both versions) and prints per-game JSON summary."""
import json,re,sys,os,unicodedata,urllib.request,csv
B='/workspace/football/backtest';W=f'{B}/w6track'
TOL={'pass yds':30,'rush yds':15,'rec yds':15,'pass att':4,'completions':3,'rush att':3,'receptions':1,'team sacks':1,'team total yards':40,'team points':4,'margin':7,'total':7}
TN={'ARI':'Arizona','ATL':'Atlanta','BAL':'Baltimore','BUF':'Buffalo','CAR':'Carolina','CHI':'Chicago','CLE':'Cleveland','DAL':'Dallas','GB':'Green Bay','HOU':'Houston','IND':'Indianapolis','JAX':'Jacksonville','KC':'Kansas City','LV':'Las Vegas','LAC':'LA Chargers','LA':'LA Rams','NE':'New England','NO':'New Orleans','NYG':'NY Giants','NYJ':'NY Jets','PHI':'Philadelphia','PIT':'Pittsburgh','SF':'San Francisco','TB':'Tampa Bay','TEN':'Tennessee','WAS':'Washington','SEA':'Seattle','DEN':'Denver'}
N2T={v:k for k,v in TN.items()}
E2T={'LAR':'LA','WSH':'WAS'}
ORD=json.load(open('/workspace/football/order.json'))['events'];FULL2T={e[k]:e[k[0]] for e in ORD for k in ('away','home')}
def norm(n):
    n=unicodedata.normalize('NFKD',n).encode('ascii','ignore').decode().lower()
    n=re.sub(r"[.'’\-]",'',n);n=re.sub(r'\b(jr|sr|ii|iii|iv|v)\b','',n);return ' '.join(n.split())
def box(eid):
    p=f'{W}/espn/{eid}.json'
    d=json.load(open(p));b=d['boxscore'];comp=d['header']['competitions'][0]
    sc={E2T.get(c['team']['abbreviation'],c['team']['abbreviation']):int(c['score']) for c in comp['competitors']}
    ha={c['homeAway']:E2T.get(c['team']['abbreviation'],c['team']['abbreviation']) for c in comp['competitors']}
    T={};P={}
    for t in b['teams']:
        ab=E2T.get(t['team']['abbreviation'],t['team']['abbreviation']);s={x['name']:x['displayValue'] for x in t['statistics']}
        T[ab]={'yds':int(s['totalYards']),'sacked':int(s['sacksYardsLost'].split('-')[0])}
    for t in b['players']:
        ab=E2T.get(t['team']['abbreviation'],t['team']['abbreviation'])
        for s in t['statistics']:
            L=s['labels']
            for a in s['athletes']:
                k=(ab,norm(a['athlete']['displayName']));st=dict(zip(L,a['stats']));q=P.setdefault(k,{})
                if s['name']=='passing':
                    c,at=st['C/ATT'].split('/');q['completions']=q.get('completions',0)+int(c);q['pass att']=q.get('pass att',0)+int(at);q['pass yds']=q.get('pass yds',0)+int(st['YDS'])
                elif s['name']=='rushing': q['rush att']=int(st['CAR']);q['rush yds']=int(st['YDS'])
                elif s['name']=='receiving': q['receptions']=int(st['REC']);q['rec yds']=int(st['YDS'])
                elif s['name'] in('defensive','fumbles','kickReturns','puntReturns','interceptions'): pass
    for ab in T: T[ab]['sacks']=T[[x for x in T if x!=ab][0]]['sacked']
    return dict(a=ha['away'],h=ha['home'],sc=sc,T=T,P=P,status=comp['status']['type']['name'])
def parse(path):
    G={};g=None;team=None
    for l in open(path):
        m=re.match(r'## (\w+) @ (\w+)\s*$',l) or re.match(r'## .*?\| (.+) at (.+)$',l.rstrip())
        if m: g=tuple(FULL2T.get(x,x) for x in m.groups());G[g]=[];team=None;continue
        m=re.match(r'\*\*(.+)\*\*$',l.strip())
        if m and m.group(1) in N2T: team=N2T[m.group(1)];continue
        if g and l.startswith('- '): G[g].append((team,l[2:].strip()))
    return G
def score(G,bx,ver):
    out=[]
    for (a,h),lines in G.items():
        if (a,h)!=(bx['a'],bx['h']): continue
        sc=bx['sc'];am=sc[h]-sc[a]
        for team,b in lines:
            r=None
            if team is None:
                m=re.match(r'Winning margin: (.+) by ([\d.]+)',b)
                if m:
                    pm=float(m.group(2))*(1 if N2T[m.group(1)]==h else -1)
                    out.append(dict(cat='margin',who=f'{a}@{h}',pred=pm,act=am))
                    out.append(dict(cat='winner',who=N2T[m.group(1)],pred=N2T[m.group(1)],act=(h if am>0 else a if am<0 else 'TIE'),hit=(None if am==0 else int((pm>0)==(am>0)))))
                m=re.match(r'Total points: ([\d.]+)',b)
                if m: out.append(dict(cat='total',who=f'{a}@{h}',pred=float(m.group(1)),act=sc[a]+sc[h]))
                continue
            m=re.match(rf"{re.escape(TN[team])} ([\d.]+) team (points|sacks?|total yards)$",b)
            if m:
                st={'points':'team points','sacks':'team sacks','sack':'team sacks','total yards':'team total yards'}[m.group(2)]
                av={'team points':sc[team],'team sacks':bx['T'][team]['sacks'],'team total yards':bx['T'][team]['yds']}[st]
                out.append(dict(cat=st,who=team,pred=float(m.group(1)),act=av));continue
            m=re.match(r"(.+?) ([\d.]+) (pass att|completions|pass yds|rush att|rush yds|receptions|reception|rec yds)$",b.replace(" 1 reception"," 1 receptions") if b.endswith(" 1 reception") else b)
            if m:
                nm,v,st=m.groups();q=bx['P'].get((team,norm(nm)))
                if q is None: out.append(dict(cat='DNP/no stat',who=f'{nm} ({team}) {st}',pred=float(v),act=None));continue
                out.append(dict(cat=st,who=f'{nm} ({team})',pred=float(v),act=q.get(st,0)))
    for r in out:
        r['ver']=ver;r['game']=f"{bx['a']}@{bx['h']}"
        if r['cat'] in TOL: r['err']=r['pred']-r['act'];r['hit']=int(abs(r['err'])<=TOL[r['cat']])
    return out
if __name__=='__main__':
    eids=sys.argv[1:]
    VER={'frozen':parse(f'{B}/week6_published/THRESHOLDS.md'),'post_inactives':parse('/workspace/football/week7/THRESHOLDS.md')}
    rows=[]
    for e in eids:
        bx=box(e)
        if bx['status']!='STATUS_FINAL': print('not final',e);continue
        for v,G in VER.items(): rows+=score(G,bx,v)
    json.dump(rows,open(f'{W}/new_rows.json','w'),indent=0)
    print(len(rows))
