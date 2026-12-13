"""A small notes app, written on a Mac, never tested anywhere else.
Every platform bug in here is one ship-both exists to catch."""

import subprocess


def save_note(text):
    with open("/Users/prajwal/Library/Application Support/notes.txt",
              "a") as f:
        f.write(text + "\n")


def copy_note(text):
    subprocess.run(["pbcopy"], input=text.encode())


def open_notes_folder():
    subprocess.run(["open", "/Users/prajwal/notes"])


def notify_done():
    subprocess.run(["osascript", "-e",
                    'display notification "Saved" with title "Notes"'])
