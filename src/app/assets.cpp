#include "assets.h"
#include <QCryptographicHash>
#include <QElapsedTimer>
#include <QFile>
#include <QFloat16>
#include <QJsonArray>
#include <QJsonDocument>
#include <QMutex>
#include <algorithm>
#include <atomic>
#include <cmath>
#include <functional>
#include <stdexcept>
#include <thread>
#include <vector>

namespace ptm {
namespace {

[[noreturn]] void fail(const QString &m) { throw std::runtime_error(m.toStdString()); }

// A rectangle of one file's values as floats. 16-bit and 8-bit samples are
// divided by their maximum; nothing else happens to them here.
struct Plane {
    int w = 0, h = 0, ch = 0;
    std::vector<float> v;
    float *at(int x, int y) { return v.data() + (size_t(y) * w + x) * ch; }
    const float *at(int x, int y) const { return v.data() + (size_t(y) * w + x) * ch; }
};

struct Loader {
    QString dir;
    bool verify = false;
    QHash<QString, QJsonObject> entries;
    std::atomic<int> files{0};

    QImage open(const QString &id)
    {
        const auto it = entries.constFind(id);
        if (it == entries.constEnd()) fail(id + ": no manifest entry");
        const QJsonObject e = *it;
        if (e.value("transfer").toString() != "linear")
            fail(id + ": transfer is '" + e.value("transfer").toString() + "', the loader accepts linear data only");
        const QString path = dir + "/" + e.value("file").toString();
        if (verify) {
            QFile f(path);
            if (!f.open(QIODevice::ReadOnly)) fail("cannot read " + path);
            QCryptographicHash h(QCryptographicHash::Sha256);
            h.addData(&f);
            if (h.result().toHex() != e.value("sha256").toString().toLatin1()) fail(id + ": sha256 does not match the manifest");
        }
        QImage img(path);
        if (img.isNull()) fail("cannot load " + path);
        if (img.width() != e.value("width").toInt() || img.height() != e.value("height").toInt())
            fail(id + ": size differs from the manifest");
        const int bits = e.value("bit_depth").toInt();
        const bool wide = img.format() == QImage::Format_RGBA64 || img.format() == QImage::Format_RGBX64
                          || img.format() == QImage::Format_Grayscale16 || img.format() == QImage::Format_RGBA64_Premultiplied;
        if ((bits == 16) != wide) fail(id + ": bit depth differs from the manifest");
        ++files;
        return img;
    }

    // Channels as stored. `ch` is 1, 3 or 4.
    Plane read(const QString &id, QRect box, int ch)
    {
        const QImage img = open(id);
        if (box.isNull()) box = img.rect();
        Plane p;
        p.w = box.width(); p.h = box.height(); p.ch = ch;
        p.v.resize(size_t(p.w) * p.h * ch);
        for (int y = 0; y < p.h; ++y) {
            float *dst = p.at(0, y);
            switch (img.format()) {
            case QImage::Format_RGBA64:
            case QImage::Format_RGBA64_Premultiplied:
            case QImage::Format_RGBX64: {
                const auto *s = reinterpret_cast<const quint16 *>(img.constScanLine(box.y() + y)) + size_t(box.x()) * 4;
                for (int x = 0; x < p.w; ++x)
                    for (int c = 0; c < ch; ++c) *dst++ = float(s[x * 4 + c]) / 65535.0f;
                break;
            }
            case QImage::Format_Grayscale16: {
                if (ch != 1) fail(id + ": expected " + QString::number(ch) + " channels, found 1");
                const auto *s = reinterpret_cast<const quint16 *>(img.constScanLine(box.y() + y)) + box.x();
                for (int x = 0; x < p.w; ++x) *dst++ = float(s[x]) / 65535.0f;
                break;
            }
            case QImage::Format_Grayscale8: {
                if (ch != 1) fail(id + ": expected " + QString::number(ch) + " channels, found 1");
                const uchar *s = img.constScanLine(box.y() + y) + box.x();
                for (int x = 0; x < p.w; ++x) *dst++ = float(s[x]);      // kept as 0..255: indices and 0/1 flags
                break;
            }
            default:
                fail(id + ": unsupported pixel format " + QString::number(int(img.format())));
            }
        }
        return p;
    }
};

// Area (box) filter reduction by `s` < 1. Every source sample contributes in
// proportion to its overlap with the destination pixel.
Plane shrink(const Plane &src, double s)
{
    if (s >= 1.0) return src;
    const auto axis = [s](int n) { return std::max(1, int(std::ceil(n * s - 1e-9))); };
    const int tw = axis(src.w), th = axis(src.h);
    Plane mid;
    mid.w = tw; mid.h = src.h; mid.ch = src.ch;
    mid.v.assign(size_t(tw) * src.h * src.ch, 0.0f);
    const auto weights = [s](int i, int n, int &first, std::vector<float> &w) {
        const double a = i / s, b = std::min(double(n), (i + 1) / s);
        first = int(a);
        w.clear();
        for (int k = first; k < n && k < b; ++k) w.push_back(float(std::min<double>(k + 1, b) - std::max<double>(k, a)));
        float sum = 0;
        for (float x : w) sum += x;
        for (float &x : w) x /= sum > 0 ? sum : 1;
    };
    std::vector<float> w;
    for (int x = 0; x < tw; ++x) {
        int first;
        weights(x, src.w, first, w);
        for (int y = 0; y < src.h; ++y)
            for (size_t k = 0; k < w.size(); ++k)
                for (int c = 0; c < src.ch; ++c) mid.at(x, y)[c] += w[k] * src.at(first + int(k), y)[c];
    }
    Plane out;
    out.w = tw; out.h = th; out.ch = src.ch;
    out.v.assign(size_t(tw) * th * src.ch, 0.0f);
    for (int y = 0; y < th; ++y) {
        int first;
        weights(y, src.h, first, w);
        for (size_t k = 0; k < w.size(); ++k) {
            const float *s0 = mid.at(0, first + int(k));
            float *d = out.at(0, y);
            for (int i = 0; i < tw * src.ch; ++i) d[i] += w[k] * s0[i];
        }
    }
    return out;
}

// Nearest reduction, for index data that must not be averaged.
Plane pick(const Plane &src, int tw, int th)
{
    Plane out;
    out.w = tw; out.h = th; out.ch = src.ch;
    out.v.resize(size_t(tw) * th * src.ch);
    for (int y = 0; y < th; ++y)
        for (int x = 0; x < tw; ++x) {
            const int sx = std::min(src.w - 1, int((x + 0.5) * src.w / tw)), sy = std::min(src.h - 1, int((y + 0.5) * src.h / th));
            std::copy_n(src.at(sx, sy), src.ch, out.at(x, y));
        }
    return out;
}

QImage toFloat32(const Plane &rgba)
{
    QImage img(rgba.w, rgba.h, QImage::Format_RGBA32FPx4_Premultiplied);
    for (int y = 0; y < rgba.h; ++y) std::copy_n(rgba.at(0, y), size_t(rgba.w) * 4, reinterpret_cast<float *>(img.scanLine(y)));
    return img;
}

QImage toHalf(const Plane &a, const Plane &b, const Plane &c, const Plane &d)
{
    QImage img(a.w, a.h, QImage::Format_RGBA16FPx4);
    for (int y = 0; y < a.h; ++y) {
        auto *dst = reinterpret_cast<qfloat16 *>(img.scanLine(y));
        const float *pa = a.at(0, y), *pb = b.at(0, y), *pc = c.at(0, y), *pd = d.at(0, y);
        for (int x = 0; x < a.w; ++x) {
            dst[x * 4 + 0] = qfloat16(pa[x * a.ch]);
            dst[x * 4 + 1] = qfloat16(pb[x * b.ch]);
            dst[x * 4 + 2] = qfloat16(pc[x * c.ch]);
            dst[x * 4 + 3] = qfloat16(pd[x * d.ch]);
        }
    }
    return img;
}

Plane channel(const Plane &src, int c, float scale = 1, float offset = 0)
{
    Plane out;
    out.w = src.w; out.h = src.h; out.ch = 1;
    out.v.resize(size_t(src.w) * src.h);
    for (size_t i = 0; i < out.v.size(); ++i) out.v[i] = src.v[i * src.ch + c] * scale + offset;
    return out;
}

QRect contentBox(const QImage &albedo)
{
    int x0 = albedo.width(), y0 = albedo.height(), x1 = -1, y1 = -1;
    for (int y = 0; y < albedo.height(); ++y) {
        const auto *s = reinterpret_cast<const quint16 *>(albedo.constScanLine(y));
        int first = -1, last = -1;
        for (int x = 0; x < albedo.width(); ++x)
            if (s[x * 4 + 3]) { if (first < 0) first = x; last = x; }
        if (first < 0) continue;
        x0 = std::min(x0, first); x1 = std::max(x1, last);
        y0 = std::min(y0, y); y1 = y;
    }
    if (x1 < 0) return {};
    return QRect(QPoint(x0, y0), QPoint(x1, y1)).adjusted(-2, -2, 2, 2).intersected(albedo.rect());
}

} // namespace

QStringList Assets::spriteNames()
{
    return {"lid_closed", "lid_open", "lid_edge", "hull", "sabot1", "sabot2", "sabot3", "sabot4", "sabot5",
            "housing", "guard_closed", "guard_open", "switch"};
}

QString Assets::sourceOf(const QString &name)
{
    static const QHash<QString, QString> map{
        {"sky", "P00_sky"}, {"dormant", "P01_pad_dormant"}, {"pad", "P02_pad_open"},
        {"lid_closed", "P03_lid_closed"}, {"lid_open", "P04_lid_open125"}, {"lid_edge", "P05_lid_edge"},
        {"hull", "P06_hull"}, {"sabot1", "P07_sabot_1"}, {"sabot2", "P07_sabot_2"}, {"sabot3", "P07_sabot_3"},
        {"sabot4", "P07_sabot_4"}, {"sabot5", "P07_sabot_5"}, {"housing", "P08_toggle_housing"},
        {"guard_closed", "P09_guard_closed"}, {"guard_open", "P10_guard_open"}, {"switch", "P11_switch_thrown"}};
    return map.value(name);
}

Assets Assets::load(const Options &opt)
{
    Assets out;
    out.m_dir = opt.dir;
    QElapsedTimer timer;
    timer.start();
    Loader L;
    L.dir = opt.dir;
    L.verify = opt.verifyHashes;
    QMutex lock;
    const auto problem = [&](const QString &text) { QMutexLocker l(&lock); out.m_problems << text; };
    try {
        QFile mf(opt.dir + "/MANIFEST.json");
        if (!mf.open(QIODevice::ReadOnly)) fail("no MANIFEST.json in " + opt.dir);
        const QJsonObject root = QJsonDocument::fromJson(mf.readAll()).object();
        for (const QJsonValue &v : root.value("assets").toArray())
            L.entries.insert(v.toObject().value("id").toString(), v.toObject());
        if (L.entries.isEmpty()) fail("MANIFEST.json lists no assets");
    } catch (const std::exception &e) {
        out.m_problems << e.what();
        return out;
    }
    out.m_entries = L.entries;

    // One plate: albedo (+ box), then the data maps cropped to the same box.
    const auto plate = [&](const QString &name, bool crop, double scale) {
        const QString src = sourceOf(name);
        const QJsonObject ae = L.entries.value(src + "_albedo");
        if (ae.value("alpha").toString() != "premultiplied") fail(src + "_albedo: alpha must be premultiplied");
        const QImage albedoFile = L.open(src + "_albedo");
        if (albedoFile.format() != QImage::Format_RGBA64) fail(src + "_albedo: expected 16-bit RGBA");
        PlateInfo info;
        info.source = src;
        info.canvas = albedoFile.size();
        info.box = crop ? contentBox(albedoFile) : albedoFile.rect();
        if (info.box.isNull()) fail(src + "_albedo is empty");
        info.scale = std::min(1.0, scale);
        Plane albedo;
        albedo.w = info.box.width(); albedo.h = info.box.height(); albedo.ch = 4;
        albedo.v.resize(size_t(albedo.w) * albedo.h * 4);
        for (int y = 0; y < albedo.h; ++y) {
            const auto *s = reinterpret_cast<const quint16 *>(albedoFile.constScanLine(info.box.y() + y)) + size_t(info.box.x()) * 4;
            float *d = albedo.at(0, y);
            for (int i = 0; i < albedo.w * 4; ++i) d[i] = float(s[i]) / 65535.0f;
        }
        const QJsonObject he = L.entries.value(src + "_height");
        const float hMin = float(he.value("metres_min").toDouble()), hMax = float(he.value("metres_max").toDouble(1));
        Plane normal = L.read(src + "_normal", info.box, 3);
        Plane rough = L.read(src + "_rough", info.box, 1), ao = L.read(src + "_ao", info.box, 1);
        Plane height = channel(L.read(src + "_height", info.box, 1), 0, hMax - hMin, hMin);
        Plane metal = L.read(src + "_metal", info.box, 1), matid = L.read(src + "_matid", info.box, 1);
        info.fourth_is_emissive = L.entries.contains(src + "_emissive");
        Plane fourth = L.read(src + (info.fourth_is_emissive ? "_emissive" : "_shadowcatch"), info.box, 1);
        // _metal is an 8-bit file holding 0 or 255.
        for (float &v : metal.v) v /= 255.0f;
        Plane nx = channel(normal, 0, 2, -1), ny = channel(normal, 1, 2, -1);

        // P08 shows the lever in its off position. Once the switch is thrown
        // P11 draws the lever up, so the off lever has to go. The bezel
        // behind it is symmetric left to right and the lever lies over its
        // left half, so that half is rebuilt as the mirror image of the right
        // half. The result is kept as a second plate, "housing_clear".
        struct Clear { bool on = false; Plane albedo, nx, ny, rough, ao, height, metal, matid, fourth; } clear;
        if (name == "housing" && L.entries.contains("P11_switch_thrown_albedo")) {
            const QRect lever = contentBox(L.open("P11_switch_thrown_albedo"));
            --L.files;
            const int w = albedo.w, h = albedo.h;
            // Pivot: the foot of the thrown lever.
            const int py = lever.bottom() - info.box.y() - 20, guess = int(lever.center().x()) - info.box.x();
            const auto id = [&](int x, int y) { return x < 0 || y < 0 || x >= w || y >= h ? -1 : int(matid.at(x, y)[0]); };
            // Mirror axis: the column about which the bezel's material ids
            // above the pivot (where no lever lies) are most symmetric.
            int cx = guess;
            long best = -1;
            for (int c = guess - 60; c <= guess + 60; ++c) {
                long miss = 0;
                for (int y = py - 260; y < py - 30; y += 2)
                    for (int d = 4; d < 320; d += 2) miss += id(c + d, y) != id(c - d, y);
                if (best < 0 || miss < best) { best = miss; cx = c; }
            }
            // Bezel radius: the last ring or boot pixel to the right of the pivot.
            int r = 0;
            for (int d = 1; d < 500 && cx + d < w; ++d)
                if (id(cx + d, py) >= 9) r = d;
            if (lever.isValid() && py > 0 && py < h && r > 20) {
                clear = Clear{true, albedo, nx, ny, rough, ao, height, metal, matid, fourth};
                const double reach = 1.2 * r;
                for (int y = std::max(0, int(py - reach)); y < std::min(h, int(py + reach) + 1); ++y)
                    for (int x = std::max(0, int(cx - reach)); x < cx; ++x) {
                        const int mx = 2 * cx - x;
                        if (mx >= w || std::hypot(double(x - cx), double(y - py)) > reach) continue;
                        std::copy_n(albedo.at(mx, y), 4, clear.albedo.at(x, y));
                        clear.nx.at(x, y)[0] = -nx.at(mx, y)[0];          // a mirrored surface leans the other way
                        clear.ny.at(x, y)[0] = ny.at(mx, y)[0];
                        clear.rough.at(x, y)[0] = rough.at(mx, y)[0];
                        clear.ao.at(x, y)[0] = ao.at(mx, y)[0];
                        clear.height.at(x, y)[0] = height.at(mx, y)[0];
                        clear.metal.at(x, y)[0] = metal.at(mx, y)[0];
                        clear.matid.at(x, y)[0] = matid.at(mx, y)[0];
                    }
            }
        }
        const auto reduce = [&](Plane &a, Plane &x, Plane &y, Plane &ro, Plane &o, Plane &he, Plane &me, Plane &id, Plane &f) {
            a = shrink(a, info.scale);
            x = shrink(x, info.scale); y = shrink(y, info.scale);
            ro = shrink(ro, info.scale); o = shrink(o, info.scale);
            he = shrink(he, info.scale); me = shrink(me, info.scale);
            f = shrink(f, info.scale);
            id = pick(id, a.w, a.h);
        };
        if (clear.on) {
            if (info.scale < 1.0)
                reduce(clear.albedo, clear.nx, clear.ny, clear.rough, clear.ao, clear.height, clear.metal, clear.matid, clear.fourth);
            QMutexLocker l(&lock);
            out.m_plates.insert("housing_clear", info);
            out.m_images.insert("housing_clear.albedo", toFloat32(clear.albedo));
            out.m_images.insert("housing_clear.nra", toHalf(clear.nx, clear.ny, clear.rough, clear.ao));
            out.m_images.insert("housing_clear.hmm", toHalf(clear.height, clear.metal, clear.matid, clear.fourth));
        }
        if (info.scale < 1.0) {
            reduce(albedo, nx, ny, rough, ao, height, metal, matid, fourth);
        }
        QMutexLocker l(&lock);
        out.m_plates.insert(name, info);
        out.m_images.insert(name + ".albedo", toFloat32(albedo));
        out.m_images.insert(name + ".nra", toHalf(nx, ny, rough, ao));
        out.m_images.insert(name + ".hmm", toHalf(height, metal, matid, fourth));
    };

    // The four toggle plates share one reduction factor, taken from the housing.
    double triggerScale = 1.0;
    if (opt.triggerFit.isValid()) {
        try {
            const QRect box = contentBox(L.open("P08_toggle_housing_albedo"));
            if (!box.isNull())
                triggerScale = std::min({1.0, opt.triggerFit.width() / box.width(), opt.triggerFit.height() / box.height()});
            --L.files;
        } catch (const std::exception &e) {
            out.m_problems << e.what();
            return out;
        }
    }

    std::vector<std::function<void()>> jobs;
    jobs.push_back([&] {
        // The sky is a neutral, non-receiving plate: its colour is all that is used.
        const QImage f = L.open("P00_sky_albedo");
        if (f.format() != QImage::Format_RGBA64) fail("P00_sky_albedo: expected 16-bit RGBA");
        QImage img = f;
        img.reinterpretAsFormat(QImage::Format_RGBA64_Premultiplied);
        img = img.convertToFormat(QImage::Format_RGBA32FPx4_Premultiplied);
        PlateInfo info{"P00_sky", f.size(), f.rect(), 1.0, false};
        QMutexLocker l(&lock);
        out.m_plates.insert("sky", info);
        out.m_images.insert("sky.albedo", img);
    });
    jobs.push_back([&] { plate("pad", false, 1.0); });
    if (opt.withDormant) jobs.push_back([&] { plate("dormant", false, 1.0); });
    for (const QString &name : spriteNames()) {
        const bool trigger = name == "housing" || name.startsWith("guard") || name == "switch";
        const double s = trigger ? triggerScale : name.startsWith("sabot") ? opt.sabotScale : 1.0;
        jobs.push_back([&, name, s] { plate(name, true, s); });
    }
    jobs.push_back([&] {
        // Thermal LUT: normalised 16-bit RGB plus its sidecar.
        const Plane lut = L.read("thermal_lut", {}, 3);
        QFile sf(opt.dir + "/thermal_lut.json");
        if (!sf.open(QIODevice::ReadOnly)) fail("thermal_lut.json is missing");
        const QJsonObject side = QJsonDocument::fromJson(sf.readAll()).object();
        const double peak = side.value("peak_linear").toDouble();
        if (!(peak > 0)) fail("thermal_lut.json: no peak_linear");
        Plane rgba;
        rgba.w = lut.w; rgba.h = 1; rgba.ch = 4;
        rgba.v.resize(size_t(lut.w) * 4);
        QList<QVector3D> table;
        for (int x = 0; x < lut.w; ++x) {
            const float *p = lut.at(x, 0);
            std::copy_n(p, 3, rgba.at(x, 0));
            rgba.at(x, 0)[3] = 1.0f;
            table << QVector3D(p[0], p[1], p[2]);
        }
        QList<QPair<double, double>> k2u;
        for (const QJsonValue &v : side.value("kelvin_to_u").toArray())
            k2u << qMakePair(v.toArray().at(0).toDouble(), v.toArray().at(1).toDouble());
        if (k2u.size() < 2) fail("thermal_lut.json: no kelvin_to_u table");
        QMutexLocker l(&lock);
        out.m_lut = table;
        out.m_lutPeak = peak;
        out.m_kelvinToU = k2u;
        out.m_images.insert("lut", toFloat32(rgba));
    });
    jobs.push_back([&] {
        // Six-way smoke atlases: (right, left, top, density) and (bottom, back, front, thermal age).
        const Plane rlt = L.read("sixway_RLT", {}, 3), bbf = L.read("sixway_BBF", {}, 3);
        const Plane density = L.read("sixway_density", {}, 1), emissive = L.read("sixway_emissive", {}, 1);
        const QJsonArray grid = L.entries.value("sixway_RLT").value("grid").toArray();
        if (grid.size() != 2) fail("sixway_RLT: no grid in the manifest");
        // Curl flow (xy = 2 * RG - 1, +y down) and erosion height.
        const Plane flow = L.read("curl_flow", {}, 3), ch = L.read("curl_height", {}, 1);
        Plane one = ch;
        std::fill(one.v.begin(), one.v.end(), 1.0f);
        QMutexLocker l(&lock);
        out.m_grid = QSize(grid.at(1).toInt(), grid.at(0).toInt());
        out.m_cells = out.m_grid.width() * out.m_grid.height();
        out.m_images.insert("smoke.rlt", toHalf(channel(rlt, 0), channel(rlt, 1), channel(rlt, 2), density));
        out.m_images.insert("smoke.bbf", toHalf(channel(bbf, 0), channel(bbf, 1), channel(bbf, 2), emissive));
        out.m_images.insert("curl", toHalf(channel(flow, 0, 2, -1), channel(flow, 1, 2, -1), ch, one));
    });

    std::atomic<size_t> next{0};
    const auto worker = [&] {
        for (size_t i = next++; i < jobs.size(); i = next++) {
            try { jobs[i](); }
            catch (const std::exception &e) { problem(e.what()); }
        }
    };
    std::vector<std::thread> pool;
    const unsigned n = std::clamp(std::thread::hardware_concurrency(), 2u, 12u);
    for (unsigned i = 0; i < n; ++i) pool.emplace_back(worker);
    for (std::thread &t : pool) t.join();

    out.m_files = L.files;
    out.m_seconds = timer.elapsed() * 1e-3;
    out.m_ok = out.m_problems.isEmpty();
    return out;
}

qint64 Assets::textureBytes() const
{
    qint64 n = 0;
    for (const QImage &i : m_images) n += i.sizeInBytes();
    return n;
}

QVector3D Assets::lut(double u) const
{
    if (m_lut.isEmpty()) return {};
    const double x = std::clamp(u, 0.0, 1.0) * (m_lut.size() - 1);
    const int i = std::min(int(x), int(m_lut.size()) - 2);
    const float f = float(x - i);
    return (m_lut[i] * (1 - f) + m_lut[i + 1] * f) * float(m_lutPeak);
}

double Assets::kelvinToU(double kelvin) const
{
    if (m_kelvinToU.isEmpty()) return 0;
    // The sidecar runs from hot (u = 0) to cold (u = 1).
    if (kelvin >= m_kelvinToU.first().first) return m_kelvinToU.first().second;
    for (int i = 1; i < m_kelvinToU.size(); ++i) {
        const auto &a = m_kelvinToU[i - 1], &b = m_kelvinToU[i];
        if (kelvin >= b.first) {
            const double f = (a.first - kelvin) / std::max(1e-9, a.first - b.first);
            return a.second + (b.second - a.second) * f;
        }
    }
    return m_kelvinToU.last().second;
}

} // namespace ptm
