#include <QtTest>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QQuickWindow>
#include <QQuickItem>
#include <QQuickStyle>
#include <QQuickWebEngineProfile>
#include <QtWebEngineQuick/qtwebenginequickglobal.h>
#include <QTemporaryDir>
#include <QWheelEvent>
#include <QJsonDocument>
#include <QElapsedTimer>
#include <QPointingDevice>
#include "backend.h"
#include "playerinput.h"
#include "content.h"
#include "theme.h"
#include "translator.h"

class GuiTests : public QObject {
    Q_OBJECT
    static QQuickItem *findItem(QQuickItem *item, const QString &name) {
        if (item->objectName() == name) return item;
        for (auto child : item->childItems()) if (auto result = findItem(child, name)) return result;
        return nullptr;
    }
private slots:
    void trackpadScrollsImmediatelyInTheFullPanel() {
        const auto root=qEnvironmentVariable("AFTER_DARK_TEST_ROOT"); QTemporaryDir dir;
        Backend backend(root,dir.filePath("settings.json"),nullptr,{"python3",root+"/tests/fake_integration.py","--state",dir.filePath("idle.json")});
        Theme theme(dir.path()); Translator translator(dir.filePath("language")); Content content(root);
        auto profile=QQuickWebEngineProfile::defaultProfile(); profile->installUrlSchemeHandler("afterdark",&content);
        {
            QQmlApplicationEngine engine; engine.rootContext()->setContextProperty("backend",&backend);
            engine.rootContext()->setContextProperty("theme",&theme); engine.rootContext()->setContextProperty("translator",&translator);
            engine.load(QUrl("qrc:/Main.qml")); QVERIFY(!engine.rootObjects().isEmpty());
            auto win=qobject_cast<QQuickWindow *>(engine.rootObjects().first()); QVERIFY(win);
            auto list=win->findChild<QQuickItem *>("module-list"); QVERIFY(list);
            auto preview=win->findChild<QQuickItem *>("module-preview"); QVERIFY(preview);
            QTRY_COMPARE_WITH_TIMEOUT(preview->property("loadProgress").toInt(),100,10000);
            QTest::qWait(300);
            const auto selected=backend.selected(); const auto previewUrl=backend.previewUrl();
            QPointingDevice touchpad("test touchpad",1234,QInputDevice::DeviceType::TouchPad,QPointingDevice::PointerType::Finger,
                QInputDevice::Capability::Position|QInputDevice::Capability::Scroll,2,0);
            ulong timestamp=1000;
            auto wheel=[&](QPoint pixels,QPoint angles,Qt::ScrollPhase phase,const QPointingDevice *device) {
                const QPointF point=list->mapToScene(QPointF(list->width()/2,list->height()/2));
                QWheelEvent event(point,win->mapToGlobal(point.toPoint()),pixels,angles,
                    Qt::NoButton,Qt::NoModifier,phase,false,Qt::MouseEventSynthesizedBySystem,device);
                event.setTimestamp(timestamp); timestamp+=8;
                QCoreApplication::sendEvent(win,&event); QCoreApplication::processEvents();
            };
            // Wayland can identify finger scrolls as the primary mouse device.
            const QList<const QPointingDevice *> devices={&touchpad,QPointingDevice::primaryPointingDevice()};
            for(const auto device : devices) {
                list->setProperty("contentY",1000.0);
                wheel({}, {},Qt::ScrollBegin,device);
                wheel({0,-1},{0,-12},Qt::ScrollUpdate,device);
                QCOMPARE(list->property("contentY").toReal(),1001.0);
                // Wayland carries fractional pixels between events. Zero-pixel
                // frames must not count the alternative angle representation.
                double remainder=0; int total=1;
                for(int i=0;i<120;i++) {
                    const double raw=(i<60 ? -.4 : .2);
                    const int pixel=qRound(raw+remainder); remainder+=raw-pixel; total-=pixel;
                    wheel({i%2,pixel},{0,qRound(raw*12)},Qt::ScrollUpdate,device);
                    QCOMPARE(list->property("contentY").toReal(),1000.0+total);
                    QTest::qWait(8);
                }
                wheel({0,-12},{0,-144},Qt::ScrollMomentum,device); total+=12;
                wheel({}, {},Qt::ScrollEnd,device);
                QTest::qWait(100);
                QCOMPARE(list->property("contentY").toReal(),1000.0+total);
                for(int i=0;i<5;i++) {
                    wheel({}, {},Qt::ScrollBegin,device);
                    wheel({0,-2},{0,-24},Qt::ScrollUpdate,device);
                    wheel({}, {},Qt::ScrollEnd,device); total+=2;
                }
                QCOMPARE(list->property("contentY").toReal(),1000.0+total);
                const qreal maximum=list->property("originY").toReal()+qMax(0.0,list->property("contentHeight").toReal()-list->height());
                list->setProperty("contentY",maximum-1);
                wheel({0,-100},{0,-1200},Qt::ScrollUpdate,device);
                QCOMPARE(list->property("contentY").toReal(),maximum);
                list->setProperty("contentY",list->property("originY"));
                wheel({0,100},{0,1200},Qt::ScrollUpdate,device);
                QCOMPARE(list->property("contentY"),list->property("originY"));
            }
            list->setProperty("contentY",1000.0);
            wheel({}, {0,-120},Qt::NoScrollPhase,QPointingDevice::primaryPointingDevice());
            QVERIFY(list->property("contentY").toReal()>=1050);
            QCOMPARE(backend.selected(),selected); QCOMPARE(backend.previewUrl(),previewUrl);
            QVERIFY(win->grabWindow().save("/tmp/after-dark-trackpad-panel.png"));
        }
        profile->removeUrlSchemeHandler(&content);
    }
    void searchTypingLatency() {
        const auto root=qEnvironmentVariable("AFTER_DARK_TEST_ROOT"); QTemporaryDir dir;
        Backend backend(root,dir.filePath("settings.json"),nullptr,{"python3",root+"/tests/fake_integration.py","--state",dir.filePath("idle.json")});
        Theme theme(dir.path()); Translator translator(dir.filePath("language")); Content content(root);
        auto profile=QQuickWebEngineProfile::defaultProfile(); profile->installUrlSchemeHandler("afterdark",&content);
        {
            QQmlApplicationEngine engine; engine.rootContext()->setContextProperty("backend",&backend);
            engine.rootContext()->setContextProperty("theme",&theme); engine.rootContext()->setContextProperty("translator",&translator);
            engine.load(QUrl("qrc:/Main.qml")); QVERIFY(!engine.rootObjects().isEmpty());
            auto win=qobject_cast<QQuickWindow *>(engine.rootObjects().first()); QVERIFY(win); QTest::qWait(1200);
            auto search=win->findChild<QQuickItem *>("module-search"); QVERIFY(search);
            auto list=win->findChild<QQuickItem *>("module-list"); QVERIFY(list);
            QVERIFY(list->property("model").value<QObject *>()==backend.moduleSearch());
            QSignalSpy resets(backend.moduleSearch(),&QAbstractItemModel::modelReset);
            const auto previewUrl=backend.previewUrl();
            QSignalSpy edits(&backend,&Backend::changed); QElapsedTimer total; total.start(); qint64 worst=0;
            const QStringList queries={"S","St","Sta","Star","Star ","Star T","Star Tr","Star Tre","Star Trek","Mar","Marb","Marbles","","zzzz","a",""};
            for(int repeat=0;repeat<5;repeat++) for(const auto &query:queries) {
                QElapsedTimer key; key.start(); search->setProperty("text",query); QCoreApplication::processEvents(QEventLoop::AllEvents);
                worst=qMax(worst,key.nsecsElapsed());
            }
            qInfo().noquote()<<"SEARCH_BENCH keys=80 total_ms="<<total.elapsed()<<"worst_ms="<<worst/1000000.0;
            QCOMPARE(backend.selected(),QString("toasters")); QCOMPARE(edits.count(),0);
            QCOMPARE(resets.count(),0); QCOMPARE(backend.previewUrl(),previewUrl);
        }
        profile->removeUrlSchemeHandler(&content);
    }
    void remappedKeyStartsTheOriginalStarTrekExam() {
        const auto root=qEnvironmentVariable("AFTER_DARK_TEST_ROOT");
        QTemporaryDir dir; Backend backend(root,dir.filePath("settings.json"));
        backend.select("star-trek-final-exam"); backend.captureInteractionKey(Qt::Key_F10); backend.setInteractionHost(true);
        backend.setAudioOwner(true); backend.setMuted(false); backend.setVolume(0);
        PlayerInput input("F10",true,true,nullptr,0); QSignalSpy dismiss(&input,&PlayerInput::dismissRequested);
        Content content(root); auto profile=QQuickWebEngineProfile::defaultProfile(); profile->installUrlSchemeHandler("afterdark",&content);
        {
            QQmlApplicationEngine engine; engine.rootContext()->setContextProperty("backend",&backend);
            engine.rootContext()->setContextProperty("playerInput",&input);
            engine.load(QUrl::fromLocalFile(root+"/tests/StarTrekProbe.qml")); QVERIFY(!engine.rootObjects().isEmpty());
            auto win=qobject_cast<QQuickWindow *>(engine.rootObjects().first()); QVERIFY(win);
            QTRY_VERIFY_WITH_TIMEOUT(win->property("ready").toBool(),10000);
            QTest::keyClick(win,Qt::Key_F10); QTRY_VERIFY(win->property("interactive").toBool());
            QTest::keyClick(win,Qt::Key_Space);
            QTRY_VERIFY_WITH_TIMEOUT(win->property("answering").toBool(),20000);
            const int answer=win->property("answer").toInt(); QVERIFY(answer>=1 && answer<=4);
            QTest::keyClick(win,Qt::Key(Qt::Key_0+answer)); QTRY_VERIFY(win->property("correct").toBool());
            QTRY_VERIFY(win->property("decoded").toInt()>0);
            QTest::mouseMove(win,QPoint(400,300)); QCOMPARE(dismiss.count(),0);
            QTest::keyClick(win,Qt::Key_Escape); QCOMPARE(dismiss.count(),1);
        }
        profile->removeUrlSchemeHandler(&content);
    }
    void remappedInteractionReachesTheActualTiltControls() {
        const auto root = qEnvironmentVariable("AFTER_DARK_TEST_ROOT");
        QTemporaryDir dir; Backend backend(root, dir.filePath("settings.json"));
        backend.select("marbles-tilt"); backend.captureInteractionKey(Qt::Key_F10); backend.setInteractionHost(true);
        PlayerInput input(backend.interactionKey(), true, true, nullptr, 0);
        QSignalSpy dismiss(&input, &PlayerInput::dismissRequested);
        Content content(root); auto profile = QQuickWebEngineProfile::defaultProfile();
        profile->installUrlSchemeHandler("afterdark", &content);
        {
            QQmlApplicationEngine engine;
            engine.rootContext()->setContextProperty("backend", &backend);
            engine.rootContext()->setContextProperty("playerInput", &input);
            engine.load(QUrl::fromLocalFile(root + "/tests/InteractionProbe.qml"));
            QVERIFY(!engine.rootObjects().isEmpty());
            auto win=qobject_cast<QQuickWindow *>(engine.rootObjects().first()); QVERIFY(win);
            QTRY_VERIFY_WITH_TIMEOUT(win->property("ready").toBool(),10000);
            QTest::keyClick(win,Qt::Key_F10); QTRY_VERIFY(win->property("bridgeActive").toBool());
            QTest::keyClick(win,Qt::Key_Right); QTRY_VERIFY(win->property("gravityX").toReal() > 0.05);
            QTest::mouseMove(win,QPoint(400,300)); QCOMPARE(dismiss.count(),0);
            QTest::keyClick(win,Qt::Key_Escape); QCOMPARE(dismiss.count(),1);
        }
        profile->removeUrlSchemeHandler(&content);
    }
    void originalAudioDecodesOffline() {
        const auto root = qEnvironmentVariable("AFTER_DARK_TEST_ROOT");
        QTemporaryDir dir; Backend backend(root, dir.filePath("settings.json"));
        backend.setMuted(false); backend.setVolume(0); backend.setAudioOwner(true);
        Content content(root); auto profile = QQuickWebEngineProfile::defaultProfile();
        profile->installUrlSchemeHandler("afterdark", &content);
        for (const auto &id : {"hula", "points", "toasters-40", "star-trek-brain-cells", "star-trek-communications", "star-trek-final-frontier", "star-trek-horta", "star-trek-mission", "star-trek-sickbay", "star-trek-sounder", "star-trek-spock", "star-trek-tribbles", "star-trek-ship-panels"}) {
            qInfo().noquote() << "OFFLINE_AUDIO_PROBE" << id;
            backend.select(id);
            if (QString(id)=="star-trek-ship-panels") backend.setValue("redraw-every","10 sec.");
            QQmlApplicationEngine engine;
            engine.setInitialProperties({{"musicOnly", QStringList{"hula", "points", "toasters-40"}.contains(id)}});
            engine.rootContext()->setContextProperty("backend", &backend);
            engine.load(QUrl::fromLocalFile(root + "/tests/AudioProbe.qml"));
            QVERIFY(!engine.rootObjects().isEmpty());
            auto window = engine.rootObjects().first();
            QTRY_VERIFY_WITH_TIMEOUT(window->property("finished").toBool(), 15000);
            auto status = QJsonDocument::fromJson(window->property("audioStatus").toString().toUtf8()).object();
            QVERIFY2(status.value("error").toString().isEmpty(), id);
            QVERIFY2(status.value("probe").toObject().value("started").toBool(), id);
            // A long track may exceed the cache budget and play without being retained.
            QVERIFY2(status.value("active").toInt() > 0, id);
        }
        profile->removeUrlSchemeHandler(&content);
    }
    void originalSlidersDragCommitAndKeepKeyboardFocus() {
        const auto root = qEnvironmentVariable("AFTER_DARK_TEST_ROOT"); QTemporaryDir dir;
        Backend backend(root, dir.filePath("settings.json"), nullptr,
            {"python3", root + "/tests/fake_integration.py", "--state", dir.filePath("idle.json")});
        backend.select("star-trek-brain-cells");
        Theme theme(dir.path()); Translator translator(dir.filePath("language")); Content content(root);
        qApp->installTranslator(&translator);
        auto profile = QQuickWebEngineProfile::defaultProfile(); profile->installUrlSchemeHandler("afterdark", &content);
        {
            QQmlApplicationEngine engine;
            connect(&translator, &Translator::changed, &engine, &QQmlEngine::retranslate);
            engine.rootContext()->setContextProperty("backend", &backend);
            engine.rootContext()->setContextProperty("theme", &theme);
            engine.rootContext()->setContextProperty("translator", &translator);
            engine.load(QUrl("qrc:/Main.qml")); QVERIFY(!engine.rootObjects().isEmpty());
            auto win = qobject_cast<QQuickWindow *>(engine.rootObjects().first()); QVERIFY(win); QTest::qWait(300);
            QPointer<QQuickItem> slider = findItem(win->contentItem(), "option-max-cells-slider"); QVERIFY(slider);
            auto clear = findItem(win->contentItem(), "option-clear-every-slider"); QVERIFY(clear);
            QCOMPARE(slider->property("value").toInt(), 51); QCOMPARE(clear->property("value").toInt(), 14);
            QSignalSpy edits(&backend, &Backend::changed);
            const qreal padding = slider->property("leftPadding").toReal(), width = slider->property("availableWidth").toReal();
            const QPoint start = slider->mapToScene(QPointF(padding + width * .51, slider->height() / 2)).toPoint();
            const QPoint finish = slider->mapToScene(QPointF(padding + width * .75, slider->height() / 2)).toPoint();
            QTest::mousePress(win, Qt::LeftButton, Qt::NoModifier, start);
            QTest::mouseMove(win, finish, 60); QCoreApplication::processEvents();
            QCOMPARE(backend.value("max-cells"), QString("51"));
            QCOMPARE(edits.count(), 0);
            QTest::mouseRelease(win, Qt::LeftButton, Qt::NoModifier, finish);
            QTRY_VERIFY(backend.value("max-cells").toInt() >= 70); QVERIFY(slider);
            slider->forceActiveFocus(); QTest::keyClick(win, Qt::Key_Home); QTRY_COMPARE(backend.value("max-cells"), QString("0"));
            QTest::keyClick(win, Qt::Key_Right); QTRY_COMPARE(backend.value("max-cells"), QString("1"));
            QTest::keyClick(win, Qt::Key_Right); QTRY_COMPARE(backend.value("max-cells"), QString("2"));
            QTest::keyClick(win, Qt::Key_End); QTRY_COMPARE(backend.value("max-cells"), QString("100"));
            backend.setValue("clear-every", "98"); QTRY_COMPARE(clear->property("value").toInt(), 98);
            QTest::qWait(400);
            QVERIFY(win->grabWindow().save("/tmp/after-dark-original-sliders.png"));
            { QFile language(dir.filePath("language")); QVERIFY(language.open(QIODevice::WriteOnly)); language.write("da\n"); }
            QTRY_COMPARE(translator.language(), QString("da"));
            auto description = findItem(win->contentItem(), "option-clear-every-description"); QVERIFY(description);
            QTRY_COMPARE(description->property("text").toString(), QString("9 min 48 sek"));
            QVERIFY(win->grabWindow().save("/tmp/after-dark-original-sliders-da.png"));
            backend.resetModule(); QTRY_COMPARE(slider->property("value").toInt(), 51);
            QTRY_COMPARE(clear->property("value").toInt(), 14); QVERIFY(backend.error().isEmpty());
        }
        profile->removeUrlSchemeHandler(&content);
        qApp->removeTranslator(&translator);
    }
    void searchConfigureApplyAndTranslate() {
        const auto root = qEnvironmentVariable("AFTER_DARK_TEST_ROOT");
        QTemporaryDir dir;
        Backend backend(root, dir.filePath("settings.json"), nullptr,
                        {"python3", root + "/tests/fake_integration.py", "--state", dir.filePath("idle.json")});
        Theme theme(dir.path()); Translator translator(dir.filePath("language"));
        qApp->installTranslator(&translator);
        Content content(root);
        auto profile = QQuickWebEngineProfile::defaultProfile();
        profile->installUrlSchemeHandler("afterdark", &content);
        {
            QQmlApplicationEngine engine;
            connect(&translator, &Translator::changed, &engine, &QQmlEngine::retranslate);
            engine.rootContext()->setContextProperty("backend", &backend);
            engine.rootContext()->setContextProperty("theme", &theme);
            engine.rootContext()->setContextProperty("translator", &translator);
            engine.load(QUrl("qrc:/Main.qml"));
            QVERIFY(!engine.rootObjects().isEmpty());
            auto win = qobject_cast<QQuickWindow *>(engine.rootObjects().first()); QVERIFY(win);
            QTest::qWait(2500);
            QTRY_VERIFY(backend.integrationKnown()); QCOMPARE(backend.idleTimeout(), 150);
            auto toggle = win->findChild<QQuickItem *>("idle-override"); QVERIFY(toggle);
            QTest::mouseClick(win, Qt::LeftButton, Qt::NoModifier, toggle->mapToScene(QPointF(24, 24)).toPoint());
            QTRY_VERIFY(backend.idleOverride());
            auto lockToggle = win->findChild<QQuickItem *>("lock-override"); QVERIFY(lockToggle);
            QTest::mouseClick(win, Qt::LeftButton, Qt::NoModifier, lockToggle->mapToScene(QPointF(24, 24)).toPoint());
            QTRY_VERIFY(backend.lockOverride());
            auto timeout = win->findChild<QQuickItem *>("idle-timeout"); QVERIFY(timeout);
            QCOMPARE(timeout->property("displayText").toString(), QString("2.5"));
            QVERIFY(timeout->width() <= 110); QVERIFY(timeout->height() <= 34);
            timeout->forceActiveFocus();
            QTest::keyClick(win, Qt::Key_A, Qt::ControlModifier);
            QTest::keyClick(win, Qt::Key_5); QTest::keyClick(win, Qt::Key_Return);
            QTRY_COMPARE(backend.idleTimeout(), 300);
            QTest::mouseClick(win, Qt::LeftButton, Qt::NoModifier, timeout->mapToScene(QPointF(timeout->width() - 11, 8)).toPoint());
            QTRY_COMPARE(backend.idleTimeout(), 360);
            QTest::mouseClick(win, Qt::LeftButton, Qt::NoModifier, timeout->mapToScene(QPointF(timeout->width() - 11, 24)).toPoint());
            QTRY_COMPARE(backend.idleTimeout(), 300);
            QTRY_VERIFY(!backend.integrationBusy()); QTest::qWait(600);
            QFile idle(dir.filePath("idle.json")); QVERIFY(idle.open(QIODevice::ReadOnly));
            QCOMPARE(QJsonDocument::fromJson(idle.readAll()).object()["timeout"].toInt(), 300);
            QVERIFY(win->grabWindow().save("/tmp/after-dark-settings-tested.png"));
            auto search = win->findChild<QQuickItem *>("module-search"); QVERIFY(search);
            auto list = win->findChild<QQuickItem *>("module-list"); QVERIFY(list);
            const qreal beforeScroll = list->property("contentY").toReal();
            const auto wheelPoint = list->mapToScene(QPointF(100, 150));
            QWheelEvent wheel(wheelPoint, win->mapToGlobal(wheelPoint.toPoint()), QPoint(), QPoint(0, 120), Qt::NoButton, Qt::NoModifier, Qt::NoScrollPhase, false);
            QCoreApplication::sendEvent(win, &wheel);
            QTest::qWait(200);
            QVERIFY(list->property("contentY").toReal() < beforeScroll - 50);
            search->forceActiveFocus();
            QTest::keyClick(win, 'q'); QVERIFY(win->isVisible());
            QTest::keyClick(win, Qt::Key_A, Qt::ControlModifier);
            for (char key : QByteArray("Marbles")) QTest::keyClick(win, key);
            QTRY_COMPARE(list->property("count").toInt(), 3);
            QTest::mouseClick(win, Qt::LeftButton, Qt::NoModifier, list->mapToScene(QPointF(100, 22)).toPoint());
            QTRY_COMPARE(backend.selected(), QString("marbles"));
            QQuickItem *combo = nullptr;
            QTRY_VERIFY((combo = findItem(win->contentItem(), "option-speed")) != nullptr);
            QTest::qWait(350);
            QVERIFY(win->grabWindow().save("/tmp/after-dark-before-combo.png"));
            combo->forceActiveFocus();
            QTest::mouseClick(win, Qt::LeftButton, Qt::NoModifier, combo->mapToScene(QPointF(100, 25)).toPoint());
            QTest::qWait(250); QTest::keyClick(win, Qt::Key_End); QTest::keyClick(win, Qt::Key_Return);
            QTRY_COMPARE(backend.value("speed"), QString("fast"));
            QTest::qWait(350);
            auto apply = win->findChild<QQuickItem *>("apply"); QVERIFY(apply);
            auto keyButton = win->findChild<QQuickItem *>("interaction-key"); QVERIFY(keyButton);
            QTest::mouseClick(win, Qt::LeftButton, Qt::NoModifier, keyButton->mapToScene(QPointF(45,16)).toPoint());
            QTest::qWait(200); QTest::keyClick(win,Qt::Key_F10);
            QTRY_COMPARE(backend.interactionKey(),QString("F10"));
            QTest::qWait(250);
            auto audio = win->findChild<QQuickItem *>("audio-enabled"); QVERIFY(audio);
            QTest::mouseClick(win, Qt::LeftButton, Qt::NoModifier, audio->mapToScene(QPointF(20, 20)).toPoint());
            QVERIFY(!backend.muted());
            backend.setVolume(0.35);
            QTest::mouseClick(win, Qt::LeftButton, Qt::NoModifier, apply->mapToScene(QPointF(35, 25)).toPoint());
            QTRY_VERIFY(!backend.dirty()); Backend reload(root, dir.filePath("settings.json"));
            QVERIFY(!reload.muted()); QCOMPARE(reload.volume(), 0.35);
            QCOMPARE(reload.selected(), QString("marbles")); QCOMPARE(reload.value("speed"), QString("fast"));
            QFile language(dir.filePath("language")); QVERIFY(language.open(QIODevice::WriteOnly)); language.write("da\n"); language.close();
            QTRY_COMPARE(translator.language(), QString("da"));
            backend.setIdleTimeout(150);
            QTRY_COMPARE(timeout->property("displayText").toString(), QString("2,5"));
            QTest::qWait(750); QVERIFY(win->grabWindow().save("/tmp/after-dark-danish.png"));
            win->close();
        }
        profile->removeUrlSchemeHandler(&content);
        qApp->removeTranslator(&translator);
    }
};

int main(int argc, char **argv) {
    Content::registerScheme(); QtWebEngineQuick::initialize();
    QGuiApplication app(argc, argv); QQuickStyle::setStyle("Material");
    QQuickWebEngineProfile::defaultProfile()->setOffTheRecord(true);
    GuiTests tests; return QTest::qExec(&tests, argc, argv);
}
#include "gui_tests.moc"
