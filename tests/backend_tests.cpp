#include <QtTest>
#include <QTemporaryDir>
#include <QJsonArray>
#include <QJsonDocument>
#include <QUrlQuery>
#include "backend.h"
#include "playerinput.h"
#include <QKeyEvent>
#include "content.h"
#include "theme.h"
#include "translator.h"

class BackendTests : public QObject {
    Q_OBJECT
    QString root = qEnvironmentVariable("AFTER_DARK_TEST_ROOT");
private slots:
    void searchKeepsSubstringMatchesAndUpdatesRowsWithoutResetting() {
        QTemporaryDir dir; Backend backend(root,dir.filePath("settings.json")); auto model=backend.moduleSearch();
        QSignalSpy resets(model,&QAbstractItemModel::modelReset);
        QCOMPARE(model->count(),115);
        model->setQuery("mArBlEs"); QCOMPARE(model->count(),3); QVERIFY(model->indexOf("marbles")>=0);
        model->setQuery("arbles"); QCOMPARE(model->count(),3);
        model->setQuery("  Star Trek 1992  "); QCOMPARE(model->count(),16);
        model->setQuery("no such saver"); QCOMPARE(model->count(),0); QCOMPARE(model->indexOf("toasters"),-1);
        model->setQuery(""); model->setIncludeCss(true); QCOMPARE(model->count(),127);
        model->setIncludeCss(false); QCOMPARE(model->count(),115);
        QCOMPARE(resets.count(),0); QCOMPARE(backend.selected(),QString("toasters")); QVERIFY(!backend.dirty());
    }
    void interactionPreferenceAndInputPolicy() {
        QTemporaryDir dir; const auto path = dir.filePath("settings.json");
        Backend backend(root, path); QCOMPARE(backend.interactionKey(), QString("CapsLock"));
        QVERIFY(!backend.captureInteractionKey(Qt::Key_Control));
        QVERIFY(!backend.captureInteractionKey(Qt::Key_Escape));
        QVERIFY(backend.captureInteractionKey(Qt::Key_F10)); QVERIFY(backend.save());
        Backend reload(root, path); QCOMPARE(reload.interactionKey(), QString("F10"));
        reload.select("marbles-tilt"); QVERIFY(reload.interactiveSupported());
        reload.setInteractionHost(true); QVERIFY(reload.hostScript().contains("AfterDarkInteraction.configure({\"enabled\":true"));
        reload.setInteractionHost(false); QVERIFY(reload.hostScript().contains("AfterDarkInteraction.configure({\"enabled\":false"));
        QObject target;
        PlayerInput input("F10", true, true, nullptr, 0); QSignalSpy dismiss(&input, &PlayerInput::dismissRequested);
        auto key = [&](QEvent::Type type, int code) { QKeyEvent event(type, code, Qt::NoModifier); QCoreApplication::sendEvent(&target, &event); };
        key(QEvent::KeyPress, Qt::Key_F10); key(QEvent::KeyRelease, Qt::Key_F10);
        QVERIFY(input.active()); key(QEvent::KeyPress, Qt::Key_Right); QCOMPARE(dismiss.count(), 0);
        key(QEvent::KeyPress, Qt::Key_Escape); QCOMPARE(dismiss.count(), 1);
        key(QEvent::KeyPress, Qt::Key_F10); key(QEvent::KeyRelease, Qt::Key_F10);
        QVERIFY(!input.active()); key(QEvent::KeyPress, Qt::Key_Right); QCOMPARE(dismiss.count(), 2);
    }
    void audioPreferencesPersistAndRespectOwnership() {
        QTemporaryDir dir; const auto path = dir.filePath("settings.json");
        Backend backend(root, path); QVERIFY(backend.muted());
        backend.setMuted(false); backend.setVolume(0.35); QVERIFY(backend.save());
        Backend reload(root, path); QVERIFY(!reload.muted()); QCOMPARE(reload.volume(), 0.35);
        QVERIFY(reload.hostScript().contains("\"enabled\":false"));
        reload.setAudioOwner(true); QVERIFY(reload.hostScript().contains("\"enabled\":true"));
        reload.setVolume(-1); reload.setVolume(2); QCOMPARE(reload.volume(), 0.35);
    }
    void defaultsAreReadOnlyUntilApply() {
        QTemporaryDir dir; const auto path = dir.filePath("settings.json");
        Backend backend(root, path);
        QVERIFY(backend.valid()); QCOMPARE(backend.modules().size(), 127);
        QVERIFY(!backend.dirty()); QVERIFY(!QFile::exists(path));
        backend.select("marbles"); backend.setValue("speed", "fast");
        QVERIFY(backend.dirty()); QVERIFY(!QFile::exists(path));
        backend.revert(); QCOMPARE(backend.selected(), "toasters"); QVERIFY(!backend.dirty());
    }
    void persistsPerModuleSettingsAndExplicitFalse() {
        QTemporaryDir dir; const auto path = dir.filePath("settings.json");
        Backend backend(root, path);
        backend.select("marbles"); backend.setValue("speed", "fast");
        backend.select("warp-ad");
        // Find a real boolean field instead of relying on a particular edition's slug.
        for (const auto &m : backend.modules()) for (const auto &f : m.toMap()["fields"].toList()) {
            if (f.toMap()["type"] == "boolean") {
                const auto id = m.toMap()["id"].toString(), key = f.toMap()["name"].toString();
                backend.select(id); backend.setValue(key, "no");
                QVERIFY(backend.save());
                Backend reload(root, path); QCOMPARE(reload.value(key), "no");
                QCOMPARE(QUrlQuery(reload.previewUrl()).queryItemValue(key), "no");
                reload.select("marbles"); QCOMPARE(reload.value("speed"), "fast"); return;
            }
        }
        QFAIL("No boolean options found");
    }
    void everyCatalogDefaultAndChoiceIsValid() {
        QTemporaryDir dir; Backend backend(root, dir.filePath("settings.json"));
        QString error;
        for (const auto &m : backend.modules()) {
            backend.select(m.toMap()["id"].toString());
            for (const auto &f : backend.fields()) {
                const auto field = f.toMap();
                const auto name = field["name"].toString();
                backend.setValue(name, field["default"].toString());
                QVERIFY2(backend.validate(backend.config(), error), qPrintable(error));
                const auto values = field["type"] == "boolean" ? QVariantList{"yes", "no"} : field["values"].toList();
                for (const auto &v : values) {
                    backend.setValue(name, v.toString());
                    QCOMPARE(backend.value(name), v.toString());
                    QVERIFY2(backend.validate(backend.config(), error), qPrintable(error));
                }
            }
        }
    }
    void invalidEditsAndFutureVersionsAreRejected() {
        QTemporaryDir dir; Backend backend(root, dir.filePath("settings.json"));
        backend.setValue("objects", "$(touch /tmp/nope)");
        QCOMPARE(backend.value("objects"), "squadron");
        backend.select("../../etc/passwd"); QCOMPARE(backend.selected(), "toasters");
        auto config = backend.config(); config["schemaVersion"] = 2;
        QVERIFY(!backend.replaceConfig(config));
        config = backend.config(); config["audio"] = QJsonObject{{"muted", false}, {"volume", 2}};
        QVERIFY(!backend.replaceConfig(config));
    }
    void originalSliderValuesMigrateOnlyOnApply() {
        QTemporaryDir dir; const auto path = dir.filePath("settings.json");
        Backend initial(root, path); initial.select("star-trek-brain-cells");
        auto legacy = initial.config();
        legacy["settings"] = QJsonObject{{"star-trek-brain-cells", QJsonObject{{"max-cells", "Many"}, {"clear-every", "1 min"}}}};
        const auto originalBytes = QJsonDocument(legacy).toJson();
        { QFile file(path); QVERIFY(file.open(QIODevice::WriteOnly)); file.write(originalBytes); }
        Backend backend(root, path);
        QVERIFY2(backend.valid(), qPrintable(backend.error())); QVERIFY(!backend.dirty());
        QCOMPARE(backend.value("max-cells"), QString("51")); QCOMPARE(backend.value("clear-every"), QString("14"));
        QCOMPARE(QUrlQuery(backend.previewUrl()).queryItemValue("clear-every"), QString("14"));
        { QFile file(path); QVERIFY(file.open(QIODevice::ReadOnly)); QCOMPARE(file.readAll(), originalBytes); }
        for (const auto &name : {"max-cells", "clear-every"}) {
            for (int value = 0; value <= 100; ++value) {
                backend.setValue(name, QString::number(value)); QCOMPARE(backend.value(name), QString::number(value));
            }
            for (const auto &invalid : {"-1", "101", "1.5", "nan", "", "$(touch nope)"}) {
                backend.setValue(name, invalid); QCOMPARE(backend.value(name), QString("100"));
            }
        }
        backend.revert(); QCOMPARE(backend.value("max-cells"), QString("51")); QVERIFY(!backend.dirty());
        backend.setValue("max-cells", "One"); QCOMPARE(backend.value("max-cells"), QString("0"));
        QVERIFY(backend.save());
        { QFile file(path); QVERIFY(file.open(QIODevice::ReadOnly));
          const auto values = QJsonDocument::fromJson(file.readAll()).object()["settings"].toObject()["star-trek-brain-cells"].toObject();
          QCOMPARE(values["max-cells"].toString(), QString("0")); QCOMPARE(values["clear-every"].toString(), QString("14")); }
        QCOMPARE(backend.rangeDescription("max-cells", "100"), QString("Swarms"));
        QCOMPARE(backend.rangeDescription("clear-every", "14"), QString("1 min 24 sec"));
        auto numeric = backend.config(); numeric["settings"] = QJsonObject{{"star-trek-brain-cells", QJsonObject{{"max-cells", 37}}}};
        QVERIFY(backend.replaceConfig(numeric)); QCOMPARE(backend.value("max-cells"), QString("37"));
        backend.resetModule(); QCOMPARE(backend.value("max-cells"), QString("51"));
    }
    void hortaFertilityMigrationKeepsNumericCountsUnambiguous() {
        QTemporaryDir dir; const auto path = dir.filePath("settings.json");
        Backend initial(root, path); initial.select("star-trek-horta");
        auto legacy = initial.config();
        legacy["settings"] = QJsonObject{{"star-trek-horta", QJsonObject{{"horta", "2"}, {"red-shirts", "0"}, {"fertility", "Seldom"}}}};
        const auto originalBytes = QJsonDocument(legacy).toJson();
        { QFile file(path); QVERIFY(file.open(QIODevice::WriteOnly)); file.write(originalBytes); }
        Backend backend(root, path); QVERIFY2(backend.valid(), qPrintable(backend.error())); QVERIFY(!backend.dirty());
        QCOMPARE(backend.value("horta"), QString("2")); QCOMPARE(backend.value("red-shirts"), QString("0"));
        QCOMPARE(backend.value("fertility"), QString("51"));
        { QFile file(path); QVERIFY(file.open(QIODevice::ReadOnly)); QCOMPARE(file.readAll(), originalBytes); }
        for (int value = 0; value <= 100; ++value) {
            backend.setValue("fertility", QString::number(value)); QCOMPARE(backend.value("fertility"), QString::number(value));
        }
        for (int value = 0; value <= 10; ++value) {
            backend.setValue("red-shirts", QString::number(value)); QCOMPARE(backend.value("red-shirts"), QString::number(value));
        }
        backend.revert(); QCOMPARE(backend.value("red-shirts"), QString("0"));
        backend.setValue("fertility", "Never"); QCOMPARE(backend.value("fertility"), QString("0"));
        QVERIFY(backend.save());
        Backend reload(root, path); QCOMPARE(reload.value("horta"), QString("2"));
        QCOMPARE(reload.value("red-shirts"), QString("0")); QCOMPARE(reload.value("fertility"), QString("0"));
        reload.resetModule(); QCOMPARE(reload.value("red-shirts"), QString("5"));
    }
    void customTextIsEncodedAndRoundTrips() {
        QTemporaryDir dir; Backend backend(root, dir.filePath("settings.json"));
        for (const auto &m : backend.modules()) for (const auto &f : m.toMap()["fields"].toList()) {
            if (!f.toMap()["editable"].toBool()) continue;
            backend.select(m.toMap()["id"].toString());
            const auto key = f.toMap()["name"].toString();
            const QString text = "<img src=\"https://example.invalid\"> & + café? #";
            backend.setValue(key, text);
            QCOMPARE(QUrlQuery(backend.previewUrl()).queryItemValue(key, QUrl::FullyDecoded), text);
            QVERIFY(backend.save()); Backend reload(root, dir.filePath("settings.json"));
            QCOMPARE(reload.value(key), text); return;
        }
        QFAIL("No custom text field found");
    }
    void malformedSettingsAreNeverOverwritten() {
        QTemporaryDir dir; const auto path = dir.filePath("settings.json");
        QFile file(path); QVERIFY(file.open(QIODevice::WriteOnly)); file.write("broken original"); file.close();
        Backend backend(root, path); QVERIFY(!backend.valid());
        backend.select("marbles"); QVERIFY(!backend.save());
        QVERIFY(file.open(QIODevice::ReadOnly)); QCOMPARE(file.readAll(), QByteArray("broken original"));
    }
    void concurrentWindowsDoNotOverwriteEachOther() {
        QTemporaryDir dir; const auto path = dir.filePath("settings.json");
        Backend first(root, path), second(root, path);
        first.select("marbles"); QVERIFY(first.save());
        second.setValue("objects", "swarm"); QVERIFY(!second.save());
        Backend reload(root, path); QCOMPARE(reload.selected(), QString("marbles"));
    }
    void contentCannotEscapeTheBundle() {
        QVERIFY(!Content::resolvePath(root, "/all/toasters.html").isEmpty());
        QVERIFY(Content::resolvePath(root, "/all/../../../../etc/passwd").isEmpty());
        QVERIFY(Content::resolvePath(root, "/desktop/catalog.json").isEmpty());
        QTemporaryDir dir; QDir(dir.path()).mkpath("all");
        QVERIFY(QFile::link("/etc/passwd", dir.filePath("all/passwd")));
        QVERIFY(Content::resolvePath(dir.path(), "/all/passwd").isEmpty());
    }
    void sounderReadsOnlyTheExplicitAudioFolder() {
        QTemporaryDir audio, outside;
        QFile wave(audio.filePath("sound.WAV")); QVERIFY(wave.open(QIODevice::WriteOnly)); wave.write("test"); wave.close();
        QFile other(outside.filePath("private.wav")); QVERIFY(other.open(QIODevice::WriteOnly)); other.write("private"); other.close();
        QCOMPARE(Content::resolveAudioPath(audio.path(), "sound.WAV"), wave.fileName());
        QVERIFY(Content::resolveAudioPath("", "sound.WAV").isEmpty());
        QVERIFY(Content::resolveAudioPath(audio.path(), "../private.wav").isEmpty());
        QVERIFY(Content::resolveAudioPath(audio.path(), other.fileName()).isEmpty());
        QVERIFY(QFile::link(other.fileName(), audio.filePath("link.wav")));
        QVERIFY(Content::resolveAudioPath(audio.path(), "link.wav").isEmpty());
        QFile large(audio.filePath("large.wav")); QVERIFY(large.open(QIODevice::WriteOnly)); QVERIFY(large.resize(64*1024*1024+1)); large.close();
        QVERIFY(Content::resolveAudioPath(audio.path(), "large.wav").isEmpty());
        Backend backend(root, audio.filePath("settings.json")); backend.select("star-trek-sounder");
        backend.setValue("sound-directory", audio.path());
        QVERIFY(backend.hostScript().contains("user-audio/sound.WAV"));
        QVERIFY(!backend.hostScript().contains("user-audio/link.wav"));
        QVERIFY(!backend.hostScript().contains("user-audio/large.wav"));
    }
    void themeAndTranslationFallbacks() {
        QTemporaryDir dir; Theme theme(dir.path()); QCOMPARE(theme.accent(), QString("#FFD60A"));
        QFile language(dir.filePath("language")); QVERIFY(language.open(QIODevice::WriteOnly)); language.write("da\n"); language.close();
        Translator translator(language.fileName()); QCOMPARE(translator.translate("Main", "Apply"), QString("Anvend"));
        QVERIFY(translator.translate("Main", "Untranslated").isNull());
    }
    void completePaletteFollowsLightAndDarkChangesWithTheSameAccent() {
        QTemporaryDir dir; QDir(dir.path()).mkpath("theme");
        const auto path = dir.filePath("theme/colors.toml");
        auto write = [&](const QByteArray &data) { QFile file(path); QVERIFY(file.open(QIODevice::WriteOnly)); file.write(data); };
        write("mode = \"light\"\nbackground = \"#eff1f5\"\nforeground = \"#4c4f69\"\naccent = \"#1e66f5\"\n");
        Theme theme(dir.path()); QVERIFY(!theme.dark()); QCOMPARE(theme.background(), QString("#eff1f5"));
        QCOMPARE(theme.foreground(), QString("#4c4f69"));
        write("mode = \"dark\"\nbackground = \"#1e1e2e\"\nforeground = \"#cdd6f4\"\naccent = \"#1e66f5\"\n");
        QTRY_VERIFY(theme.dark()); QCOMPARE(theme.background(), QString("#1e1e2e"));
        QCOMPARE(theme.accent(), QString("#1e66f5")); QCOMPARE(theme.foreground(), QString("#cdd6f4"));
    }
    void realDesktopIsOptInAndOlderSettingsStillLoad() {
        QTemporaryDir dir; Backend backend(root, dir.filePath("settings.json"));
        QVERIFY(!backend.realScreen()); auto old = backend.config(); auto playback = old["playback"].toObject();
        playback.remove("realScreen"); old["playback"] = playback;
        QVERIFY(backend.replaceConfig(old)); QVERIFY(!backend.realScreen());
        backend.setRealScreen(true); QVERIFY(backend.save());
        Backend reload(root, dir.filePath("settings.json")); QVERIFY(reload.realScreen());
    }
};
QTEST_MAIN(BackendTests)
#include "backend_tests.moc"
