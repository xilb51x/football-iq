# Quick slips v1.9: balance legs against chance (Dec 24 2026)

James (Dec 24): "Low probability slips should have less legs because the payout should be more. Higher probability legs should
have more because the payout is less. So you just need to find a balance ... the user can spend as little time in the dashboard
as possible while simultaneously having proper slips that are high reward and lowest risk."

## Rule (autoslip.js 1.9)
Each tier's legs (same picks as 1.8: best of Yes/No, one direction per player, one leg per player+stat, Kalshi combo check),
best chance first. A slip takes legs until one more would take its combined model chance under the tier's floor, then the next
slip starts. Up to 5 slips a tap. "Submit all" sends them (each with Submit's checks and LIVE confirmation).

| Tier | legs | floor (slip chance) | typical legs a slip |
|---|---|---|---|
| High chance | 78%+ | 60% | ~5 (9 when legs are 95%) |
| Medium | 55-78% | 35% | ~3 |
| Low (upside) | 30-55% | 20% | 2 |

## Week 15 test (settled Kalshi slip legs, one leg per player, new model chance where it has one, else the purchase chance)
| Tier | balanced slips | avg legs | won | model expected |
|---|---|---|---|---|
| High | 36 | 5.4 | 22 (61%) | 22.9 |
| Medium | 40 | 2.8 | 13 (33%) | 16.7 |
| Low | 16 | 2.0 | 5 (31%) | 3.9 |

The Week 15 High slips as built (11+ legs) won 0 of 35. Floors tried: High 30-60%, Medium 15-35%, Low 8-20%; win counts tracked
the model at every floor, so the floor sets the risk/payout mix, not the edge. The first 5 slips of a tap use the very best legs
(High: 9-19 legs of 95%+ legs); in Week 15 they won 2 of 5 High (3.1 expected), 1 of 5 Medium (1.8), 0 of 5 Low (1.4). One week,
small samples. Aggregates only; slip rows stay private.
