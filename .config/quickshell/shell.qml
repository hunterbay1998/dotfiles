import Quickshell
import Quickshell.Io

ShellRoot {
    Launcher {
        id: launcher
    }

    // Driven from niri: `qs ipc call launcher toggle`.
    // Types must be annotated explicitly or the function isn't registered.
    IpcHandler {
        target: "launcher"

        function toggle(): void { launcher.toggle(); }
        function reveal(): void { launcher.show(); }
        function hide(): void { launcher.hide(); }

        // Jump straight into a tree: "apps", "weblinks" or "power".
        function open(tree: string): void {
            launcher.showTree(tree);
        }

        // Same, but a second press closes it. For keybinds.
        function toggleTree(tree: string): void {
            if (launcher.visible)
                launcher.hide();
            else
                open(tree);
        }
    }
}
