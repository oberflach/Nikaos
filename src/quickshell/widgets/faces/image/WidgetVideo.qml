import QtQuick
import QtQuick.Effects
import QtMultimedia
import "../../../"

// Video shown by the image widget when its file is a video: looped, muted,
// clipped to the widget's corners. It pauses during game mode and with the
// "Static wallpapers" performance setting, like video wallpapers.
Item {
    id: root
    property string path: ""
    property real radius: 0
    property bool crop: false
    readonly property bool ready: player.mediaStatus === MediaPlayer.LoadedMedia
                                  || player.mediaStatus === MediaPlayer.BufferedMedia
                                  || player.mediaStatus === MediaPlayer.BufferingMedia
                                  || player.mediaStatus === MediaPlayer.EndOfMedia
    readonly property bool shouldPlay: root.visible && !GameMode.active && !Wallpaper.staticWallpapers

    MediaPlayer {
        id: player
        source: root.path === "" ? "" : (root.path.startsWith("file://") ? root.path : "file://" + root.path)
        videoOutput: output
        audioOutput: null
        loops: MediaPlayer.Infinite
        onMediaStatusChanged: root.sync()
    }

    function sync() {
        if (!root.ready) return;
        if (root.shouldPlay) player.play(); else player.pause();
    }
    onShouldPlayChanged: sync()

    Item {
        id: frame
        anchors.fill: parent
        layer.enabled: root.radius > 0
        layer.smooth: true
        layer.effect: MultiEffect {
            maskEnabled: true
            maskSource: mask
            autoPaddingEnabled: false
        }

        VideoOutput {
            id: output
            anchors.fill: parent
            fillMode: root.crop ? VideoOutput.PreserveAspectCrop : VideoOutput.PreserveAspectFit
        }
    }

    Item {
        id: mask
        anchors.fill: parent
        visible: false
        layer.enabled: true
        layer.smooth: true
        Rectangle {
            anchors.fill: parent
            radius: root.radius
            color: "white"
            antialiasing: true
        }
    }
}
