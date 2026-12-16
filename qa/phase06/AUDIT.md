# Phase 6 independent audit · WO-020

**Astra 6.3 · 16 December 2026 · `f891f09f709db3d12b12a3d047acf44bc40e86ce` · HOLD for visual review.** Build and shared checks are in the Phase 5 delta.

The transition tests passed. In the tick 921 and 1000 stills the open artwork is on the left as in S01 f0185. Its small lower tab appears suspended to the left of the rim and the underside reads much wider and brighter than the reference. At ticks 514 and 571 the silhouette is shorter than in the corresponding reference frames. In the lower-right crop of `--offline --tick 0 --trigger 116 --thrown` I see one lever under the raised red guard, with no second resting lever.

| Independent check | Result |
|---|---|
| `--lid-blend 427:1022` | Peak second difference 2.82% at 445, within 5% |
| `--lid-blend 2362:2542` | Peak second difference 3.03% at 2494, within 5% |
| `--cue-trace` | C00, C01, C02, C04, C05, C07, C08 at target. C06 one tick early within tolerance. C03 is a hold with no observable state in this trace. |
| `--no-audio --inject-stall 600:50` | First poll 0.36 ms after the stall reached requested tick 606. Completed in 21.185 s against 21.183 nominal. One injected stall. |

Two fresh processes rendering `--offline --tick 1200` gave byte-identical outputs in both formats.

| Format | SHA256 |
|---|---|
| PNG | `1988bba4697d65210796d621c3dd04e35f396ff4d93b09d44e7641a0251c5c88` |
| EXR | `c3630fdca52bc230f48f8f0f1ca992a1216a56276a4b991aa81bcceb49d98563` |

I sign these test results. I cannot certify a frame-for-frame match or independently observe C03 from the trace.
