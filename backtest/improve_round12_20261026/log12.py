# Append batch results as R12-xxxx rows to HYPOTHESES.md (same columns: ID | Round | Metric | Hypothesis | Result | Verdict)
import pandas as pd,re,os,sys
H='/workspace/football/backtest/HYPOTHESES.md'
def nxt():
    ids=re.findall(r'^\| R12-(\d{4}) ',open(H).read(),flags=re.M);return max(map(int,ids))+1 if ids else 1
def append(df,batch):
    """df columns: metric, hyp, result, verdict"""
    s=open(H).read();n=nxt()
    if '## Round 12' not in s:
        s+='\n## Round 12 — automated combinatorial walk-forward search (Oct 26, 2026, ET)\n\n| ID | Round | Metric | Hypothesis | Result | Verdict |\n|---|---|---|---|---|---|\n'
    rows=[f"| R12-{n+i:04d} | 12 | {r.metric} | [{batch}] {r.hyp} | {r.result} | {r.verdict} |" for i,r in enumerate(df.itertuples())]
    if not s.endswith('\n'): s+='\n'
    open(H,'w').write(s+'\n'.join(rows)+'\n')
    tot=len(re.findall(r'^\| R\d',open(H).read(),flags=re.M));print(f'appended {len(rows)} ({batch}); logged total {tot}');return tot
def total(): return len(re.findall(r'^\| R\d',open(H).read(),flags=re.M))
