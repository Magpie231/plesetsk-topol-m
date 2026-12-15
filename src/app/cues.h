// Canonical cue and anchor loader. Parses the fenced `yaml anchors` block of
// docs/CONTRACT.md and the `yaml cues` block of docs/TIMELINE_CUES.md directly
// (CONTRACT 0.2.4) and evaluates envelopes on integer 120 Hz ticks.
#pragma once
#include <QHash>
#include <QList>
#include <QPointF>
#include <QRectF>
#include <QString>
#include <QVariantMap>
#include <optional>

namespace ptm {

struct Key { int tick; double value; };

struct Cue {
    QString id;
    QString name;
    int tick = 0;
    int durTicks = 0;
    int tolTicks = 0;
    QString curve;                       // "smoothstep" | "linear" | ""
    QString audio;                       // stem name, e.g. "a02_detent_thud"; empty if none
    QHash<QString, QList<Key>> envelopes; // keyed, local ticks
    QHash<QString, double> scalars;       // numeric params
    QHash<QString, QList<double>> lists;  // flat numeric lists, e.g. stagger_ticks
};

struct Anchors {
    QString output;          // canvas.output, e.g. "DP-1"
    int widthPx = 0, heightPx = 0;
    double pxPerM = 0, horizonY = 0, vfovDeg = 0, heightM = 0;
    QPointF principalPoint;
    QRectF hoverTrigger;     // A05, scene space S
    QPointF siloCenter;      // A01
    QPointF ignitionOrigin;  // A07
    QVariantMap raw;         // every anchor, for QML
};

class Timeline {
public:
    // Throws std::runtime_error with a readable message on any problem.
    static Timeline load(const QString &docsDir);

    const QList<Cue> &cues() const { return m_cues; }
    const Anchors &anchors() const { return m_anchors; }
    const Cue &cue(const QString &id) const;
    int tickHz() const { return m_tickHz; }
    int endTick() const { return m_cues.last().tick; }
    quint32 seed(const QString &name) const { return m_seeds.value(name); }
    bool locked() const { return m_locked; }
    QStringList envelopeNames() const;

    // Value of a named envelope at an integer tick. Inside a cue the keys are
    // interpolated with that cue's curve; endpoints are held across gaps.
    // Before the first cue that carries the envelope it is 0, with the two
    // exceptions ratified in CONTRACT v1.7 (TIMELINE_CUES 4): `opacity` is 1
    // before C01, and `occlusion` is 1 from C06 until C08 takes over.
    // A negative tick means "before C00" (idle).
    double value(const QString &envelope, int tick) const;
    // The same, at a fractional tick (used for sample-accurate audio gain).
    double valueAt(const QString &envelope, double tick) const;

private:
    QList<Cue> m_cues;
    Anchors m_anchors;
    QHash<QString, quint32> m_seeds;
    int m_tickHz = 120;
    bool m_locked = false;
};

// Quantise elapsed seconds since C00 to a tick. A late frame jumps to the
// correct tick; the sequence never slows down (CONTRACT 3.6).
inline int tickAt(double seconds, int hz = 120) { return int(seconds * hz + 1e-9); }

} // namespace ptm
