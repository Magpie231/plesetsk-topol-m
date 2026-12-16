# Phase 8 independent audit · WO-020

**Astra 6.3 · 16 December 2026 · `f891f09f709db3d12b12a3d047acf44bc40e86ce` · HOLD.** The C12 cutoff, idle budget and live interaction gate remain open.

## Layer separation and edges

At tick 1301 with bloom disabled I rendered the full frame, base only and FX only. For scene-linear RGB, the absolute difference between the full frame and FX + (1 − FX alpha) × base averaged 0.0000459. The 99.9th percentile was 0.000829 and the maximum 0.03597. About one in a million channel samples exceeded 0.01. This is consistent with FP16 composition. I found no systematic duplicate layer.

The spill mask at tick 1301 over black passed `scripts/audit_runtime_gates.py --check-g3 --bits 8` with zero constant blocks in 2,336,575. I inspected FX RGBA at ticks 1150, 1233 and 1700 composited over black, white and #FF8800. No persistent matte fringe was visible. There were 6,075, 1,434,108 and 737,050 pixels with alpha codes 5–250 respectively and zero nonblack pixels at alpha zero. Straight-alpha PNGs cannot retain additive light at zero alpha. A live compositor check remains useful.

## Side outputs and focus

Live geometry reported DP-2 (1080×1920) inward (+1,0) and HDMI-A-1 (1920×1080) inward (−1,0). A temporary offscreen driver linked the audited Qt resources and fed SideSurface.qml these directions, dimensions and timeline ticks. At tick 1301 the mean 8-bit RGB codes over the first/last ten columns were 175.96/10.38 and 10.32/177.00 respectively. A sliding minimum/maximum over all RGB channels found **zero uniform 9×9 blocks** on either. The DP-2 peak was still 0.4673 at tick 1463 and zero at 1464. The audited version lacks the v1.12 24-tick fade. Check the revised fade live in the Phase 10 window.

`tools/focus-smoke.sh` with a silent wrapper passed. All four surfaces requested keyboard interactivity zero, with zero activations, keyboard enters and pointer enters. Only the widget had a nonempty input region at (3360,1836), size 384×216. Side surfaces became live at 1186 and dormant at 1464. `tools/check-stalls.sh -n 3` passed with longest clock gaps 3.0, 3.0 and 3.4 ms. Zero GUI stalls above 8.33 ms and zero dormant frames were reported. See Phase 5 for the failed idle budget.

I sign the offline and protocol findings. Full G.8 typing and click-through via `tools/check-g8.py` awaits the approved hands-off Phase 10 desktop window. No input was injected.
