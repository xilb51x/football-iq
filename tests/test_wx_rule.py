"""Rulebook 8.1 weather trigger over the kickoff window, zero-floor blanks, no 0%/100% (QA Nov 26 2026)."""
import datetime as dt
import os
import sys
from zoneinfo import ZoneInfo

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'football'))
import wx_rule as R
import triplet_lib as TL

ET = ZoneInfo('America/New_York')


def rows(winds, fc='Cloudy', pop=20, gusts=()):
    r = [[f'11-26T{20 + i}:00', 37, w, 'W', pop, fc] for i, w in enumerate(winds)]
    return r + [['gusts_mph_that_day', list(gusts)]]


def test_parse_mph():
    assert R.parse_mph('13 mph') == 13 and R.parse_mph('15 to 20 mph') == 20 and R.parse_mph(None) is None and R.parse_mph(7) == 7


def test_calm_game_not_flagged():
    assert R.trigger(rows(['5 mph', '6 mph', '7 mph', '6 mph']), {'gust_kick_window': 14, 'pulled': 'x'}, {'gust': 12}) == (False, [])


def test_legacy_kickoff_hour_still_fires():
    f, why = R.trigger(rows(['16 mph', '10 mph', '9 mph', '8 mph']))
    assert f and 'kickoff-hour' in why[0]


def test_wind_later_in_window_fires():
    f, why = R.trigger(rows(['12 mph', '14 mph', '15 to 18 mph', '13 mph']))
    assert f and any('inside the kickoff window' in w for w in why)


def test_window_gust_fires_without_espn():
    f, why = R.trigger(rows(['13 mph'] * 4), {'gust_kick_window': 31, 'pulled': 'x'}, None)
    assert f and any('kickoff-window gust 31' in w for w in why)


def test_window_off_switch_restores_old_rule():
    flags = {'weather_81': {'window': False}}
    assert R.trigger(rows(['12 mph', '16 mph', '9 mph', '8 mph']), {'gust_kick_window': 31, 'pulled': 'x'}, None, flags)[0] is False


def test_legacy_espn_path():
    assert R.trigger(rows(['10 mph'] * 4, gusts=[['2026-11-26T18:00', 30]]), None, {'gust': 27}, {'weather_81': {'window': False}})[0] is True


def test_heavy_precip_on_by_default_with_off_switch():
    r = rows(['8 mph'] * 4, fc='Heavy Rain', pop=90)
    assert R.heavy_precip(R.hour_rows(r))
    f, why = R.trigger(r)
    assert f and 'heavy precipitation' in why[0]
    assert R.trigger(r, flags={'weather_81': {'precip_trigger': False}})[0] is False


def test_plain_or_light_rain_is_not_heavy():
    assert R.heavy_precip(R.hour_rows(rows(['8 mph'] * 4, fc='Rain', pop=100))) is None
    assert R.heavy_precip(R.hour_rows(rows(['8 mph'] * 4, fc='Chance Snow Showers', pop=50))) is None
    assert R.heavy_precip(R.hour_rows(rows(['8 mph'] * 4, fc='Snow', pop=80)))


def test_window_gust_night_game_uses_next_utc_day():
    ko = dt.datetime(2026, 11, 26, 20, 20, tzinfo=ET)  # 01:20 UTC Nov 27
    vals = [('2026-11-26T18:00:00+00:00/PT2H', 45), ('2026-11-27T00:00:00+00:00/PT2H', 33), ('2026-11-27T06:00:00+00:00/PT1H', 50)]
    assert R.window_gust(vals, ko, 4) == 33


def test_window_gust_none_when_no_overlap():
    assert R.window_gust([('2026-11-25T00:00:00+00:00/PT1H', 40)], dt.datetime(2026, 11, 26, 18, 0), 4) is None


def test_zero_floor_blank():
    assert TL.zero_floor_blank('- Ray Davis 0 receptions', True) == '- Ray Davis receptions: blank, floor rounds to 0 (an automatic hit, no information)'
    assert TL.zero_floor_blank('- Chicago 0 team FGs', True).startswith('- Chicago team FGs: blank')
    assert TL.zero_floor_blank('- Josh Allen 0 INTs', True) is None
    assert TL.zero_floor_blank('- Sione Vaki 10 rec yds', True) is None
    assert TL.zero_floor_blank('- Ray Davis 0 receptions', False) is None


def test_zero_floor_blank_parses_as_blank():
    import pub_lib
    it = {'full': 'Ray Davis', 'lines': [TL.zero_floor_blank('- Ray Davis 0 receptions', True), '- Ray Davis 5 rec yds']}
    val, bl, whole = pub_lib.parse_player(it)
    assert bl.get('Rec', '').startswith('floor rounds to 0') and val.get('Rec yds') == '5' and whole is None


def test_pct_text_never_certain():
    assert TL.pct_text(1.0) == '>99%' and TL.pct_text(0.0) == '<1%' and TL.pct_text(0.42) == '42%' and TL.pct_text(0.985) == '98%' and TL.pct_text(0.994) == '>99%' and TL.pct_text(0.005) == '<1%' and TL.pct_text(0.0099) == '<1%' and TL.pct_text(0.01) == '1%'


def test_pct_num_clamped_and_parseable():
    import re
    assert TL.pct_num(1.0) == '99%' and TL.pct_num(0.0) == '1%' and TL.pct_num(0.005) == '1%' and TL.pct_num(0.416) == '42%'
    assert re.match(r'^\d+%$', TL.pct_num(0.0)) and re.match(r'^\d+%$', TL.pct_num(1.0))


def test_rec_yds_player_floor():
    assert TL.player_floor([60, 70, 80], 70, .14) == 65            # q.14 = 62.8 / mean 70 -> 70*.897 = 62.8 -> 65
    assert TL.player_floor([0, 0, 120, 90], 60, .14) == 0           # volatile boom-bust player -> 0 floor (blanked downstream by drop_zero_floor)
    assert TL.player_floor([50, 60], 60, .14) is None               # <3 games -> k-formula fallback
    assert TL.player_floor([100, 100, 100], 55, .14) == 55          # never above the published prediction
    assert TL.player_floor(list(range(10, 200, 10)), 85, .14, 3, 16) == TL.player_floor(list(range(10, 200, 10))[-16:], 85, .14)
