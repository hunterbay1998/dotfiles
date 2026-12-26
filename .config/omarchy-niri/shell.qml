import QtQuick
import Quickshell
import Quickshell.Io
import qs.Commons as Commons
import "services"
import "plugins/menu"
import "plugins/imagepicker"
import "plugins/reminders"
import "plugins/speedtest" as Speedtest
import "plugins/diskspeedtest" as DiskSpeedtest
import "plugins/wifiqr" as WifiQr

// Omarchy's menu and a few of its overlays, without the rest of its shell, for niri.
ShellRoot {
  id: shell

  property var bar: null
  property AppLibrary appLibrary: AppLibrary { shell: shell }

  // To port another overlay: copy its folder into plugins/, then add it to the
  // imports above and to both lists here. Each is created when first opened.
  Component { id: imagePicker; ImagePicker {} }
  Component { id: reminders; ReminderFlow { shell: shell } }
  Component { id: speedtest; Speedtest.Panel { shell: shell } }
  Component { id: diskSpeedtest; DiskSpeedtest.Panel { shell: shell } }
  Component { id: wifiQr; WifiQr.Panel { shell: shell } }
  readonly property var overlays: ({
    "omarchy.image-picker": imagePicker,
    "omarchy.reminders": reminders,
    "omarchy.speedtest": speedtest,
    "omarchy.disk-speedtest": diskSpeedtest,
    "omarchy.wifiqr": wifiQr
  })
  property var created: ({ "omarchy.menu": menu })

  // The menu, app library and overlays call these on Omarchy's full shell.
  function summon(id, payload) {
    if (!created[id]) {
      if (!overlays[id]) return false
      created[id] = overlays[id].createObject(shell)
      // Each names itself by its manifest when asking to be hidden.
      if (created[id] && "manifest" in created[id]) created[id].manifest = { id: id }
    }
    if (!created[id]) return false
    created[id].open(payload || "{}")
    return true
  }
  function hide(id) { if (created[id]) created[id].close() }

  Menu { id: menu; shell: shell }

  IpcHandler {
    target: "menu"
    function toggle(payload: string): void { if (menu.opened) menu.close(); else menu.open(payload) }
    function summon(payload: string): void { menu.open(payload) }
    function close(): void { menu.close() }
    function refresh(): string { return menu.refresh() }
    function ping(): string { return "ok" }
  }

  IpcHandler {
    target: "shell"
    function summon(id: string, payload: string): string { return shell.summon(id, payload) ? "ok" : "unknown" }
    function toggle(id: string, payload: string): string {
      var item = shell.created[id]
      if (item && item.opened) { item.close(); return "ok" }
      return shell.summon(id, payload) ? "ok" : "unknown"
    }
    function hide(id: string): void { shell.hide(id) }
    // omarchy-theme-set sends the new palette here, base64 encoded.
    function applyTheme(colors: string, theme: string): string {
      Commons.Color.loadColors(Qt.atob(colors))
      Commons.Color.loadShell(Qt.atob(theme))
      return "ok"
    }
  }
}
