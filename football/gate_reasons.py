"""gate_reasons v1.1 (Dec 18 2026, P1 item 4; v1.1 adds ir_move_resolved): one short reason group for every player the roster & injury gate removes.
Used by gate.py (run log + gate_removed.csv) and tools/gate_audit.py."""
import re
import datetime as _dt

CATS = [
    ("official inactive", r"OFFICIAL INACTIVE"),
    ("stale ESPN Out held", r"STALE-OUT"),
    ("injury report Out/Doubtful/IR", r"^Injury:"),
    ("not on this team's ESPN roster", r"^Source A \(ESPN roster\): not on"),
    ("on another team's roster", r"^Source A: on .* roster, not"),
    ("ESPN roster group IR/suspended/practice squad", r"^Source A: ESPN group"),
    ("not on nflverse weekly roster", r"^Source B \(nflverse"),
    ("nflverse status not ACT", r"^Source B: "),
    ("unresolved transaction", r"^Transaction "),
]


def category(why):
    for name, rx in CATS:
        if re.search(rx, str(why)):
            return name
    return "other"


def tx_clause(text, name):
    """The sentence or clause of a transaction note that names this player (falls back to the whole note)."""
    ln = (name or "").split()[-1] if name else ""
    cl = [c for c in re.split(r"(?<=\.)\s|;", text or "") if ln and ln in c]
    return cl[0] if cl else (text or "")


def ir_move_resolved(text, date, name, pulled):
    """P1 item 4 (Dec 18 2026): True when an unresolved transaction is only an injured-reserve move
    (placed on IR / designated to return from IR) dated a day or more before the roster pull.
    gate.py calls this only after BOTH rosters list the player active for this team (ESPN active group
    and nflverse ACT) and the injury report does not list him Out/Doubtful/IR. Releases, waivers,
    trades, suspensions and terminations in the player's own clause never resolve."""
    if not re.search(r"injured reserve|reserve/injured", text or "", re.I):
        return False
    if re.search(r"releas|waiv|trad|suspend|terminat", tx_clause(text, name), re.I):
        return False
    try:
        cutoff = (pulled - _dt.timedelta(days=1)).strftime("%Y-%m-%d")
    except Exception:
        return False
    return str(date)[:10] <= cutoff
