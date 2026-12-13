"""The same notes app after ship-both: all platform code goes
through the platform layer, so this file runs anywhere."""

from platform_layer import app_data_dir, copy_to_clipboard, notify, open_path


def save_note(text):
    path = app_data_dir("notes") / "notes.txt"
    with open(path, "a", encoding="utf-8") as f:
        f.write(text + "\n")


def copy_note(text):
    copy_to_clipboard(text)


def open_notes_folder():
    open_path(app_data_dir("notes"))


def notify_done():
    notify("Notes", "Saved")
