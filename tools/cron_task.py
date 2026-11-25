#!/usr/bin/env python3
"""cron_task.py WORKFLOW.yml [--now ISO_UTC] - task of the newest cron slot of WORKFLOW that passed in the last 25 min (t850u).
Each schedule line is `- cron: "..."   # task ...` ; the task is the first word of the comment, or the task of the previous
line when the comment has none (continuation lines). Prints nightly when no slot matches (old plain-dispatch behaviour)."""
import datetime as dt, re, sys
def field(f, v, lo, hi):
    for part in f.split(","):
        if part == "*": return True
        a, _, b = part.partition("-")
        if (int(a) <= v <= int(b)) if b else v == int(a): return True
    return False
def match(c, t):
    mi, h, dom, mo, dow = c.split()
    return (field(mi, t.minute, 0, 59) and field(h, t.hour, 0, 23) and field(dom, t.day, 1, 31) and field(mo, t.month, 1, 12)
            and field(dow.replace("7", "0"), (t.weekday() + 1) % 7, 0, 6))
def table(y):
    out, last = [], None
    for c, com in re.findall(r'-\s*cron:\s*"([^"]+)"\s*(?:#\s*(\w+))?', y):
        t = com if com in ("nightly", "postgame", "weekly", "review", "betting", "slate", "gameday") else last
        out.append((c, t)); last = t
    return out
def main():
    y = open(sys.argv[1]).read(); a = sys.argv[2:]
    now = dt.datetime.fromisoformat(a[a.index("--now") + 1]) if "--now" in a else dt.datetime.now(dt.timezone.utc)
    now = now.replace(second=0, microsecond=0)
    for back in range(0, 26):
        t = now - dt.timedelta(minutes=back)
        for c, task in table(y):
            if task and match(c, t): print(task); return
    print("nightly")
if __name__ == "__main__": main()
