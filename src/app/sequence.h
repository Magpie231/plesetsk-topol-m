// Sequence clock and cue state for QML. The state is a pure function of the
// tick (CONTRACT 3.6): live runs read the monotonic clock, the offline mode
// sets the tick directly.
#pragma once
#include "cues.h"
#include <QElapsedTimer>
#include <QObject>
#include <QPointF>
#include <QRectF>
#include <QTimer>

class Sequence : public QObject {
    Q_OBJECT
    Q_PROPERTY(int tick READ tick NOTIFY tickChanged)
    Q_PROPERTY(bool running READ running NOTIFY runningChanged)
    Q_PROPERTY(double light READ light NOTIFY tickChanged)
    Q_PROPERTY(double smoke READ smoke NOTIFY tickChanged)
    Q_PROPERTY(double bloomK READ bloomK NOTIFY tickChanged)
    Q_PROPERTY(double veil READ veil NOTIFY tickChanged)
    Q_PROPERTY(double hazePx READ hazePx NOTIFY tickChanged)
    Q_PROPERTY(double shockPx READ shockPx NOTIFY tickChanged)
    Q_PROPERTY(double lidAngle READ lidAngle NOTIFY tickChanged)
    Q_PROPERTY(double kelvin READ kelvin NOTIFY tickChanged)
    Q_PROPERTY(QRectF trigger READ trigger CONSTANT)
    Q_PROPERTY(QPointF ignitionOrigin READ ignitionOrigin CONSTANT)
public:
    explicit Sequence(const ptm::Timeline &timeline, QObject *parent = nullptr);

    int tick() const { return m_tick; }
    bool running() const { return m_running; }
    double light() const { return m_t.value("light", m_tick); }
    double smoke() const { return m_t.value("smoke", m_tick); }
    double bloomK() const { return m_t.value("bloom_k", m_tick); }
    double veil() const { return m_t.value("veil", m_tick); }
    double hazePx() const { return m_t.value("haze_px", m_tick); }
    double shockPx() const { return m_t.value("shock_px", m_tick); }
    double lidAngle() const { return m_t.value("angle_curve", m_tick); }
    double kelvin() const;
    QRectF trigger() const { return m_t.anchors().hoverTrigger; }
    QPointF ignitionOrigin() const { return m_t.anchors().ignitionOrigin; }
    const ptm::Timeline &timeline() const { return m_t; }

    Q_INVOKABLE double value(const QString &envelope) const { return m_t.value(envelope, m_tick); }
    bool overlayWanted() const;   // C00 <= tick < C17 while running
    bool sideWanted() const;      // C09 <= tick < C12 while running

public slots:
    void start();                 // C00; ignored while a sequence is running
    void setTick(int tick);       // offline mode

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
    QElapsedTimer m_clock;
    QTimer m_timer;
};
