.pragma library

// What changes in Omarchy's own menu under niri. Everything else is read live
// from /usr/share/omarchy/default/omarchy/omarchy-menu.jsonc.

// Hidden with everything below them: they need Hyprland or Omarchy's shell.
var hide = [
  "system.screensaver",
  "learn.herdr-keybindings",
  "appearance.icons", "appearance.top-bar", "appearance.dock", "appearance.windows",
  "appearance.workspace-layout", "appearance.animations-on", "appearance.animations-off",
  "appearance.branding.screensaver",
  "trigger.toggle.idle-lock-off", "trigger.toggle.notifications-off", "trigger.toggle.nightlight-off",
  "trigger.toggle.screensaver-on", "trigger.toggle.screensaver-off",
  "trigger.capture.screenrecord",
  "trigger.hardware.laptop-display-on", "trigger.hardware.laptop-display-off",
  "trigger.hardware.mirror-display-on", "trigger.hardware.mirror-display-off",
  "trigger.hardware.touchpad-on", "trigger.hardware.touchpad-off",
  "trigger.hardware.touchscreen-on", "trigger.hardware.touchscreen-off",
  "setup.plugin", "setup.security.fingerprint", "setup.config.hyprsunset",
  "setup.keyboard.inputs", "setup.keyboard.input-methods", "setup.input",
  "setup.region.language",
  "update.process.hyprsunset", "update.process.shell",
  "update.config.hyprland", "update.config.hyprsunset", "update.config.shell", "update.config.dock"
]

// Same row, different command. `when: ""` drops Omarchy's own condition.
var change = {
  "apps": { action: "" },
  "system.about": { action: "omarchy-launch-floating-terminal-with-presentation fastfetch" },
  "system.lock": { action: "noctalia msg session lock" },
  "system.logout": { action: "niri msg action quit" },
  "system.reboot": { action: "systemctl reboot" },
  "system.firmware": { action: "systemctl reboot --firmware-setup" },
  "system.shutdown": { action: "systemctl poweroff" },
  "learn.hyprland": { label: "Niri", action: "omarchy-launch-webapp 'https://niri-wm.github.io/niri/'" },
  "appearance.background": { action: "noctalia msg panel-toggle wallpaper" },
  "trigger.toggle.idle-lock-on": { label: "Stay awake", action: "noctalia msg caffeine-toggle", when: "" },
  "trigger.toggle.notifications-on": { label: "Do not disturb", action: "noctalia msg notification-dnd-toggle", when: "" },
  "trigger.toggle.nightlight-on": { label: "Night light", action: "noctalia msg nightlight-force-toggle", when: "" },
  "trigger.emoji": { action: "noctalia msg panel-toggle launcher /emo" },
  "trigger.clipboard-history": { action: "noctalia msg panel-toggle clipboard" },
  "trigger.capture.screenshot": { action: "niri msg action screenshot" },
  "trigger.share": { when: "command -v localsend" },
  "setup.config.hyprland": { label: "Niri", action: "omarchy-launch-editor ~/.config/niri/config.kdl" },
  "setup.keyboard.keybindings": { action: "omarchy-launch-editor ~/.config/niri/keybinds.kdl", when: "" }
}

// Holds the place of "mine" (my-menu.jsonc) right after Apps; rows otherwise
// land at the bottom. It stays hidden while the submenu is empty.
function place(entry) {
  if (entry.id !== "apps") return [entry]
  return [entry, Object.assign({}, entry, { id: "mine", kind: "menu", label: "My tools", action: "", provider: "", aliases: [], searchTerms: [] })]
}

function apply(items) {
  return Array.prototype.concat.apply([], (items || []).map(place)).filter(function(entry) {
    return !hide.some(function(id) { return entry.id === id || entry.id.indexOf(id + ".") === 0 })
  }).map(function(entry) {
    var edit = change[entry.id]
    if (!edit) return entry
    var next = Object.assign({}, entry, edit)
    next.kind = next.action ? "action" : (next.target ? "link" : "menu")
    return next
  })
}
