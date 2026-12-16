// Everything the QML scenes and shaders need, as properties: the constant
// stage description, and the per-tick state computed from src/app/scene.*.
// The per-tick state is a pure function of the sequence tick (CONTRACT 3.6).
#pragma once
#include "assets.h"
#include "scene.h"
#include "sequence.h"
#include <QHash>
#include <QMatrix4x4>
#include <QObject>
#include <QTimer>
#include <QVector3D>
#include <QVariantMap>
#include <functional>

class SceneBridge : public QObject {
    Q_OBJECT
    Q_PROPERTY(bool ready READ ready CONSTANT)                 // assets are loaded
    Q_PROPERTY(QVariantMap stage READ stage CONSTANT)          // constants: camera, plate rectangles, LUT
    Q_PROPERTY(QVariantMap frame READ frame NOTIFY frameChanged)        // launch state at the current tick
    Q_PROPERTY(QVariantMap trigger READ trigger NOTIFY triggerChanged)  // toggle housing and guard
    Q_PROPERTY(double idleTime READ idleTime NOTIFY idleTimeChanged)    // micro-life clock, seconds
    Q_PROPERTY(bool microLife READ microLife CONSTANT)
    Q_PROPERTY(bool vignette READ vignette CONSTANT)
    Q_PROPERTY(int debugView READ debugView CONSTANT)
public:
    struct Options {
        bool microLife = true;
        bool vignette = true;
        bool relight = true;
        int debugView = 0;
        double idleHz = 10;          // micro-life redraw rate; the motion is far below one pixel per step
        double fixedIdleTime = -1;   // >= 0: freeze the micro-life clock (offline stills)
        QHash<QString, double> tune; // calibration overrides of the look constants (--tune)
    };
    SceneBridge(Sequence *seq, const ptm::Assets *assets, const Options &opt, QObject *parent = nullptr);

    bool ready() const { return m_assets && m_assets->ok(); }
    QVariantMap stage() const { return m_stage; }
    QVariantMap frame() const { return m_frame; }
    QVariantMap trigger() const { return m_trigger; }
    double idleTime() const { return m_idleTime; }
    bool microLife() const { return m_opt.microLife; }
    bool vignette() const { return m_opt.vignette; }
    int debugView() const { return m_opt.debugView; }

    void setClack(std::function<void()> f) { m_clack = std::move(f); }
    void startIdleClock();           // live surfaces only
    static QMatrix4x4 mat(const ptm::M3 &m, bool homography = true);
    const ptm::Lid &lid() const { return m_lid; }
    const ptm::Hull &hull() const { return m_hull; }
    const ptm::Sabots &sabots() const { return m_sabots; }
    const ptm::Camera &camera() const { return m_cam; }
    double treelineAheadM() const { return m_treeZ; }
    // Gate G.4, runtime half: replace every light by one emitter-sized sphere
    // at this camera-space position (intensity 1 = the emitter at C10).
    void setLightOverride(bool on, const ptm::V3 &posCam = {}, double intensity = 1.0, bool bounce = true);
    // GUI-thread cost of one tick: computing the state and re-evaluating the QML bindings.
    struct Cost { double meanMs = 0, maxMs = 0; int maxTick = 0; int ticks = 0; };
    Cost cost() const { return m_cost; }
    void resetCost() { m_cost = {}; m_costSumNs = 0; }

public slots:
    void hover(bool inside);         // pointer over A05
    void click();                    // click on A05
    void forceTrigger(double opacity, double guardDeg, bool thrown);   // offline stills

signals:
    void frameChanged();
    void triggerChanged();
    void idleTimeChanged();

private:
    void buildStage();
    double tune(const char *name, double fallback) const;
    void updateFrame();
    void updateTrigger();
    void animate();
    QVariantMap spriteAt(const ptm::M3 &now, const ptm::M3 &open, double weight) const;

    Sequence *m_seq;
    const ptm::Assets *m_assets;
    Options m_opt;
    ptm::Camera m_cam;
    ptm::Lid m_lid;
    ptm::Hull m_hull;
    ptm::Sabots m_sabots;
    ptm::Plume m_plume;
    ptm::TriggerMachine m_machine;
    ptm::M3 m_place;                 // trigger plate px -> canvas px
    QVariantMap m_stage, m_frame, m_trigger;
    double m_idleTime = 0;
    bool m_forced = false;
    double m_forcedOpacity = 0, m_forcedGuard = 0;
    bool m_forcedThrown = false;
    QTimer m_idleTimer, m_animTimer;
    std::function<void()> m_clack;
    Cost m_cost;
    bool m_lightOverride = false, m_bounce = true;
    ptm::V3 m_lightOverridePos;
    double m_lightOverrideIntensity = 1;
    QVector3D m_fogColour;
    double m_treeZ = 0;     // m ahead of the camera; 0 = not known
    qint64 m_costSumNs = 0;
};
