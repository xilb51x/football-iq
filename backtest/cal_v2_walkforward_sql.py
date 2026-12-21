#!/usr/bin/env python3
"""Print the walk-forward SQL used for cal v2 (Dec 21 2026). Run it on the football NCB instance (MariaDB, no WITH allowed):
prediction_grades + predictions_frozen. Test weeks 12-15; each test week is scored with anchors from earlier weeks only.
Old = p_floor/p_pred from every graded line (export_slate.py before cal v2); new = only lines whose anchor is > 0.
Same clamps and min_graded=30 fallback as export_slate.calibration(). Output: per stat Brier (lower is better)."""
G = "(SELECT game_id, week, model_version, pred_id, stat, floor, prediction, floor_hit, pred_hit FROM prediction_grades WHERE kind='line' AND (is_test=0 OR is_test IS NULL) AND player IS NOT NULL AND floor_hit IS NOT NULL AND season=2026 AND stat<>'anytime TD')"
V = f"(SELECT g.game_id, g.model_version, MAX(f.created_at_et) ca, MAX(g.model_version LIKE '%post_inactives') pri FROM {G} g LEFT JOIN predictions_frozen f ON f.pred_id=g.pred_id GROUP BY g.game_id, g.model_version)"
K = f"(SELECT game_id, model_version FROM (SELECT v.*, ROW_NUMBER() OVER (PARTITION BY game_id ORDER BY pri DESC, ca DESC) rn FROM {V} v) x WHERE rn=1)"
GK = f"(SELECT g.* FROM {G} g JOIN {K} k ON k.game_id=g.game_id AND k.model_version=g.model_version)"
WK = "(SELECT 12 w UNION SELECT 13 UNION SELECT 14 UNION SELECT 15)"
C0 = f"(SELECT wk.w, gk.stat, COUNT(*) n, AVG(floor_hit) pfo, AVG(pred_hit) ppo, SUM(floor>0) nf, AVG(CASE WHEN floor>0 THEN floor_hit END) pfn, SUM(prediction>0) np, AVG(CASE WHEN prediction>0 THEN pred_hit END) ppn FROM {WK} wk JOIN {GK} gk ON gk.week < wk.w GROUP BY wk.w, gk.stat)"
C1 = f"(SELECT w, stat, IF(n>=30, LEAST(GREATEST(pfo,.55),.98), .80) pf_old, IF(nf>=30, LEAST(GREATEST(pfn,.55),.98), IF(n>=30, LEAST(GREATEST(pfo,.55),.98), .80)) pf_new, ppo, ppn, n, np FROM {C0} c0)"
C = f"(SELECT w, stat, pf_old, pf_new, IF(n>=30, LEAST(GREATEST(ppo,.20), pf_old-.02), .5) pp_old, IF(np>=30, LEAST(GREATEST(ppn,.20), pf_new-.02), IF(n>=30, LEAST(GREATEST(ppo,.20), pf_new-.02), .5)) pp_new FROM {C1} c1)"
T = f"(SELECT gk.*, c.pf_old, c.pf_new, c.pp_old, c.pp_new FROM {GK} gk JOIN {C} c ON c.w=gk.week AND c.stat=gk.stat)"
print(f"SELECT stat, SUM(floor>0) nF, ROUND(AVG(CASE WHEN floor>0 THEN floor_hit END),3) hitF, ROUND(AVG(CASE WHEN floor>0 THEN pf_old END),3) pFo, ROUND(AVG(CASE WHEN floor>0 THEN pf_new END),3) pFn, ROUND(AVG(CASE WHEN floor>0 THEN POW(pf_old-floor_hit,2) END),4) bFo, ROUND(AVG(CASE WHEN floor>0 THEN POW(pf_new-floor_hit,2) END),4) bFn, SUM(prediction>0) nP, ROUND(AVG(CASE WHEN prediction>0 THEN pred_hit END),3) hitP, ROUND(AVG(CASE WHEN prediction>0 THEN pp_old END),3) pPo, ROUND(AVG(CASE WHEN prediction>0 THEN pp_new END),3) pPn, ROUND(AVG(CASE WHEN prediction>0 THEN POW(pp_old-pred_hit,2) END),4) bPo, ROUND(AVG(CASE WHEN prediction>0 THEN POW(pp_new-pred_hit,2) END),4) bPn FROM {T} t GROUP BY stat WITH ROLLUP")
