import QtQuick
import "../"
import "../reusables"

// Local (Nikaos): extra buttons on a wallpaper card, shared by the classic,
// grid and gallery picker styles.
//  - local wallpaper: add to / remove from the slideshow, delete the file
//  - search result: source badge (motionbgs / moewalls), add to the library
Item {
    id: actions
    required property var host
    property string fileName: ""
    property string fileUrl: ""
    property string posterUrl: ""
    property bool isVideo: false
    property bool shown: false
    property real buttonSize: host.s(30)
    // Counter-skew applied to each control (the classic cards are skewed).
    property real skew: 0

    readonly property bool isSearch: host.currentFilter === "Search"
    readonly property string filePath: fileUrl !== "" ? decodeURIComponent(fileUrl.replace("file://", "")) : ""
    readonly property string posterPath: posterUrl !== "" ? decodeURIComponent(posterUrl.replace("file://", "")) : ""
    readonly property bool inSlideshow: host.isPathInSlideshow(filePath)
    readonly property string source: isSearch ? host.getSearchSource(fileName) : ""
    readonly property bool saved: isSearch && host.isSearchResultSaved(fileName)
    readonly property bool saving: host.isAddingToLibrary && host.libraryAddingName === fileName

    opacity: shown && !host.isApplying ? 1.0 : 0.0
    visible: opacity > 0.01
    Behavior on opacity { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }

    // Slideshow toggle (top right, local wallpapers).
    IconButton {
        visible: !actions.isSearch
        anchors.top: parent.top
        anchors.right: deleteBtn.left
        anchors.rightMargin: actions.host.s(6)
        size: actions.buttonSize
        cornerRadius: actions.host.s(9)
        iconFontSize: actions.host.s(15)
        buttonIcon: actions.inSlideshow ? "✓" : "+"
        textColor: actions.inSlideshow ? ThemeBackend.green : ThemeBackend.text
        accentColor: Qt.rgba(ThemeBackend.surface0.r, ThemeBackend.surface0.g, ThemeBackend.surface0.b, 0.75)
        onClicked: actions.host.toggleSlideshowItem(actions.filePath, actions.isVideo, actions.posterPath)
        transform: Matrix4x4 { property real k: -actions.skew; matrix: Qt.matrix4x4(1, k, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1) }
    }

    // Delete from disk (top right, local wallpapers).
    DeleteButton {
        id: deleteBtn
        visible: !actions.isSearch
        anchors.top: parent.top
        anchors.right: parent.right
        size: actions.buttonSize
        cornerRadius: actions.host.s(9)
        iconFontSize: actions.host.s(14)
        accentColor: Qt.rgba(ThemeBackend.surface0.r, ThemeBackend.surface0.g, ThemeBackend.surface0.b, 0.75)
        onClicked: actions.host.deleteWallpaperFile(actions.fileName, actions.fileUrl, actions.isVideo, actions.posterUrl)
        transform: Matrix4x4 { property real k: -actions.skew; matrix: Qt.matrix4x4(1, k, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1) }
    }

    // Save a search result into photo/ or video/ (bottom centre).
    IconButton {
        visible: actions.isSearch
        anchors.bottom: parent.bottom
        anchors.horizontalCenter: parent.horizontalCenter
        size: actions.buttonSize
        cornerRadius: actions.host.s(9)
        iconFontSize: actions.host.s(15)
        buttonIcon: actions.saved ? "✓" : (actions.saving ? "…" : "↓")
        textColor: actions.saved ? ThemeBackend.green : ThemeBackend.text
        accentColor: Qt.rgba(ThemeBackend.surface0.r, ThemeBackend.surface0.g, ThemeBackend.surface0.b, 0.75)
        enabled: !actions.saved && !actions.saving
        onClicked: actions.host.addSearchResultToLibrary(actions.fileName)
        transform: Matrix4x4 { property real k: -actions.skew; matrix: Qt.matrix4x4(1, k, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1) }
    }

    // Where a search result comes from (bottom left).
    Rectangle {
        visible: actions.host.sourceBadgeLabel(actions.source) !== ""
        anchors.bottom: parent.bottom
        anchors.left: parent.left
        width: badgeText.implicitWidth + actions.host.s(10)
        height: actions.host.s(18)
        radius: actions.host.s(5)
        color: Qt.rgba(0, 0, 0, 0.55)
        border.width: actions.host.s(1)
        border.color: actions.host.sourceBadgeColor(actions.source)
        transform: Matrix4x4 { property real k: -actions.skew; matrix: Qt.matrix4x4(1, k, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1) }

        Text {
            id: badgeText
            anchors.centerIn: parent
            text: actions.host.sourceBadgeLabel(actions.source)
            color: actions.host.sourceBadgeColor(actions.source)
            font.pixelSize: actions.host.s(10)
            font.bold: true
        }
    }
}
