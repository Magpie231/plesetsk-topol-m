#include "offline.h"
#include <ImfRgbaFile.h>
#include <QCoreApplication>
#include <QFloat16>
#include <QLoggingCategory>
#include <QQmlComponent>
#include <QQuickItem>
#include <QQuickRenderControl>
#include <QQuickRenderTarget>
#include <QQuickWindow>
#include <rhi/qrhi.h>

Q_LOGGING_CATEGORY(lcOff, "ptm.offline")

struct OfflineRenderer::Private {
    QQuickRenderControl control;
    QQuickWindow window{&control};
    QQuickItem *root = nullptr;
    QRhi *rhi = nullptr;
    QRhiTexture *tex = nullptr;
    QRhiRenderBuffer *ds = nullptr;
    QRhiTextureRenderTarget *rt = nullptr;
    QRhiRenderPassDescriptor *rp = nullptr;
    QSize size;
    Precision precision = Half;
};

OfflineRenderer::OfflineRenderer(QQmlEngine *engine, const QUrl &qml, QSize size, Precision p,
                                 const QVariantMap &props)
    : d(new Private)
{
    d->size = size;
    d->precision = p;
    d->window.setColor(Qt::transparent);
    d->window.resize(size);

    QQmlComponent component(engine, qml);
    QObject *obj = component.createWithInitialProperties(props);
    d->root = qobject_cast<QQuickItem *>(obj);
    if (!d->root) {
        qCCritical(lcOff).noquote() << "cannot create" << qml.toString() << component.errorString();
        return;
    }
    d->root->setParentItem(d->window.contentItem());
    d->root->setSize(size);

    if (!d->control.initialize()) {
        qCCritical(lcOff) << "cannot initialise the scene graph";
        return;
    }
    d->rhi = d->control.rhi();
    d->tex = d->rhi->newTexture(p == Float ? QRhiTexture::RGBA32F : QRhiTexture::RGBA16F, size, 1,
                                QRhiTexture::RenderTarget | QRhiTexture::UsedAsTransferSource);
    d->ds = d->rhi->newRenderBuffer(QRhiRenderBuffer::DepthStencil, size, 1);
    if (!d->tex->create() || !d->ds->create()) {
        qCCritical(lcOff) << "cannot create a" << size << "float render target";
        return;
    }
    QRhiTextureRenderTargetDescription desc{QRhiColorAttachment(d->tex)};
    desc.setDepthStencilBuffer(d->ds);
    d->rt = d->rhi->newTextureRenderTarget(desc);
    d->rp = d->rt->newCompatibleRenderPassDescriptor();
    d->rt->setRenderPassDescriptor(d->rp);
    if (!d->rt->create()) return;
    d->window.setRenderTarget(QQuickRenderTarget::fromRhiRenderTarget(d->rt));
    m_ok = true;
}

OfflineRenderer::~OfflineRenderer()
{
    delete d->root;
    d->control.invalidate();
    delete d->rt;
    delete d->rp;
    delete d->ds;
    delete d->tex;
    delete d;
}

void OfflineRenderer::setProperty(const char *name, const QVariant &v)
{
    if (d->root) d->root->setProperty(name, v);
}

FloatFrame OfflineRenderer::render()
{
    FloatFrame frame;
    if (!m_ok) return frame;
    QRhiReadbackResult result;
    // Two passes: the first lets every layer in the chain take its first
    // content, the second is the frame that is read back.
    for (int pass = 0; pass < 2; ++pass) {
        QCoreApplication::processEvents();
        d->control.polishItems();
        d->control.beginFrame();
        d->control.sync();
        d->control.render();
        if (pass == 1) {
            QRhiResourceUpdateBatch *batch = d->rhi->nextResourceUpdateBatch();
            batch->readBackTexture(QRhiReadbackDescription(d->tex), &result);
            d->control.commandBuffer()->resourceUpdate(batch);
        }
        d->control.endFrame();
    }
    const int w = result.pixelSize.width(), h = result.pixelSize.height();
    if (w != d->size.width() || h != d->size.height() || result.data.isEmpty()) {
        qCCritical(lcOff) << "readback failed, got" << result.pixelSize;
        return frame;
    }
    frame.size = result.pixelSize;
    frame.rgba.resize(size_t(w) * h * 4);
    const bool flip = d->rhi->isYUpInFramebuffer();
    for (int y = 0; y < h; ++y) {
        const int srcY = flip ? h - 1 - y : y;
        float *dst = frame.rgba.data() + size_t(y) * w * 4;
        if (d->precision == Float) {
            memcpy(dst, result.data.constData() + size_t(srcY) * w * 16, size_t(w) * 16);
        } else {
            const auto *src = reinterpret_cast<const qfloat16 *>(result.data.constData()) + size_t(srcY) * w * 4;
            qFloatFromFloat16(dst, src, w * 4);
        }
    }
    return frame;
}

double FloatFrame::luminanceSum() const
{
    double s = 0;
    for (size_t i = 0; i < rgba.size(); i += 4)
        s += 0.2126 * rgba[i] + 0.7152 * rgba[i + 1] + 0.0722 * rgba[i + 2];
    return s;
}

float FloatFrame::maxValue() const
{
    float m = 0;
    for (size_t i = 0; i < rgba.size(); i += 4) m = std::max({m, rgba[i], rgba[i + 1], rgba[i + 2]});
    return m;
}

QImage FloatFrame::toImage8(bool overBlack) const
{
    QImage img(size, QImage::Format_RGBA8888_Premultiplied);
    for (int y = 0; y < size.height(); ++y) {
        uchar *line = img.scanLine(y);
        const float *src = rgba.data() + size_t(y) * size.width() * 4;
        for (int i = 0; i < size.width() * 4; ++i)
            line[i] = uchar(std::clamp(src[i], 0.0f, 1.0f) * 255.0f + 0.5f);
        if (overBlack)
            for (int x = 0; x < size.width(); ++x) line[x * 4 + 3] = 255;
    }
    return overBlack ? img.convertToFormat(QImage::Format_RGB888) : img;
}

bool FloatFrame::writeExr(const QString &path) const
{
    try {
        std::vector<Imf::Rgba> px(size_t(size.width()) * size.height());
        for (size_t i = 0; i < px.size(); ++i)
            px[i] = Imf::Rgba(rgba[i * 4], rgba[i * 4 + 1], rgba[i * 4 + 2], rgba[i * 4 + 3]);
        Imf::RgbaOutputFile file(path.toLocal8Bit().constData(), size.width(), size.height(), Imf::WRITE_RGBA);
        file.setFrameBuffer(px.data(), 1, size.width());
        file.writePixels(size.height());
        return true;
    } catch (const std::exception &e) {
        qCCritical(lcOff) << "EXR write failed:" << e.what();
        return false;
    }
}
