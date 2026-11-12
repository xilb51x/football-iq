exec(open('r14_hist.py').read().split('RES=[]\nfor lab')[0])
RES=[];p=np.round(rc.pred.values);fl_l=wf(p,a,.85,True,seas,S)
for tau in (.80,.82,.86,.91,.92,.94):
    fl_c=np.array([pf(x,tau) for x in p]);RES.append(summarize(f'R14-01c receptions Poisson tau{tau} (rounded mean)',p,a,S,fl_l,fl_c,.85,True,seas))
pd.to_pickle(RES,'r14_hist2.pkl')
