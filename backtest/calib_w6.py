"""Calibration check of published probability markets, Week 6 (only week with frozen published probabilities). Oct 20 2026."""
import re,os,sys,pandas as pd,numpy as np
os.environ.setdefault('BT_PBP','/workspace/football/backtest/w6data/all_w6.pkl');sys.path.insert(0,'/workspace/football/backtest');import bt
P=bt.PB[bt.PB.week==6];n=bt.g2n
L=open('/workspace/football/backtest/week6_published/THRESHOLDS.md').read().split('\n');rows=[]
for l in L:
    m=re.match(r'- (First TD scorer|Most rushing yards|Most receiving yards): ([^(]+?) \((\d+)%\)$',l)
    if m: rows.append(dict(mkt=m.group(1),who=m.group(2).strip(),p=int(m.group(3))/100))
out=[]
for r in rows:
    # the game this player played in
    ids=[g for g,nm in n.items() if nm==r['who']]
    g=P[P.receiver_player_id.isin(ids)|P.rusher_player_id.isin(ids)|P.passer_player_id.isin(ids)].game_id.unique()
    if not len(g): out.append({**r,'hit':np.nan});continue
    G=P[P.game_id==g[0]]
    if r['mkt']=='First TD scorer':
        td=G[(G.touchdown==1)&G.td_player_id.notna()].sort_values(['qtr','game_seconds_remaining'],ascending=[True,False]).iloc[0]
        hit=td.td_player_id in ids;act=n.get(td.td_player_id,td.td_player_name)
    else:
        col,yc=(('rusher_player_id','rushing_yards') if 'rushing' in r['mkt'] else ('receiver_player_id','receiving_yards'))
        s=G.groupby(col)[yc].sum();hit=s.idxmax() in ids;act=n.get(s.idxmax())
    out.append({**r,'game':g[0],'actual':act,'hit':float(hit)})
D=pd.DataFrame(out);D.to_csv('/workspace/football/backtest/r2/calib_w6.csv',index=False)
print(D.groupby('mkt').agg(n=('hit','size'),stated=('p','mean'),actual=('hit','mean')).round(2))
