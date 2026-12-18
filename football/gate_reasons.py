"""gate_reasons v1.0 (Dec 18 2026, P1 item 4): one short reason group for every player the roster & injury gate removes.
Used by gate.py (run log + gate_removed.csv) and tools/gate_audit.py."""
import re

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
