import QtQuick
import QtWebEngine

Window {
    width: 640; height: 480; visible: true
    property string audioStatus: ""
    property bool finished: false
    property bool musicOnly: false
    WebEngineView {
        id: view
        anchors.fill: parent
        url: backend.previewUrl
        settings.playbackRequiresUserGesture: false
        userScripts.collection: [{name: "host", injectionPoint: WebEngineScript.DocumentCreation,
            worldId: WebEngineScript.MainWorld, sourceCode: backend.hostScript}]
    }
    Timer {
        interval: 100; running: true; repeat: true
        // Exercise actual Qt decoding through the production catalog/effect API.
        // Random original gags may legitimately stay silent for many seconds.
        onTriggered: view.runJavaScript(`(() => {
            const audio = window.AfterDarkAudio;
            if (!audio) return '{}';
            const cues = audio.catalog();
            if (!window.__offlineProbe && cues.length) {
                const cue = cues.find(cue => !cue.music && cue.duration >= .3) || cues.find(cue => cue.duration >= .3) || cues[0];
                window.__offlineProbe = {cue: cue.id, started: false};
                Promise.resolve(audio[${musicOnly ? "'music'" : "'effect'"}](cue.id, {loop: false, cooldown: 0}))
                    .then(started => { window.__offlineProbe.started = started; });
            }
            return JSON.stringify({...audio.status(), probe: window.__offlineProbe});
        })()`, function(result) {
            audioStatus = result || "";
            if (result) {
                const status = JSON.parse(result)
                if (status.probe?.started && status.active > 0) finished = true
            }
        })
    }
}
