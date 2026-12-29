pragma Singleton
import QtQuick
import Quickshell

// Empty stand-in: the mode that provides this is off.
Singleton {
    readonly property bool enabled: false
    readonly property bool always: false
    readonly property bool isTabletMode: false
}
