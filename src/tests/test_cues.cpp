// Unit tests for the canonical loader and envelope evaluation. Expected values
// are worked by hand from docs/TIMELINE_CUES.md v1 (locked).
#include "cues.h"
#include "noise.h"
#include <cmath>
#include <cstdio>
#include <stdexcept>

static int failures = 0;
#define CHECK(cond) do { if (!(cond)) { std::printf("FAIL %s:%d  %s\n", __FILE__, __LINE__, #cond); ++failures; } } while (0)
static bool near(double a, double b, double eps = 1e-9) { return std::fabs(a - b) <= eps; }

int main(int argc, char **argv)
{
    const QString docs = argc > 1 ? QString::fromLocal8Bit(argv[1]) : QStringLiteral(PTM_REPO_ROOT "/docs");
    ptm::Timeline t;
    try {
        t = ptm::Timeline::load(docs);
    } catch (const std::exception &e) {
        std::printf("FAIL load: %s\n", e.what());
        return 1;
    }
    // Structure
    CHECK(t.locked());
    CHECK(t.cues().size() == 18);
    CHECK(t.cues().first().id == "C00" && t.cues().last().id == "C17");
    CHECK(t.endTick() == 2542);
    CHECK(t.tickHz() == 120);
    CHECK(t.seed("sabots") == 0x544F504Du && t.seed("smoke") == 0x504C4553u && t.seed("micro") == 0x50555348u);
    CHECK(t.cue("C09").tick == 1186 && t.cue("C10").tick == 1301 && t.cue("C12").tick == 1464);
    CHECK(near(t.cue("C05").scalars.value("angle_deg"), 142.3));

    // Anchors
    const ptm::Anchors &a = t.anchors();
    CHECK(a.output == "DP-1" && a.widthPx == 3840 && a.heightPx == 2160);
    CHECK(near(a.pxPerM, 162.9) && near(a.horizonY, 0.5625) && near(a.vfovDeg, 52.9) && near(a.heightM, 3.37));
    CHECK(a.hoverTrigger == QRectF(0.875, 0.85, 0.1, 0.1));
    CHECK(near(a.ignitionOrigin.x(), 0.4555) && near(a.ignitionOrigin.y(), 0.7833));
    CHECK(a.raw.size() == 9);

    // Envelopes: zero before the first cue that carries them
    CHECK(t.value("light", 0) == 0.0 && t.value("light", 1185) == 0.0);
    CHECK(t.value("light", 1186) == 0.0);
    // C09 light [[0,0],[115,1]] smoothstep; local 46 -> x = 0.4 -> 0.352
    CHECK(near(t.value("light", 1186 + 46), 0.4 * 0.4 * (3 - 0.8)));
    // C10 starts at 1301 with 1.0 and falls to 0.65 over 115 ticks
    CHECK(near(t.value("light", 1301), 1.0));
    CHECK(near(t.value("light", 1416), 0.65));           // C11 picks up at the same value
    CHECK(near(t.value("light", 1416 + 72), 0.65 + (0.32 - 0.65) * 0.5));
    // Gap between C11 end (1560) and C13 start (1560): continuous, then fades to 0
    CHECK(near(t.value("light", 1560), 0.32));
    CHECK(t.value("light", 1680) == 0.0 && t.value("light", 2542) == 0.0);
    // Hold across a gap: bloom_k ends C13 at 0 and stays there
    CHECK(near(t.value("bloom_k", 1301), 0.15) && t.value("bloom_k", 2000) == 0.0);
    // shock_px: C06 peak 5.0 at local 10, back to 0 at local 48, C09 peak 6.0 at local 8
    CHECK(near(t.value("shock_px", 1022 + 10), 5.0) && t.value("shock_px", 1022 + 48) == 0.0);
    CHECK(near(t.value("shock_px", 1186 + 8), 6.0) && t.value("shock_px", 1186 + 48) == 0.0);
    // Lid: measured curve, stop, then the derived close
    CHECK(t.value("angle_curve", 426) == 0.0);
    CHECK(near(t.value("angle_curve", 427 + 494), 143.5));   // C05 begins at the peak
    CHECK(near(t.value("angle_curve", 921 + 43), 142.3));
    CHECK(near(t.value("angle_curve", 2361), 142.3));
    CHECK(near(t.value("angle_curve", 2362 + 90), 71.15));
    CHECK(t.value("angle_curve", 2542) == 0.0);

    // Pre-cue defaults (CONTRACT v1.7 D-4): opacity is 1 before commit and
    // fades over C01; occlusion is 0 before C06, 1 from C06 to C08, then fades.
    CHECK(t.value("opacity", -1) == 1.0 && t.value("opacity", -100000) == 1.0);
    CHECK(t.value("opacity", 0) == 1.0 && near(t.value("opacity", 12), 0.5) && t.value("opacity", 24) == 0.0);
    CHECK(t.value("opacity", 2542) == 0.0);
    CHECK(t.value("occlusion", -1) == 0.0 && t.value("occlusion", 1021) == 0.0);
    CHECK(t.value("occlusion", 1022) == 1.0 && t.value("occlusion", 1165) == 1.0 && t.value("occlusion", 1166) == 1.0);
    CHECK(t.value("occlusion", 1166 + 19) == 0.0 && t.value("occlusion", 2542) == 0.0);
    // Every other envelope is 0 before C00
    for (const QString &name : t.envelopeNames())
        if (name != "opacity") CHECK(t.value(name, -1) == 0.0);
    // Fractional ticks agree with integer ticks and interpolate between them
    CHECK(t.valueAt("light", 1232.0) == t.value("light", 1232));
    CHECK(t.valueAt("gain", 24 + 9.0) == 0.5 && t.valueAt("gain", 24 + 4.5) < t.valueAt("gain", 24 + 5.0));
    // Audio stems named by the cues
    CHECK(t.cue("C00").audio == "a02_detent_thud" && t.cue("C01").audio.isEmpty());
    CHECK(t.cue("C16").audio == "a03_hatch_hydraulics");

    // Display caps and reset, over every tick
    double shock = 0, haze = 0, bloom = 0;
    for (int k = 0; k <= t.endTick(); ++k) {
        shock = std::max(shock, t.value("shock_px", k));
        haze = std::max(haze, t.value("haze_px", k));
        bloom = std::max(bloom, t.value("bloom_k", k));
    }
    CHECK(shock <= 6.0 && haze <= 2.0 && bloom <= 0.15);
    for (const QString &name : t.envelopeNames())
        if (name != "angle_curve")
            CHECK(t.value(name, t.cue("C16").tick) == 0.0);
    CHECK(t.envelopeNames().size() == 12);

    // Tick quantisation: a late frame jumps, it never slows down
    CHECK(ptm::tickAt(0.0) == 0 && ptm::tickAt(1.0 / 120) == 1 && ptm::tickAt(21.18) == 2541);
    CHECK(ptm::tickAt(9.8833334) == 1186);

    // Stand-in dither noise: deterministic and uniform in each channel
    const QImage n1 = ptm::placeholderNoise(1), n2 = ptm::placeholderNoise(1);
    CHECK(n1 == n2 && n1.width() == 256 && n1.height() == 256);
    double mean = 0;
    for (int y = 0; y < 256; ++y) {
        auto *l = reinterpret_cast<const quint16 *>(n1.constScanLine(y));
        for (int x = 0; x < 256; ++x) mean += l[x * 4] / 65535.0;
    }
    CHECK(near(mean / 65536.0, 0.5, 1e-3));

    // --dump prints every envelope at every tick for the cross-check against
    // scripts/phase01_look.py (tools/check-cues.py).
    if (argc > 2 && QString(argv[2]) == "--dump") {
        for (const QString &name : t.envelopeNames()) {
            std::printf("%s", qPrintable(name));
            // From 120 ticks before C00, so the pre-cue defaults are covered.
            for (int k = -120; k <= t.endTick(); ++k) std::printf(" %.17g", t.value(name, k));
            std::printf("\n");
        }
        return failures != 0;
    }
    std::printf(failures ? "%d FAILED\n" : "OK cues: 18 cues, 9 anchors, %d envelopes, 2542 ticks\n",
                failures ? failures : int(t.envelopeNames().size()));
    return failures != 0;
}
