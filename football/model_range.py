"""MODEL-RANGE floors and ceilings (James, Nov 30 2026, t236u: "No hit rates it's flawed and you block things that may not be true";
card answer: "Remove hit rates everywhere: floors come from the model's own range and no leg is blocked by hit-rate history").

Every published floor / ceiling is a FIXED quantile of the model's own predictive distribution for that line:
    floor   = the model's 10th percentile (FLOOR_Q)
    ceiling = the model's 90th percentile (CEIL_Q)
Nothing here is fit to make historical hit rates land anywhere: there is no target, no k x prediction factor, no tau and no weekly
quantile refit. The quantiles are constants; change them only by editing FLOOR_Q / CEIL_Q (documented in the PR and the write-ups).

Which distribution is "the model's own":
  - player volume stats (pass att, completions, pass yds, rush att, rush yds, receptions, rec yds, rush+rec yds): volume.py's
    picked band (20th / 50th / 80th percentile; method b = projected mean +- 0.84 SD from the player's own game-log SD), read as a
    normal: SD = (p80 - p50) / 0.84 above the median and (p50 - p20) / 0.84 below it (the upper side when the lower one is clipped at 0).
  - team total yards: user_stats' team yards band (median x (1 - 0.84 x team CV)), same normal reading.
  - team points: the drive-level Monte Carlo already used for every game line (10th / 90th percentile of the simulated points).
  - pass TDs, INTs, team FGs, team sacks: the model's Poisson rate (floor = largest n with P(X >= n) >= 1 - FLOOR_Q, ceiling = the
    CEIL_Q Poisson quantile).
Fail closed: no model distribution for a line -> band() returns None and the caller publishes a blank with the reason
("no model range"), never a tuned or guessed number."""
from __future__ import annotations

import math

FLOOR_Q = 0.10
CEIL_Q = 0.90
Z_BAND = 0.84                      # volume.py / user_stats bands are mean +- 0.84 SD (20th / 80th percentiles)
Z_FLOOR = 1.2815515655446004       # standard-normal 90th percentile: 10th percentile = median - Z_FLOOR x SD
Z_CEIL = 1.2815515655446004
METHOD = "model_range_p10_p90"
# SMALL-SAMPLE CORRECTION (R22, Dec 16 2026, James: "A. Rule-safe fix"). The SD behind a player's band comes from n games this season,
# so the textbook predictive 10th/90th percentile for the next game is median -/+ t(0.90, n-1) x SD x sqrt(1 + 1/n) instead of 1.2816 x SD.
# t and n are fixed by the game count (nothing fit to hit rates). n < 3 rows keep the normal z (volume.py already widens them).
# Turned on per stat only where the walk-forward backtest (backtest/r22, GitHub Actions) lowered the loss on every season.
SMALL_N_STATS: frozenset = frozenset({"rec yds"})   # R22 run 49696039888: only rec yds beat the current loss on every season 2022-2026
YD = {"pass yds", "rush yds", "rec yds", "rush+rec yds", "team total yards"}
POIS = {"pass TDs", "INTs", "team FGs", "team sacks"}
NOTE = ("Floor = the model's own 10th percentile for this line and ceiling = its 90th percentile (fixed quantiles of the model's "
        "predictive range, never fit to a hit rate). Volume stats read the volume model's band as a normal (SD from the player's own "
        "game-to-game spread); team points use the game simulation; pass TDs, INTs, team FGs and team sacks use the model's Poisson rate.")


def r5(x: float) -> int:
    return int(5 * round(float(x) / 5))


def rnd(x: float, cat: str) -> int:
    return r5(x) if cat in YD else int(round(float(x)))


def _fix(cat: str, med: float, lo: float, hi: float):
    pr = rnd(med, cat)
    fl = max(0, min(rnd(max(lo, 0.0), cat), pr))
    ce = max(rnd(hi, cat), pr)
    return int(fl), int(ce)


def small_n_z(n) -> float | None:
    """Predictive multiplier t(CEIL_Q, n-1) x sqrt(1 + 1/n) for a band whose SD came from n games; None when n < 3 or unknown."""
    try:
        n = int(n)
    except (TypeError, ValueError):
        return None
    if n < 3:
        return None
    from scipy.stats import t as _t
    return float(_t.ppf(CEIL_Q, n - 1) * math.sqrt(1 + 1 / n))


def normal_band(cat: str, med: float, p20=None, p80=None, sd=None, scale: float = 1.0, p50=None, n=None, small_n=None):
    """10th/90th percentile of the model's normal band around `med` (already scaled), or None when the spread is unknown.
    `n` = games behind the SD; the small-sample t multiplier applies when `small_n` (default: cat in SMALL_N_STATS) and n >= 3."""
    try:
        med = float(med)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(med) or med < 0:
        return None
    sd_lo = sd_hi = None
    if sd is not None and math.isfinite(float(sd)) and float(sd) > 0:
        sd_lo = sd_hi = float(sd) * scale
    else:
        b_med = float(p50) if p50 is not None and math.isfinite(float(p50)) and float(p50) >= 0 else (med / scale if scale > 0 else med)
        if p80 is not None and math.isfinite(float(p80)) and float(p80) > b_med:
            sd_hi = (float(p80) - b_med) / Z_BAND * scale
        if p20 is not None and math.isfinite(float(p20)) and 0 < float(p20) < b_med:
            sd_lo = (b_med - float(p20)) / Z_BAND * scale
        if sd_lo is None and p20 is not None and math.isfinite(float(p20)) and float(p20) <= 0 < b_med:
            sd_lo = sd_hi if sd_hi is not None else b_med / Z_BAND * scale   # lower side clipped at 0: the floor is 0 either way
        if sd_hi is None:
            sd_hi = sd_lo
    if sd_lo is None or sd_hi is None:
        return None
    zf, zc = Z_FLOOR, Z_CEIL
    if (cat in SMALL_N_STATS if small_n is None else small_n):
        zt = small_n_z(n)
        if zt is not None:
            zf = zc = zt
    return _fix(cat, med, med - zf * sd_lo, med + zc * sd_hi)


def poisson_band(lam):
    """(floor, ceiling) from the model's Poisson rate: floor = largest n with P(X >= n) >= 1 - FLOOR_Q; ceiling = CEIL_Q quantile."""
    try:
        lam = float(lam)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(lam) or lam < 0:
        return None
    from scipy.stats import poisson
    lam = max(lam, 1e-9)
    n = 0
    while poisson.sf(n, lam) >= 1 - FLOOR_Q:   # sf(n) = P(X >= n + 1)
        n += 1
    return int(n), int(poisson.ppf(CEIL_Q, lam))


def sample_band(cat: str, samples, med=None):
    """10th/90th percentile of simulated outcomes (team points)."""
    import numpy as np
    x = np.asarray(samples, float)
    x = x[np.isfinite(x)]
    if len(x) < 100:
        return None
    lo, hi = np.quantile(x, [FLOOR_Q, CEIL_Q])
    return _fix(cat, float(np.median(x)) if med is None else float(med), float(lo), float(hi))


def band(cat: str, med: float, rng: dict | None, scale: float = 1.0):
    """Dispatch on the model range record: {'kind': 'normal', 'p20', 'p80'} | {'kind': 'poisson', 'lam'} | {'kind': 'samples', 'x'}.
    `scale` = prediction / model median (metric-layer multiplier), applied to the whole band. None -> no model range (fail closed)."""
    if not rng:
        return None
    k = rng.get("kind")
    if k == "poisson" or cat in POIS:
        lam = rng.get("lam")
        return poisson_band(None if lam is None else float(lam) * scale)
    if k == "samples":
        import numpy as np
        return sample_band(cat, np.asarray(rng.get("x"), float) * scale, med)
    if k == "normal":
        return normal_band(cat, med, rng.get("p20"), rng.get("p80"), rng.get("sd"), scale=scale, p50=rng.get("p50"), n=rng.get("n"))
    return None


def band_detail(cat: str, med: float, rng: dict | None, scale: float = 1.0) -> dict | None:
    """P0 Dec 18 2026 (write-up math): the same numbers band() computes, kept step by step so a write-up can print every one of them
    (spread below / above, multiplier, unrounded 10th / 90th percentile, Poisson rate, simulation size). Never changes a number:
    `band` holds exactly what band() returns for the same inputs. Football numbers only; None when band() is None."""
    b = band(cat, med, rng, scale=scale)
    if b is None:
        return None
    k = (rng or {}).get("kind")
    out = {"kind": k, "cat": cat, "med": round(float(med), 4), "scale": round(float(scale), 6), "band": [int(b[0]), int(b[1])],
           "floor_q": FLOOR_Q, "ceil_q": CEIL_Q}
    if k == "poisson" or cat in POIS:
        lam = float(rng.get("lam")) * scale
        out.update(kind="poisson", lam=round(lam, 4))
        return out
    if k == "samples":
        import numpy as np
        x = np.asarray(rng.get("x"), float) * scale
        x = x[np.isfinite(x)]
        lo, hi = np.quantile(x, [FLOOR_Q, CEIL_Q])
        out.update(n_sims=int(len(x)), lo=round(float(lo), 3), hi=round(float(hi), 3), sim_median=round(float(np.median(x)), 3),
                   sim_mean=round(float(np.mean(x)), 3))
        return out
    # normal: repeat normal_band's arithmetic and keep each number
    sd = rng.get("sd")
    p20, p50, p80, n = rng.get("p20"), rng.get("p50"), rng.get("p80"), rng.get("n")
    sd_lo = sd_hi = None
    b_med = None
    if sd is not None and math.isfinite(float(sd)) and float(sd) > 0:
        sd_lo = sd_hi = float(sd) * scale
    else:
        b_med = float(p50) if p50 is not None and math.isfinite(float(p50)) and float(p50) >= 0 else (med / scale if scale > 0 else med)
        if p80 is not None and math.isfinite(float(p80)) and float(p80) > b_med:
            sd_hi = (float(p80) - b_med) / Z_BAND * scale
        if p20 is not None and math.isfinite(float(p20)) and 0 < float(p20) < b_med:
            sd_lo = (b_med - float(p20)) / Z_BAND * scale
        if sd_lo is None and p20 is not None and math.isfinite(float(p20)) and float(p20) <= 0 < b_med:
            sd_lo = sd_hi if sd_hi is not None else b_med / Z_BAND * scale
        if sd_hi is None:
            sd_hi = sd_lo
    z = Z_FLOOR
    zt = small_n_z(n) if cat in SMALL_N_STATS else None
    if zt is not None:
        z = zt
    out.update(kind="normal", p20=None if p20 is None else round(float(p20), 3), p50=None if b_med is None else round(b_med, 3),
               p80=None if p80 is None else round(float(p80), 3), sd=None if sd is None else round(float(sd), 3), n=n,
               sd_lo=round(sd_lo, 3), sd_hi=round(sd_hi, 3), z=round(z, 4), small_n=zt is not None,
               lo=round(float(med) - z * sd_lo, 3), hi=round(float(med) + z * sd_hi, 3))
    return out
