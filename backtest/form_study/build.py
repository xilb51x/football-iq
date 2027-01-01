# football metrics study v1.0 (form_study): join pre-game team/player features (nflverse 2026, weeks < W) to our graded lines (weeks 12-17)
import csv,gzip,json,collections as C,re,glob,statistics as st
import os
N=os.environ.get('FORM_NFL_DIR','/tmp/form_nfl')+'/'
GR=os.environ.get('FORM_GRADES','football/results')
def norm(s): return re.sub(r'[^a-z]','',re.sub(r'\b(jr|sr|ii|iii|iv)\b','',(s or '').lower()))
# ---- play by play -> team-week metrics
T=C.defaultdict(lambda:C.Counter())   # (team,week) -> sums
for p in csv.DictReader(gzip.open(N+'play_by_play_2026.csv.gz','rt')):
    if p['season_type']!='REG' or p['play_type'] not in ('pass','run'): continue
    w=int(p['week']); off=p['posteam']; de=p['defteam']
    if not off: continue
    try: epa=float(p['epa'] or 0)
    except: epa=0
    wp=float(p['wp'] or .5) if p['wp'] not in ('','NA') else .5
    neutral= .2<=wp<=.8 and p['qtr'] in ('1','2','3') 
    ps=p['play_type']=='pass'
    a=T[(off,w)]; d=T[(de,w)]
    a['plays']+=1; a['epa']+=epa; a['pass']+=ps
    d['dplays']+=1; d['depa']+=epa; d['dpass']+=ps
    if ps: d['dpass_epa']+=epa; d['dpassn']+=1; d['sacks']+= p['sack']=='1'; a['sacked']+= p['sack']=='1'
    else: d['drush_epa']+=epa; d['drushn']+=1
    if neutral:
        a['n_plays']+=1; a['n_pass']+=ps
        try: a['xpass']+=float(p['xpass'])
        except: pass
# per-game info
G={}
for g in csv.DictReader(open(N+'games.csv')):
    if g['season']!='2026' or g['game_type']!='REG': continue
    G[g['game_id']]=g
def team_prior(team,w,k=None):
    ws=[x for x in range(1,w) if (team,x) in T]
    if k: ws=ws[-k:]
    s=C.Counter()
    for x in ws: s.update(T[(team,x)])
    n=len(ws)
    if not n or not s['plays']: return None
    return dict(games=n, pace=s['plays']/n, epa=s['epa']/s['plays'], passrate=s['pass']/s['plays'],
        proe=(s['n_pass']-s['xpass'])/max(1,s['n_plays']), npass=s['n_pass']/max(1,s['n_plays']),
        depa=s['depa']/max(1,s['dplays']), dpass_epa=s['dpass_epa']/max(1,s['dpassn']), drush_epa=s['drush_epa']/max(1,s['drushn']),
        dsack=s['sacks']/max(1,s['dpassn']), sacked=s['sacked']/max(1,s['pass']), dpace=s['dplays']/n)
# ---- player weekly stats
PS=C.defaultdict(dict)   # (team,norm name) -> week -> row
TT=C.defaultdict(lambda:C.Counter())  # team-week targets/carries
for r in csv.DictReader(open(N+'stats_player_week_2026.csv')):
    if r['season_type']!='REG': continue
    w=int(r['week']); k=(r['team'],norm(r['player_display_name'])); PS[k][w]=r
    TT[(r['team'],w)]['targets']+=int(float(r['targets'] or 0)); TT[(r['team'],w)]['carries']+=int(float(r['carries'] or 0))
SN=C.defaultdict(dict)
for r in csv.DictReader(open(N+'snap_counts_2026.csv')):
    if r['game_type']!='REG': continue
    try: SN[(r['team'],norm(r['player']))][int(r['week'])]=float(r['offense_pct'] or 0)
    except: pass
STATCOL={'receptions':'receptions','rec yds':'receiving_yards','rush att':'carries','rush yds':'rushing_yards','pass yds':'passing_yards','pass att':'attempts','completions':'completions','pass TD':'passing_tds','INT':'passing_interceptions'}
def fnum(v):
    try: return float(v)
    except: return None
def player_prior(team,name,stat,w):
    k=(team,norm(name)); h=PS.get(k,{})
    ws=[x for x in sorted(h) if x<w]
    if not ws: return {}
    out={'pgames':len(ws)}
    def val(r):
        if stat=='rush+rec yds': return fnum(r['rushing_yards'] or 0)+fnum(r['receiving_yards'] or 0)
        c=STATCOL.get(stat); return fnum(r[c]) if c else None
    vals=[val(h[x]) for x in ws]; vals=[v for v in vals if v is not None]
    if vals:
        out['avg']=st.mean(vals); out['l3']=st.mean(vals[-3:]); out['last']=vals[-1]
        out['sd']=st.pstdev(vals) if len(vals)>1 else 0
    tg=[int(float(h[x]['targets'] or 0)) for x in ws]; ca=[int(float(h[x]['carries'] or 0)) for x in ws]
    tt=[TT[(team,x)]['targets'] or 1 for x in ws]; tc=[TT[(team,x)]['carries'] or 1 for x in ws]
    out['tshare']=sum(tg)/sum(tt); out['tshare3']=sum(tg[-3:])/sum(tt[-3:])
    out['cshare']=sum(ca)/sum(tc); out['cshare3']=sum(ca[-3:])/sum(tc[-3:])
    sn=[SN.get(k,{}).get(x) for x in ws]; sn=[v for v in sn if v is not None]
    if sn: out['snap']=st.mean(sn); out['snap3']=st.mean(sn[-3:])
    return out
rows=[]
for f in sorted(glob.glob(GR+'/week*/grades_lines.csv')):
    seen=set()
    for x in csv.DictReader(open(f)):
        if x['status']!='ok' or x['stat'] not in list(STATCOL)+['rush+rec yds']: continue
        key=(x['game_id'],x['team'],x['player'],x['stat'])
        if key in seen: continue
        seen.add(key)
        gid=x['game_id']; w=int(gid.split('_')[1]); g=G.get(gid)
        if not g: continue
        a=fnum(x['actual']); pr=fnum(x['prediction']); fl=fnum(x['floor']); ce=fnum(x['ceiling'])
        if a is None or pr is None: continue
        home= x['team']==g['home_team']; opp= g['away_team'] if home else g['home_team']
        tp=team_prior(x['team'],w); op=team_prior(opp,w); tp3=team_prior(x['team'],w,3); op3=team_prior(opp,w,3)
        pp=player_prior(x['team'],x['player'],x['stat'],w)
        hs,as_=fnum(g['home_score']),fnum(g['away_score'])
        r=dict(week=w,game_id=gid,team=x['team'],opp=opp,home=int(home),player=x['player'],stat=x['stat'],pred=pr,floor=fl,ceil=ce,actual=a,
               err=a-pr, rest=fnum(g['home_rest'] if home else g['away_rest']), orest=fnum(g['away_rest'] if home else g['home_rest']),
               roof=g['roof'],wind=fnum(g['wind']),temp=fnum(g['temp']),div=int(g['div_game'] or 0),
               act_margin=(hs-as_)*(1 if home else -1) if hs is not None else None, act_total=(hs+as_) if hs is not None else None)
        for pre,d in (('t_',tp),('o_',op),('t3_',tp3),('o3_',op3)):
            if d: r.update({pre+k:v for k,v in d.items()})
        r.update({'p_'+k:v for k,v in pp.items()})
        rows.append(r)
print('lines',len(rows),C.Counter(r['week'] for r in rows))
print('with player history',sum(1 for r in rows if 'p_avg' in r))
# our own projected team points -> projected game total / margin (football only)
tot=C.defaultdict(dict)
for f in sorted(glob.glob(GR+'/week*/grades_lines.csv')):
    for x in csv.DictReader(open(f)):
        if x['stat']=='team points' and x['status']=='ok' and fnum(x['prediction']) is not None: tot[x['game_id']][x['team']]=fnum(x['prediction'])
for r in rows:
    t=tot.get(r['game_id'],{})
    if r['team'] in t and r['opp'] in t: r['g_ptotal']=t[r['team']]+t[r['opp']]; r['g_pmargin']=t[r['team']]-t[r['opp']]
json.dump(rows,open(N+'lines_feat.json','w'))
