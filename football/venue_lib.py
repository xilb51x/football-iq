"""Venue resolution per game (Oct 20 2026, Paris fix): nflverse schedule row + venue_overrides.json.
venue(row) -> dict(stadium, city, roof, surface, neutral, lat, lon, tz, kickoff_utc, wx_source, override, note)
lat/lon/tz/wx_source are None for non-overridden games (callers keep their own team-stadium tables)."""
import json,os,datetime as dt
from zoneinfo import ZoneInfo
_F=os.path.join(os.path.dirname(os.path.abspath(__file__)),'venue_overrides.json')
def load_overrides():
    return json.load(open(_F))['games'] if os.path.exists(_F) else {}
OV=load_overrides()
def kickoff_utc(r):
    return dt.datetime.fromisoformat(f"{r.gameday}T{r.gametime}").replace(tzinfo=ZoneInfo('America/New_York')).astimezone(dt.timezone.utc)
def _s(x): return None if x is None or str(x) in ('nan','') else str(x)
def venue(r):
    o=OV.get(r.game_id,{});ko=kickoff_utc(r)
    v=dict(stadium=_s(r.stadium),city=None,roof=_s(r.roof),surface=_s(r.surface),neutral=(str(r.location)=='Neutral'),lat=None,lon=None,tz=None,
           kickoff_utc=ko,wx_source=None,override=bool(o),note=None)
    for k in ('stadium','city','roof','surface','neutral','lat','lon','tz','wx_source','note'):
        if k in o: v[k]=o[k]
    if 'kickoff_utc' in o:
        k2=dt.datetime.fromisoformat(o['kickoff_utc'].replace('Z','+00:00'))
        if k2!=ko: raise SystemExit(f"VENUE OVERRIDE FAIL: {r.game_id} kickoff_utc {o['kickoff_utc']} != schedule {ko:%Y-%m-%dT%H:%MZ} ({r.gameday} {r.gametime} ET)")
    return v
def utc_offset_h(tz,when):
    return when.astimezone(ZoneInfo(tz)).utcoffset().total_seconds()/3600
