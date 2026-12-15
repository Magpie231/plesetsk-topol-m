// Offline self-checks against the processed assets: gate G.5 (GPU readback
// of a premultiplied edge texel, thermal LUT entries and 16-bit precision),
// the idle match against P01, and the lid cross-blend continuity.
#pragma once
#include "assets.h"
#include "sequence.h"
#include <QQmlEngine>

namespace selfcheck {
int textures(QQmlEngine *engine, const ptm::Assets &assets);                    // G.5 (a) (b) (c)
int idleMatch(QQmlEngine *engine, const ptm::Assets &assets, Sequence *seq);    // needs Options::withDormant
int relight(QQmlEngine *engine, const ptm::Assets &assets, Sequence *seq, int tick);   // G.7 preparation
int lidBlend(QQmlEngine *engine, Sequence *seq, int fromTick, int toTick);
double deltaE2000(const double lab1[3], const double lab2[3]);
}
