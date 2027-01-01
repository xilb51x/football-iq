# football metrics study v1.0: which pre-game football factors predict actual over/under OUR projection (walk-forward, weeks 12-17)
import os
import json,collections as C,math,numpy as np
R=json.load(open(os.environ.get('FORM_NFL_DIR','/tmp/form_nfl')+'/lines_feat.json'))
R=[r for r in R if r['err']!=0]
def grp(s): return {'receptions':'rec','rec yds':'rec','rush att':'rush','rush yds':'rush','rush+rec yds':'rush+rec','pass yds':'pass','pass att':'pass','completions':'pass','pass TD':'passTD','INT':'INT'}[s]
def g(r,k): v=r.get(k); return v
F={
 'form_l3_vs_pred':lambda r:(r['p_l3']-r['pred'])/max(1,abs(r['pred'])) if r.get('p_l3') is not None else None,
 'form_avg_vs_pred':lambda r:(r['p_avg']-r['pred'])/max(1,abs(r['pred'])) if r.get('p_avg') is not None else None,
 'last_game_vs_pred':lambda r:(r['p_last']-r['pred'])/max(1,abs(r['pred'])) if r.get('p_last') is not None else None,
 'target_share_trend':lambda r:(r['p_tshare3']-r['p_tshare']) if r.get('p_tshare') is not None else None,
 'carry_share_trend':lambda r:(r['p_cshare3']-r['p_cshare']) if r.get('p_cshare') is not None else None,
 'snap_trend':lambda r:(r['p_snap3']-r['p_snap']) if r.get('p_snap') is not None else None,
 'snap_level':lambda r:r.get('p_snap3'),
 'volatility':lambda r:r['p_sd']/max(1,abs(r['pred'])) if r.get('p_sd') is not None else None,
 'team_proe':lambda r:r.get('t_proe'),'team_neutral_pass':lambda r:r.get('t_npass'),
 'team_pace':lambda r:r.get('t_pace'),'game_pace':lambda r:(r['t_pace']+r['o_pace']) if r.get('t_pace') and r.get('o_pace') else None,
 'team_off_epa':lambda r:r.get('t_epa'),'opp_def_epa':lambda r:r.get('o_depa'),
 'opp_pass_def_epa':lambda r:r.get('o_dpass_epa'),'opp_rush_def_epa':lambda r:r.get('o_drush_epa'),
 'opp_off_epa':lambda r:r.get('o_epa'),'opp_sack_rate':lambda r:r.get('o_dsack'),'team_sacked':lambda r:r.get('t_sacked'),
 'shootout_index':lambda r:(r['t_epa']+r['o_epa']+r['t_depa']+r['o_depa']) if all(r.get(k) is not None for k in ('t_epa','o_epa','t_depa','o_depa')) else None,
 'team_off_epa_l3':lambda r:r.get('t3_epa'),'opp_def_epa_l3':lambda r:r.get('o3_depa'),
 'proj_total':lambda r:r.get('g_ptotal'),'proj_margin':lambda r:r.get('g_pmargin'),
 'rest_diff':lambda r:(r['rest']-r['orest']) if r.get('rest') is not None and r.get('orest') is not None else None,
 'home':lambda r:r['home'],'wind':lambda r:r.get('wind'),'dome':lambda r:int(r.get('roof') in ('dome','closed')),'div':lambda r:r['div'],
}
TEST=(14,15,16,17)
def wf(fname,f,groups=None):
    out=C.Counter()
    for W in TEST:
        tr=[r for r in R if r['week']<W]; te=[r for r in R if r['week']==W]
        for gname in set(grp(r['stat']) for r in R):
            a=[(f(r),r['err']>0) for r in tr if grp(r['stat'])==gname and f(r) is not None]
            if len(a)<60: continue
            vs=sorted(v for v,_ in a); cuts=[vs[len(vs)//3],vs[2*len(vs)//3]]
            def b(v): return 0 if v<cuts[0] else 1 if v<cuts[1] else 2
            po=[C.Counter(),C.Counter()]
            rate={}
            for k in range(3):
                s=[o for v,o in a if b(v)==k]
                rate[k]=(sum(s)/len(s),len(s)) if s else (.5,0)
            for r in te:
                if grp(r['stat'])!=gname: continue
                v=f(r)
                if v is None: continue
                p,n=rate[b(v)]
                if n>=20 and abs(p-.5)>=.06:
                    pick= p>.5; hit= (r['err']>0)==pick
                    out['n']+=1; out['hit']+=hit; out[f'n{W}']+=1; out[f'h{W}']+=hit
    return out
res=[]
for fn,f in F.items():
    o=wf(fn,f)
    if o['n']>=40: res.append((o['hit']/o['n'],o['n'],fn,o))
res.sort(reverse=True)
print('feature | picks (wks14-17 walk-forward) | hit% over/under our projection | by week')
for h,n,fn,o in res:
    print(f"{fn} | {n} | {100*h:.1f} | "+' '.join(f"w{W} {o[f'h{W}']}/{o[f'n{W}']}" for W in TEST if o[f'n{W}']))
# base rate: P(actual > projection) overall by group
print('\nbase over-rate by group:',{k:round(sum(r['err']>0 for r in R if grp(r['stat'])==k)/sum(1 for r in R if grp(r['stat'])==k),3) for k in set(grp(r['stat']) for r in R)})
