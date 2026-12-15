#include "cues.h"
#include <QFile>
#include <QRegularExpression>
#include <stdexcept>
#include <yaml-cpp/yaml.h>

namespace ptm {
namespace {

[[noreturn]] void fail(const QString &m) { throw std::runtime_error(m.toStdString()); }

YAML::Node block(const QString &path, const QString &tag)
{
    QFile f(path);
    if (!f.open(QIODevice::ReadOnly))
        fail("cannot read " + path);
    const QString doc = QString::fromUtf8(f.readAll());
    QRegularExpression re("^```yaml " + QRegularExpression::escape(tag) + "\\n(.*?)^```$",
                          QRegularExpression::MultilineOption
                              | QRegularExpression::DotMatchesEverythingOption);
    auto it = re.globalMatch(doc);
    if (!it.hasNext())
        fail("no `yaml " + tag + "` block in " + path);
    const QString body = it.next().captured(1);
    if (it.hasNext())
        fail("more than one `yaml " + tag + "` block in " + path);
    try {
        return YAML::Load(body.toStdString());
    } catch (const YAML::Exception &e) {
        fail(path + ": " + e.what());
    }
}

QPointF point(const YAML::Node &n)
{
    if (!n.IsSequence() || n.size() != 2)
        fail("expected an [x, y] pair");
    return {n[0].as<double>(), n[1].as<double>()};
}

QVariant variant(const YAML::Node &n)
{
    if (n.IsSequence()) {
        QVariantList l;
        for (const auto &c : n) l << variant(c);
        return l;
    }
    if (n.IsMap()) {
        QVariantMap m;
        for (const auto &kv : n) m.insert(QString::fromStdString(kv.first.as<std::string>()), variant(kv.second));
        return m;
    }
    if (n.IsNull()) return {};
    bool ok = false;
    const QString s = QString::fromStdString(n.as<std::string>());
    const double d = s.toDouble(&ok);
    return ok ? QVariant(d) : QVariant(s);
}

bool isKeyList(const YAML::Node &n)
{
    if (!n.IsSequence() || n.size() < 2) return false;
    for (const auto &k : n)
        if (!k.IsSequence() || k.size() != 2 || !k[0].IsScalar() || !k[1].IsScalar()) return false;
    return true;
}

} // namespace

Timeline Timeline::load(const QString &docsDir)
{
    Timeline t;
    const YAML::Node a = block(docsDir + "/CONTRACT.md", "anchors");
    const YAML::Node c = block(docsDir + "/TIMELINE_CUES.md", "cues");
    try {
        t.m_locked = a["locked"].as<bool>() && c["locked"].as<bool>();
        Anchors &an = t.m_anchors;
        an.output = QString::fromStdString(a["canvas"]["output"].as<std::string>());
        an.widthPx = a["canvas"]["width_px"].as<int>();
        an.heightPx = a["canvas"]["height_px"].as<int>();
        if (a["canvas"]["space"].as<std::string>() != "S") fail("anchors are not in scene space S");
        an.pxPerM = a["scale"]["px_per_m"].as<double>();
        an.horizonY = a["camera"]["horizon_y"].as<double>();
        an.vfovDeg = a["camera"]["vfov_deg"].as<double>();
        an.heightM = a["camera"]["height_m"].as<double>();
        an.principalPoint = point(a["camera"]["principal_point"]);
        const YAML::Node rows = a["anchors"];
        const YAML::Node r = rows["A05_hover_trigger"]["xywh"];
        if (!r.IsSequence() || r.size() != 4) fail("A05_hover_trigger.xywh must have four numbers");
        an.hoverTrigger = QRectF(r[0].as<double>(), r[1].as<double>(), r[2].as<double>(), r[3].as<double>());
        an.siloCenter = point(rows["A01_silo_center"]["xy"]);
        an.ignitionOrigin = point(rows["A07_ignition_origin"]["xy"]);
        for (const auto &kv : rows)
            an.raw.insert(QString::fromStdString(kv.first.as<std::string>()), variant(kv.second));

        t.m_tickHz = c["clock"]["tick_hz"].as<int>();
        if (t.m_tickHz != 120) fail("tick_hz must be 120");
        for (const auto &kv : c["seeds"])
            t.m_seeds.insert(QString::fromStdString(kv.first.as<std::string>()),
                             QString::fromStdString(kv.second.as<std::string>()).toUInt(nullptr, 0));
        int last = 0;
        for (const auto &row : c["cues"]) {
            Cue q;
            q.id = QString::fromStdString(row["id"].as<std::string>());
            q.name = QString::fromStdString(row["name"].as<std::string>());
            q.tick = row["tick"].as<int>();
            q.durTicks = row["dur_ticks"].as<int>();
            q.tolTicks = row["tol_ticks"].as<int>();
            if (q.tick < last) fail(q.id + ": ticks must be non-decreasing");
            last = q.tick;
            const YAML::Node p = row["params"];
            if (p["curve"]) q.curve = QString::fromStdString(p["curve"].as<std::string>());
            if (row["audio"] && !row["audio"].IsNull())
                q.audio = QString::fromStdString(row["audio"].as<std::string>());
            for (const auto &kv : p) {
                const QString name = QString::fromStdString(kv.first.as<std::string>());
                if (isKeyList(kv.second)) {
                    QList<Key> keys;
                    int prev = -1;
                    for (const auto &k : kv.second) {
                        Key key{k[0].as<int>(), k[1].as<double>()};
                        if (key.tick <= prev || key.tick > q.durTicks)
                            fail(q.id + "." + name + ": keys must increase and stay inside dur_ticks");
                        prev = key.tick;
                        keys << key;
                    }
                    if (q.curve != "smoothstep" && q.curve != "linear")
                        fail(q.id + "." + name + ": unsupported or missing curve '" + q.curve + "'");
                    q.envelopes.insert(name, keys);
                } else if (kv.second.IsScalar()) {
                    bool ok = false;
                    const double d = QString::fromStdString(kv.second.as<std::string>()).toDouble(&ok);
                    if (ok) q.scalars.insert(name, d);
                } else if (kv.second.IsSequence()) {
                    QList<double> values;
                    bool flat = kv.second.size() > 0;
                    for (const auto &v : kv.second) {
                        bool ok = false;
                        const double d = v.IsScalar() ? QString::fromStdString(v.as<std::string>()).toDouble(&ok) : 0;
                        if (!ok) { flat = false; break; }
                        values << d;
                    }
                    if (flat) q.lists.insert(name, values);
                }
            }
            t.m_cues << q;
        }
    } catch (const YAML::Exception &e) {
        fail(QString("canonical blocks: ") + e.what());
    }
    if (t.m_cues.isEmpty() || t.m_cues.first().tick != 0) fail("the first cue must be at tick 0");
    return t;
}

const Cue &Timeline::cue(const QString &id) const
{
    for (const Cue &q : m_cues)
        if (q.id == id) return q;
    fail("unknown cue " + id);
}

QStringList Timeline::envelopeNames() const
{
    QStringList names;
    for (const Cue &q : m_cues)
        for (auto it = q.envelopes.keyBegin(); it != q.envelopes.keyEnd(); ++it)
            if (!names.contains(*it)) names << *it;
    names.sort();
    return names;
}

double Timeline::value(const QString &envelope, int tick) const
{
    return valueAt(envelope, double(tick));
}

double Timeline::valueAt(const QString &envelope, double tick) const
{
    // Pre-cue defaults (CONTRACT v1.7, TIMELINE_CUES 4).
    double v = 0.0;
    if (envelope == QLatin1String("opacity"))
        v = 1.0;                                   // the trigger is visible until commit
    else if (envelope == QLatin1String("occlusion") && tick >= cue(QStringLiteral("C06")).tick)
        v = 1.0;                                   // hull base still inside the collar
    for (const Cue &q : m_cues) {
        const auto it = q.envelopes.constFind(envelope);
        if (it == q.envelopes.constEnd()) continue;
        const QList<Key> &keys = *it;
        const double local = tick - q.tick;
        if (local < keys.first().tick) break;       // later cues start later still
        if (local >= keys.last().tick) { v = keys.last().value; continue; }
        for (int i = 0; i + 1 < keys.size(); ++i) {
            const Key &a = keys[i], &b = keys[i + 1];
            if (local < a.tick || local >= b.tick) continue;
            double x = (local - a.tick) / double(b.tick - a.tick);
            if (q.curve == "smoothstep") x = x * x * (3.0 - 2.0 * x);
            v = a.value + (b.value - a.value) * x;
            break;
        }
    }
    return v;
}

} // namespace ptm
