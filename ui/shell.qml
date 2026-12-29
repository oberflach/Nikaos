//@ pragma ShellId nika-mode
// The modes application runs apart from the shell, so it survives a broken mode.
// It follows the shell's own look: palette, font and corner radius.
import QtQuick
import Quickshell
import Quickshell.Io

ShellRoot {
    id: root

    property var info: ({ modes: [], report: "", applying: "", chat: [], key: "general", current: "",
                          history: [], models: [], model: "", busy: "", ai: "", available: [], focus: [] })
    property var modal: null                 // { kind: "new" | "delete", id, title }
    property string panel: ""                // "", "history" or "models"
    property var colors: ({ base: "#140d08", mantle: "#221a15", surface0: "#261e18", surface1: "#312822",
                            surface2: "#3c332d", text: "#f0dfd6", subtext0: "#d6c3b7", subtext1: "#9f8d83",
                            blue: "#ffb783", red: "#ffb4ab" })
    property string fontFamily: "Adwaita Mono"
    property int radius: 16
    property string current: "general"       // conversation shown
    property var expected: ({})              // switches clicked, not applied yet
    property string lastStatus: ""
    property real lastFocus: -1
    readonly property var currentMode: info.modes.find(m => m.id === current) || null
    readonly property string defaultModel: "Modèle par défaut" + (info.default ? " (" + info.default + ")" : "")
    readonly property var voice: info.voice || { phase: "", ready: false, live: "", text: "", stamp: 0, send: "", key: "" }
    property real heard: -1                  // stamp of the last dictation written
    readonly property bool working: info.busy === current + " " + info.current
    readonly property string home: Quickshell.env("HOME")
    readonly property string engine: Quickshell.shellDir + "/../engine.py"
    readonly property var icons: ({ "superg": "󰖲", "fonds-ecran": "󰸉", "tactile": "󰓶", "verrouillage": "󰌾",
                                    "barre-widgets": "󰜬", "aide-raccourcis": "󰌌", "reglages": "󰒓" })

    function run(args) { Quickshell.execDetached(["python3", engine].concat(args)); soon.restart() }
    function refresh() { statusProc.running = true }
    signal dictated(var said)
    signal speaking(string live)
    function isOn(m) { return expected[m.id] !== undefined ? expected[m.id] : m.on }
    function toggle(m) {
        const next = Object.assign({}, expected)
        next[m.id] = !isOn(m)
        expected = next
        run([next[m.id] ? "enable" : "disable", m.id])
    }
    onCurrentChanged: { lastStatus = ""; panel = ""; modal = null; refresh() }

    FileView {
        path: root.home + "/.local/state/serpantinum/qs_colors.json"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: { try { root.colors = JSON.parse(text()) } catch (e) {} }
    }
    FileView {
        path: root.home + "/.config/serpantinum/settings.json"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: {
            try {
                const theme = JSON.parse(text()).theme || {}
                if (theme.fontFamily) root.fontFamily = theme.fontFamily
                if (theme.borderRadius !== undefined) root.radius = theme.borderRadius
            } catch (e) {}
        }
    }
    Process {
        id: statusProc
        command: ["python3", root.engine, "status", root.current]
        stdout: StdioCollector {
            onStreamFinished: {
                if (text === root.lastStatus) return
                let next
                try { next = JSON.parse(text) } catch (e) { return }
                if (next.key !== root.current) return
                root.lastStatus = text
                // Forget a click once the engine agrees with it, or refused it.
                const kept = {}
                for (const m of next.modes)
                    if (root.expected[m.id] !== undefined && root.expected[m.id] !== m.on
                        && !m.broken && next.report === "") kept[m.id] = root.expected[m.id]
                root.expected = kept
                root.info = next
                const said = next.voice.stamp
                if (root.heard >= 0 && said > root.heard) root.dictated(next.voice)
                else if (next.voice.phase !== "") root.speaking(next.voice.live)
                root.heard = said
                const stamp = next.focus.length === 2 ? next.focus[1] : 0
                if (root.lastFocus >= 0 && stamp > root.lastFocus) root.current = next.focus[0]
                root.lastFocus = stamp
            }
        }
    }
    Timer {
        interval: root.voice.phase !== "" ? 200 : root.info.busy || Object.keys(root.expected).length ? 350 : 1500
        repeat: true; triggeredOnStart: true; running: page.visible
        onTriggered: root.refresh()
    }
    Timer { id: soon; interval: 250; onTriggered: root.refresh() }

    component Label: Text {
        color: root.colors.text
        font.family: root.fontFamily
        font.pixelSize: 13
    }
    component Dim: Label { color: root.colors.subtext1; font.pixelSize: 11 }

    component Switcher: Rectangle {
        id: sw
        property bool on: false
        signal clicked()
        implicitWidth: 40; implicitHeight: 22; radius: 11
        color: on ? root.colors.blue : root.colors.surface2
        Behavior on color { ColorAnimation { duration: 150 } }
        Rectangle {
            width: 16; height: 16; radius: 8; y: 3
            x: sw.on ? 21 : 3
            color: sw.on ? root.colors.base : root.colors.subtext0
            Behavior on x { NumberAnimation { duration: 180; easing.type: Easing.OutQuint } }
        }
        MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: sw.clicked() }
    }

    component Pill: Rectangle {
        id: pill
        property alias label: t.text
        property bool strong: false
        property color accent: root.colors.blue
        signal clicked()
        implicitWidth: t.implicitWidth + 24; implicitHeight: 28
        radius: Math.min(height / 2, root.radius)
        color: strong ? accent : area.containsMouse ? root.colors.surface1 : root.colors.surface0
        Behavior on color { ColorAnimation { duration: 120 } }
        Label { id: t; anchors.centerIn: parent; font.pixelSize: 12
            color: pill.strong ? root.colors.base : root.colors.text }
        MouseArea { id: area; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: pill.clicked() }
    }

    component Entry: Rectangle {
        id: entry
        property string glyph: ""
        property string title: ""
        property string key: ""
        property var mode: null
        height: 42; radius: Math.min(21, root.radius)
        color: root.current === key ? root.colors.surface1 : hover.containsMouse ? root.colors.surface0 : "transparent"
        Behavior on color { ColorAnimation { duration: 120 } }
        MouseArea { id: hover; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.current = entry.key }
        Label { id: icon; x: 14; anchors.verticalCenter: parent.verticalCenter; text: entry.glyph
            font.family: "Iosevka Nerd Font"; font.pixelSize: 17
            color: entry.mode && entry.mode.broken ? root.colors.red : root.current === entry.key ? root.colors.blue : root.colors.subtext0 }
        Label {
            anchors { left: icon.right; leftMargin: 12; right: parent.right; rightMargin: entry.mode ? 60 : 8; verticalCenter: parent.verticalCenter }
            text: entry.title; elide: Text.ElideRight
            color: entry.mode && !root.isOn(entry.mode) ? root.colors.subtext1 : root.colors.text
        }
        Switcher {
            visible: entry.mode !== null && !entry.mode.broken && !entry.mode.empty
            anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
            on: entry.mode !== null && root.isOn(entry.mode)
            opacity: entry.mode && root.expected[entry.mode.id] !== undefined ? 0.55 : 1
            onClicked: root.toggle(entry.mode)
        }
    }

    function send() {
        const text = input.text.trim()
        if (text === "" || info.busy !== "") return
        run(["ask", current, text]); input.text = ""
    }

    FloatingWindow {
        id: page
        visible: false
        title: "Nika Mode"
        implicitWidth: 1100; implicitHeight: 720
        color: root.colors.base
        onVisibleChanged: if (visible) input.forceActiveFocus(); else if (root.voice.phase !== "") root.run(["voice-cancel"])
        property string typed: ""      // what was in the box before speaking
        property bool dictating: false
        function write(said) {
            input.text = typed === "" ? said : said === "" ? typed : typed.replace(/\s*$/, " ") + said
            input.cursorPosition = input.length
        }
        Connections {
            target: root
            function onSpeaking(live) {
                if (!page.dictating) { page.typed = input.text; page.dictating = true }
                if (live !== "") page.write(live)
            }
            function onDictated(said) {
                if (!page.dictating) page.typed = input.text
                page.dictating = false
                page.write(said.text)
                input.forceActiveFocus()
                if (said.send === "yes" && said.key === root.current) root.send()
            }
        }

        // ---- sidebar, like the settings window
        Rectangle {
            id: side
            anchors { left: parent.left; top: parent.top; bottom: parent.bottom }
            width: 300; color: root.colors.mantle

            Label { id: heading; x: 22; y: 20; text: "Nika Mode"; font.pixelSize: 17; font.bold: true }
            Entry {
                id: general
                anchors { top: heading.bottom; topMargin: 16; left: parent.left; right: parent.right; margins: 10 }
                glyph: "󰭹"; title: "Général"; key: "general"
            }
            Rectangle { id: rule; anchors { top: general.bottom; topMargin: 8; left: parent.left; right: parent.right; leftMargin: 22; rightMargin: 22 }
                height: 1; color: root.colors.surface1 }
            Column {
                id: adder
                anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 16 }
                spacing: 6
                Row {
                    spacing: 6
                    Pill { label: "󰐕  Ajouter un mode"; strong: true; onClicked: root.run(["choose-mode"]) }
                    Pill { label: "󰆒  Coller"; onClicked: root.run(["read-mode"]) }
                }
                Dim { width: parent.width; wrapMode: Text.Wrap; text: "Tu peux aussi glisser son fichier dans la fenêtre." }
            }
            ListView {
                anchors { top: rule.bottom; topMargin: 8; bottom: adder.top; bottomMargin: 8; left: parent.left; right: parent.right; leftMargin: 10; rightMargin: 10 }
                clip: true; spacing: 2; boundsBehavior: Flickable.StopAtBounds
                model: root.info.modes
                delegate: Entry {
                    required property var modelData
                    width: ListView.view.width
                    glyph: root.icons[modelData.id] || "󰐱"
                    title: modelData.name; key: modelData.id; mode: modelData
                }
            }
        }

        // ---- the conversation of the selected entry
        Item {
            anchors { left: side.right; right: parent.right; top: parent.top; bottom: parent.bottom; leftMargin: 28; rightMargin: 28 }

            Column {
                id: header
                anchors { top: parent.top; topMargin: 20; left: parent.left; right: parent.right }
                spacing: 8
                Label { width: parent.width - (share.visible ? share.width + 12 : 0); elide: Text.ElideRight
                    height: Math.max(implicitHeight, 28); verticalAlignment: Text.AlignVCenter
                    text: root.currentMode ? root.currentMode.name : "Conversation générale"; font.pixelSize: 17; font.bold: true }
                Flow {
                        width: parent.width; spacing: 6
                        Repeater {
                            model: root.info.available
                            Pill {
                                required property string modelData
                                label: modelData === "claude" ? "Claude" : "Codex"
                                strong: root.info.ai === modelData
                                onClicked: root.run(["ai", modelData])
                            }
                        }
                        Pill {
                            visible: root.info.models.length > 0
                            label: "󰚩  " + (root.info.model ? (root.info.models.find(m => m.id === root.info.model) || { name: root.info.model }).name
                                                    : root.defaultModel)
                            strong: root.panel === "models"
                            onClicked: root.panel = root.panel === "models" ? "" : "models"
                        }
                        Pill {
                            visible: root.currentMode !== null
                            label: "󰋚  Historique (" + root.info.history.length + ")"
                            strong: root.panel === "history"
                            onClicked: root.panel = root.panel === "history" ? "" : "history"
                        }
                        Pill { visible: root.currentMode !== null; label: "󰐕  Nouvelle"; onClicked: root.modal = { kind: "new" } }
                        Pill {
                            visible: root.currentMode === null && root.info.chat.length > 0 && root.info.busy === ""
                            label: "󰑓  Recommencer"
                            onClicked: root.run(["new-chat", "general"])
                        }
                        Pill {
                            visible: !!(root.currentMode && !root.isOn(root.currentMode))
                            label: "󰆴  Supprimer le mode"
                            onClicked: root.modal = { kind: "delete-mode", title: root.currentMode.name }
                        }
                }
                Dim {
                    width: parent.width; wrapMode: Text.Wrap
                    text: !root.currentMode ? "Pour démarrer : décris ce que tu veux, et la nouveauté aura aussitôt sa propre page."
                        : (root.currentMode.check ? "À vérifier, l'original a changé. " : "") + root.currentMode.description
                }
                Label {
                    visible: !!(root.currentMode && root.currentMode.missing && root.currentMode.missing.length)
                    width: parent.width; wrapMode: Text.Wrap; color: root.colors.red
                    text: visible ? "Il manque sur ce PC : " + root.currentMode.missing.join(", ") : ""
                }
                Pill {
                    visible: !!(root.currentMode && !root.currentMode.empty && !root.currentMode.broken && root.info.busy === "")
                    label: "Adapter à mon PC"; onClicked: root.run(["adapt", root.current])
                }
                Label {
                    visible: !!(root.currentMode && root.currentMode.broken)
                    width: parent.width; wrapMode: Text.Wrap; color: root.colors.red
                    text: root.currentMode ? "Incompatible : " + root.currentMode.broken : ""
                }
                Pill {
                    visible: !!(root.currentMode && root.currentMode.broken)
                    label: "Réparer avec l'IA"; strong: true; accent: root.colors.red; onClicked: root.run(["repair", root.current])
                }
                Label { visible: root.info.report !== ""; width: parent.width; wrapMode: Text.Wrap; color: root.colors.red; text: root.info.report }
                Rectangle { width: parent.width; height: 1; color: root.colors.surface1 }
            }

            Pill {
                id: share
                anchors { top: header.top; right: parent.right }
                visible: !!(root.currentMode && !root.currentMode.empty)
                label: "󰆏  Copier le mode"
                onClicked: root.run(["copy-mode", root.current])
            }

            ListView {
                id: log
                anchors { top: header.bottom; topMargin: 12; bottom: box.top; bottomMargin: 12; left: parent.left; right: parent.right }
                clip: true; spacing: 4; boundsBehavior: Flickable.StopAtBounds
                model: root.info.chat
                onCountChanged: Qt.callLater(positionViewAtEnd)
                delegate: Item {
                    id: line
                    required property var modelData
                    required property int index
                    readonly property string role: modelData.role
                    readonly property int gap: role === "me" && index > 0 ? 14 : 0
                    width: log.width
                    height: msg.implicitHeight + gap + 2
                    Label {
                        y: line.gap
                        visible: line.role !== "ai"
                        text: line.role === "me" ? "❯" : line.role === "step" ? "·" : "!"
                        font.bold: true
                        color: line.role === "me" ? root.colors.blue : line.role === "error" ? root.colors.red : root.colors.subtext1
                    }
                    TextEdit {
                        id: msg
                        anchors { left: parent.left; right: parent.right; leftMargin: 20 }
                        y: line.gap
                        readOnly: true; selectByMouse: true; wrapMode: TextEdit.Wrap
                        textFormat: line.role === "ai" ? TextEdit.MarkdownText : TextEdit.PlainText
                        text: line.modelData.text
                        font.family: root.fontFamily; font.pixelSize: line.role === "step" ? 11 : 13
                        selectionColor: root.colors.blue; selectedTextColor: root.colors.base
                        color: line.role === "me" ? root.colors.blue : line.role === "error" ? root.colors.red
                             : line.role === "step" ? root.colors.subtext1 : root.colors.text
                    }
                }
                footer: Item {
                    width: log.width; height: root.working ? 24 : 0
                    Dim { x: 20; anchors.bottom: parent.bottom; visible: parent.height > 0; text: "l'IA travaille…" }
                }
                Dim {
                    visible: log.count === 0; anchors.centerIn: parent; width: parent.width - 80
                    horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; font.pixelSize: 12
                    text: (root.currentMode ? "Demande un changement ou une réparation de ce mode, ou un nouveau mode à partir de lui."
                        : "Décris la nouveauté que tu veux.\nUne simple question reçoit sa réponse ici.") + "\nL'IA ne modifie que les dossiers des modes."
                }
            }

            Rectangle {
                id: box
                anchors { left: parent.left; right: parent.right; bottom: parent.bottom; bottomMargin: 18 }
                height: Math.min(150, Math.max(44, input.implicitHeight + 24))
                radius: Math.min(22, root.radius); color: root.colors.surface0
                border.width: 1; border.color: input.activeFocus ? root.colors.blue : "transparent"
                Label { x: 16; anchors.verticalCenter: parent.verticalCenter; text: "❯"; color: root.colors.blue; font.bold: true }
                TextEdit {
                    id: input
                    anchors { fill: parent; leftMargin: 36; rightMargin: mic.width + 16; topMargin: 13; bottomMargin: 11 }
                    wrapMode: TextEdit.Wrap; clip: true
                    font.family: root.fontFamily; font.pixelSize: 13; color: root.colors.text
                    Keys.onReturnPressed: (e) => { if (e.modifiers & Qt.ShiftModifier) e.accepted = false; else if (root.voice.phase !== "") root.run(["voice-send"]); else root.send() }
                    readOnly: root.voice.phase === "recording" || root.voice.phase === "working"
                }
                Pill {
                    id: mic
                    anchors { right: parent.right; rightMargin: 8; bottom: parent.bottom; bottomMargin: 8 }
                    accent: root.colors.red
                    strong: root.voice.phase === "recording"
                    label: root.voice.phase === "recording" ? "󰓛  Arrêter  " + Math.floor((root.voice.seconds || 0) / 60) + ":"
                               + String((root.voice.seconds || 0) % 60).padStart(2, "0") + "  "
                               + "▮".repeat(Math.min(6, Math.ceil(Math.sqrt(root.voice.level || 0) * 7))).padEnd(6, "▯") : root.voice.phase === "working" ? "󰔟  Je relis…"
                         : root.voice.phase === "installing" ? "󰔟  Installation…"
                         : root.voice.ready ? "󰍬" : "󰍬  Installer le micro"
                    onClicked: if (root.voice.phase !== "working" && root.voice.phase !== "installing") root.run(["voice", root.current])
                }
                Dim {
                    visible: input.text === ""; x: 36; anchors.verticalCenter: parent.verticalCenter; font.pixelSize: 13
                    text: root.info.busy === "" ? "Écris ta demande, puis Entrée"
                        : root.working ? "L'IA travaille…" : "L'IA travaille dans une autre conversation…"
                }
            }
        }
    }

    Item {
        id: overlay
        parent: page.contentItem
        anchors.fill: parent
        z: 10

        // list of models, or of past conversations
        MouseArea { anchors.fill: parent; visible: root.panel !== ""; onClicked: root.panel = "" }
        Rectangle {
            visible: root.panel !== ""
            anchors { top: parent.top; right: parent.right; topMargin: 86; rightMargin: 28 }
            width: root.panel === "history" ? 420 : 300
            height: Math.min(parent.height - 140, list.contentHeight + (other.visible ? 62 : 16))
            radius: Math.min(20, root.radius); color: root.colors.mantle
            border.width: 1; border.color: root.colors.surface2
            MouseArea { anchors.fill: parent }
            ListView {
                id: list
                anchors { fill: parent; margins: 8; bottomMargin: other.visible ? 54 : 8 }
                clip: true; spacing: 2; boundsBehavior: Flickable.StopAtBounds
                model: root.panel === "history" ? root.info.history
                     : root.panel === "models" ? [{ id: "", name: root.defaultModel }].concat(root.info.models) : []
                delegate: Rectangle {
                    id: choice
                    required property var modelData
                    readonly property bool past: root.panel === "history"
                    readonly property bool chosen: past ? modelData.id === root.info.current : modelData.id === root.info.model
                    width: ListView.view.width; height: past ? 50 : 34; radius: 12
                    color: chosen ? root.colors.surface1 : over.containsMouse ? root.colors.surface0 : "transparent"
                    MouseArea {
                        id: over; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: {
                            root.run(choice.past ? ["select-chat", root.current, choice.modelData.id]
                                                 : ["model", root.info.ai, choice.modelData.id])
                            root.panel = ""
                        }
                    }
                    Column {
                        anchors { left: parent.left; right: bin.visible ? bin.left : parent.right; leftMargin: 12; rightMargin: 8; verticalCenter: parent.verticalCenter }
                        spacing: 2
                        Label { width: parent.width; elide: Text.ElideRight; font.pixelSize: 12
                            text: choice.past ? choice.modelData.title : choice.modelData.name }
                        Dim { visible: choice.past; text: choice.past ? choice.modelData.when + " · " + choice.modelData.count + " messages" : "" }
                    }
                    Pill {
                        id: bin
                        visible: choice.past
                        anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
                        label: "󰆴"
                        onClicked: { root.modal = { kind: "delete", id: choice.modelData.id, title: choice.modelData.title }; root.panel = "" }
                    }
                }
            }
            Rectangle {
                id: other
                visible: root.panel === "models"
                anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 8 }
                height: 38; radius: 12; color: root.colors.surface0
                TextInput {
                    id: custom
                    anchors { fill: parent; leftMargin: 12; rightMargin: 12 }
                    verticalAlignment: TextInput.AlignVCenter; clip: true
                    font.family: root.fontFamily; font.pixelSize: 12; color: root.colors.text
                    onAccepted: { if (text.trim()) root.run(["model", root.info.ai, text.trim()]); text = ""; root.panel = "" }
                }
                Dim { x: 12; anchors.verticalCenter: parent.verticalCenter; visible: custom.text === ""; text: "Autre nom de modèle, puis Entrée" }
            }
        }

        // what just happened: copied, added, refused
        Rectangle {
            visible: !!root.info.notice
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 90 }
            width: Math.min(parent.width - 60, said.implicitWidth + 40); height: said.implicitHeight + 24
            radius: Math.min(20, root.radius); color: root.colors.blue
            Label { id: said; anchors.centerIn: parent; width: Math.min(implicitWidth, page.width - 100)
                wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter; textFormat: Text.PlainText
                color: root.colors.base; font.bold: true; text: root.info.notice || "" }
        }

        // a mode file dragged onto the window
        DropArea {
            id: drop
            anchors.fill: parent
            onDropped: (d) => { if (d.hasUrls) { root.run(["read-mode", d.urls[0].toString()]); d.accept() } }
        }
        Rectangle {
            visible: drop.containsDrag
            anchors { fill: parent; margins: 10 }
            radius: Math.min(24, root.radius); color: "#c0000000"
            border.width: 2; border.color: root.colors.blue
            Label { anchors.centerIn: parent; text: "Lâche le mode ici"; font.pixelSize: 17 }
        }

        // someone else's mode is shown before it is added
        Rectangle {
            visible: !!root.info.incoming
            anchors.fill: parent; color: "#c0000000"
            MouseArea { anchors.fill: parent; hoverEnabled: true }
            Rectangle {
                anchors.centerIn: parent
                width: 500; height: arrival.implicitHeight + 48
                radius: Math.min(24, root.radius); color: root.colors.mantle
                border.width: 1; border.color: root.colors.surface2
                Column {
                    id: arrival
                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 24 }
                    spacing: 14
                    Label { width: parent.width; wrapMode: Text.Wrap; font.pixelSize: 17; font.bold: true
                        textFormat: Text.PlainText
                        text: root.info.incoming ? "Ajouter « " + root.info.incoming.name + " » ?" : "" }
                    Label { width: parent.width; wrapMode: Text.Wrap; textFormat: Text.PlainText
                        text: root.info.incoming ? root.info.incoming.description : "" }
                    Dim { width: parent.width; wrapMode: Text.Wrap; textFormat: Text.PlainText
                        text: root.info.incoming ? root.info.incoming.files.length + " fichiers : "
                            + root.info.incoming.files.slice(0, 8).join(", ")
                            + (root.info.incoming.files.length > 8 ? "…" : "") : "" }
                    Label { width: parent.width; wrapMode: Text.Wrap; color: root.colors.red
                        text: "Un mode est un programme : une fois activé, il peut tout faire sur ton PC. Ajoute seulement ceux de personnes en qui tu as confiance." }
                    Row {
                        anchors.right: parent.right; spacing: 8
                        Pill { label: "Annuler"; onClicked: root.run(["forget-mode"]) }
                        Pill { label: "Ajouter (désactivé)"; strong: true; onClicked: root.run(["add-mode"]) }
                    }
                }
            }
        }

        // confirmations
        Rectangle {
            id: veil
            readonly property bool danger: root.modal !== null && root.modal.kind !== "new"
            readonly property bool whole: root.modal !== null && root.modal.kind === "delete-mode"
            visible: root.modal !== null
            anchors.fill: parent; color: "#c0000000"
            MouseArea { anchors.fill: parent; hoverEnabled: true; onClicked: root.modal = null }
            Rectangle {
                anchors.centerIn: parent
                width: 460; height: body.implicitHeight + 48
                radius: Math.min(24, root.radius); color: root.colors.mantle
                border.width: veil.danger ? 2 : 1; border.color: veil.danger ? root.colors.red : root.colors.surface2
                MouseArea { anchors.fill: parent }
                Column {
                    id: body
                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 24 }
                    spacing: 14
                    Label { font.pixelSize: 17; font.bold: true; color: veil.danger ? root.colors.red : root.colors.text
                        text: veil.whole ? "󰀪  Supprimer ce mode ?" : veil.danger ? "󰀪  Supprimer pour toujours ?" : "Nouvelle conversation ?" }
                    Label { width: parent.width; wrapMode: Text.Wrap
                        text: veil.whole ? "« " + root.modal.title + " »\n\nLe mode et ses conversations iront à la corbeille."
                            : veil.danger ? "« " + root.modal.title + " »\n\nCette conversation sera effacée. Aucun retour possible, aucune copie n'est gardée."
                                          : "La conversation actuelle reste dans l'historique." }
                    Row {
                        anchors.right: parent.right; spacing: 8
                        Pill { label: veil.danger ? "Non, garder" : "Annuler"; strong: veil.danger; onClicked: root.modal = null }
                        Pill {
                            visible: !veil.danger; label: "Commencer"; strong: true
                            onClicked: { root.run(["new-chat", root.current]); root.modal = null }
                        }
                        Rectangle {     // held, not clicked
                            id: hold
                            visible: veil.danger
                            property real progress: 0
                            width: 230; height: 28; radius: 14; color: root.colors.surface0; clip: true
                            Rectangle { width: parent.width * hold.progress; height: parent.height; radius: 14; color: root.colors.red }
                            Label { anchors.centerIn: parent; font.pixelSize: 12
                                color: hold.progress > 0.5 ? root.colors.base : root.colors.red
                                text: "Maintenir 2 s pour supprimer" }
                            NumberAnimation {
                                id: filling; target: hold; property: "progress"; from: 0; to: 1; duration: 2000
                                onFinished: if (hold.progress === 1) {
                                    if (veil.whole) { root.run(["delete-mode", root.current]); root.current = "general" }
                                    else root.run(["delete-chat", root.current, root.modal.id])
                                    root.modal = null
                                }
                            }
                            MouseArea {
                                anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                onPressed: filling.restart()
                                onReleased: { filling.stop(); hold.progress = 0 }
                                onCanceled: { filling.stop(); hold.progress = 0 }
                            }
                            onVisibleChanged: progress = 0
                        }
                    }
                }
            }
        }
    }

    IpcHandler {
        target: "modes"
        function toggle(): void { page.visible = !page.visible; root.refresh() }
        function reveal(key: string): void { root.current = key; page.visible = true; root.refresh() }
        function view(name: string): void { root.panel = name === "delete" ? "" : name
            root.modal = name === "delete" && root.info.history.length
                ? { kind: "delete", id: "", title: root.info.history[0].title } : null }
    }
}
