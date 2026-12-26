pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io

// Same look as the Omarchy menu (Super+Space). Colours follow the current
// Omarchy theme; the sizes are that menu's at its 14px base font.
Singleton {
    id: root

    property var palette: ({})

    readonly property color bg:       palette.background || "#1a1b26"
    readonly property color fg:       palette.foreground || "#a9b1d6"
    readonly property color accent:   palette.accent || "#7aa2f7"
    readonly property color error:    palette.red || "#f7768e"
    readonly property color scrim:    alpha(bg, 0.5)
    readonly property color selected: alpha(fg, 0.08)

    // Used by AppLauncher.qml.
    readonly property color surface:  "#24283b"
    readonly property color fgDim:    "#9aa5ce"
    readonly property color fgMuted:  "#565f89"
    readonly property color accentFg: "#16161e"
    readonly property color success:  "#bb9af7"
    readonly property int radiusSm: 10

    readonly property string uiFont:   "JetBrainsMono Nerd Font"
    readonly property string iconFont: "JetBrainsMono Nerd Font"

    readonly property int fontSize: 19
    readonly property int fontSmall: 13
    readonly property int iconSize: 21

    readonly property int rounding: 12
    readonly property int borderWidth: 2
    readonly property int cardWidth: 350
    readonly property int padding: 21
    readonly property int headerHeight: 40
    readonly property int headerGap: 7
    readonly property int rowHeight: 58
    readonly property int detailRowHeight: 68
    readonly property int rowGap: 4

    function alpha(c, a) {
        return Qt.rgba(c.r, c.g, c.b, a);
    }

    FileView {
        path: Quickshell.env("HOME") + "/.local/state/omarchy/current/theme/colors.toml"
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
        onLoaded: {
            const next = {};
            for (const line of text().split("\n")) {
                const m = line.match(/^\s*(\w+)\s*=\s*["'](#[0-9a-fA-F]{6})["']/);
                if (m)
                    next[m[1]] = m[2];
            }
            root.palette = next;
        }
    }
}
