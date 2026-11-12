import csv,collections,re,json,sys
R=list(csv.DictReader(open('/workspace/football/backtest/w7_snf/lines.csv')))
CATS=[('Pass attempts',['pass att']),('Completions',['completions']),('Pass yards',['pass yds']),('Pass TDs',['pass TD']),('Interceptions',['INT']),
('Rush attempts',['rush att']),('Rush yards',['rush yds']),('Receptions',['receptions']),('Receiving yards',['rec yds']),('Rush+rec yards',['rush+rec yds']),
('Team points',['team points']),('Team FGs',['team FGs']),('Team sacks',['team sacks']),('Team total yards',['team total yards']),
('Winner',['winner']),('Spread, direction (James default)',['margin:dir']),('Spread, within 7',['margin:t7']),('Total, at-or-above (James default)',['total:dir']),('Total, within 7',['total:t7']),
('Quarter leaders',['1st-quarter leader','2nd-quarter leader','3rd-quarter leader','4th-quarter leader']),('Half leaders',['1st-half leader','2nd-half leader']),('Halftime/full-time',['HT/FT leader']),
('Yes/no props (BTTS, every-qtr, OT, D/ST TD)',['both teams score','both score every quarter','overtime','def/ST TD']),('First TD team',['first TD team']),('First TD scorer',['first TD scorer']),('Anytime TD',['anytime TD']),('Most rush/rec yds',['most rushing yds','most receiving yds'])]
PL={'pass att','completions','pass yds','pass TD','INT','rush att','rush yds','receptions','rec yds','rush+rec yds'};TM={'team points','team FGs','team sacks','team total yards'}
def val(r,view,sub=None):
    if r['kind']!='pub': return None
    if r['cat'] in('margin','total'):
        k=r['mt_direction'] if sub!='t7' else r['mt_tol7']
        return None if k=='' else int(k)
    k=r['hit_floor'] if view=='floor' else r['hit_median'];return None if k=='' else int(k)
def agg(rows,view):
    out={}
    for name,cs in CATS:
        h=n=0
        for c in cs:
            cc,sub=(c.split(':')+[None])[:2]
            for r in rows:
                if r['cat']!=cc: continue
                v=val(r,view,sub)
                if v is None: continue
                h+=v;n+=1
        out[name]=(h,n)
    def grp(f,sub=None):
        h=n=0
        for r in rows:
            if not f(r['cat']): continue
            v=val(r,view,sub)
            if v is None: continue
            h+=v;n+=1
        return h,n
    out['**Player stat lines**']=grp(lambda c:c in PL);out['**Team stat lines**']=grp(lambda c:c in TM)
    out['**Game picks incl. spread + total (direction)**']=grp(lambda c:c not in PL|TM)
    out['**All graded lines (spread/total by direction)**']=grp(lambda c:True)
    out['**All graded lines (spread/total within 7)**']=grp(lambda c:True,'t7')
    return out
def f(hn): h,n=hn;return '—' if n==0 else (f'{h}/{n} ({100*h/n:.0f}%)' if n>=3 else f'{h}/{n}')
G=collections.OrderedDict()
for r in R: G.setdefault(r['game'],[]).append(r)
def cat_table(sets):
    hdr='| Category | '+' | '.join(f'{k} floor | {k} median' for k,_ in sets)+' |'
    L=[hdr,'|---|'+'---|---|'*len(sets)]
    A=[(agg(rows,'floor'),agg(rows,'median')) for _,rows in sets]
    for name in A[0][0]:
        L.append(f'| {name} | '+' | '.join(f'{f(a[name])} | {f(b[name])}' for a,b in A)+' |')
    return '\n'.join(L)
def fmtn(x):
    if x=='': return ''
    v=float(x);return str(int(v)) if v==int(v) else f'{v:g}'
def line_table(game):
    L=[];
    for team in [t for t in dict.fromkeys(r['team'] for r in G[game]) if t!='game']:
        L.append(f'\n**{team}**\n\n| Line | Floor | Median | Actual | Floor | Median |\n|---|---|---|---|---|---|')
        for r in G[game]:
            if r['team']!=team: continue
            if r['kind']=='pub' and r['cat'] in PL|TM:
                nm=re.sub(r' [\d.]+ (team )?(points|FGs?|sacks?|total yards|pass att|completions|pass yds|pass TDs?|INTs?|rush att|rush yds|receptions?|rec yds|rush\+rec yds)$',r' \2',r['line_floor'])
                L.append(f"| {nm} | {fmtn(r['pred_floor'])} | {fmtn(r['pred_median'])} | {fmtn(r['act'])} | {'HIT' if r['hit_floor']=='1' else 'miss'} | {'HIT' if r['hit_median']=='1' else 'miss'} |")
            elif r['kind']=='pub':
                L.append(f"| {r['line_floor']} | pick | pick | {r['actual']} | {'HIT' if r['hit_floor']=='1' else 'miss'} | {'HIT' if r['hit_median']=='1' else 'miss'} |")
            elif r['kind']=='dnp': L.append(f"| {r['line_floor']} | | | did not play | not graded | not graded |")
    return '\n'.join(L)
def game_table(game):
    L=['| Line | Model | Actual | Result (both views) |','|---|---|---|---|']
    for r in G[game]:
        if r['team']!='game' or r['kind']!='pub': continue
        if r['cat'] in('margin','total'):
            L.append(f"| {r['line_floor'].replace(' (margin ±7)','')} — direction | {fmtn(r['pred_floor'])} (home-signed) | {r['actual']} | {'HIT' if r['mt_direction']=='1' else 'miss'} |" if r['cat']=='margin' else f"| {r['line_floor']} — at-or-above | {fmtn(r['pred_floor'])} | {r['actual']} | {'HIT' if r['mt_direction']=='1' else 'miss'} |")
            L.append(f"| {r['cat']} — within 7 | | off by {abs(float(r['pred_floor'])-float(r['act'])):g} | {'HIT' if r['mt_tol7']=='1' else 'miss'} |")
        else: L.append(f"| {r['line_floor']} | | {r['actual']} | {'HIT' if r['hit_floor']=='1' else 'miss'} |")
    return '\n'.join(L)
def blanks(game):
    return '\n'.join(f"- {r['line_floor']} — {r['actual']}; {r['verdict']}" for r in G[game] if r['kind']=='blank')
if __name__=='__main__':
    late=[r for g in ('DEN@ARI','GB@DET','LA@LV') for r in G[g]]
    json.dump({'snf':cat_table([('KC@SEA',G['KC@SEA'])]),'late':cat_table([('DEN@ARI',G['DEN@ARI']),('GB@DET',G['GB@DET']),('LA@LV',G['LA@LV']),('Late 3 games',late)]),
      **{f'lines_{g}':line_table(g) for g in G},**{f'game_{g}':game_table(g) for g in G},**{f'blank_{g}':blanks(g) for g in G}},open('/workspace/football/backtest/w7_snf/tables.json','w'))
    print(cat_table([('KC@SEA',G['KC@SEA'])]));print(cat_table([('DEN@ARI',G['DEN@ARI']),('GB@DET',G['GB@DET']),('LA@LV',G['LA@LV']),('Late',late)]))
