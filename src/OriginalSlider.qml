import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

RowLayout {
    id: control
    required property var field
    property alias value: slider.value
    property bool synchronizing: false
    spacing: 12
    function sync() {
        if (!field || !slider || slider.pressed) return
        synchronizing = true
        slider.value = Number(backend.value(field.name))
        synchronizing = false
    }
    function commit() {
        const value = Math.round(slider.value).toString()
        if (!synchronizing && value !== backend.value(field.name)) backend.setValue(field.name, value)
    }
    Component.onCompleted: sync()
    onFieldChanged: sync()
    Connections {
        target: backend
        function onChanged() { control.sync() }
    }
    Slider {
        id: slider
        objectName: control.objectName + "-slider"
        Layout.fillWidth: true
        Layout.preferredHeight: 32
        from: control.field.minimum
        to: control.field.maximum
        stepSize: control.field.step
        snapMode: Slider.SnapAlways
        live: false
        focusPolicy: Qt.StrongFocus
        Accessible.name: qsTr(control.field.label)
        Accessible.description: description.text
        ToolTip.visible: hovered
        ToolTip.text: qsTr("%1 – %2").arg(qsTr(control.field.annotations[0].label)).arg(qsTr(control.field.annotations[control.field.annotations.length - 1].label))
        onMoved: if (!pressed) control.commit()
        onPressedChanged: if (!pressed) Qt.callLater(control.commit)
        Keys.onPressed: event => {
            if (event.key === Qt.Key_Home || event.key === Qt.Key_End) {
                value = event.key === Qt.Key_Home ? from : to
                control.commit()
                event.accepted = true
            } else event.accepted = false
        }
    }
    Label {
        id: description
        objectName: control.objectName + "-description"
        Layout.preferredWidth: 140
        horizontalAlignment: Text.AlignRight
        text: {
            const language = translator.language
            return backend.rangeDescription(control.field.name, Math.round(slider.pressed ? slider.from + slider.position * (slider.to - slider.from) : slider.value).toString())
        }
        color: theme.foreground
    }
}
