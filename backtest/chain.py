import sys;sys.path.insert(0,'/workspace/football/backtest');import sc2
for pair in sys.argv[1:]:
    a,b=pair.split(':');sb,sc,k=sc2.compare(b,a)
    print(f"{a}->{b}: "+' '.join(f"{s}:{sb[s]['nmae']:.4f}->{sc[s]['nmae']:.4f}" for s in ('TUNE','HOLD','W6','ALL'))+f" win {sb['ALL']['win']}->{sc['ALL']['win']} hit {sb['ALL']['hit']:.3f}->{sc['ALL']['hit']:.3f} side {sb['ALL']['side']:.3f}->{sc['ALL']['side']:.3f} hc {sb['ALL']['hc']:.3f}->{sc['ALL']['hc']:.3f} {'KEEP' if k else 'reject'}")
