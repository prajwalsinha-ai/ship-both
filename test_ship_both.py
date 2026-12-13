"""Tests for ship-both. The demo apps are the fixtures."""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scanner import scan, summarise
from ship_both import main
from templates import CI_WORKFLOWS, PLATFORM_LAYERS, parity_checklist

REPO = os.path.dirname(os.path.abspath(__file__))
MAC_ONLY = os.path.join(REPO, "examples", "mac-only-app")
FIXED = os.path.join(REPO, "examples", "fixed-app")


def test_scanner_catches_mac_only_app():
    findings = scan(MAC_ONLY)
    rules = {f.rule for f in findings}
    assert "SB-001" in rules   # /Users path
    assert "SB-002" in rules   # ~/Library path is inside the string
    assert "SB-003" in rules   # pbcopy
    assert "SB-004" in rules   # osascript
    assert "SB-005" in rules   # open command
    counts = summarise(findings)
    assert counts["blocker"] >= 4


def test_fixed_app_is_clean():
    # The fixed app calls the platform layer; the layer itself is
    # written by init, not committed in the example.
    findings = scan(FIXED)
    assert findings == []


def test_scan_exit_codes(capsys):
    assert main(["scan", MAC_ONLY]) == 1
    assert main(["scan", FIXED]) == 0
    assert "Clean" in capsys.readouterr().out


def test_scan_json(capsys):
    main(["scan", MAC_ONLY, "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert payload["counts"]["blocker"] >= 4
    assert payload["findings"][0]["severity"] == "blocker"


def test_init_writes_everything(tmp_path):
    assert main(["init", str(tmp_path), "--stack", "python",
                 "--features", "Notes,Sync,Export"]) == 0
    assert (tmp_path / "platform_layer.py").exists()
    workflow = (tmp_path / ".github" / "workflows"
                / "build-both.yml").read_text()
    assert "macos-latest" in workflow
    assert "windows-latest" in workflow
    parity = (tmp_path / "PARITY.md").read_text()
    assert "| Notes | [ ] | [ ] |" in parity


def test_init_never_overwrites_without_force(tmp_path, capsys):
    main(["init", str(tmp_path), "--stack", "python"])
    (tmp_path / "platform_layer.py").write_text("# mine")
    main(["init", str(tmp_path), "--stack", "python"])
    assert (tmp_path / "platform_layer.py").read_text() == "# mine"
    assert "skipping" in capsys.readouterr().out


def test_every_stack_has_layer_and_ci():
    for stack in ("python", "electron", "tauri"):
        assert stack in PLATFORM_LAYERS
        assert "windows-latest" in CI_WORKFLOWS[stack]
        assert "macos-latest" in CI_WORKFLOWS[stack]


def test_parity_checklist_shape():
    text = parity_checklist("notes", ["Save", "Sync"])
    assert "# Feature parity: notes" in text
    assert "## Exceptions" in text


def test_platform_layer_is_valid_python(tmp_path):
    main(["init", str(tmp_path), "--stack", "python"])
    code = (tmp_path / "platform_layer.py").read_text()
    compile(code, "platform_layer.py", "exec")
    assert "def app_data_dir" in code
    assert "def copy_to_clipboard" in code


def test_scanner_skips_platform_layer(tmp_path):
    # The layer contains pbcopy/osascript on purpose, behind platform
    # checks. Scanning a freshly initialised project must be clean,
    # or nobody will trust the scanner.
    main(["init", str(tmp_path), "--stack", "python"])
    assert scan(str(tmp_path)) == []
