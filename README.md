# ship-both

Build on Mac. Ship on Windows too.

Half the dev tools on GitHub are Mac-only for one boring reason: the author owns a Mac, the app quietly filled up with Mac-only code, and by release day a Windows version meant rewriting. Nobody decided to exclude Windows users. It just happened, one hardcoded path at a time.

ship-both stops that from happening. It has three parts, and you need all three:

1. **A scanner** that finds the code that breaks on Windows, before your users do.
2. **A platform layer** so Mac/Windows differences live in one file instead of scattered through your app.
3. **CI that builds both** on GitHub's Mac and Windows runners, so you never need a Windows machine to ship a Windows release.

Plus a skill for Claude Code and Antigravity that enforces the rules while your agent writes code, so the Windows version exists from the first commit instead of being ported at the end.

## Quick start

```bash
# What in this project breaks on Windows?
python ship_both.py scan .

# Set up the platform layer, dual-platform CI, parity checklist
python ship_both.py init . --stack python
```

Stacks: `python`, `electron`, `tauri`.

## The scanner

Fourteen rules, each one something that works on a Mac and breaks on Windows: hardcoded `/Users/...` paths, `~/Library` app data, `pbcopy`, AppleScript, the `open` command, Keychain calls, Cmd-only shortcuts, `/tmp`, Unix-only imports like `fcntl` and `pwd`, `os.fork`, app bundle path assumptions, Unix signals. Every finding names the file, the line, why it breaks, and what to do instead.

```text
$ python ship_both.py scan examples/mac-only-app
app.py:8 [BLOCKER] SB-001 Hardcoded macOS home path
    fix: Use Path.home() or the platform layer's app_data_dir().
app.py:14 [BLOCKER] SB-003 macOS clipboard command
    fix: Use the platform layer's copy_to_clipboard().
app.py:22 [BLOCKER] SB-004 AppleScript call
    fix: No Windows equivalent. Replace with a cross-platform API or gate the feature by platform.
--- 6 blockers, 0 major, 0 minor
```

Exit code 1 when blockers exist, so it works as a CI gate. `--json` for machines. The platform layer itself is exempt from scanning, because containing platform-specific code is its entire job.

## The platform layer

`init` writes one file, `platform_layer.py` or `platform.js`, with the five things every desktop app needs and every platform does differently: app data directory, clipboard, opening files, notifications, and the modifier key (Cmd on Mac, Ctrl everywhere else). Your app calls the interface. The differences stay in one place, reviewed once, instead of rediscovered in every feature.

## CI builds both

`init` also writes a GitHub Actions workflow with a two-OS matrix, `macos-latest` and `windows-latest`. Tag a release and both builds come out as artifacts: the .dmg side and the .exe side, from the same commit, with the same features. This is the part that actually removes the blocker. Most Mac-only tools are not Mac-only because porting was hard. They are Mac-only because the author had no Windows machine and no build pipeline. Now the pipeline is one file.

## Feature parity

`init` writes `PARITY.md`: every feature, a checkbox for Mac, a checkbox for Windows. A feature that only works on one side is a bug, not a platform difference, unless it is listed under Exceptions with a reason. iCloud sync is an exception. A broken shortcut is a bug.

## Use it as an agent skill

```bash
/plugin marketplace add prajwalsinha-ai/ship-both
/plugin install ship-both@ship-both
```

The skill tells your coding agent the rules while it writes: never hardcode a path, never call a Mac-only command directly, shortcuts accept Cmd and Ctrl, run the scanner before calling anything done, new feature means a new parity row. The cheapest Windows port is the one that was never needed.

## Honest limits

A native SwiftUI or AppKit app cannot be converted by a scanner and a skill. If that is what you have, the real options are a shared core with two thin native shells, or moving the UI to Tauri. ship-both will tell you that instead of pretending.

Mac-only services have no Windows equal: iCloud, AppleScript, Touch ID, Keychain specifics. Those features get flagged for a human decision. Replace them, degrade them, or list them as exceptions. What you cannot do is ship them silently broken.

Code signing is separate on both platforms and stays your problem. The workflow builds unsigned artifacts; notarisation on Mac and Authenticode on Windows need your certificates.

The scanner is pattern-based. It catches the known traps, not every possible one. It is a seatbelt, not a proof.

## Files

- scanner.py: the fourteen portability rules
- templates.py: platform layers, CI workflows, parity checklist
- ship_both.py: the command line
- examples/mac-only-app: a notes app with every classic bug
- examples/fixed-app: the same app through the platform layer, scans clean
- skills/ship-both: the agent skill

## Tests

```bash
python -m pytest test_ship_both.py -v
```

Ten tests, and CI runs them on Ubuntu, macOS and Windows. A tool about shipping on both platforms that only tested on one would be embarrassing.
