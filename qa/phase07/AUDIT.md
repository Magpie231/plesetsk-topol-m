# Phase 7 independent audit · WO-020

**Astra 6.3 · 16 December 2026 · `f891f09f709db3d12b12a3d047acf44bc40e86ce` · HOLD.** Runtime backlighting, banding and HDR checks pass. The locked reference comparison fails. See the Phase 5 delta for the build and G.6 profile.

## Independent renders on black

* `--backlit 1301` passed 5/5. Mean increases including bounce were +1.76% left mast, +1.04% right mast, +5.18% treeline (material 8, 1,437 pixels), +0.29% vent dome and +5.15% open lid. Limit 10%.
* I rendered tick 1301 before and after bloom, and the base alone with default fog and with fogMax=0. `scripts/audit_runtime_gates.py --check-g7` passed with the registered core and puddle masks. Linear peaks before/after were 170.25/169.75 and 5.848/5.539. Energy ratio was 0.999694. Contrast retention was 98.41% in the mast crop (x=0, y=80, w=260, h=1240) and 99.29% in the treeline crop (2400,1190,1000,320). Both crops came from the new EXRs.
* `--check-g3 --bits 8` on tick 1850 over black gave 0 constant windows in 7,370,663 eligible smoke windows.
* At tick 1420 I swept smokeLightAz through 0/90/180/270 with `--only fx --bloom-k 0`, fireGain=0 and spillGain=0. Relative luminance RMS differences against 0° were 2.63%, 3.39% and 2.46%. The response is directional. I could not reproduce the reported 67–94% magnitude on this whole-frame metric. Zero fire gain still writes fire alpha in this version, which can occlude the smoke.

## Fidelity

With vignette disabled and opaque sRGB captures, `scripts/phase01_look.py` gave ΔE00 4.914, 2.055, 2.381, 4.089 and 3.655 at tick 0 against frame 0. Against f0240 at the owner's selected tick 1260 the apron and puddle passed at 5.687 and 5.565. **At the scheduled tick 1186 they failed at 25.301 and 24.771.** The later sample cannot establish a timing match.

I used `scripts/phase10_compare.py --plan` and rendered all 13 PNG/EXR pairs. The offline full report exited 1 with **4/17** SDR regions within ΔE00 6, all 13 pairs readable, G.9 clean and 0/18 live observations supplied. No timing pass is inferred. The vignetted upper sky scored 8.08. The peak core scored 14.42, S03 mid-plume and fold 29.05 and 51.79, and S04 mid-plume 34.44. The comparator uses alternate camera views in S03/S04. S04 is editorial only.

In the side-by-side stills the saturated central area is too small at the S01 peak. The surrounding flame reads pale tan with a wide sharp fringe. The foreground clouds repeat on opposite sides and leave a clear opening through the centre as they cool. The original footage has denser overlapping shadows and a less regular silhouette. The left hatch tab and guard are covered in Phase 6. I sign these findings and withhold visual acceptance.
