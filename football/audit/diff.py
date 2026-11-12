import re,glob
import sys
BASE=sys.argv[1] if len(sys.argv)>1 else 'audit_bak/old/'
def parse(fn,vol):
    d={};team=None
    for l in open(fn):
        m=re.match(r'\*\*(\w+)\*\* \(',l)
        if m: team=m.group(1)
        if l.startswith('| ') and not l.startswith('| Player'):
            c=[x.strip() for x in l.strip().strip('|').split('|')]
            try: v=(float(c[2]),float(c[3]),float(c[4].split()[0]))
            except: continue
            d[((team if vol else ''),c[0],c[1])]=v
    return d
for f in ['VOLUME_ALL.md']+[x.split('/')[-1] for x in sorted(glob.glob('week7/*_at_*.md')) if 'VOLUME' not in x]:
    o=parse(BASE+f,'VOL' in f);n=parse('week7/'+f,'VOL' in f)
    for k in n:
        if k in o:
            a,b=o[k][1],n[k][1];fa,fb=o[k][0],n[k][0]
            if abs(b-a)>=max(0.15*abs(a),1.0 if k[2] in('pass att','completions','rush att','receptions') else 8) or (abs(fb-fa)>=max(0.25*abs(fa),1.0 if k[2] in('pass att','completions','rush att','receptions') else 10)):
                print(f"{f[:-3]:12s} {k[0]:4s} {k[1]:24s} {k[2]:13s} old {o[k][0]:g}/{o[k][1]:g}/{o[k][2]:g} -> new {n[k][0]:g}/{n[k][1]:g}/{n[k][2]:g}")
    for k in set(o)-set(n): print(f[:-3],'REMOVED',k)
    for k in set(n)-set(o): print(f[:-3],'ADDED',k)
