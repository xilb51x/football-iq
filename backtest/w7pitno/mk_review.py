import pandas as pd
d=pd.read_csv('w7pitno/lines.csv')
R=lambda h:'HIT' if h==1 else 'miss'
out=[]
def pl_table(team):
    rows=d[(d.team==team)]
    t=['| Line | Projected | Actual | Result |','|---|---|---|---|']
    for r in rows.itertuples():
        if r.kind=='pub' and r.cat not in('anytime TD',):
            ln=r.line
            # strip leading number from line text to get label
            import re
            m=re.match(r'(.+?) ([\d.]+) (.+)$',ln)
            lab=f"{m.group(1)} {m.group(3)}" if m else ln
            t.append(f"| {lab} | {float(r.pred):g} | {r.act} | {R(r.hit_james)} |")
        elif r.kind=='pub':
            t.append(f"| {r.line} | yes | {r.actual} | {R(r.hit_james)} |")
        else:
            t.append(f"| {r.line} | — | {r.actual} | {r.kind}: {r.verdict if isinstance(r.verdict,str) else 'not graded'} |")
    return '\n'.join(t)
open('w7pitno/tbl_PIT.md','w').write(pl_table('PIT'));open('w7pitno/tbl_NO.md','w').write(pl_table('NO'))
g=d[d.kind=='pub'].copy()
grp={'pass att':'Pass attempts','completions':'Completions','pass yds':'Pass yards','pass TD':'Pass TDs','INT':'Interceptions','rush att':'Rush attempts','rush yds':'Rush yards','receptions':'Receptions','rec yds':'Receiving yards','rush+rec yds':'Rush+rec yards','team points':'Team points','team FGs':'Team FGs','team sacks':'Team sacks','team total yards':'Team total yards','winner':'Winner','margin':'Spread (margin)','total':'Total points','1st-quarter leader':'Quarter leaders','2nd-quarter leader':'Quarter leaders','3rd-quarter leader':'Quarter leaders','4th-quarter leader':'Quarter leaders','1st-half leader':'Half leaders','2nd-half leader':'Half leaders','HT/FT leader':'Halftime/full-time','both teams score':'Yes/no props','both score every quarter':'Yes/no props','overtime':'Yes/no props','def/ST TD':'Yes/no props','first TD team':'First TD team','first TD scorer':'First TD scorer','anytime TD':'Anytime TD','most rushing yds':'Most rush/rec yds'}
g['G']=g.cat.map(grp)
order=list(dict.fromkeys(grp.values()))
s=g.groupby('G').hit_james.agg(['sum','count'])
print(s.loc[[o for o in order if o in s.index]])
