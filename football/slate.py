# Regenerates SLATE_SUMMARY.md from R.pkl (game model) and PUBLISHED.json (published THRESHOLDS.md lines). Runs after thresholds.py.
# Games in kickoff order (ET), away team first, full names, Final games dropped; key numbers are the published medians (blanks stay blank).
import pickle,os,json,re,pandas as pd
OUT=os.environ.get('OUT','week7')
R={(r['a'],r['h']):r for r in pickle.load(open('R.pkl','rb'))};J=json.load(open(f'{OUT}/PUBLISHED.json'))
old=open('audit_bak/old/SLATE_SUMMARY.md').read()
head=old.split('\n## ')[0].replace('Built Fri Oct 16 ~20:05 ET.',f"Built {pd.Timestamp.now().strftime('%a %b %d %H:%M')} ET. Games in kickoff order (ET), away team first; finished games dropped. Key numbers are the published THRESHOLDS.md medians.")
foot='## Biggest data gaps'+old.split('## Biggest data gaps')[1]
if json.load(open('week.json'))['week']!=6:  # WEEK SETUP Oct 20: the saved header/footer are Week-6 text; other weeks get a generic header + the slate-wide (not week-specific) gaps
    _ws=json.load(open('wx.json')).get('_src',{}) if os.path.exists('wx.json') else {};_ovw=('; Open-Meteo + met.no for venue-override games abroad ('+', '.join(k.replace('_',' at ') for k in _ws)+'; venue_overrides.json)') if _ws else ''  # VENUE OVERRIDE Oct 20
    from pub_lib import week_label as _wl;_W,_D=_wl();_m=lambda f:pd.Timestamp(os.path.getmtime(f),unit='s',tz='UTC').tz_convert('America/New_York').strftime('%b %d %H:%M') if os.path.exists(f) else 'NOT FOUND'
    head=(f"# {_W} 2026 Slate Summary ({_D}) — saved in {OUT}/\n"
          f"Built {pd.Timestamp.now().strftime('%a %b %d %H:%M')} ET. Games in kickoff order (ET), away team first; finished games dropped. Key numbers are the published THRESHOLDS.md medians. Schedule: nflverse games.csv + ESPN scoreboard API ({len(J['order'])} games).\n"
          f"Sources: nflverse pbp 2026 (pulled {_m('pbp.csv.gz')} ET); NFL.com injury report ({_m('nfl_inj.csv')} ET; empty until this week's report posts); ESPN injuries API ({_m('espn_allinj2.json')} ET); nflverse depth charts ({_m('depth.csv.gz')} ET); weather.gov hourly ({_m('wx.json')} ET){_ovw}. QB identity per game file §9 / roster gate (GATE_LOG.md).\n")
    foot=('## Biggest data gaps (slate-wide)\n'+'\n'.join(l for l in foot.split('\n') if l.startswith('- ') and not any(k in l for k in ('Backup-QB','Week-6','Huntley')))+'\n')
def trig(s): return 'STRONG FADE' if s>=3 else ('FADE' if s>=2 else ('FAVORS OFFENSE' if s<=-2 else 'no trigger'))
out=[head.rstrip()]
import elo_pick as _EP  # ROUND 8
for o in J['order']:
    a,h=o['a'],o['h'];r=R[(a,h)]
    L=[o['header'],f"- Projected: {o['away']} {r['sc'][a]['score']:.1f} – {o['home']} {r['sc'][h]['score']:.1f} | margin {_EP.pub(r)[0]} by {_EP.pub(r)[1]:.1f} | total {r['total']:.1f} | script {r['script']} | confidence {r['conf']}"]
    for t in (a,h):
        s,fired,p33,q=r['iq'][t];L.append(f"- IQ audit {t} offense ({q}): score {s} ({trig(s)}); factors fired {fired or 'none'}; 3.3 pressure {'TRIGGERED' if p33 else 'no'}")
    L.append('- Top drivers: '+' | '.join(r['drivers']))
    kf=[]
    for it in J['items']:
        if (it['a'],it['h'])!=(a,h) or not it['name']: continue
        for l in it['lines']:
            l=l.split(' \u25bd')[0]  # LOWER PROBABILITY flag Oct 26 2026: strip a display-only tag (lines are floor form; no-op)
            m=re.match(rf"^- {re.escape(it['full'])} (\d+) (pass yds|rush yds|rec yds)$",l)
            if m and (m.group(2)!='rec yds' or int(m.group(1))>=40) and (m.group(2)!='rush yds' or int(m.group(1))>=40): kf.append(f"{it['full']} {m.group(1)} {m.group(2)}")
    L.append('- Key published medians: '+('; '.join(kf) or 'none'))
    out.append('\n'.join(L))
out.append(foot)
open(f"{OUT}/SLATE_SUMMARY.md",'w').write('\n\n'.join(out))
