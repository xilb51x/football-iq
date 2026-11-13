"""R19 helpers (football metrics only; DB read-only; no betting/line data)."""
import re,duckdb,numpy as np,pandas as pd
DB='/workspace/football-db/football.duckdb'
BAN=re.compile(r'spread|odds|moneyline|vegas|implied|sportsbook|over_?under|total_line',re.I)
def con(): return duckdb.connect(DB,read_only=True)
def norm(s): return re.sub(r'[^a-z]','',re.sub(r'\b(jr|sr|ii|iii|iv|v)\b','',str(s).lower()))
def nocols(df):
    bad=[c for c in df.columns if BAN.search(c)];assert not bad,bad;return df
def played(c):
    """(week,team,normname) -> offensive snaps (W<=9 snaps table) or volume flag from player_week (W10)."""
    s=c.execute("select week,team,player,offense_snaps from snaps where season=2026 and game_type='REG'").df()
    s['k']=s.player.map(norm)
    pw=c.execute("select week,team,player_display_name player,coalesce(attempts,0)+coalesce(carries,0)+coalesce(targets,0) vol from player_week where season=2026 and season_type='REG'").df()
    pw['k']=pw.player.map(norm)
    return s,pw
def graded_lines(c):
    g=c.execute("""select week,model_version,is_test,game_id,team,player,stat,floor,prediction,ceiling,actual,floor_hit,above_ceiling,status
                   from prediction_grades where kind='line' and season=2026 and stat<>'anytime TD' and floor is not null and actual is not null""").df()
    return nocols(g)
