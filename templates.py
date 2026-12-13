"""Templates ship-both writes into your project.

The platform layer is the whole trick: your app calls one interface,
and the Mac/Windows differences live in one file instead of scattered
through the codebase. The CI workflow is the other half: GitHub's
Windows runner builds your Windows release, so you never need a
Windows machine to ship one.
"""

PYTHON_PLATFORM_LAYER = '''"""Platform layer: the only file that knows which OS this is.

Call these functions from anywhere. Never call pbcopy, osascript,
open, or hardcode a home path outside this file.
"""

import os
import platform
import subprocess
import sys
from pathlib import Path

IS_MAC = platform.system() == "Darwin"
IS_WINDOWS = platform.system() == "Windows"
IS_LINUX = platform.system() == "Linux"


def app_data_dir(app_name):
    """Where settings and data belong, per platform."""
    if IS_MAC:
        base = Path.home() / "Library" / "Application Support"
    elif IS_WINDOWS:
        base = Path(os.environ.get("APPDATA", Path.home()))
    else:
        base = Path(os.environ.get(
            "XDG_DATA_HOME", Path.home() / ".local" / "share"))
    path = base / app_name
    path.mkdir(parents=True, exist_ok=True)
    return path


def copy_to_clipboard(text):
    if IS_MAC:
        cmd = ["pbcopy"]
    elif IS_WINDOWS:
        cmd = ["clip"]
    else:
        cmd = ["xclip", "-selection", "clipboard"]
    subprocess.run(cmd, input=text.encode(), check=True)


def open_path(path):
    """Open a file or URL with the default application."""
    if IS_MAC:
        subprocess.run(["open", str(path)], check=True)
    elif IS_WINDOWS:
        os.startfile(str(path))  # noqa: S606, Windows only
    else:
        subprocess.run(["xdg-open", str(path)], check=True)


def notify(title, message):
    """Best-effort desktop notification. Never raises."""
    try:
        if IS_MAC:
            script = 'display notification "%s" with title "%s"' % (
                message, title)
            subprocess.run(["osascript", "-e", script], check=False)
        elif IS_WINDOWS:
            # No built-in toast CLI; print is the honest fallback.
            print("%s: %s" % (title, message))
        else:
            subprocess.run(["notify-send", title, message],
                           check=False)
    except Exception:
        print("%s: %s" % (title, message))


def modifier_pressed(event):
    """Cmd on Mac, Ctrl on Windows and Linux. For keyboard handlers
    that expose metaKey/ctrlKey attributes."""
    if IS_MAC:
        return bool(getattr(event, "metaKey", False))
    return bool(getattr(event, "ctrlKey", False))
'''

ELECTRON_PLATFORM_LAYER = '''// Platform layer: the only file that knows which OS this is.
// Call these from anywhere. Never hardcode paths or shortcuts
// outside this file.

const { app, clipboard, shell, Notification } = require("electron");
const path = require("path");

const isMac = process.platform === "darwin";
const isWindows = process.platform === "win32";

function appDataDir() {
  // Electron already resolves this per platform. Use it.
  return app.getPath("userData");
}

function copyToClipboard(text) {
  clipboard.writeText(text);
}

function openPath(target) {
  return shell.openPath(target);
}

function notify(title, body) {
  if (Notification.isSupported()) {
    new Notification({ title, body }).show();
  }
}

function modifierPressed(event) {
  // Cmd on Mac, Ctrl on Windows and Linux.
  return isMac ? event.metaKey : event.ctrlKey;
}

module.exports = {
  isMac, isWindows, appDataDir, copyToClipboard,
  openPath, notify, modifierPressed,
};
'''

CI_WORKFLOWS = {
    "python": '''name: Build for Mac and Windows
on:
  push:
    tags: ["v*"]
  workflow_dispatch:
jobs:
  build:
    strategy:
      matrix:
        os: [macos-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install pyinstaller
      - run: pyinstaller --onefile --name app main.py
      - uses: actions/upload-artifact@v4
        with:
          name: app-${{ matrix.os }}
          path: dist/
''',
    "electron": '''name: Build for Mac and Windows
on:
  push:
    tags: ["v*"]
  workflow_dispatch:
jobs:
  build:
    strategy:
      matrix:
        os: [macos-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: "20"
      - run: npm ci
      - run: npm run build
      - uses: actions/upload-artifact@v4
        with:
          name: app-${{ matrix.os }}
          path: dist/
''',
    "tauri": '''name: Build for Mac and Windows
on:
  push:
    tags: ["v*"]
  workflow_dispatch:
jobs:
  build:
    strategy:
      matrix:
        os: [macos-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: "20"
      - uses: dtolnay/rust-toolchain@stable
      - run: npm ci
      - run: npm run tauri build
      - uses: actions/upload-artifact@v4
        with:
          name: app-${{ matrix.os }}
          path: src-tauri/target/release/bundle/
''',
}

PLATFORM_LAYERS = {
    "python": ("platform_layer.py", PYTHON_PLATFORM_LAYER),
    "electron": ("platform.js", ELECTRON_PLATFORM_LAYER),
    "tauri": ("platform.js", ELECTRON_PLATFORM_LAYER),
}


def parity_checklist(app_name, features):
    lines = [
        "# Feature parity: %s" % app_name,
        "",
        "Every feature, verified on both platforms before release.",
        "A feature that only works on one side is a bug, not a "
        "platform difference, unless it is listed under Exceptions "
        "with a reason.",
        "",
        "| Feature | macOS | Windows |",
        "|---|---|---|",
    ]
    for feature in features:
        lines.append("| %s | [ ] | [ ] |" % feature)
    lines += [
        "",
        "## Exceptions",
        "",
        "Features that cannot exist on one platform, and why:",
        "",
        "- (none yet)",
        "",
    ]
    return "\n".join(lines)
