import json,math,re,collections
d=json.load(open('slate.json')); box=json.load(open('box.json'))
act=collections.defaultdict(lambda: collections.defaultdict(float))
def num(x):
    try:return float(x)
    except: return 0.0
for t in box['boxscore']['players']:
    for cat in t['statistics']:
        for a in cat['athletes']:
            n=a['athlete']['displayName']; s=dict(zip(cat['labels'],a['stats'])); A=act[n]
            if cat['name']=='passing':
                c,at=s['C/ATT'].split('/'); A['completions']=num(c);A['pass att']=num(at);A['pass yds']=num(s['YDS']);A['pass TD']=num(s['TD']);A['INT']=num(s['INT'])
            if cat['name']=='rushing':
                A['rush att']=num(s['CAR']);A['rush yds']=num(s['YDS']);A['rtd']=num(s['TD'])
            if cat['name']=='receiving':
                A['receptions']=num(s['REC']);A['rec yds']=num(s['YDS']);A['ctd']=num(s['TD']);A['tgts']=num(s['TGTS'])
for n,A in act.items():
    A['rush+rec yds']=A['rush yds']+A['rec yds']; A['anytime TD']=A['rtd']+A['ctd']
json.dump({k:dict(v) for k,v in act.items()},open('actuals.json','w'),indent=1)
L=[l for l in d['lines'] if l['game_id']=='2026_14_MIN_NE']
rows=[]
def nm(p): return p.replace('Aaron Jones','Aaron Jones Sr.') if p=='Aaron Jones' else p
for l in sorted(L,key=lambda l:(l['team'],l['player'],l['stat'])):
    p=l['player']; 
    key=[k for k in act if k==p or k==p+' Sr.' or k==p+' Jr.' or k.replace(' III','')==p.replace(' III','')]
    seen=bool(key); A=act[key[0]] if key else {}
    a=A.get(l['stat'],0.0) if seen else 0.0
    if l['stat']=='anytime TD': a=A.get('anytime TD',0.0) if seen else 0.0
    rows.append((l['team'],p,l['stat'],l['floor'],l['prediction'],l['ceiling'],l['td_prob'],a,seen,'dist' in l['line_id']))
json.dump(rows,open('rows.json','w'))
hdr=None
agg=collections.Counter()
for r in rows:
    t,p,s,f,pr,c,tp,a,seen,dist=r
    if s=='anytime TD': 
        print(f"{t} {p:22s} anytimeTD p={tp} actual TDs={a:.0f} {'HIT' if a>=1 else 'MISS'} {'(not in box)' if not seen else ''}")
        continue
    fh=a>=f; ph=a>=pr; ch=a>=c
    agg['n']+=1;agg['floor']+=fh;agg['pred']+=ph;agg['ceil']+=ch
    print(f"{t} {p:20s} {s:13s} {f!s:>5} {pr!s:>5} {c!s:>6} act={a:g} F:{'HIT' if fh else 'MISS'} P:{'HIT' if ph else 'MISS'} C:{'HIT' if ch else 'MISS'} err={a-pr:+.1f}{' (not in box)' if not seen else ''}")
print(dict(agg))
