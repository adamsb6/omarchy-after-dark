import QtQuick
import QtQuick.Controls

ListView {
    id: view
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    flickableDirection: Flickable.VerticalFlick
    reuseItems: true
    cacheBuffer: Math.max(0, height)
    WheelHandler {
        target: null
        acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
        onWheel: event => {
            // Apply finger movement immediately, as Omarchy's menu does. Flickable's
            // drag threshold and wheel animation otherwise swallow short gestures.
            // A phased zero-pixel packet is still a touchpad packet: Wayland carries
            // fractional pixels forward, so falling back to angles would count twice.
            const phased = event.phase !== Qt.NoScrollPhase
            const delta = phased || event.pixelDelta.y !== 0
                ? event.pixelDelta.y
                : event.angleDelta.y / 120 * Qt.styleHints.wheelScrollLines * 54
            view.cancelFlick()
            const bottom = view.originY + Math.max(0, view.contentHeight - view.height)
            view.contentY = Math.max(view.originY, Math.min(bottom, view.contentY - delta))
            event.accepted = true
        }
    }
    ScrollBar.vertical: ScrollBar {
        policy: ScrollBar.AlwaysOn
        minimumSize: 0.08
        width: 14
    }
}
