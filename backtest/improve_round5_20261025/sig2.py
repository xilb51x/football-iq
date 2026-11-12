import pandas as pd,numpy as np,sig
X=sig.X
b=['dome','wind15','cold']
for extra in (['grass'],['stot25'],['grass','stot25'],['den']):
    d1=sig.test('et',b+extra,'+'.join(extra)+' over dome/wind/cold');d0=sig.test('et',b,'dome/wind/cold')
    print('   incremental',round(d1-d0,4))
# team-level split of total resid by home/away team identity is the same as stadium; check stadium stability: split-half corr of stadium resid across seasons
E=X[(X.season>=2010)&~X.neu];m=E.groupby(['stadium_id',E.season%2]).et.mean().unstack();print('stadium total resid odd/even season corr',round(m.corr().iloc[0,1],3),len(m))
m=E.groupby(['home_team',E.season%2]).em.mean().unstack();print('team home margin resid odd/even season corr',round(m.corr().iloc[0,1],3))
