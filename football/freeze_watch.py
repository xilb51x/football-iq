#!/usr/bin/env python3
"""When a frozen game may be rebuilt before kickoff.

Three triggers, compared with the per-game fingerprint stored at the last freeze
(football/weekN/input_fingerprint.json, blob football/input_fingerprint.json):

  1. The official inactive list changed.
  2. Game-time weather changed materially versus the forecast stored at freeze.
  3. A football transaction or suspension changed who is available (transactions.json).
     Injury-report Out/Doubtful updates ol_out in the refit; it is not itself a third
     rebuild, except where that same player is a suspension or other availability move.
     Thresholds live in freeze_watch.json (next to this file):

       pop_delta_points  20     precip probability moves by this many points
       pop_bands         40, 60 crossing either band (60 is the model's heavy-precip PoP)
       wind_mph_bands    10, 15, 20   sustained wind crosses a band (15 is wx_rule's wind trigger)
       temp_f_band       10     temperature crosses a 10F band
       temp_freeze_f     32     temperature crosses freezing
       indoor_roofs      dome, closed, indoor   roof/dome status change

     A precip-type change (none / rain / snow / mix) is always material.
     A one- or two-degree wobble, or a wind change that stays inside a band, is not.

A missing outdoor forecast is not a quiet "no change": callers raise MissingForecast
so the run fails and the previous slate stays up. After kickoff the game is locked
and neither trigger rebuilds it. Earlier freezes stay in the fingerprint `freezes`
list and in predictions_frozen (a new model_version; the old row is not overwritten).

Football inputs only. No betting lines, spreads, totals, or prices.
"""
import json, os, re

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'freeze_watch.json')
_CFG = None


class MissingForecast(RuntimeError):
    """Outdoor game has no usable game-time forecast. The run must stop and alert."""


def load_config(path=None):
    global _CFG
    if path is None and _CFG is not None:
        return _CFG
    with open(path or CONFIG_PATH) as f:
        cfg = json.load(f)
    if path is None:
        _CFG = cfg
    return cfg


def _num(v):
    if v is None or v == '':
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    m = re.search(r'-?\d+(?:\.\d+)?', str(v))
    return float(m.group(0)) if m else None


def precip_type(text):
    """none / rain / snow / mix from a forecast phrase. Dry wording stays none."""
    t = str(text or '').lower()
    snow = bool(re.search(r'\b(snow|flurr|sleet|freezing)\b', t))
    rain = bool(re.search(r'\b(rain|showers?|drizzle|thunder)\b', t))
    if snow and rain:
        return 'mix'
    if snow:
        return 'snow'
    if rain:
        return 'rain'
    return 'none'


def snapshot(hours, roof=None):
    """Normalized kickoff-hour weather fingerprint. None/empty hours are indoor."""
    if isinstance(hours, dict) and hours.get('error'):
        return {'roof': 'outdoor', 'missing': True, 'temp_f': None, 'wind_mph': None, 'pop': None, 'precip_type': 'none'}
    if not hours:
        return {'roof': roof or 'indoor', 'temp_f': None, 'wind_mph': None, 'pop': None, 'precip_type': 'none'}
    row = hours[0]
    return {
        'roof': roof or 'outdoor',
        'temp_f': _num(row[1]) if len(row) > 1 else None,
        'wind_mph': _num(row[2]) if len(row) > 2 else None,
        'pop': _num(row[4]) if len(row) > 4 else None,
        'precip_type': precip_type(row[5] if len(row) > 5 else ''),
    }


def stored_snapshot(game):
    """Weather fingerprint at the last publish. Falls back to the stored hourly rows."""
    if not game:
        return None
    if game.get('weather_fp'):
        return game['weather_fp']
    return snapshot(game.get('weather'))


def _indoor(snap, cfg):
    if not snap:
        return False
    roof = str(snap.get('roof') or '').lower()
    return roof in set(cfg.get('indoor_roofs') or [])


def _band(value, edges):
    return sum(1 for e in edges if value >= e)


def material_weather(old, new, cfg=None):
    """Reason strings for a material change, or [] when the forecast is still the freeze forecast.

    Raises MissingForecast when the new outdoor forecast is unusable. Indoor-to-indoor is never material.
    """
    cfg = cfg or load_config()
    if not old or not new:
        return []
    reasons = []
    old_in, new_in = _indoor(old, cfg), _indoor(new, cfg)
    if old_in != new_in:
        reasons.append(f"roof {old.get('roof') or 'outdoor'} -> {new.get('roof') or 'outdoor'}")
        return reasons
    if old_in and new_in:
        return []
    if old.get('missing') or new.get('missing'):
        raise MissingForecast('game-time forecast missing')
    op, npop = _num(old.get('pop')), _num(new.get('pop'))
    if op is not None and npop is not None:
        bands = cfg.get('pop_bands') or []
        if abs(npop - op) >= float(cfg.get('pop_delta_points') or 20) or _band(op, bands) != _band(npop, bands):
            reasons.append(f"precip probability {op:g}% -> {npop:g}%")
    ot, nt = old.get('precip_type') or 'none', new.get('precip_type') or 'none'
    if ot != nt:
        reasons.append(f"precip type {ot} -> {nt}")
    ow, nw = _num(old.get('wind_mph')), _num(new.get('wind_mph'))
    edges = cfg.get('wind_mph_bands') or []
    if ow is not None and nw is not None and _band(ow, edges) != _band(nw, edges):
        crossed = [e for e in edges if (ow >= e) != (nw >= e)]
        reasons.append(f"wind {ow:g} mph -> {nw:g} mph (crossed {crossed[0]:g})" if crossed else f"wind {ow:g} mph -> {nw:g} mph")
    otemp, ntemp = _num(old.get('temp_f')), _num(new.get('temp_f'))
    if otemp is not None and ntemp is not None:
        band = float(cfg.get('temp_f_band') or 10)
        freeze = float(cfg.get('temp_freeze_f') or 32)
        bits = []
        if int(otemp // band) != int(ntemp // band):
            bits.append(f"{band:g}F band")
        if (otemp >= freeze) != (ntemp >= freeze):
            bits.append(f"{freeze:g}F")
        if bits:
            reasons.append(f"temperature {otemp:g}F -> {ntemp:g}F (crossed {', '.join(bits)})")
    return reasons


def _tx_map(obj):
    out = {}
    for team, names in (obj or {}).items():
        vals = sorted({str(x).strip() for x in (names or []) if str(x).strip()})
        if vals:
            out[str(team)] = vals
    return out


def transactions_reason(old, new):
    """None when the availability picture matches. old/new are {team: [labels]}."""
    old, new = _tx_map(old), _tx_map(new)
    if old == new:
        return None
    parts = []
    for team in sorted(set(old) | set(new)):
        a, b = old.get(team) or [], new.get(team) or []
        if a != b:
            parts.append(f"{team} {', '.join(a) or '-'} -> {', '.join(b) or '-'}")
    if not parts:
        return None
    return "transaction/suspension " + "; ".join(parts)


def inactives_reason(old, new):
    """None when the official lists match. old/new are {team: [names]}."""
    old, new = old or {}, new or {}
    if old == new:
        return None
    parts = []
    for team in sorted(set(old) | set(new)):
        a = list(old.get(team) or [])
        b = list(new.get(team) or [])
        if a != b:
            parts.append(f"{team} {', '.join(a) or '-'} -> {', '.join(b) or '-'}")
    if not parts:
        return None
    return 'inactives ' + '; '.join(parts)


def revision_note(reasons):
    body = '; '.join(r for r in reasons if r)
    return f'revision: {body}' if body else 'revision'


def next_freeze_version(base, prior_versions, had_baseline=False):
    """Next model_version. The first freeze keeps `base` (..._post_inactives).

    A later pre-kickoff rebuild uses <stem>_rN_post_inactives so the previous
    predictions_frozen row stays. had_baseline is true when this game already
    has a stored inactive list (it was frozen at least once).
    """
    if not str(base).endswith('_post_inactives'):
        raise ValueError(f'model version must end with _post_inactives: {base}')
    stem = str(base)[: -len('_post_inactives')]
    n = 0
    for v in prior_versions or []:
        v = str(v or '')
        m = re.search(r'_r(\d+)_post_inactives$', v)
        if m:
            n = max(n, int(m.group(1)))
        elif v.endswith('_post_inactives'):
            n = max(n, 1)
    if had_baseline:
        n = max(n, 1)
    if n == 0:
        return base, False
    return f'{stem}_r{n + 1}_post_inactives', True


def append_freezes(fp, records):
    """Append revision records. The previous entries stay. Same version+note is not repeated."""
    games = fp.setdefault('games', {})
    for key, rec in (records or {}).items():
        row = games.setdefault(key, {})
        hist = row.get('freezes') if isinstance(row.get('freezes'), list) else []
        rec = dict(rec)
        rec.setdefault('weather_fp', row.get('weather_fp'))
        rec.setdefault('inactives', row.get('inactives'))
        if hist and hist[-1].get('model_version') == rec.get('model_version') and hist[-1].get('note') == rec.get('note'):
            row['freezes'] = hist
            continue
        hist.append(rec)
        row['freezes'] = hist
        if rec.get('model_version'):
            row['freeze_version'] = rec['model_version']
    return fp
