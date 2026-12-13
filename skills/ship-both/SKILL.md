---
name: ship-both
description: Keep an app working on Mac and Windows from the first commit. Use whenever building, changing or releasing a desktop app, CLI or dev tool, especially when the developer is on a Mac and Windows users exist.
---

# Ship both

Half the dev tools on GitHub are Mac-only because the author owns a
Mac and never set up a Windows build. Your job is to make sure this
project is not one of them. The Windows version is not ported at the
end. It exists from the first commit.

## Rules while writing code

- Never hardcode a path. No /Users/..., no ~/Library, no /tmp.
  App data goes through the platform layer's app_data_dir().
- Never call Mac-only commands directly: pbcopy, osascript, open,
  defaults, security. Route clipboard, opening files and
  notifications through the platform layer.
- Keyboard shortcuts accept Cmd on Mac and Ctrl on Windows:
  (e.metaKey || e.ctrlKey), never metaKey alone.
- No Unix-only imports (fcntl, termios, pwd) or os.fork without a
  platform guard and a Windows path.
- If a feature genuinely cannot exist on Windows (iCloud,
  AppleScript, Touch ID), say so plainly, gate it, and record it
  under Exceptions in PARITY.md. Never silently ship it broken.

## Workflow

1. If the project has no platform layer, run:
   `python ship_both.py init . --stack python|electron|tauri`
   This writes the platform layer, a CI workflow that builds on
   macos-latest and windows-latest, and PARITY.md.
2. Before calling anything done, run:
   `python ship_both.py scan .`
   Blockers must be zero. Fix them through the platform layer, not
   with platform checks scattered through the app.
3. New feature means a new row in PARITY.md, verified on both
   platforms before release. CI builds both; a green Mac build and
   a red Windows build is a failed release.

## Honest limits

A native SwiftUI or AppKit app cannot be converted by rules like
these. Say so, and offer the real options: shared core with two
thin shells, or move the UI to Tauri. Code signing and notarisation
are separate on both platforms; wire the CI steps, but the
certificates belong to the developer.
