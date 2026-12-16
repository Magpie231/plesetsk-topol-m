#include "surfaces.h"
#include <LayerShellQt/Window>
#include <QGuiApplication>
#include <QLoggingCategory>
#include <QColorSpace>
#include <QQuickItem>
#include <QSurfaceFormat>
#include <rhi/qrhi.h>

Q_LOGGING_CATEGORY(lcSurf, "ptm.surface")

static const char *formatName(QRhiSwapChain::Format f)
{
    switch (f) {
    case QRhiSwapChain::SDR: return "SDR";
    case QRhiSwapChain::HDRExtendedSrgbLinear: return "HDRExtendedSrgbLinear (scRGB, FP16)";
    case QRhiSwapChain::HDR10: return "HDR10 (BT.2020 PQ, 10-bit)";
    case QRhiSwapChain::HDRExtendedDisplayP3Linear: return "HDRExtendedDisplayP3Linear";
    }
    return "unknown";
}

Surfaces::Surfaces(QQmlEngine *engine, Sequence *seq, const SurfaceOptions &opt, QObject *parent)
    : QObject(parent), m_engine(engine), m_seq(seq), m_opt(opt), m_frameTick(seq->tick())
{
    // Render threads must not read the GUI thread's mutable Sequence.
    connect(seq, &Sequence::tickChanged, this, [this] {
        m_frameTick.store(m_seq->tick(), std::memory_order_relaxed);
    });
}

Surfaces::~Surfaces()
{
    // The views have no parent. Stop their render threads before the
    // frameSwapped callbacks lose access to m_counts and m_countLock.
    qDeleteAll(m_sides);
    delete m_overlay;
    delete m_widget;
}

QPointF Surfaces::innerEdge(const QRect &hero, const QRect &side)
{
    // Compare centres along the axis with the larger separation.
    const QPointF d = QRectF(hero).center() - QRectF(side).center();
    if (qAbs(d.x()) >= qAbs(d.y()))
        return d.x() > 0 ? QPointF(-1, 0) : QPointF(1, 0);   // hero to the right: inner edge is the right edge
    return d.y() > 0 ? QPointF(0, -1) : QPointF(0, 1);
}

QQuickView *Surfaces::makeView(QScreen *screen, const QString &scope, bool overlayLayer, bool clickThrough,
                               const QUrl &qml, const QVariantMap &props)
{
    auto *view = new QQuickView(m_engine, nullptr);
    view->setColor(Qt::transparent);
    view->setResizeMode(QQuickView::SizeRootObjectToView);
    Qt::WindowFlags flags = Qt::FramelessWindowHint | Qt::WindowDoesNotAcceptFocus;
    if (clickThrough) flags |= Qt::WindowTransparentForInput;   // empty input region
    view->setFlags(flags);
    view->setScreen(screen);
    view->setGeometry(screen->geometry());
    if (m_opt.hdrRequested) {
        // Mesa's Vulkan WSI hands KWin FP16 buffers without a colour
        // description, and KWin then shows them as sRGB-encoded (measured on
        // host black, see qa/phase05/PREP_SPIKE.md). Setting the colour space
        // on the window makes QtWayland attach an extended-linear-sRGB image
        // description through wp_color_manager_v1.
        QSurfaceFormat f = view->format();
        f.setColorSpace(QColorSpace(QColorSpace::SRgbLinear));
        view->setFormat(f);
    }

    using LayerShellQt::Window;
    Window *ls = Window::get(view);
    ls->setScope(scope);
    ls->setLayer(overlayLayer ? Window::LayerOverlay : Window::LayerBottom);
    ls->setAnchors(Window::Anchors(Window::AnchorTop | Window::AnchorBottom | Window::AnchorLeft | Window::AnchorRight));
    ls->setExclusiveZone(-1);
    ls->setKeyboardInteractivity(Window::KeyboardInteractivityNone);   // never, on any surface
    ls->setActivateOnShow(false);
    ls->setScreen(screen);

    view->setInitialProperties(props);
    view->setSource(qml);
    if (view->status() != QQuickView::Ready) {
        for (const auto &e : view->errors()) qCCritical(lcSurf).noquote() << e.toString();
        delete view;
        return nullptr;
    }
    { QMutexLocker lock(&m_countLock); m_counts.insert(view, Count{scope}); }
    // Counted where the frame is presented (the render thread), so the
    // intervals are not blurred by the GUI thread's event queue.
    connect(view, &QQuickWindow::frameSwapped, view, [this, view] {
        const qint64 now = Sequence::nowNs();
        QMutexLocker lock(&m_countLock);
        Count &c = m_counts[view];
        ++c.total;
        if (c.live) {
            if (c.lastNs && now - c.lastNs > c.maxGapNs) { c.maxGapNs = now - c.lastNs; c.maxGapTick = m_frameTick.load(std::memory_order_relaxed); }
            c.lastNs = now;
        } else if (c.settle > 0) {
            --c.settle;                 // the frames that draw the dormant state itself
        } else {
            ++c.dormant;
        }
    }, Qt::DirectConnection);
    connect(view, &QQuickWindow::frameSwapped, this, [this, view, scope] { report(view, scope); },
            Qt::QueuedConnection);
    return view;
}

bool Surfaces::create()
{
    for (QScreen *s : QGuiApplication::screens())
        if (s->name() == m_opt.heroOutput) m_hero = s;
    if (!m_hero) {
        qCCritical(lcSurf).noquote() << "hero output" << m_opt.heroOutput << "not found";
        return false;
    }
    const QVariantMap common{{"testPattern", m_opt.testPattern}, {"alignMarks", m_opt.alignMarks}, {"alignOffset", m_opt.alignOffset}};

    m_widget = makeView(m_hero, "ptm-widget", false, false, QUrl("qrc:/qml/WidgetSurface.qml"), common);
    if (!m_widget) return false;
    // Input region = the A05 rectangle only (CONTRACT 7.1).
    const QRectF t = m_seq->trigger();
    const QSize px = m_hero->geometry().size();
    m_widget->setMask(QRegion(QRect(qRound(t.x() * px.width()), qRound(t.y() * px.height()),
                                    qRound(t.width() * px.width()), qRound(t.height() * px.height()))));
    if (m_opt.devTrigger)
        connect(m_widget->rootObject(), SIGNAL(triggerClicked()), m_seq, SLOT(start()));

    // The transient surfaces are created, mapped and drawn once now, and then
    // stay dormant: fully transparent, click-through, and not redrawn. Going
    // live at C00 and C09 is then a property change, not a surface map, which
    // used to block this thread for 30 to 167 ms (CONTRACT 5.1, v1.9 D-5).
    m_overlay = makeView(m_hero, "ptm-overlay", true, true, QUrl("qrc:/qml/OverlaySurface.qml"), common);
    if (!m_overlay) return false;
    for (QScreen *s : QGuiApplication::screens()) {
        if (s == m_hero) continue;
        const QPointF edge = innerEdge(m_hero->geometry(), s->geometry());
        qCInfo(lcSurf).noquote() << "side output" << s->name() << s->geometry() << "inner edge direction" << edge;
        if (auto *v = makeView(s, "ptm-side-" + s->name(), true, true, QUrl("qrc:/qml/SideSurface.qml"),
                               {{"innerEdge", edge}}))
            m_sides << v;
    }
    connect(m_seq, &Sequence::mappingChanged, this, &Surfaces::applyMapping);
    connect(m_seq, &Sequence::runningChanged, this, &Surfaces::applyMapping);
    m_widget->show();
    setLive(m_overlay, false);
    for (QQuickView *v : m_sides) setLive(v, false);
    if (!m_opt.mapOnDemand) {
        m_overlay->show();
        for (QQuickView *v : m_sides) v->show();
        qCInfo(lcSurf) << "transient surfaces pre-created and dormant:" << 1 + m_sides.size();
    }
    return true;
}

void Surfaces::setLive(QQuickView *view, bool live)
{
    {
        QMutexLocker lock(&m_countLock);
        Count &c = m_counts[view];
        c.live = live;
        c.lastNs = 0;
        c.settle = live ? 0 : 3;
    }
    view->rootObject()->setProperty("live", live);
}

void Surfaces::applyMapping()
{
    const bool overlay = m_seq->overlayWanted(), side = m_seq->sideWanted();
    const auto isLive = [this](QQuickView *v) { QMutexLocker lock(&m_countLock); return m_counts[v].live; };
    if (isLive(m_overlay) != overlay) {
        setLive(m_overlay, overlay);
        if (m_opt.mapOnDemand) m_overlay->setVisible(overlay);
        qCInfo(lcSurf) << "overlay" << (overlay ? "live" : "dormant") << "at tick" << m_seq->tick();
    }
    for (QQuickView *v : m_sides)
        if (isLive(v) != side) {
            setLive(v, side);
            if (m_opt.mapOnDemand) v->setVisible(side);
            qCInfo(lcSurf).noquote() << v->screen()->name() << "side flash" << (side ? "live" : "dormant")
                                     << "at tick" << m_seq->tick();
        }
}

QList<Surfaces::FrameCount> Surfaces::frameCounts() const
{
    QList<FrameCount> out;
    for (QQuickView *v : QList<QQuickView *>{m_widget, m_overlay} + m_sides) {
        QMutexLocker lock(&m_countLock);
        const Count c = m_counts.value(v);
        out << FrameCount{c.role, c.total, c.dormant, double(c.maxGapNs) * 1e-6, c.maxGapTick};
    }
    return out;
}

void Surfaces::resetFrameCounts()
{
    QMutexLocker lock(&m_countLock);
    for (Count &c : m_counts) { c.total = c.dormant = c.maxGapNs = c.lastNs = 0; }
}

void Surfaces::report(QQuickView *view, const QString &role)
{
    if (m_reported.value(view)) return;
    QRhiSwapChain *sc = view->swapChain();
    if (!sc) return;
    m_reported.insert(view, true);
    const QRhiSwapChain::Format f = sc->format();
    const bool hdr = f != QRhiSwapChain::SDR;
    const QSize buf = sc->currentPixelSize();
    const QRhiSwapChainHdrInfo info = sc->hdrInfo();
    QString limits;
    if (info.limitsType == QRhiSwapChainHdrInfo::LuminanceInNits)
        limits = QString("minNits=%1 maxNits=%2").arg(info.limits.luminanceInNits.minLuminance)
                     .arg(info.limits.luminanceInNits.maxLuminance);
    else
        limits = QString("maxColorComponent=%1 maxPotential=%2").arg(info.limits.colorComponentValue.maxColorComponentValue)
                     .arg(info.limits.colorComponentValue.maxPotentialColorComponentValue);
    qCInfo(lcSurf).noquote().nospace()
        << "REPORT role=" << role << " output=" << view->screen()->name()
        << " logical=" << view->width() << "x" << view->height() << " dpr=" << view->effectiveDevicePixelRatio()
        << " buffer=" << buf.width() << "x" << buf.height()
        << " backend=" << view->rhi()->backendName()
        << " swapchain=\"" << formatName(f) << "\" hdr=" << (hdr ? "yes" : "no")
        << " surface_colour_space=" << (m_opt.hdrRequested ? "ext-linear-sRGB (requested via QtWayland)" : "default sRGB")
        << " " << limits;
    const bool hero = view->screen() == m_hero;
    if (hero && m_opt.hdrRequested && !hdr)
        qCWarning(lcSurf).noquote() << "HDR FALLBACK: no HDR swap chain was negotiated on" << view->screen()->name()
                                    << "- the scene is tone-mapped to SDR (report as a Phase 5 finding)";
    if (QQuickItem *root = view->rootObject()) {
        root->setProperty("encoding", f == QRhiSwapChain::HDRExtendedSrgbLinear ? 1 : 0);
        if (hero) root->setProperty("transformMode", hdr && !m_opt.sdrTransform ? 1 : 0);
    }
    if (m_opt.probe && view == m_widget) QCoreApplication::quit();
}
