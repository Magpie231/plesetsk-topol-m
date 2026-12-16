// Sequence clock and cue state for QML. The state is a pure function of the
// tick (CONTRACT 3.6): live runs read the monotonic clock, the offline mode
// sets the tick directly.
#pragma once
#include "audio.h"
#include "cues.h"
#include <functional>
#include <QObject>
#include <QPointF>
#include <QRectF>
#include <QTimer>

class Sequence : public QObject {
    Q_OBJECT
    Q_PROPERTY(int tick READ tick NOTIFY tickChanged)
    Q_PROPERTY(bool running READ running NOTIFY runningChanged)
    Q_PROPERTY(double light READ light NOTIFY tickChanged)
    Q_PROPERTY(double sideLight READ sideLight NOTIFY tickChanged)
    Q_PROPERTY(double smoke READ smoke NOTIFY tickChanged)
    Q_PROPERTY(double bloomK READ bloomK NOTIFY tickChanged)
    Q_PROPERTY(double veil READ veil NOTIFY tickChanged)
    Q_PROPERTY(double hazePx READ hazePx NOTIFY tickChanged)
    Q_PROPERTY(double shockPx READ shockPx NOTIFY tickChanged)
    Q_PROPERTY(double lidAngle READ lidAngle NOTIFY tickChanged)
    Q_PROPERTY(double kelvin READ kelvin NOTIFY tickChanged)
    Q_PROPERTY(QPointF impulse READ impulse NOTIFY tickChanged)
    Q_PROPERTY(QRectF trigger READ trigger CONSTANT)
    Q_PROPERTY(QPointF ignitionOrigin READ ignitionOrigin CONSTANT)
public:
    explicit Sequence(const ptm::Timeline &timeline, QObject *parent = nullptr);

    int tick() const { return m_tick; }
    bool running() const { return m_running; }
    double light() const { return m_t.value("light", m_tick); }
    double sideLight() const;
    double smoke() const { return m_t.value("smoke", m_tick); }
    double bloomK() const { return m_t.value("bloom_k", m_tick); }
    double veil() const { return m_t.value("veil", m_tick); }
    double hazePx() const { return m_t.value("haze_px", m_tick); }
    double shockPx() const { return m_t.value("shock_px", m_tick); }
    double lidAngle() const { return m_t.value("angle_curve", m_tick); }
    double kelvin() const;
    // Micro-impulse: content displacement in pixels at 4K (CONTRACT 8).
    QPointF impulse() const { return m_impulse ? m_impulse->at(m_tick) : QPointF(); }
    void setImpulse(const ptm::Impulse *impulse) { m_impulse = impulse; }
    QRectF trigger() const { return m_t.anchors().hoverTrigger; }
    QPointF ignitionOrigin() const { return m_t.anchors().ignitionOrigin; }
    const ptm::Timeline &timeline() const { return m_t; }

    Q_INVOKABLE double value(const QString &envelope) const { return m_t.value(envelope, m_tick); }
    bool overlayWanted() const;   // C00 <= tick < C17 while running
    bool sideWanted() const;      // C09 <= tick < C12 while running

    // Called at click 2 with the click time (CLOCK_MONOTONIC, ns). Returns the
    // time at which t = 0 starts, which may be later so that sound and image
    // land together (CONTRACT 8). Without a hook t = 0 is the click.
    void setCommitHook(std::function<qint64(qint64)> hook) { m_commit = std::move(hook); }
    static qint64 nowNs();        // CLOCK_MONOTONIC
    // Longest gap between two clock polls in the last run, a stall detector.
    double maxPollGapMs() const { return m_maxGapNs * 1e-6; }
    int maxPollGapTick() const { return m_maxGapTick; }
    double lastRunSeconds() const { return m_lastRunNs * 1e-9; }
    // Every gap longer than one tick (8.33 ms) in the last run: the tick it
    // followed and its length. CONTRACT 5.1 allows none at C00 and C09.
    struct Stall { int tick; double ms; };
    const QList<Stall> &stalls() const { return m_stalls; }

public slots:
    void start();                 // click 2; ignored while a sequence is running
    void setTick(int tick);       // offline mode
    // Test hook (Phase 6 determinism): block the GUI thread once for `ms` when the
    // run reaches `tick`, then report where the next poll lands.
    void injectStall(int tick, int ms) { m_stallTick = tick; m_stallMs = ms; }

signals:
    void tickChanged();
    void runningChanged();
    void mappingChanged();

private:
    void poll();
    ptm::Timeline m_t;
    int m_tick = 0;
    bool m_running = false;
    bool m_overlay = false, m_side = false;
    const ptm::Impulse *m_impulse = nullptr;
    std::function<qint64(qint64)> m_commit;
    qint64 m_t0 = 0, m_lastPoll = 0, m_maxGapNs = 0, m_lastRunNs = 0;
    int m_maxGapTick = 0;
    QList<Stall> m_stalls;
    int m_stallTick = -1, m_stallMs = 0, m_stallFrom = -1;
    qint64 m_stallEndNs = 0;
    QTimer m_timer;
};
