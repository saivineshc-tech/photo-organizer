"""Favorites: a COPY of the photo goes to a "Favorites" folder next to the sorted folder.

The photo also stays where it was sorted, and the original is only read.
history/favorites.json remembers which copy belongs to which original.
"""
import filecmp, os, shutil, sys, time

sys.path.insert(0, os.path.dirname(__file__))
import dump, history
from common import load, save

FAV = os.path.join(history.HIST, "favorites.json")


def folder():
    return os.path.join(os.path.dirname(dump.dump_dir()), "Favorites")


def rows():   # a copy removed in the folder itself is no longer a favorite
    return [r for r in load(FAV, []) if os.path.isfile(r["file"])]


def write(new):
    save(FAV + ".tmp", new)
    os.replace(FAV + ".tmp", FAV)


def add(original):
    with dump.lock:
        now = rows()
        if any(r["original"] == original for r in now):
            return
        if not os.path.isfile(original):
            raise ValueError("The original photo is not there any more.")
        os.makedirs(folder(), exist_ok=True)
        to = dump.free_name(os.path.join(folder(), os.path.basename(original)))
        try:
            shutil.copy2(original, to)
            write(now + [{"original": original, "file": to, "at": time.time()}])
        except Exception:
            if os.path.exists(to):   # half a copy, or one we could not remember
                os.remove(to)
            raise
        history.log("favorited", path=original)


def remove(original):
    with dump.lock:
        now = rows()
        r = next((x for x in now if x["original"] == original), None)
        if not r:
            return
        if os.path.isfile(original) and filecmp.cmp(original, r["file"], shallow=False):
            os.remove(r["file"])   # an exact copy: the original and the sorted photo are still there
        else:                      # edited, or the last one left: never erase it
            keep = dump.free_name(os.path.join(dump.dump_dir(), "Favorites", os.path.basename(r["file"])))
            os.makedirs(os.path.dirname(keep), exist_ok=True)
            shutil.move(r["file"], keep)
        write([x for x in now if x is not r])
        history.log("unfavorited", path=original)
