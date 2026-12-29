import QtQuick
import qs.sdk

PluginMain {
    id: root

    Ipc {
        function open() {
            root.plugin.exec(["sh", "-c", "exec python3 \"${XDG_DATA_HOME:-$HOME/.local/share}/nika-mode/engine.py\" open"]);
        }
    }
}
