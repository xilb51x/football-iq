"""Quick slips review v1.0 (Dec 21 2026 ET): prints the NCB SQL behind backtest/QUICK_SLIPS_REVIEW_20261221.md.
Run against 778050_bettingdb (NCB execute_sql). No WITH clauses (NCB blocks them)."""
WEEKS = "('13','14','15')"
LEGS = ("JSON_TABLE(t.result_json,'$.legs[*]' COLUMNS (tk VARCHAR(80) PATH '$.ticker', ks VARCHAR(5) PATH '$.kalshi_side', "
        "won VARCHAR(8) PATH '$.won', a DOUBLE PATH '$.ask', m DOUBLE PATH '$.model_p')) j")
Q = {
 "slip_size": f"""SELECT CASE WHEN n<=2 THEN '1-2' WHEN n<=4 THEN '3-4' WHEN n<=8 THEN '5-8' WHEN n<=20 THEN '9-20' WHEN n<=50 THEN '21-50' ELSE '51+' END sz,
  COUNT(*) slips, SUM(pnl>0) wins, ROUND(SUM(cost),2) cost, ROUND(SUM(pnl),2) pnl, ROUND(AVG(px),4) avg_price
  FROM (SELECT JSON_LENGTH(slip_json,'$.legs') n, JSON_VALUE(result_json,'$.pnl_usd') pnl, JSON_VALUE(result_json,'$.cost_usd') cost,
  JSON_VALUE(result_json,'$.combo_price') px FROM trade_slips WHERE status='settled' AND JSON_VALUE(slip_json,'$.week') IN {WEEKS}) x GROUP BY sz ORDER BY MIN(n)""",
 "combo_vs_product": f"""SELECT CASE WHEN n<=4 THEN '2-4' WHEN n<=8 THEN '5-8' WHEN n<=20 THEN '9-20' ELSE '21+' END sz, COUNT(*) slips,
  ROUND(AVG(px/prod),3) combo_over_product, ROUND(AVG(px),4) combo, ROUND(AVG(prod),4) prod_ask, ROUND(AVG(pm),4) prod_model
  FROM (SELECT t.id, COUNT(*) n, MAX(JSON_VALUE(t.result_json,'$.combo_price')) px, EXP(SUM(LN(j.a))) prod, EXP(SUM(LN(j.m))) pm
  FROM trade_slips t, {LEGS} WHERE t.status='settled' AND JSON_VALUE(t.slip_json,'$.week') IN {WEEKS} AND j.a>0 AND j.m>0 GROUP BY t.id) s
  WHERE px>0 GROUP BY sz ORDER BY MIN(n)""",
 "combo_test": f"""SELECT JSON_VALUE(slip_json,'$.week') wk, CASE WHEN JSON_VALUE(result_json,'$.combo_test') IS NULL THEN 'none'
  WHEN JSON_VALUE(result_json,'$.combo_test')+0 >= 1.05 THEN '1.05+' WHEN JSON_VALUE(result_json,'$.combo_test')+0 >= 0.5 THEN '0.5-1.05' ELSE '<0.5' END grp,
  COUNT(*) slips, SUM(JSON_VALUE(result_json,'$.pnl_usd')+0>0) wins, ROUND(SUM(JSON_VALUE(result_json,'$.cost_usd')+0),2) cost,
  ROUND(SUM(JSON_VALUE(result_json,'$.pnl_usd')+0),2) pnl, ROUND(AVG(JSON_LENGTH(slip_json,'$.legs')),1) avg_legs
  FROM trade_slips WHERE status='settled' AND JSON_VALUE(slip_json,'$.week') IN {WEEKS} GROUP BY wk, grp ORDER BY wk, grp""",
 "leg_edge": f"""SELECT wk, grp, COUNT(*) n, ROUND(AVG(w),3) hit, ROUND(AVG(a),3) ask, ROUND(AVG(m),3) model, ROUND(SUM(w-a),2) pnl_per_contract
  FROM (SELECT wk, tk, ks, MAX(w) w, MAX(a) a, MAX(m) m, CASE WHEN MAX(m) < MAX(a) THEN 'model<ask' WHEN MAX(m) < MAX(a)+0.05 THEN 'edge0-5'
  WHEN MAX(m) < MAX(a)+0.15 THEN 'edge5-15' ELSE 'edge15+' END grp FROM (SELECT JSON_VALUE(t.slip_json,'$.week') wk, j.tk, j.ks,
  CASE WHEN j.won='true' THEN 1 ELSE 0 END w, j.a, j.m FROM trade_slips t, {LEGS} WHERE t.status='settled' AND j.won IN ('true','false')
  AND j.a IS NOT NULL AND j.m IS NOT NULL) z GROUP BY wk, tk, ks) u GROUP BY wk, grp ORDER BY wk, grp""",
}
if __name__ == "__main__":
    print("quick_slips_review_sql v1.0")
    for k, v in Q.items():
        print(f"-- {k}\n{' '.join(v.split())};\n")
