"""Command line for ship-both.

  python ship_both.py scan .                  # what breaks on Windows
  python ship_both.py init . --stack python   # platform layer + CI
  python ship_both.py scan . --json           # for CI gates

Exit codes: 0 clean or done, 1 blockers found, 2 error. Wire `scan`
into CI and a Mac-only commit fails the build before it ships.
"""

import argparse
import json
import os
import sys

from scanner import scan, summarise
from templates import CI_WORKFLOWS, PLATFORM_LAYERS, parity_checklist


def cmd_scan(args):
    findings = scan(args.path)
    counts = summarise(findings)
    if args.json:
        print(json.dumps({
            "counts": counts,
            "findings": [f.as_dict() for f in findings],
        }, indent=2))
    else:
        for f in findings:
            print("%s:%d [%s] %s %s" % (f.path, f.line,
                                        f.severity.upper(),
                                        f.rule, f.title))
            print("    fix: %s" % f.fix)
        if findings:
            print("--- %d blockers, %d major, %d minor"
                  % (counts["blocker"], counts["major"],
                     counts["minor"]))
        else:
            print("Clean. Nothing in here is Mac-only.")
    return 1 if counts["blocker"] else 0


def cmd_init(args):
    written = []
    filename, content = PLATFORM_LAYERS[args.stack]
    layer_path = os.path.join(args.path, filename)
    if os.path.exists(layer_path) and not args.force:
        print("exists, skipping: %s (use --force to overwrite)"
              % layer_path)
    else:
        with open(layer_path, "w", encoding="utf-8") as f:
            f.write(content)
        written.append(layer_path)

    workflow_dir = os.path.join(args.path, ".github", "workflows")
    os.makedirs(workflow_dir, exist_ok=True)
    workflow_path = os.path.join(workflow_dir, "build-both.yml")
    if os.path.exists(workflow_path) and not args.force:
        print("exists, skipping: %s" % workflow_path)
    else:
        with open(workflow_path, "w", encoding="utf-8") as f:
            f.write(CI_WORKFLOWS[args.stack])
        written.append(workflow_path)

    parity_path = os.path.join(args.path, "PARITY.md")
    if os.path.exists(parity_path) and not args.force:
        print("exists, skipping: %s" % parity_path)
    else:
        app_name = os.path.basename(os.path.abspath(args.path))
        features = [f.strip() for f in (args.features or "").split(",")
                    if f.strip()] or ["App launches",
                                       "Core feature works",
                                       "Settings persist",
                                       "Keyboard shortcuts",
                                       "Clipboard",
                                       "Notifications"]
        with open(parity_path, "w", encoding="utf-8") as f:
            f.write(parity_checklist(app_name, features))
        written.append(parity_path)

    for path in written:
        print("wrote %s" % path)
    print("Next: run `python ship_both.py scan %s` and fix blockers "
          "through the platform layer." % args.path)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="ship-both: build on Mac, ship on Windows too")
    sub = parser.add_subparsers(dest="command", required=True)

    scan_cmd = sub.add_parser(
        "scan", help="find code that breaks on Windows")
    scan_cmd.add_argument("path", nargs="?", default=".")
    scan_cmd.add_argument("--json", action="store_true")
    scan_cmd.set_defaults(func=cmd_scan)

    init = sub.add_parser(
        "init", help="write platform layer, CI workflow, checklist")
    init.add_argument("path", nargs="?", default=".")
    init.add_argument("--stack", choices=list(CI_WORKFLOWS),
                      default="python")
    init.add_argument("--features",
                      help="comma-separated features for PARITY.md")
    init.add_argument("--force", action="store_true")
    init.set_defaults(func=cmd_init)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except OSError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
