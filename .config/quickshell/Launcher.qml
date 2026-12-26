import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Widgets

PanelWindow {
    id: root

    property string terminal: "kitty"

    // "" is the start menu; anything else is a tree we've drilled into.
    property string mode: ""
    // Tree opened directly by a keybind, or "". Escape closes from there
    // instead of unwinding to the start menu.
    property string directTree: ""
    // Key of the power action waiting for a second Enter, or "".
    property string confirmKey: ""
    readonly property string query: search.text.trim().toLowerCase()

    readonly property bool showDetail: mode === "" && query !== ""
    // Last pointer position seen over a row since opening, or null.
    property var pointer: null

    visible: false
    color: "transparent"
    exclusionMode: ExclusionMode.Ignore
    aboveWindows: true
    focusable: visible
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "quickshell-launcher"
    anchors { top: true; bottom: true; left: true; right: true }

    function showTree(tree) {
        show();
        enter(tree);
        directTree = tree;
    }

    function show() {
        directTree = "";
        pointer = null;
        mode = "";
        confirmKey = "";
        search.text = "";
        list.currentIndex = 0;
        visible = true;
        search.forceActiveFocus();
    }

    function selectFirst() {
        list.currentIndex = 0;
        list.positionViewAtBeginning();
    }

    function hide() {
        visible = false;
    }

    function toggle() {
        if (visible)
            hide();
        else
            show();
    }

    function enter(tree) {
        mode = tree;
        confirmKey = "";
        search.text = "";
        list.currentIndex = 0;
    }

    // Escape and backspace both unwind one level at a time: clear the query,
    // then leave the tree, then close.
    function back() {
        if (directTree !== "" && mode === directTree)
            hide();
        else if (confirmKey !== "")
            confirmKey = "";
        else if (search.text !== "")
            search.text = "";
        else if (mode !== "")
            enter("");
        else
            hide();
    }

    // ── Entry sources ───────────────────────────────────────────────
    // Everything is normalised to the same shape so one delegate and one
    // ranking pass can handle apps, links and categories alike.
    function categoryEntries() {
        return [
            {
                key: "cat:apps",
                kind: "category",
                name: "Applications",
                desc: DesktopEntries.applications.values.length + " installed",
                glyph: "\uf009",
                icon: "",
                payload: "apps"
            },
            {
                key: "cat:weblinks",
                kind: "category",
                name: "Web Links",
                desc: WebLinks.links.length + " bookmarked",
                glyph: "\uf0ac",
                icon: "",
                payload: "weblinks"
            },
            {
                key: "cat:power",
                kind: "category",
                name: "Power",
                desc: "Lock, sleep, log out, restart, shut down",
                glyph: "\uf011",
                icon: "",
                payload: "power"
            }
        ];
    }

    // Noctalia owns the lock screen, so its session actions do the work.
    // `confirm` entries need activating twice.
    function powerEntries() {
        const item = (action, name, desc, extra, glyph, confirm) => ({
            key: "power:" + action,
            kind: "power",
            name: name,
            desc: desc,
            extra: extra,
            glyph: glyph,
            icon: "",
            confirm: confirm,
            payload: action
        });
        return [
            item("lock", "Lock", "Lock the screen", "", "\uf023", false),
            item("lock-and-suspend", "Sleep", "Lock, then suspend", "", "\uf186", false),
            item("logout", "Log out", "End this session", "logout exit quit", "\uf08b", true),
            item("reboot", "Restart", "Reboot the computer", "", "\uf021", true),
            item("shutdown", "Shut down", "Turn the computer off", "shutdown poweroff", "\uf011", true)
        ];
    }

    function appEntries() {
        // Already excludes NoDisplay/Hidden entries.
        return DesktopEntries.applications.values.map(a => ({
            key: "app:" + a.id,
            kind: "app",
            name: a.name,
            desc: a.comment || a.genericName || "",
            extra: (a.keywords || []).join(" "),
            glyph: "󰀻",
            icon: a.icon ? Quickshell.iconPath(a.icon, true) : "",
            payload: a
        }));
    }

    function weblinkEntries() {
        return (WebLinks.links || []).map(l => ({
            key: "web:" + l.url,
            kind: "weblink",
            name: l.name,
            desc: l.url,
            extra: l.tags || "",
            glyph: l.glyph || "\uf0ac",
            icon: "",
            payload: l
        }));
    }

    // Lower is better; -1 means no match at all.
    function score(e, q) {
        const name = e.name.toLowerCase();
        if (name === q) return 0;
        if (name.startsWith(q)) return 1;
        if (name.split(/[\s\-_]+/).some(w => w.startsWith(q))) return 2;
        if (name.includes(q)) return 3;
        if ((e.desc || "").toLowerCase().includes(q)) return 4;
        if ((e.extra || "").toLowerCase().includes(q)) return 5;
        return -1;
    }

    function rank(pool, q) {
        return pool
            .map(e => ({ e: e, s: root.score(e, q) }))
            .filter(r => r.s >= 0)
            .sort((a, b) =>
                a.s - b.s
                || Usage.count(b.e.key) - Usage.count(a.e.key)
                || a.e.name.localeCompare(b.e.name))
            .map(r => r.e);
    }

    function byUsage(pool) {
        return pool.sort((a, b) =>
            Usage.count(b.key) - Usage.count(a.key)
            || a.name.localeCompare(b.name));
    }

    function buildEntries() {
        const q = root.query;

        if (mode === "")
            // Typing at the start menu searches every tree at once.
            return q === ""
                ? categoryEntries()
                : rank(appEntries().concat(weblinkEntries(), powerEntries()), q).concat(searchRow(q));

        // Fixed order: power actions shouldn't move around with use.
        if (mode === "power")
            return q === "" ? powerEntries() : rank(powerEntries(), q);

        const pool = mode === "apps" ? appEntries() : weblinkEntries();
        const listed = q === "" ? byUsage(pool) : rank(pool, q);
        return mode === "weblinks" ? listed.concat(searchRow(q)) : listed;
    }

    function searchRow(q) {
        if (q === "")
            return [];
        return [{
            key: "search:web",
            kind: "websearch",
            name: "Search the web for “" + search.text.trim() + "”",
            desc: "DuckDuckGo",
            extra: "",
            glyph: "\uf002",
            icon: "",
            payload: search.text.trim()
        }];
    }

    function activate(e) {
        if (!e)
            return;

        if (e.kind === "category") {
            enter(e.payload);
            return;
        }

        if (e.kind === "power") {
            if (e.confirm && confirmKey !== e.key) {
                confirmKey = e.key;
                return;
            }
            hide();
            Quickshell.execDetached(["noctalia", "msg", "session", e.payload]);
            return;
        }

        hide();
        Usage.record(e.key);

        if (e.kind === "app") {
            const a = e.payload;
            if (a.runInTerminal) {
                // execute() ignores runInTerminal, so wrap it ourselves.
                Quickshell.execDetached({
                    command: [root.terminal].concat(a.command),
                    workingDirectory: a.workingDirectory
                });
            } else {
                a.execute();
            }
        } else if (e.kind === "weblink") {
            WebLinks.open(e.payload.url);
        } else if (e.kind === "websearch") {
            WebLinks.search(e.payload);
        }
    }

    ScriptModel {
        id: entryModel
        objectProp: "key"
        values: root.buildEntries()
        // The list follows the selected item as rows move around it, so put
        // the selection back on the best match once the new rows are in.
        onValuesChanged: Qt.callLater(root.selectFirst)
    }

    Rectangle {
        anchors.fill: parent
        color: Theme.scrim
    }

    // Click anywhere outside the card to dismiss.
    MouseArea {
        anchors.fill: parent
        onClicked: root.hide()
    }

    Rectangle {
        id: card

        // Centred for the full list of the current tree. Searching keeps that
        // top edge, so the card doesn't jump around while typing.
        readonly property int rowLimit: 8
        readonly property int fullRows: Math.min(rowLimit,
            root.mode === "apps" ? DesktopEntries.applications.values.length
            : root.mode === "weblinks" ? WebLinks.links.length
            : root.mode === "power" ? root.powerEntries().length
            : root.categoryEntries().length)
        readonly property int chrome: Theme.padding * 2 + Theme.headerHeight + Theme.headerGap
        readonly property int fullHeight: chrome + Math.max(1, fullRows) * (Theme.rowHeight + Theme.rowGap) - Theme.rowGap
        readonly property int rowStep: (root.showDetail ? Theme.detailRowHeight : Theme.rowHeight) + Theme.rowGap
        readonly property int maxRows: Math.max(1, Math.min(rowLimit, Math.floor((parent.height - y - 10 - chrome + Theme.rowGap) / rowStep)))

        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.max(10, Math.round((parent.height - fullHeight) / 2))
        width: Theme.cardWidth
        height: chrome + Math.max(1, Math.min(list.count, maxRows)) * rowStep - Theme.rowGap
        color: Theme.bg
        radius: Theme.rounding
        border.width: Theme.borderWidth
        border.color: Theme.fg

        // Swallow clicks so they don't reach the dismiss handler behind.
        MouseArea { anchors.fill: parent }

        // ── Header ──────────────────────────────────────────────────
        Item {
            id: header
            anchors { top: parent.top; left: parent.left; right: parent.right; margins: Theme.padding }
            height: Theme.headerHeight

            Text {
                id: backButton
                visible: root.mode !== ""
                anchors { left: parent.left; verticalCenter: parent.verticalCenter }
                width: 30
                text: "←"
                font.family: Theme.uiFont
                font.pixelSize: Theme.fontSize
                color: backHover.containsMouse ? Theme.accent : Theme.alpha(Theme.fg, 0.55)

                MouseArea {
                    id: backHover
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.enter("")
                }
            }

            TextInput {
                id: search
                anchors {
                    left: backButton.visible ? backButton.right : parent.left
                    right: parent.right
                    verticalCenter: parent.verticalCenter
                }
                font.family: Theme.uiFont
                font.pixelSize: Theme.fontSize
                color: Theme.fg
                selectionColor: Theme.alpha(Theme.accent, 0.45)
                selectedTextColor: Theme.fg
                clip: true

                onTextChanged: {
                    list.currentIndex = 0;
                    root.confirmKey = "";
                }

                Text {
                    anchors.fill: parent
                    verticalAlignment: Text.AlignVCenter
                    visible: !search.text
                    text: root.mode === "apps" ? "Applications…"
                        : root.mode === "weblinks" ? "Web Links…"
                        : root.mode === "power" ? "Power…"
                        : "Go…"
                    font: search.font
                    color: Theme.fg
                    opacity: 0.58
                }

                Keys.onEscapePressed: root.back()
                Keys.onDownPressed: list.incrementCurrentIndex()
                Keys.onUpPressed: list.decrementCurrentIndex()
                Keys.onRightPressed: event => {
                    // Right only navigates when it can't be a cursor move.
                    const e = list.currentItem ? list.currentItem.entry : null;
                    if (search.text === "" && e && e.kind === "category")
                        root.activate(e);
                    else
                        event.accepted = false;
                }
                Keys.onReturnPressed: root.activate(list.currentItem ? list.currentItem.entry : null)
                Keys.onEnterPressed: root.activate(list.currentItem ? list.currentItem.entry : null)
                Keys.onPressed: event => {
                    if (event.key === Qt.Key_Backspace && search.text === "" && root.mode !== "") {
                        root.enter("");
                        event.accepted = true;
                    }
                }
            }
        }

        // ── Results ─────────────────────────────────────────────────
        ListView {
            id: list
            anchors {
                top: header.bottom; topMargin: Theme.headerGap
                left: parent.left; leftMargin: Theme.padding
                right: parent.right; rightMargin: Theme.padding
                bottom: parent.bottom; bottomMargin: Theme.padding
            }
            clip: true
            model: entryModel
            spacing: Theme.rowGap
            currentIndex: 0
            onCurrentIndexChanged: root.confirmKey = ""
            highlightMoveDuration: 120
            boundsBehavior: Flickable.StopAtBounds

            delegate: Rectangle {
                id: row

                required property var modelData
                required property int index
                readonly property alias entry: row.modelData
                readonly property bool current: ListView.isCurrentItem
                readonly property bool confirming: root.confirmKey !== "" && root.confirmKey === entry.key
                readonly property color tint: confirming ? Theme.error : current ? Theme.accent : Theme.fg

                width: list.width
                height: root.showDetail ? Theme.detailRowHeight : Theme.rowHeight
                radius: Theme.rounding
                color: current ? Theme.selected : "transparent"

                Item {
                    id: iconHolder
                    width: 42
                    height: Theme.iconSize
                    anchors { left: parent.left; leftMargin: 9; verticalCenter: parent.verticalCenter }

                    IconImage {
                        id: appIcon
                        anchors.centerIn: parent
                        implicitSize: Theme.iconSize
                        asynchronous: true
                        source: row.entry.icon || ""
                        visible: row.entry.icon !== "" && status === Image.Ready
                    }

                    Text {
                        anchors.centerIn: parent
                        visible: !appIcon.visible
                        text: row.entry.glyph
                        font.family: Theme.iconFont
                        font.pixelSize: Theme.iconSize
                        color: row.tint
                    }
                }

                Column {
                    anchors {
                        left: iconHolder.right; leftMargin: 7
                        right: chevron.left; rightMargin: 7
                        verticalCenter: parent.verticalCenter
                    }
                    spacing: 4

                    Text {
                        width: parent.width
                        text: row.confirming ? row.entry.name + " now?" : row.entry.name
                        textFormat: Text.PlainText
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.fontSize
                        font.weight: Font.Medium
                        color: row.tint
                        elide: Text.ElideRight
                    }

                    // Searching from the start menu mixes every tree, so say
                    // where each hit came from.
                    Text {
                        width: parent.width
                        visible: root.showDetail
                        text: ({ app: "Applications", weblink: "Web Links", power: "Power", websearch: "DuckDuckGo" })[row.entry.kind] || ""
                        font.family: Theme.uiFont
                        font.pixelSize: Theme.fontSmall
                        color: Theme.fg
                        opacity: 0.52
                        elide: Text.ElideRight
                    }
                }

                Text {
                    id: chevron
                    width: 16
                    anchors { right: parent.right; rightMargin: 9; verticalCenter: parent.verticalCenter }
                    text: row.entry.kind === "category" ? "›" : ""
                    font.family: Theme.uiFont
                    font.pixelSize: Theme.fontSize
                    color: row.tint
                    opacity: 0.36
                }

                MouseArea {
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    // Only a real mouse move selects. Otherwise the menu opening
                    // under a resting pointer could preselect, say, Shut down.
                    onPositionChanged: mouse => {
                        const p = mapToItem(null, mouse.x, mouse.y);
                        if (root.pointer && (p.x !== root.pointer.x || p.y !== root.pointer.y))
                            list.currentIndex = row.index;
                        root.pointer = p;
                    }
                    onClicked: {
                        list.currentIndex = row.index;
                        root.activate(row.entry);
                    }
                }
            }

            Text {
                anchors.centerIn: parent
                visible: list.count === 0
                text: "No matches"
                font.family: Theme.uiFont
                font.pixelSize: Theme.fontSize
                color: Theme.fg
                opacity: 0.58
            }
        }
    }
}
