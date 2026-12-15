#include "premultexture.h"
#include <QLoggingCategory>
#include <QQuickWindow>
#include <QSGTexture>
#include <QSGTextureProvider>
#include <rhi/qrhi.h>

Q_LOGGING_CATEGORY(lcTex, "ptm.texture")

namespace {
QImage g_noise;
const ptm::Assets *g_assets = nullptr;

class RawSgTexture : public QSGTexture {
public:
    explicit RawSgTexture(const QImage &image) : m_image(image) {}
    ~RawSgTexture() override { delete m_tex; }
    qint64 comparisonKey() const override { return qint64(quintptr(this)); }
    QRhiTexture *rhiTexture() const override { return m_tex; }
    QSize textureSize() const override { return m_image.size(); }
    bool hasAlphaChannel() const override { return true; }
    bool hasMipmaps() const override { return false; }
    void commitTextureOperations(QRhi *rhi, QRhiResourceUpdateBatch *batch) override
    {
        if (m_tex || m_image.isNull()) return;
        const bool isFloat = m_image.format() == QImage::Format_RGBA32FPx4_Premultiplied
                             || m_image.format() == QImage::Format_RGBA32FPx4;
        const bool isHalf = m_image.format() == QImage::Format_RGBA16FPx4
                            || m_image.format() == QImage::Format_RGBA16FPx4_Premultiplied;
        m_tex = rhi->newTexture(isFloat ? QRhiTexture::RGBA32F : isHalf ? QRhiTexture::RGBA16F : QRhiTexture::RGBA8,
                                m_image.size());
        if (!m_tex->create()) {
            qCCritical(lcTex) << "cannot create texture" << m_image.size();
            return;
        }
        // Raw bytes: the values reach the GPU exactly as stored.
        QRhiTextureSubresourceUploadDescription desc(m_image.constBits(), quint32(m_image.sizeInBytes()));
        desc.setDataStride(quint32(m_image.bytesPerLine()));
        batch->uploadTexture(m_tex, QRhiTextureUploadDescription(QRhiTextureUploadEntry(0, 0, desc)));
    }
private:
    QImage m_image;
    QRhiTexture *m_tex = nullptr;
};
} // namespace

class RawTextureProvider : public QSGTextureProvider {
public:
    QSGTexture *texture() const override
    {
        if (!m_texture && !image.isNull()) {
            m_texture = new RawSgTexture(image);
            m_texture->setFiltering(nearest ? QSGTexture::Nearest : QSGTexture::Linear);
            const auto wrap = repeat ? QSGTexture::Repeat : QSGTexture::ClampToEdge;
            m_texture->setHorizontalWrapMode(wrap);
            m_texture->setVerticalWrapMode(wrap);
        }
        return m_texture;
    }
    ~RawTextureProvider() override { delete m_texture; }
    QImage image;
    bool nearest = false, repeat = false;
private:
    mutable RawSgTexture *m_texture = nullptr;
};

RawTexture::RawTexture(QQuickItem *parent) : QQuickItem(parent)
{
    connect(this, &RawTexture::sourceChanged, this, &RawTexture::invalidate);
}

RawTexture::~RawTexture()
{
    if (m_provider) m_provider->deleteLater();   // lives on the render thread
}

void RawTexture::setNoise(const ptm::DitherNoise &noise) { g_noise = widen(noise.image); }
void RawTexture::setAssets(const ptm::Assets *assets) { g_assets = assets; }

QImage RawTexture::widen(const QImage &rgba64)
{
    QImage img = rgba64;
    if (img.format() != QImage::Format_RGBA64 && img.format() != QImage::Format_RGBA64_Premultiplied)
        img = img.convertToFormat(QImage::Format_RGBA64);
    img.reinterpretAsFormat(QImage::Format_RGBA64_Premultiplied);       // relabel, no arithmetic
    return img.convertToFormat(QImage::Format_RGBA32FPx4_Premultiplied); // premultiplied to premultiplied
}

QImage RawTexture::loadPremultiplied(const QString &path)
{
    QImage img(path);
    if (img.isNull()) {
        qCWarning(lcTex).noquote() << "cannot load" << path;
        return {};
    }
    if (img.format() == QImage::Format_RGBA64 || img.format() == QImage::Format_RGBA64_Premultiplied)
        return widen(img);
    if (img.format() == QImage::Format_Grayscale16 || img.format() == QImage::Format_RGBX64)
        return widen(img.convertToFormat(QImage::Format_RGBA64));
    // 8-bit sources. Convert the channel order without touching alpha, then relabel.
    if (img.format() == QImage::Format_ARGB32_Premultiplied)
        img.reinterpretAsFormat(QImage::Format_ARGB32);
    img = img.convertToFormat(QImage::Format_RGBA8888);
    img.reinterpretAsFormat(QImage::Format_RGBA8888_Premultiplied);
    return img;
}

void RawTexture::setSource(const QString &s)
{
    if (s == m_source) return;
    m_source = s;
    if (s == QLatin1String("builtin:noise")) {
        m_image = g_noise;
    } else if (s.startsWith(QLatin1String("asset:"))) {
        m_image = g_assets ? g_assets->image(s.mid(6)) : QImage();
        if (m_image.isNull()) {
            // No asset: a single transparent texel keeps the shader valid.
            m_image = QImage(1, 1, QImage::Format_RGBA8888_Premultiplied);
            m_image.fill(Qt::transparent);
        }
    } else {
        m_image = loadPremultiplied(s);
    }
    setImplicitSize(m_image.width(), m_image.height());
    emit sourceChanged();
}

void RawTexture::invalidate()
{
    if (m_provider)
        qCWarning(lcTex) << "RawTexture properties changed after first use; they are fixed once the texture exists";
}

QSGTextureProvider *RawTexture::textureProvider() const
{
    // Called on the render thread during sync, with the GUI thread blocked.
    if (!m_provider) {
        m_provider = new RawTextureProvider;
        m_provider->image = m_image;
        m_provider->nearest = m_nearest;
        m_provider->repeat = m_repeat;
    }
    return m_provider;
}
