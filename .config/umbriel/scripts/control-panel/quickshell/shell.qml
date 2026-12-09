// The control panel's menus in Quickshell: the same pages as the rofi version,
// in one window that stays open and resizes itself, so moving between menus
// never swaps windows.
//
// The control panel (pages/rofi_mode.py, with CONTROL_FRONTEND=quickshell)
// connects to the socket below and sends one JSON line per menu:
//     {"show": {prompt, message, rows, row, custom, password, keys}, "width": chars}
//     {"close": true}
// and gets one line back per action, the same events rofi gives it:
//     {"retv": 1, "entry": row, "info": index}   Enter on a row
//     {"retv": 2, "entry": text, "info": ""}     Enter on typed text (text boxes)
//     {"retv": 10 + n, ...}                      hot key n of "keys" (Esc, Ctrl+D…)
//     {"quit": true}                             Ctrl+G or a click outside the box
//     {"taken": true}                            another menu took the window over
//
// Also an app launcher (Super+Ctrl+Space): qs -p <this folder> ipc call control apps
//
// Started by niri at login: qs -n -d -p ~/.config/umbriel/scripts/control-panel/quickshell

import QtQuick
import Quickshell
import Quickshell.Io

ShellRoot {
    id: shell

    property var client: null  // the control panel's connection that's driving the menu

    function send(sock, obj) {
        sock.write(JSON.stringify(obj) + "\n");
        sock.flush();
    }

    // Only one control panel drives the window at a time: the newest wins.
    function takeOver(sock) {
        if (client && client !== sock)
            send(client, { taken: true });
        client = sock;
    }

    function receive(sock, line) {
        let msg;
        try {
            msg = JSON.parse(line);
        } catch (e) {
            return;
        }
        takeOver(sock);
        if (msg.close)
            menu.dismiss();
        else if (msg.show)
            menu.showSpec(msg.show, msg.width || 40);
    }

    Menu {
        id: menu
        onAction: ev => {
            if (shell.client)
                shell.send(shell.client, ev);
        }
    }

    SocketServer {
        active: true
        path: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/control-qs.sock"
        handler: Socket {
            id: sock
            parser: SplitParser {
                onRead: line => shell.receive(sock, line)
            }
            onConnectedChanged: {
                if (!connected && shell.client === sock) {
                    shell.client = null;  // the control panel quit: put the menu away
                    if (menu.mode === "menu")
                        menu.dismiss();
                }
            }
        }
    }

    IpcHandler {
        target: "control"

        function apps(): void {
            shell.takeOver(null);
            menu.showApps();
        }
        function close(): void {
            menu.dismiss();
        }
    }
}
