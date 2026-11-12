import json,os,datetime as dt
def load_gate(max_age_h=12):
    if not os.path.exists('gate.json'): raise SystemExit('GATE FAIL: gate.json missing - run gate.py first (rulebook §1.5)')
    G=json.load(open('gate.json'));age=(dt.datetime.now()-dt.datetime.fromisoformat(G['built'])).total_seconds()/3600
    if age>max_age_h: raise SystemExit(f'GATE FAIL: gate.json is {age:.1f} h old (> {max_age_h} h) - rerun gate.py')
    PASS={(t,g) for t,v in G['teams'].items() for g in list(v['passed'])+list(v['arrivals_passed'])}
    PNAME={(t,n) for t,v in G['teams'].items() for n in list(v['passed'].values())+list(v['arrivals_passed'].values())}
    return G,PASS,PNAME
def gate_md(G,t):
    v=G['teams'][t];L=[f"- **{t}**: checked {v['n_checked']}, passed {len(v['passed'])+len(v['arrivals_passed'])}, removed {len(v['removed'])}"]
    L+=[f"  - REMOVED {n}: {w}" for g,(n,w) in sorted(v['removed'].items(),key=lambda x:x[1][0])]
    L+=[f"  - FLAG {n}: {'; '.join(f)}" for g,(n,f) in v['flags'].items()]
    return L
