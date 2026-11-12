exec(open('r13_total.py').read().split("SETS={")[0])
SETS={'W2-4':['W2','W3','W4'],**TS}
for w in (0,.25,.5,.75):
    b=np.round((1-w)*G.ltot+w*G.pt);aa=G['at']>=b;w7=(b-G['at']).abs()<=7
    print(w,{k:(round(float(aa[G.wk.isin(v)].mean()),2),round(float(w7[G.wk.isin(v)].mean()),2)) for k,v in SETS.items()},'ALL',round(aa.mean(),3),round(w7.mean(),3))
