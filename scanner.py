"""Portability scanner: find the code that makes an app Mac-only.

Every rule is something that works on a Mac and breaks, silently or
loudly, on Windows. Each finding names the file, the line, why it
breaks, and what to do instead. The fix is almost never complicated;
the problem is that nobody looks until a Windows user files the issue.
"""

import os
import re
from dataclasses import dataclass


@dataclass
class Finding:
    rule: str
    severity: str  # blocker, major, minor
    path: str
    line: int
    title: str
    fix: str

    def as_dict(self):
        return {"rule": self.rule, "severity": self.severity,
                "path": self.path, "line": self.line,
                "title": self.title, "fix": self.fix}


# (id, severity, regex, title, fix)
RULES = [
    ("SB-001", "blocker", r"/Users/[A-Za-z0-9_.-]+/",
     "Hardcoded macOS home path",
     "Use Path.home() or the platform layer's app_data_dir()."),
    ("SB-002", "blocker", r"(~/Library/|/Library/Application Support)",
     "macOS Library path",
     "App data lives in %APPDATA% on Windows. Use app_data_dir()."),
    ("SB-003", "blocker", r"\b(pbcopy|pbpaste)\b",
     "macOS clipboard command",
     "Use the platform layer's copy_to_clipboard()."),
    ("SB-004", "blocker", r"\bosascript\b",
     "AppleScript call",
     "No Windows equivalent. Replace with a cross-platform API or "
     "gate the feature by platform."),
    ("SB-005", "blocker", r"subprocess\.[a-z]+\(\[?['\"]open['\"]",
     "macOS `open` command",
     "Use the platform layer's open_path() (startfile on Windows)."),
    ("SB-006", "major", r"\bdefaults\s+(write|read)\b",
     "macOS defaults command",
     "Store settings in a config file under app_data_dir() instead."),
    ("SB-007", "major", r"['\"]security['\"].*find-(generic|internet)-password",
     "macOS Keychain via security command",
     "Use a cross-platform keyring library, or the platform layer."),
    ("SB-008", "major", r"metaKey(?![^\n]*ctrlKey)",
     "Cmd-key shortcut with no Ctrl equivalent",
     "Accept metaKey on Mac and ctrlKey on Windows: "
     "(e.metaKey || e.ctrlKey)."),
    ("SB-009", "major", r"['\"]/tmp/",
     "Hardcoded /tmp path",
     "Use tempfile.gettempdir(); Windows has no /tmp."),
    ("SB-010", "major", r"\bimport\s+(fcntl|termios|pwd|grp)\b",
     "Unix-only standard library module",
     "Guard the import by platform and provide a Windows path."),
    ("SB-011", "major", r"\bos\.fork\s*\(",
     "os.fork does not exist on Windows",
     "Use multiprocessing or subprocess."),
    ("SB-012", "minor", r"\.app\b.*Contents/MacOS",
     "macOS app bundle path assumption",
     "Resolve executables per platform; Windows ships .exe."),
    ("SB-013", "minor", r"['\"][^'\"]*\\n['\"].*join|os\.linesep\s*==\s*['\"]\\n",
     "Unix line-ending assumption",
     "Open files with newline='' handling or universal newlines."),
    ("SB-014", "minor", r"signal\.SIG(USR1|USR2|HUP)\b",
     "Unix-only signal",
     "SIGUSR1/2 and SIGHUP do not exist on Windows. Guard them."),
]

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv",
             "dist", "build", ".next", "target"}
# The platform layer is allowed to contain platform-specific code.
# That is its entire job. Everything else routes through it.
SKIP_FILES = {"platform_layer.py", "platform.js"}
TEXT_EXTS = {".py", ".js", ".ts", ".tsx", ".jsx", ".sh", ".json",
             ".toml", ".yaml", ".yml", ".md", ".rs", ".go", ".rb"}


def scan_file(path, rel_path):
    findings = []
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            lines = f.read().splitlines()
    except OSError:
        return findings
    for number, line in enumerate(lines, 1):
        for rule_id, severity, pattern, title, fix in RULES:
            if re.search(pattern, line):
                findings.append(Finding(rule_id, severity, rel_path,
                                        number, title, fix))
    return findings


def scan(root):
    """Scan a project directory. Returns findings, blockers first."""
    findings = []
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in sorted(files):
            if name in SKIP_FILES:
                continue
            if os.path.splitext(name)[1] not in TEXT_EXTS:
                continue
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, root)
            findings.extend(scan_file(path, rel))
    order = {"blocker": 0, "major": 1, "minor": 2}
    findings.sort(key=lambda f: (order[f.severity], f.path, f.line))
    return findings


def summarise(findings):
    counts = {"blocker": 0, "major": 0, "minor": 0}
    for f in findings:
        counts[f.severity] += 1
    return counts
