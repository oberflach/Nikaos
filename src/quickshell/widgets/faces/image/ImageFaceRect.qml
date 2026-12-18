import QtQuick
import QtQuick.Layouts
import "../../../reusables"
import "../../../"

Item {
    id: root
    anchors.fill: parent
    clip: true

    property real minWidth: 30
    property real minHeight: 30
    property real maxWidth: 4000
    property real maxHeight: 4000
    property real minAspect: 0.02
    property real maxAspect: 50.0
    property bool isRound: false

    property string imagePath: (typeof model !== "undefined" && model && model.wImagePath) ? model.wImagePath : (parent && parent.wImagePath ? parent.wImagePath : "")
    readonly property bool isVideo: /\.(mp4|mkv|mov|webm)$/i.test(root.imagePath)

    Rectangle {
        anchors.fill: parent
        color: (root.imagePath === "" || (root.isVideo && !videoView.ready)) ? ThemeBackend.surface0 : "transparent"
        clip: true

        BoundedImage {
            id: srcImage
            anchors.fill: parent
            source: root.imagePath !== "" && !root.isVideo ? (root.imagePath.startsWith("file://") ? root.imagePath : "file://" + root.imagePath) : ""
            fillMode: Image.PreserveAspectFit
            asynchronous: true
            cache: true
            smooth: true
            antialiasing: true
            allowAnimation: true
            playing: true
            visible: status === Image.Ready
        }

        // Loaded from its file: QtMultimedia only loads for video widgets.
        Loader {
            id: videoView
            anchors.fill: parent
            active: root.isVideo
            visible: root.isVideo
            source: "WidgetVideo.qml"
            readonly property bool ready: item ? item.ready : false
            onLoaded: {
                item.path = Qt.binding(() => root.isVideo ? root.imagePath : "");
                item.radius = Qt.binding(() => 0);
                item.crop = false;
            }
        }

        Item {
            anchors.fill: parent
            visible: root.isVideo ? !videoView.ready : (root.imagePath === "" || srcImage.status !== Image.Ready)

            Text {
                anchors.centerIn: parent
                text: "󰋩"
                font.family: ThemeBackend.iconFont
                font.pixelSize: Math.max(16, Math.min(root.width, root.height) * 0.35)
                color: ThemeBackend.subtext0
            }
        }
    }
}
