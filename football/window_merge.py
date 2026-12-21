"""window_merge v1.1 (Dec 21 2026: MERGE_ORDER=pub appends changed games missing from the published slate). PROCESS Oct 20: splice a per-window rebuild into the published slate.
env NEW (full fresh build dir), PUB (currently published dir, default week7), MERGED (output dir), WINDOW json = inactives/last_window.json.
Window games: every block comes from NEW. Other not-final games: their blocks are copied byte-for-byte from PUB (header line re-labelled only if the
day prefix changed because earlier games went Final). Slate files spliced: THRESHOLDS.md, PUBLISHED.json, USER_STATS.md, SLATE_SUMMARY.md, VOLUME_ALL.md.
INDEX.md/MESSAGE.md are regenerated afterwards by published_sync.py from the merged PUBLISHED.json. Per-game files: only the window games' files."""
import json,os,re,shutil,sys
NEW=os.environ['NEW'];PUB=os.environ.get('PUB','week7');M=os.environ['MERGED'];W=json.load(open(os.environ.get('WINDOW','inactives/last_window.json')))
WG={tuple(g) for g in W['games']}
os.makedirs(M,exist_ok=True)
JN=json.load(open(f'{NEW}/PUBLISHED.json'));JO=json.load(open(f'{PUB}/PUBLISHED.json'))
NH={o['header']:(o['a'],o['h']) for o in JN['order']};OH={o['header']:(o['a'],o['h']) for o in JO['order']};NK={v:k for k,v in NH.items()};OK={v:k for k,v in OH.items()}
PUB_ORDER=os.environ.get('MERGE_ORDER')=='pub'
new_games={(o['a'],o['h']) for o in JN['order']}
if PUB_ORDER:
    # Changed-game refresh: the new build has only the games that were re-run. The published
    # order is the slate. A changed game missing from the new build is a hard failure.
    missing=[g for g in WG if g not in new_games]
    if missing: raise SystemExit(f'MERGE FAIL: changed games {missing} are not in the new build; published slate not replaced')
    order=[(o['a'],o['h']) for o in JO['order']]
    # Dec 21 2026 (game_isolate.py v1.1): a game left off the weekly full build (its QB/roster check failed alone) is not
    # in the published order. When a refresh rebuilds it, append it (new build's order) instead of silently dropping it.
    added=[(o['a'],o['h']) for o in JN['order'] if (o['a'],o['h']) in WG and (o['a'],o['h']) not in OK]
    if added: print('MERGE ADD (not on the published slate yet):',added); order=order+added
    if [g for g in order if g not in WG and g not in OK]:
        raise SystemExit('MERGE FAIL: published order is missing its own blocks')
else:
    order=[(o['a'],o['h']) for o in JN['order']]
    lost=[g for g in order if g not in WG and g not in OK]
    if lost: raise SystemExit(f'MERGE FAIL: games {lost} are outside window {W["window"]} but have no published block in {PUB}; run the full ./run.sh first')
if not WG&set(order): raise SystemExit(f'MERGE FAIL: no window game in the new build (games final?)')
def split(path,hdr_re,keyf):
    pre=[];blocks={};cur=None;tail=[]
    for l in open(path).read().split('\n'):
        m=re.match(hdr_re,l)
        if m and keyf(l) is not None: cur=keyf(l);blocks[cur]=[l];continue
        if m: cur='__tail__';tail.append(l);continue
        if cur is None: pre.append(l)
        elif cur=='__tail__': tail.append(l)
        else: blocks[cur].append(l)
    return pre,blocks,tail
def splice(fn,hdr_re,keyN,keyO,relabel=True,own_order=False):
    pn,bn,tn=split(f'{NEW}/{fn}',hdr_re,keyN);po,bo,to=split(f'{PUB}/{fn}',hdr_re,keyO);out=list(pn)
    gl=list(bn) if own_order else order  # VOLUME_ALL keeps the build's own block list (it also carries Final games)
    note=f"Window rebuild ({W['window']}, inactives pulled {W['pulled']} ET): "+', '.join(f'{a} at {h}' for a,h in sorted(WG))+" re-projected from scratch with official inactives; other games unchanged from their last published build."
    if fn in ('THRESHOLDS.md','USER_STATS.md','SLATE_SUMMARY.md'):
        out=[l for l in out if not l.startswith('Window rebuild (')];i=max(1,len(out)-1)
        while i>0 and out[i-1]=='' : i-=1
        out.insert(i,note)
    for g in gl:
        if g in WG or g not in bo:
            if g not in bn: raise SystemExit(f'MERGE FAIL: {fn} has no new block for {g}; published slate not replaced')
            out+=bn[g]
        else:
            b=list(bo[g])
            if relabel and fn!='VOLUME_ALL.md' and g in NK: b[0]=NK[g]
            out+=b
    out+=tn if tn else to
    open(f'{M}/{fn}','w').write('\n'.join(out))
hk=lambda D:(lambda l:D.get(l.rstrip()))
splice('THRESHOLDS.md',r'^## ',hk(NH),hk(OH))
splice('USER_STATS.md',r'^## ',hk(NH),hk(OH))
splice('SLATE_SUMMARY.md',r'^## ',hk(NH),hk(OH))
vk=lambda l:(lambda m:(m.group(1),m.group(2)) if m else None)(re.match(r'^## (\w+) @ (\w+) ',l))
splice('VOLUME_ALL.md',r'^## ',vk,vk,relabel=False,own_order=not PUB_ORDER)
if PUB_ORDER:
    for g in WG:
        if not any((it.get('a'),it.get('h'))==g for it in JN.get('items') or []):
            raise SystemExit(f'MERGE FAIL: new build has no published lines for {g}; published slate not replaced')
items=[]
for g in order:
    src=JN if g in WG else JO
    for it in src['items']:
        if (it['a'],it['h'])==g:
            it=dict(it)
            if g not in WG and g in NK: it['game']=NK[g][3:]
            items.append(it)
# ROUND 19 (Nov 13 2026) FIX: keep the build's other top-level keys (triplet, lower_probability, display_r13). Without 'triplet' predict.py
# parsed a merged window file as median-form and froze lines with no floor/ceiling.
if PUB_ORDER:
    idx_new={(o['a'],o['h']):o for o in JN['order']};idx_old={(o['a'],o['h']):o for o in JO['order']}
    full_order=[]
    for g in order:
        full_order.append(idx_new[g] if g in WG and g in idx_new else idx_old[g])
    pub_order=full_order
else:
    pub_order=JN['order']
json.dump(dict(order=pub_order,items=items,window=W,**{k:v for k,v in JN.items() if k not in ('order','items','window')}),open(f'{M}/PUBLISHED.json','w'),indent=1)
for a,h in WG:
    for f in (f'{a}_at_{h}.md',f'VOLUME_{a}_at_{h}.md'):
        if os.path.exists(f'{NEW}/{f}'): shutil.copy(f'{NEW}/{f}',f'{M}/{f}')
for f in ('INDEX.md','MESSAGE.md'): shutil.copy(f'{NEW}/{f}',f'{M}/{f}')  # regenerated by published_sync.py next
print('MERGE OK',W['window'],'window games',sorted(WG),'kept',[g for g in order if g not in WG])
