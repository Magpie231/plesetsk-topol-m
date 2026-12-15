// Offline self-checks against the processed assets: gate G.5 (GPU readback
// of a premultiplied edge texel, thermal LUT entries and 16-bit precision),
// the idle match against P01, and the lid cross-blend continuity.
#pragma once
#include "scenebridge.h"
#include "assets.h"
#include "sequence.h"
#include <QQmlEngine>

namespace selfcheck {
int textures(QQmlEngine *engine, const ptm::Assets &assets);                    // G.5 (a) (b) (c)
int idleMatch(QQmlEngine *engine, const ptm::Assets &assets, Sequence *seq);    // needs Options::withDormant
int relight(QQmlEngine *engine, const ptm::Assets &assets, Sequence *seq, int tick);   // G.7 preparation
int cueTrace(const SceneBridge &scene, Sequence *seq);                             // Phase 6: C00..C08 within tol_ticks
int backlit(QQmlEngine *engine, const ptm::Assets &assets, Sequence *seq, SceneBridge *scene, int tick);   // G.4 runtime
int lidBlend(QQmlEngine *engine, Sequence *seq, int fromTick, int toTick);
double deltaE2000(const double lab1[3], const double lab2[3]);
}
