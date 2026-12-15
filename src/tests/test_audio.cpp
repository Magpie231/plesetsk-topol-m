// Unit tests for the stem loader, the cue-aligned mix and the micro-impulse.
// Expected placements are worked by hand from docs/TIMELINE_CUES.md and
// assets/audio/MANIFEST.json (400 frames per tick at 48 kHz).
#include "audio.h"
#include <QCryptographicHash>
#include <cmath>
#include <cstdio>
#include <stdexcept>

static int failures = 0;
#define CHECK(cond) do { if (!(cond)) { std::printf("FAIL %s:%d  %s\n", __FILE__, __LINE__, #cond); ++failures; } } while (0)

static QByteArray digest(const std::vector<float> &v)
{
    return QCryptographicHash::hash(QByteArrayView(reinterpret_cast<const char *>(v.data()), qsizetype(v.size() * sizeof(float))),
                                    QCryptographicHash::Sha256).toHex();
}

int main(int argc, char **argv)
{
    const QString repo = argc > 1 ? QString::fromLocal8Bit(argv[1]) : QStringLiteral(PTM_REPO_ROOT);
    ptm::Timeline t;
    ptm::AudioBank bank;
    try {
        t = ptm::Timeline::load(repo + "/docs");
        bank = ptm::AudioBank::load(repo);
    } catch (const std::exception &e) {
        std::printf("FAIL load: %s\n", e.what());
        return 1;
    }

    // Stems: six, with the manifest's lengths and marked onsets
    CHECK(bank.stems().size() == 6);
    const struct { const char *name; qint64 frames, transient; } want[] = {
        {"a01_guard_clack", 20160, 480}, {"a02_detent_thud", 24000, 480}, {"a03_hatch_hydraulics", 393600, -1},
        {"a04_mortar_thump", 76800, 480}, {"a05_motor_roar", 374400, 480}, {"a06_sub_bass", 201600, -1}};
    for (const auto &w : want) {
        const ptm::Stem *s = bank.byName(w.name);
        CHECK(s && s->frames == w.frames && s->transientFrame == w.transient && qint64(s->pcm.size()) == w.frames * 2);
    }
    // 24-bit decode: values stay inside full scale and are not silent
    for (const ptm::Stem &s : bank.stems()) {
        float peak = 0;
        for (float v : s.pcm) peak = std::max(peak, std::fabs(v));
        CHECK(peak > 0.05f && peak < 1.0f);
    }

    // Plan: each marked onset lands on its cue tick
    const QList<ptm::Placement> plan = ptm::planMix(t, bank);
    CHECK(plan.size() == 6);
    auto find = [&](const char *cue) -> const ptm::Placement & {
        for (const ptm::Placement &p : plan) if (p.cue == cue) return p;
        std::printf("FAIL no placement for %s\n", cue); ++failures; return plan.first();
    };
    CHECK(find("C00").start == -480 && find("C00").stem->name == "a02_detent_thud");
    CHECK(find("C02").start == 24 * 400 && find("C02").cueGain && find("C02").length == 940 * 400);
    CHECK(find("C06").start == 1022 * 400 - 480 && find("C06").length == 76800);
    CHECK(find("C09").start == 1186 * 400 - 480 && find("C09").length == 374400);
    CHECK(find("C10").start == 1301 * 400 && find("C10").length == 201600);
    CHECK(find("C16").start == 2362 * 400 && find("C16").length == 180 * 400);
    CHECK(std::fabs(20 * std::log10(find("C16").gain) + 2.0) < 1e-9 && find("C16").edgeFade == 2400);

    // Mix: t = 0 sits 480 frames in, so the thud's lead-in is kept
    const ptm::Mix mix = ptm::renderMix(t, plan);
    CHECK(mix.origin == 480);
    CHECK(mix.frames() == 480 + 2542 * 400);
    // Before the hydraulics start only the thud plays: the mix equals the stem there
    const ptm::Stem *thud = bank.byName("a02_detent_thud");
    bool same = true;
    for (qint64 i = 0; i < 480 + 24 * 400; ++i)
        same = same && mix.pcm[size_t(i * 2)] == thud->pcm[size_t(i * 2)];
    CHECK(same);
    // The thud's marked onset is at t = 0
    CHECK(mix.pcm[size_t(mix.origin * 2)] == thud->pcm[size_t(480 * 2)]);
    // Peak: under the -1 dBFS ceiling, and equal to the Phase 2 remaster's trial (-2.905 dBFS sample peak)
    const double peak = mix.peakDbfs();
    CHECK(peak <= -1.0 && std::fabs(peak - (-2.905)) < 0.05);
    // C16 is gated: silence at the very end, sound in the middle of the close
    CHECK(mix.pcm[mix.pcm.size() - 2] == 0.0f);
    double mid = 0;
    for (qint64 i = (2362 + 60) * 400; i < (2362 + 120) * 400; ++i) mid = std::max(mid, double(std::fabs(mix.pcm[size_t((i + mix.origin) * 2)])));
    CHECK(mid > 0.01);
    // Deterministic
    CHECK(digest(mix.pcm) == digest(ptm::renderMix(t, ptm::planMix(t, bank)).pcm));

    // Micro-impulse: two 18-tick windows, never above 4 px, zero elsewhere, repeatable
    const ptm::Impulse imp = ptm::Impulse::build(t, bank), again = ptm::Impulse::build(t, bank);
    CHECK(imp.windows().size() == 2 && imp.windows()[0].startTick == 1022 && imp.windows()[1].startTick == 1301);
    double longest = 0;
    int moving = 0;
    for (int k = -200; k <= t.endTick() + 200; ++k) {
        const QPointF o = imp.at(k);
        const double len = std::hypot(o.x(), o.y());
        longest = std::max(longest, len);
        const bool inside = (k >= 1022 && k < 1022 + 18) || (k >= 1301 && k < 1301 + 18);
        if (!inside) CHECK(o.isNull());
        if (len > 0) ++moving;
        CHECK(o == again.at(k));
    }
    CHECK(longest <= ptm::Impulse::kCapPx && longest > 1.0);
    CHECK(moving >= 20 && moving <= 36);
    // Each window ends at rest: the last tick is small
    for (const auto &w : imp.windows()) CHECK(std::hypot(w.offsets.last().x(), w.offsets.last().y()) < 0.25);

    if (argc > 2 && QString(argv[2]) == "--dump") {
        std::printf("mix frames %lld origin %lld peak %.3f dBFS sha256 %s\n", (long long)mix.frames(), (long long)mix.origin, peak, digest(mix.pcm).constData());
        for (const ptm::Placement &p : plan)
            std::printf("%s %-22s start %8lld length %7lld gain %.4f\n", qPrintable(p.cue), qPrintable(p.stem->name), (long long)p.start, (long long)p.length, p.gain);
        for (const auto &w : imp.windows()) {
            std::printf("impulse from tick %d:", w.startTick);
            for (const QPointF &o : w.offsets) std::printf(" (%.2f,%.2f)", o.x(), o.y());
            std::printf("\n");
        }
        std::printf("impulse longest %.3f px\n", longest);
    }
    std::printf(failures ? "%d FAILED\n" : "OK audio: 6 stems, 6 placements, mix peak %.2f dBFS, impulse max %.2f px\n",
                failures ? double(failures) : peak, longest);
    return failures != 0;
}
