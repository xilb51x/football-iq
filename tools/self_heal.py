#!/usr/bin/env python3
"""Self-heal: turn a failed Football IQ workflow run into a task on the AI relay (self_heal v1.0 2026-12-31).

James, Dec 31 2026: "We need self healing on this so if something is broken ai models can fix it ... it should push
to our ai bridge relay and the bot that has the least usage used should fix it".

The task is an inbox file on xilb51x/claude-grok-bridge `main` with `TO: auto` + `ROLE: dev`, so the relay's own
auto-routing rings the dev AI with the LOWEST usage (relay doorbell `pick`, Claude/ChatGPT, then OpenClaw, then Grok).
One task per workflow per ET day: a second failure of the same workflow that day is added to nothing while the first
task is unanswered (no flood); once that task has an outbox reply, a new failure opens a new task.

Env: GH_TOKEN (this repo, actions read), BRIDGE_TOKEN (contents write on the bridge; names only, never printed),
RELAY_KEY (fallback: ring the relay directly when BRIDGE_TOKEN is missing), RUN_ID, WORKFLOW_NAME, RUN_URL, HEAD_SHA,
RUN_EVENT, REPO. --dry prints the task and touches nothing.
"""
import argparse, base64, json, os, re, sys, urllib.error, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

VERSION = 'self_heal v1.1 2026-12-31'
ET = ZoneInfo('America/New_York')
BRIDGE = 'xilb51x/claude-grok-bridge'
RELAY_BASE = os.environ.get('RELAY_BASE', 'https://jay-ai-relay.netlify.app')
API = 'https://api.github.com'
ANSI = re.compile(r'\x1b\[[0-9;]*m')
STAMP = re.compile(r'^\d{4}-\d\d-\d\dT[\d:.]+Z\s?')
# Anything that looks like a key or token is cut before it can reach a task (GitHub already masks secrets).
SECRETISH = re.compile(r'(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|(?<![A-Za-z0-9/._-])(?=[A-Za-z0-9+_-]*\d)(?=[A-Za-z0-9+_-]*[A-Za-z])[A-Za-z0-9+_-]{32,}={0,2})')
ERRORISH = re.compile(r'(::error::|\bFAIL\b|FAILED|Traceback|Error\b|Exception|ALERT|exit code [1-9]|fatal:)', re.I)
NUM = re.compile(r'^(\d{3})[a-z]?-')


def _req(url, token=None, method='GET', body=None, raw=False):
    h = {'Accept': 'application/vnd.github+json', 'User-Agent': 'football-iq-self-heal', 'X-GitHub-Api-Version': '2022-11-28'}
    if token:
        h['Authorization'] = f'Bearer {token}'
    data = json.dumps(body).encode() if body is not None else None
    if data:
        h['Content-Type'] = 'application/json'
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h, method=method), timeout=60) as r:
        b = r.read()
        return b.decode('utf-8', 'replace') if raw else (json.loads(b) if b else {})


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def job_log(repo, job_id, token):
    """v1.1: the logs endpoint answers 302 to a signed storage URL; following it WITH the GitHub token gives 401
    (self-heal dry run 53010097096). Ask without following, then fetch the signed URL with no Authorization."""
    h = {'Accept': 'application/vnd.github+json', 'User-Agent': 'football-iq-self-heal', 'Authorization': f'Bearer {token}'}
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(urllib.request.Request(f'{API}/repos/{repo}/actions/jobs/{job_id}/logs', headers=h), timeout=60) as r:
            return r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as exc:
        loc = exc.headers.get('Location') if exc.code in (301, 302, 303, 307, 308) else None
        if not loc:
            raise
    with urllib.request.urlopen(urllib.request.Request(loc, headers={'User-Agent': 'football-iq-self-heal'}), timeout=60) as r:
        return r.read().decode('utf-8', 'replace')


def scrub(text):
    return SECRETISH.sub('[redacted]', text)


def error_lines(log, limit=40):
    """The lines that say what broke: ::error::/FAIL/Traceback lines, a Traceback's frames, and the last lines."""
    lines = [STAMP.sub('', ANSI.sub('', l)).rstrip() for l in log.splitlines()]
    lines = [l for l in lines if l.strip() and not l.lstrip().startswith(('##[group]', '##[endgroup]'))]
    keep = []
    for i, l in enumerate(lines):
        if ERRORISH.search(l):
            keep.extend(lines[i:i + 12] if l.startswith('Traceback') else [l])
    if not keep:
        keep = lines[-limit:]
    out, seen = [], set()
    for l in keep:
        if l not in seen:
            seen.add(l)
            out.append(scrub(l[:300]))
    return out[-limit:]


def failure_report(repo, run_id, token):
    jobs = _req(f'{API}/repos/{repo}/actions/runs/{run_id}/jobs?per_page=50', token).get('jobs') or []
    parts = []
    for j in jobs:
        if j.get('conclusion') not in ('failure', 'timed_out'):
            continue
        steps = [s['name'] for s in j.get('steps') or [] if s.get('conclusion') == 'failure']
        try:
            log = job_log(repo, j['id'], token)
        except Exception as exc:  # logs can expire or be large; the run link still works
            log = f'(log not readable: {type(exc).__name__} {getattr(exc, 'code', '')})'
        parts.append((j.get('name', '?'), steps, error_lines(log)))
    return parts


def bridge_names(token):
    names = []
    for d in ('inbox', 'outbox'):
        try:
            names += [(d, e['name']) for e in _req(f'{API}/repos/{BRIDGE}/contents/{d}?ref=main', token)]
        except urllib.error.HTTPError:
            pass
    return names


def next_number(names):
    nums = [int(m.group(1)) for _d, n in names for m in [NUM.match(n)] if m]
    return (max(nums) if nums else 0) + 1


def open_task_for(names, slug):
    """Inbox file with this slug that has no outbox reply yet (the same failure is already being fixed)."""
    out = {n for d, n in names if d == 'outbox'}
    for d, n in names:
        if d == 'inbox' and n.endswith(f'-{slug}.md') and n not in out:
            return n
    return None


def task_text(num, slug, meta, parts):
    lines = [f'# {num} - Self-heal: {meta["workflow"]} failed',
             'TO: auto',
             'ROLE: dev',
             '',
             f'Automatic task from Football IQ self-heal ({VERSION}). Nobody wrote this by hand: the relay sends it to the',
             'dev AI with the most usage left. A workflow in xilb51x/football-iq failed; find the root cause and fix it.',
             '',
             f'- Repo: xilb51x/football-iq',
             f'- Workflow: {meta["workflow"]} (event {meta["event"]})',
             f'- Run: {meta["url"]} (id {meta["run_id"]}, commit {meta["sha"][:7]})',
             f'- Failed at: {meta["when"]}',
             '']
    for name, steps, errs in parts or [('(no failed job found)', [], [])]:
        lines.append(f'## Job {name}' + (f' (step: {", ".join(steps)})' if steps else ''))
        if errs:
            lines += ['```', *errs, '```']
        lines.append('')
    lines += ['## Do',
              '1. Read the run log and find the root cause (not "flake"; one re-run at most).',
              '2. Fix it on a branch with tests and a dated CHANGELOG entry; open a PR in xilb51x/football-iq.',
              '3. Merge only under the ai-relay "Merging your own PRs" rules. A fix to a live schedule, publish or',
              '   alert needs James\'s approval: say so in the reply, and the main Claude chat asks him.',
              '4. If the slate is stale (dashboard week behind), re-run football-publish action=full for the current week.',
              '5. Reply in outbox with cause, fix, PR link and what you re-ran. Never paste keys or tokens.',
              '',
              '## Reply',
              f'outbox/{num:03d}-{slug}.md',
              '']
    return '\n'.join(lines)


def push_task(token, path, text, msg):
    body = {'message': msg, 'content': base64.b64encode(text.encode()).decode(), 'branch': 'main'}
    return _req(f'{API}/repos/{BRIDGE}/contents/{path}', token, 'PUT', body)


def ring_relay(key, meta, text):
    url = f'{RELAY_BASE}/doorbell/{key}/ring'
    body = {'from': 'james', 'to': 'auto', 'role': 'dev', 'kind': 'task',
            'note': f'Self-heal: {meta["workflow"]} failed ({meta["url"]})', 'body': text[:19000]}
    return _req(url, None, 'POST', body)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    repo = os.environ.get('REPO', 'xilb51x/football-iq')
    now = datetime.now(timezone.utc).astimezone(ET)
    meta = {'workflow': os.environ.get('WORKFLOW_NAME', '?'), 'run_id': os.environ.get('RUN_ID', ''),
            'url': os.environ.get('RUN_URL', ''), 'sha': os.environ.get('HEAD_SHA', '') or '?',
            'event': os.environ.get('RUN_EVENT', '?'), 'when': now.strftime('%a %b %-d %Y %-I:%M %p ET')}
    if not re.fullmatch(r'\d+', meta['run_id']):
        print('FAIL RUN_ID missing'); return 1
    print(VERSION)
    parts = failure_report(repo, meta['run_id'], os.environ.get('GH_TOKEN', ''))
    slug = re.sub(r'[^a-z0-9]+', '-', f'selfheal-{meta["workflow"]}-{now:%Y%m%d}'.lower()).strip('-')
    btok, rkey = os.environ.get('BRIDGE_TOKEN', ''), os.environ.get('RELAY_KEY', '')
    if a.dry:
        print(task_text(999, slug, meta, parts)); return 0
    if btok:
        names = bridge_names(btok)
        held = open_task_for(names, slug)
        if held:
            print(f'SELF-HEAL already open: inbox/{held} (no new task; same workflow failed again today)'); return 0
        num = next_number(names)
        for _ in range(5):
            path = f'inbox/{num:03d}-{slug}.md'
            try:
                push_task(btok, path, task_text(num, slug, meta, parts), f'inbox {num:03d}: self-heal {meta["workflow"]} run {meta["run_id"]}')
                print(f'SELF-HEAL task pushed: {path} (TO: auto, ROLE: dev)'); return 0
            except urllib.error.HTTPError as exc:
                if exc.code in (409, 422):
                    num += 1; continue
                print(f'SELF-HEAL bridge push failed: HTTP {exc.code}'); break
    if rkey:
        try:
            r = ring_relay(rkey, meta, task_text(0, slug, meta, parts))
            print(f'SELF-HEAL rang the relay directly (to auto): {json.dumps(r)[:300]}'); return 0
        except Exception as exc:
            print(f'SELF-HEAL relay ring failed: {type(exc).__name__}')
    print('::error::SELF-HEAL could not reach the AI relay: BRIDGE_TOKEN and RELAY_KEY missing or refused')
    return 1


if __name__ == '__main__':
    sys.exit(main())
