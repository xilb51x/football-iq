import re,sys,glob,collections
d=sys.argv[1]
def rows(fn):
    team=None;out=[]
    for l in open(fn):
        m=re.match(r'\*\*(\w+)\*\* \(',l)
        if m: team=m.group(1); tv=l
        if l.startswith('| ') and not l.startswith('| Player') and not l.startswith('|---'):
            c=[x.strip() for x in l.strip().strip('|').split('|')]
            out.append((team,c,tv if team else ''))
    return out
issues=[]
# volume file
cur=None;tm={}
for team,c,tv in rows(f'{d}/VOLUME_ALL.md'):
    nm,st=c[0],c[1]
    try: fl,md,ce=[float(x) for x in c[2:5]]
    except: continue
    if not fl<=md+1e-9<=ce+1e-9: issues.append(f'VOL {team} {nm} {st} order {fl}/{md}/{ce}')
    if st in('pass att','completions','rush att','receptions') and md>0 and (md-fl)<0.1*md: issues.append(f'VOL {team} {nm} {st} floor~median {fl}/{md}/{ce}')
    t=tm.setdefault(team,collections.defaultdict(dict));t[nm][st]=md
    m=re.search(r'rushes ([\d.]+)\)',tv); t['_rush']=float(m.group(1)) if m else 0
    m=re.search(r'dropbacks ([\d.]+)',tv); t['_db']=float(m.group(1)) if m else 0
for team,t in tm.items():
    car=sum(v.get('rush att',0) for k,v in t.items() if not k.startswith('_'))
    rec=sum(v.get('receptions',0) for k,v in t.items() if not k.startswith('_') and 'pass att' not in v)
    qb=[v for k,v in t.items() if not k.startswith('_') and 'pass att' in v][0]
    if car>t['_rush']+qb.get('rush att',0)*0+0.5+ t['_db']*0.08: issues.append(f'VOL {team} carries sum {car:.1f} > team rushes {t["_rush"]:.1f}(+scr)')
    if qb['completions']>qb['pass att']: issues.append(f'VOL {team} comp>att')
    issues.append(f'INFO {team} rushes {t["_rush"]:.1f} listed carries {car:.1f} | QB comp {qb["completions"]:.1f} listed rec {rec:.1f} ({rec/qb["completions"]:.0%})')
    for k,v in t.items():
        if k.startswith('_'):continue
        if 'rush+rec yds' in v and v['rush+rec yds']+0.5<v.get('rush yds',0): issues.append(f'VOL {team} {k} r+r<rush')
for fn in sorted(glob.glob(f'{d}/*_at_*.md')):
    if 'VOLUME' in fn: continue
    txt=open(fn).read();sec=txt.split('## 11.')[1].split('## 12.')[0]
    for l in sec.splitlines():
        if not l.startswith('| ') or l.startswith('| Player'):continue
        c=[x.strip() for x in l.strip('|').split('|')]
        try: fl,md=float(c[2]),float(c[3]);ce=float(c[4].split()[0])
        except: continue
        if not fl<=md<=ce: issues.append(f'GAME {fn.split("/")[-1]} {c[0]} {c[1]} order {fl}/{md}/{ce}')
        if c[1] in('completions','receptions','pass yds','rec yds','rush yds') and md>0 and (md-fl)<0.06*md: issues.append(f'GAME {fn.split("/")[-1]} {c[0]} {c[1]} floor~median {fl}/{md}/{ce}')
print('\n'.join(issues))
