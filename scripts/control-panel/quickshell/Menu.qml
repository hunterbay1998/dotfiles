// The menu window: Tokyo Night frosted glass, matching .config/rofi/tokyo-night.rasi.
// A full-screen transparent layer that niri blurs (control-qs rule in niri/rules.kdl)
// with the menu box in the middle. It stays mapped while you move between menus;
// only the box's contents and size change, and the size change is animated.

import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Pipewire
import Quickshell.Wayland
import Quickshell.Widgets

PanelWindow {
    id: win

    signal action(var ev)

    // ── look (values from tokyo-night.rasi) ─────────────────────────
    readonly property color bg: Qt.rgba(26 / 255, 27 / 255, 38 / 255, 0.62)
    readonly property color bgAlt: Qt.rgba(36 / 255, 40 / 255, 59 / 255, 0.55)
    readonly property color glassEdge: Qt.rgba(192 / 255, 202 / 255, 245 / 255, 0.16)
    readonly property color selectedBg: Qt.rgba(122 / 255, 162 / 255, 247 / 255, 0.85)
    readonly property color fg: "#c0caf5"
    readonly property color fgDim: "#565f89"
    readonly property color accent: "#7aa2f7"
    readonly property color accentFg: "#16161e"
    readonly property string fontFamily: "JetBrainsMono Nerd Font"
    readonly property int fontSize: 12  // points, like rofi's "12"
    readonly property int maxRows: 10

    // ── state ───────────────────────────────────────────────────────
    property string mode: ""        // "menu" (the control panel) or "apps" (launcher)
    property string prompt: ""
    property string message: ""
    property bool custom: false     // Enter on typed text is allowed (text boxes)
    property bool password: false
    property var keys: []           // hot keys; key n is sent as retv 10 + n
    property var rows: []           // [{text, info, icon, entry, w}]; w: slider/switch (ui.py)
    property var shown: []          // the rows matching what's typed
    property int chars: 40          // box width, in characters
    property bool animate: false    // no size animation as the window first appears
    property bool slide: false      // highlight glides between rows (not when the list is rebuilt)

    readonly property bool inputOnly: password
        || (custom && rows.length === 1 && rows[0].text === "⠀")
    readonly property int rowHeight: (mode === "apps" ? Math.round(fm.height * 1.4) : fm.height) + 8

    visible: false
    color: "transparent"
    exclusionMode: ExclusionMode.Normal  // stay below the bar, like rofi
    exclusiveZone: 0
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "control-qs"
    WlrLayershell.keyboardFocus: visible ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    anchors {
        top: true
        bottom: true
        left: true
        right: true
    }

    // ── opening and closing ─────────────────────────────────────────
    function reveal() {
        if (!visible) {
            animate = false;
            visible = true;
            Qt.callLater(() => { animate = true; slide = true; });
        }
        input.forceActiveFocus();
    }

    function dismiss() {
        visible = false;
        mode = "";
        input.text = "";
    }

    function quitMenu() {
        if (mode === "menu")
            action({ quit: true });
        dismiss();
    }

    function htmlDecode(s) {
        return s.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");
    }

    function showSpec(spec, width) {
        message = htmlDecode(spec.message || "");
        custom = !!spec.custom;
        password = !!spec.password;
        keys = spec.keys || [];
        // the same menu reloading in place (a slider moved, a switch flipped): keep the
        // search and update the rows where they are, so sliders and switches animate
        const widgets = spec.widgets || [];
        const same = visible && mode === "menu" && spec.prompt === prompt
            && (spec.rows || []).length === rows.length;
        mode = "menu";
        prompt = spec.prompt || "";
        rows = (spec.rows || []).map((text, i) => ({ text: text, info: i, icon: "", w: widgets[i] || null }));
        chars = width;
        if (!same)
            input.text = "";  // like rofi: the search starts empty in every new menu
        refilter(spec.row || 0, same);
        reveal();
    }

    function showApps() {
        mode = "apps";
        prompt = "Apps";
        message = "";
        custom = false;
        password = false;
        keys = [];
        loadApps();
        chars = 44;
        input.text = "";
        refilter(0);
        reveal();
    }

    function loadApps() {
        const apps = DesktopEntries.applications.values.filter(a => !a.noDisplay);
        apps.sort((a, b) => a.name.localeCompare(b.name, undefined, { sensitivity: "base" }));
        rows = apps.map((a, i) => ({ text: a.name, info: i, icon: a.icon, entry: a }));
    }

    // Quickshell reads the .desktop files in the background: start that now, and
    // fill the list in if the launcher was opened before it finished.
    Component.onCompleted: DesktopEntries.applications.values.length
    Connections {
        target: DesktopEntries.applications
        function onValuesChanged() {
            if (win.mode === "apps") {
                win.loadApps();
                win.refilter();
            }
        }
    }

    // Every word typed has to appear in the row (rofi's default matching).
    function refilter(startRow, inPlace) {
        const before = shown[list.currentIndex];
        const words = input.text.toLowerCase().split(/\s+/).filter(w => w);
        shown = rows.filter(r => words.every(w => r.text.toLowerCase().includes(w)));
        sync(inPlace);
        let index = 0;
        if (startRow !== undefined)
            index = shown.findIndex(r => r.info === startRow);
        else if (before)
            index = shown.findIndex(r => r.info === before.info);  // keep the selection
        list.currentIndex = shown.length ? Math.max(index, 0) : -1;
    }

    // Copy the shown rows into the list's model. In place (same menu, same rows):
    // the rows stay and only their values change, which is what animates.
    function sync(inPlace) {
        const items = shown.map(r => {
            const w = r.w || {};
            const slider = Array.isArray(w.slider) ? w.slider : null;
            return {
                text: r.text,
                info: r.info,
                icon: r.icon || "",
                label: w.label !== undefined ? String(w.label) : r.text,
                kind: slider ? "slider" : (w.switch !== undefined ? "switch" : ""),
                value: slider ? Number(slider[0]) : 0,
                lo: slider ? Number(slider[1]) : 0,
                hi: slider ? Number(slider[2]) : 100,
                step: slider ? Number(slider[3]) || 1 : 1,
                valueText: w.text !== undefined ? String(w.text) : "",
                on: !!w.switch,
                // native sliders change the setting here, not through the page (ui.slider)
                pw: w.native && w.native.pw !== undefined ? String(w.native.pw) : "",
                run: w.native && Array.isArray(w.native.run) ? JSON.stringify(w.native.run) : ""
            };
        });
        if (inPlace && rowModel.count === items.length) {
            items.forEach((item, i) => rowModel.set(i, item));
        } else {
            slide = false;
            rowModel.clear();
            items.forEach(item => rowModel.append(item));
            Qt.callLater(() => slide = animate);
        }
    }

    function current() {
        return list.currentIndex >= 0 ? shown[list.currentIndex] : null;
    }

    // ── actions ─────────────────────────────────────────────────────
    function accept() {
        const row = current();
        if (mode === "apps") {
            if (row) {
                dismiss();
                if (row.entry.runInTerminal)  // execute() ignores Terminal=true apps (btop…)
                    Quickshell.execDetached({
                        command: ["kitty"].concat(row.entry.command),
                        workingDirectory: row.entry.workingDirectory
                    });
                else
                    row.entry.execute();
            }
            return;
        }
        if (row && !inputOnly) {
            const i = list.currentIndex;
            if (rowModel.get(i).kind === "switch")
                rowModel.setProperty(i, "on", !rowModel.get(i).on);
            action({ retv: 1, entry: row.text, info: String(row.info) });
        }
        else if (custom)
            action({ retv: 2, entry: input.text, info: "" });
    }

    function hotKey(name) {
        const n = keys.indexOf(name);
        if (n < 0)
            return false;
        const row = inputOnly ? null : current();
        action({ retv: 10 + n, entry: row ? row.text : "", info: row ? String(row.info) : "" });
        return true;
    }

    // Runs native sliders' commands (brightness…) one at a time; while one runs,
    // only the newest value waits, so dragging never queues up a backlog.
    Process {
        id: runner
        property var pending: null
        function want(cmd) {
            pending = cmd;
            if (!running)
                next();
        }
        function next() {
            if (!pending)
                return;
            command = pending;
            pending = null;
            running = true;
        }
        onExited: Qt.callLater(next)
    }

    function move(by) {
        if (shown.length)
            list.currentIndex = Math.max(0, Math.min(shown.length - 1, list.currentIndex + by));
    }

    function key(e) {
        const ctrl = e.modifiers & Qt.ControlModifier;
        e.accepted = true;
        if (e.key === Qt.Key_Escape) {
            if (mode === "apps")
                dismiss();
            else
                hotKey("escape");
        } else if (ctrl && e.key === Qt.Key_G) {
            quitMenu();
        } else if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter) {
            accept();
        } else if (e.key === Qt.Key_Up || (ctrl && e.key === Qt.Key_P)) {
            move(-1);
        } else if (e.key === Qt.Key_Down || (ctrl && e.key === Qt.Key_N) || e.key === Qt.Key_Tab) {
            move(1);
        } else if (e.key === Qt.Key_PageUp) {
            move(-maxRows);
        } else if (e.key === Qt.Key_PageDown) {
            move(maxRows);
        } else if (mode === "menu" && e.key === Qt.Key_Left) {
            if (!(list.currentItem && list.currentItem.nudge(-1)))
                hotKey("left");
        } else if (mode === "menu" && e.key === Qt.Key_Right) {
            if (!(list.currentItem && list.currentItem.nudge(1)))
                hotKey("right");
        } else if (mode === "menu" && ctrl && e.key >= Qt.Key_A && e.key <= Qt.Key_Z) {
            e.accepted = hotKey("ctrl-" + String.fromCharCode(e.key).toLowerCase());
        } else {
            e.accepted = false;  // typing: let the search box have it
        }
    }

    ListModel {
        id: rowModel
    }

    FontMetrics {
        id: fm
        font.family: win.fontFamily
        font.pointSize: win.fontSize
    }

    // a click outside the box closes the menu (rofi does the same)
    MouseArea {
        anchors.fill: parent
        onClicked: win.quitMenu()
    }

    Rectangle {
        id: box

        anchors.centerIn: parent
        width: Math.min(win.chars * fm.averageCharacterWidth, parent.width * 0.95)
        height: content.implicitHeight + 16
        color: win.bg
        radius: 8
        border.width: 1
        border.color: win.glassEdge
        clip: true

        Behavior on width {
            enabled: win.animate
            NumberAnimation { duration: 140; easing.type: Easing.OutCubic }
        }
        Behavior on height {
            enabled: win.animate
            NumberAnimation { duration: 140; easing.type: Easing.OutCubic }
        }

        MouseArea {
            anchors.fill: parent  // clicks inside the box don't close it
        }

        Column {
            id: content

            x: 8
            y: 8
            width: box.width - 16
            spacing: 6

            // prompt + search box
            Rectangle {
                id: inputBar

                width: parent.width
                height: fm.height + 10
                color: win.bgAlt
                radius: 6
                border.width: 1
                border.color: win.glassEdge

                Text {
                    id: promptText

                    x: 10
                    anchors.verticalCenter: parent.verticalCenter
                    text: win.prompt
                    color: win.accent
                    font.family: win.fontFamily
                    font.pointSize: win.fontSize
                    font.bold: true
                }

                TextInput {
                    id: input

                    anchors.left: promptText.right
                    anchors.leftMargin: 8
                    anchors.right: parent.right
                    anchors.rightMargin: 10
                    anchors.verticalCenter: parent.verticalCenter
                    color: win.fg
                    selectionColor: win.accent
                    selectedTextColor: win.accentFg
                    font.family: win.fontFamily
                    font.pointSize: win.fontSize
                    echoMode: win.password ? TextInput.Password : TextInput.Normal
                    passwordCharacter: "•"
                    clip: true
                    focus: true
                    onTextChanged: win.refilter()
                    Keys.onPressed: e => win.key(e)

                    Text {
                        visible: !input.text
                        text: win.inputOnly ? "" : "Search…"
                        color: win.fgDim
                        font: input.font
                    }
                }
            }

            Text {
                visible: text !== ""
                width: parent.width
                leftPadding: 4
                rightPadding: 4
                text: win.message
                textFormat: Text.PlainText
                color: win.fgDim
                font.family: win.fontFamily
                font.pointSize: win.fontSize
            }

            ListView {
                id: list

                visible: !win.inputOnly && count > 0
                width: parent.width
                height: visible ? Math.min(count, win.maxRows) * (win.rowHeight + spacing) - spacing : 0
                spacing: 1
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                model: rowModel
                onCurrentIndexChanged: positionViewAtIndex(currentIndex, ListView.Contain)

                // the selection: one rounded bar that glides to the row you move to
                // (moved by hand rather than by ListView, so it eases out like the
                // sliders and switches do)
                highlightFollowsCurrentItem: false
                highlight: Rectangle {
                    y: list.currentItem ? list.currentItem.y : 0
                    width: list.width
                    height: win.rowHeight
                    radius: 5
                    color: win.selectedBg
                    Behavior on y {
                        enabled: win.slide
                        NumberAnimation { duration: 160; easing.type: Easing.OutCubic }
                    }
                }

                delegate: Rectangle {
                    id: rowItem

                    required property int index
                    required property string text
                    required property int info
                    required property string icon
                    required property string label
                    required property string kind
                    required property real value
                    required property real lo
                    required property real hi
                    required property real step
                    required property string valueText
                    required property bool on
                    required property string pw
                    required property string run

                    readonly property bool selected: ListView.isCurrentItem
                    // text goes dark once the bar is over most of the row, in step with the
                    // bar (fading it instead turned it a low-contrast grey on the way)
                    readonly property bool covered: list.highlightItem
                        ? Math.abs(list.highlightItem.y - y) < height / 2 : selected
                    readonly property color ink: covered ? win.accentFg : win.fg

                    // Native sliders (volume, brightness) change the setting right here as
                    // you drag or press ←/→: PipeWire directly, or a command through the
                    // runner. Volume also follows changes made elsewhere (media keys).
                    readonly property bool isNative: pw !== "" || run !== ""
                    readonly property var node: pw === "sink" ? Pipewire.defaultAudioSink
                        : pw === "source" ? Pipewire.defaultAudioSource
                        : pw !== "" ? (Pipewire.nodes.values.find(n => String(n.id) === pw) ?? null) : null
                    property real localValue: NaN  // a command's value, until the page sends a new one
                    onValueChanged: localValue = NaN
                    readonly property real liveValue: node && node.audio ? Math.round(node.audio.volume * 100)
                        : isNaN(localValue) ? value : localValue

                    PwObjectTracker {
                        objects: rowItem.node ? [rowItem.node] : []
                    }

                    function setNative(v) {
                        if (node && node.audio)
                            node.audio.volume = v / 100;
                        else if (run !== "") {
                            localValue = v;
                            runner.want(JSON.parse(run).map(a => a.replace("{}", String(v))));
                        }
                    }
                    // ←/→ on a native slider: one step, like the page's own ←/→ (and, like
                    // it, → leaves a volume boosted past the top alone)
                    function nudge(by) {
                        if (!isNative || kind !== "slider")
                            return false;
                        const v = liveValue;
                        if (by > 0 && v >= hi)
                            return true;
                        setNative(Math.max(lo, Math.min(hi, v + by * step)));
                        return true;
                    }

                    // slider dragging: the knob follows the pointer, and the page is told
                    // the new value as you drag (a few times a second) and when you let go
                    property real dragValue: value
                    property real sentValue: value
                    readonly property bool dragging: sliderMouse.pressed
                    readonly property real shownValue: dragging ? dragValue : liveValue
                    readonly property real frac: hi > lo ? Math.max(0, Math.min(1, (shownValue - lo) / (hi - lo))) : 0

                    function dragTo(x) {
                        const f = Math.max(0, Math.min(1, x / track.width));
                        const v = Math.max(lo, Math.min(hi, lo + Math.round(f * (hi - lo) / step) * step));
                        if (v === dragValue)
                            return;
                        dragValue = v;
                        if (isNative)
                            setNative(v);
                        else if (!sendTimer.running)
                            sendTimer.start();
                    }
                    function send() {
                        if (dragValue !== sentValue) {
                            sentValue = dragValue;
                            win.action({ set: dragValue, info: String(info) });
                        }
                    }

                    width: list.width
                    height: win.rowHeight
                    color: "transparent"  // the sliding highlight shows through

                    Timer {
                        id: sendTimer
                        interval: 120
                        onTriggered: rowItem.send()
                    }

                    MouseArea {
                        anchors.fill: parent
                        onClicked: {
                            list.currentIndex = rowItem.index;
                            win.accept();
                        }
                    }

                    // a plain row: icon (app launcher) + text
                    Row {
                        visible: rowItem.kind === ""
                        x: 10
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 10

                        IconImage {
                            visible: !!rowItem.icon
                            anchors.verticalCenter: parent.verticalCenter
                            implicitSize: Math.round(fm.height * 1.4)
                            source: rowItem.icon ? Quickshell.iconPath(rowItem.icon, "application-x-executable") : ""
                        }

                        Text {
                            anchors.verticalCenter: parent.verticalCenter
                            text: rowItem.text
                            textFormat: Text.PlainText
                            color: rowItem.ink
                            font.family: win.fontFamily
                            font.pointSize: win.fontSize
                        }
                    }

                    // a slider or switch row: its name on the left, the control on the right
                    Text {
                        visible: rowItem.kind !== ""
                        x: 10
                        anchors.verticalCenter: parent.verticalCenter
                        text: rowItem.label
                        textFormat: Text.PlainText
                        color: rowItem.ink
                        font.family: win.fontFamily
                        font.pointSize: win.fontSize
                    }

                    Item {
                        visible: rowItem.kind === "slider"
                        anchors.right: parent.right
                        anchors.rightMargin: 10
                        anchors.verticalCenter: parent.verticalCenter
                        width: Math.max(140, rowItem.width * 0.46)
                        height: parent.height

                        Text {
                            id: valueLabel
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            width: fm.averageCharacterWidth * 7
                            horizontalAlignment: Text.AlignRight
                            // while dragging, show the new number in the page's format ("60%", "4000 K")
                            text: rowItem.dragging || rowItem.isNative
                                ? rowItem.valueText.replace(/-?\d+(\.\d+)?/, String(Math.round(rowItem.shownValue)))
                                : rowItem.valueText
                            color: rowItem.ink
                            font.family: win.fontFamily
                            font.pointSize: win.fontSize
                        }

                        Item {
                            id: track
                            anchors.left: parent.left
                            anchors.right: valueLabel.left
                            anchors.rightMargin: 12
                            anchors.verticalCenter: parent.verticalCenter
                            height: 16

                            Rectangle {  // the groove
                                anchors.verticalCenter: parent.verticalCenter
                                width: parent.width
                                height: 4
                                radius: 2
                                color: rowItem.covered ? Qt.rgba(22 / 255, 22 / 255, 30 / 255, 0.25)
                                                        : Qt.rgba(192 / 255, 202 / 255, 245 / 255, 0.18)
                            }
                            Rectangle {  // the filled part
                                anchors.verticalCenter: parent.verticalCenter
                                width: knob.x + knob.width / 2
                                height: 4
                                radius: 2
                                color: rowItem.covered ? win.accentFg : win.accent
                            }
                            Rectangle {
                                id: knob
                                anchors.verticalCenter: parent.verticalCenter
                                width: 14
                                height: 14
                                radius: 7
                                color: "#eef1ff"
                                border.width: 1
                                border.color: Qt.rgba(0, 0, 0, 0.15)
                                x: rowItem.frac * (track.width - width)
                                Behavior on x {
                                    enabled: win.animate && !rowItem.dragging
                                    NumberAnimation { duration: 180; easing.type: Easing.OutCubic }
                                }
                            }

                            MouseArea {
                                id: sliderMouse
                                anchors.fill: parent
                                anchors.topMargin: -6
                                anchors.bottomMargin: -6
                                onPressed: m => {
                                    list.currentIndex = rowItem.index;
                                    rowItem.dragValue = rowItem.liveValue;
                                    rowItem.sentValue = rowItem.value;
                                    rowItem.dragTo(m.x);
                                }
                                onPositionChanged: m => rowItem.dragTo(m.x)
                                onReleased: {
                                    sendTimer.stop();
                                    if (!rowItem.isNative)
                                        rowItem.send();
                                }
                            }
                        }
                    }

                    // an on/off switch, like macOS
                    Rectangle {
                        id: toggle
                        visible: rowItem.kind === "switch"
                        anchors.right: parent.right
                        anchors.rightMargin: 10
                        anchors.verticalCenter: parent.verticalCenter
                        width: 34
                        height: 20
                        radius: 10
                        color: rowItem.on
                            ? (rowItem.covered ? Qt.rgba(22 / 255, 22 / 255, 30 / 255, 0.55) : win.accent)
                            : (rowItem.covered ? Qt.rgba(22 / 255, 22 / 255, 30 / 255, 0.22)
                                                : Qt.rgba(192 / 255, 202 / 255, 245 / 255, 0.18))
                        Behavior on color {
                            enabled: win.slide
                            ColorAnimation { duration: 160 }
                        }

                        Rectangle {
                            anchors.verticalCenter: parent.verticalCenter
                            width: 16
                            height: 16
                            radius: 8
                            color: "#eef1ff"
                            x: rowItem.on ? toggle.width - width - 2 : 2
                            Behavior on x {
                                enabled: win.animate
                                NumberAnimation { duration: 180; easing.type: Easing.OutCubic }
                            }
                        }
                    }
                }
            }
        }
    }
}
