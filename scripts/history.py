"""Past sorts and a dated list of changes.

The page always works on the open sort (dashboard/data + work). When another folder is sorted,
or an old sort is opened, those two folders are MOVED to history/<id>/ and nothing is thrown away.
history/activity.jsonl gets one line per sort, delete, put back and move.
"""
import json, os, shutil, sys, time

sys.path.insert(0, os.path.dirname(__file__))
from common import CATEGORIES, DATA, ROOT, WORK, load, save

HIST = os.path.join(ROOT, "history")
LOG = os.path.join(HIST, "activity.jsonl")
MOVING = os.path.join(HIST, "moving.json")


def sort_id(data=DATA):
    inv = os.path.join(data, "inventory.json")   # written once per scan
    return str(os.stat(inv).st_mtime_ns) if os.path.exists(inv) else None


def describe(data=DATA):
    inv, src = load(os.path.join(data, "inventory.json"), []), load(os.path.join(data, "source.json"), {})
    return {"id": sort_id(data), "at": os.path.getmtime(os.path.join(data, "source.json")), "source": src.get("source"),
            "sorted": src.get("sorted"), "limit": src.get("limit"), "files": len(inv), "bytes": sum(r["bytes"] for r in inv),
            "finished": bool(src.get("sorted")) and os.path.exists(os.path.join(data, "labels.json")),
            "people": os.path.exists(os.path.join(data, "people.json"))}


def log(type, at=None, **more):
    """Never lets a problem with the list stop the real work."""
    try:
        os.makedirs(HIST, exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"at": at or time.time(), "sort": sort_id(), "type": type, **more}) + "\n")
    except OSError as e:
        print("could not write the activity list:", e, flush=True)


def activity(limit=5000):
    if not os.path.exists(LOG):
        return []
    out = []
    with open(LOG, encoding="utf-8") as f:
        for line in f.readlines()[-limit:]:
            try:
                out.append(json.loads(line))
            except ValueError:   # a line cut off by a power cut
                pass
    return out


def sorts():
    out = [describe() | {"open": True}] if sort_id() else []
    for i in os.listdir(HIST) if os.path.isdir(HIST) else []:
        info = load(os.path.join(HIST, i, "info.json"))
        if info and os.path.isdir(os.path.join(HIST, i, "data")):
            out.append(info)
    return sorted(out, key=lambda s: -s["at"])


def rename(a, b):
    for n in range(20):   # Windows refuses while a picture inside is still being read
        try:
            return os.rename(a, b)
        except PermissionError:
            if n == 19:
                raise RuntimeError("Some photo previews are in use. Wait a moment and try again.")
            time.sleep(0.25)


def undo(pairs):
    for a, b in reversed(pairs):
        if os.path.exists(b):
            if os.path.isdir(a) and not os.listdir(a):
                os.rmdir(a)
            if not os.path.exists(a):
                rename(b, a)
    cats = os.path.join(DATA, "categories.json")
    if os.path.exists(cats):   # the folders of the sort that is open again
        shutil.copy(cats, CATEGORIES)


def switch(to=None):
    """Put the open sort away and open another one (or start empty). All or nothing."""
    now, pairs = sort_id(), []
    if to is not None:
        if to not in {s["id"] for s in sorts() if not s.get("open")}:
            raise ValueError("That sort is not in the history any more.")
    if now:
        away = os.path.join(HIST, now)
        os.makedirs(away, exist_ok=True)
        shutil.copy(CATEGORIES, os.path.join(DATA, "categories.json"))   # folders belong to the sort
        save(os.path.join(away, "info.json"), describe())
        pairs += [(DATA, os.path.join(away, "data")), (WORK, os.path.join(away, "work"))]
    elif to is not None:   # a scan that never finished: nothing worth keeping
        shutil.rmtree(DATA, ignore_errors=True)
        shutil.rmtree(WORK, ignore_errors=True)
    if to is not None:
        pairs += [(os.path.join(HIST, to, "data"), DATA), (os.path.join(HIST, to, "work"), WORK)]
    pairs = [(a, b) for a, b in pairs if os.path.isdir(a)]
    save(MOVING, pairs)
    done = []
    try:
        for a, b in pairs:
            rename(a, b)
            done.append((a, b))
        cats = os.path.join(DATA, "categories.json")
        if to is not None and os.path.exists(cats):
            shutil.copy(cats, CATEGORIES)
    except Exception:
        undo(done)
        os.remove(MOVING)
        raise
    os.remove(MOVING)
    os.makedirs(DATA, exist_ok=True)
    os.makedirs(WORK, exist_ok=True)


def startup(dump_file):
    """Finish what a crash interrupted, and give a sort made before this feature its first line."""
    if os.path.exists(MOVING):
        undo(load(MOVING, []))
        os.remove(MOVING)
    old = os.path.join(DATA, "dump.json")   # used to live with the open sort
    if os.path.exists(old) and not os.path.exists(dump_file):
        os.makedirs(HIST, exist_ok=True)
        os.replace(old, dump_file)
    if not os.path.exists(LOG) and sort_id():
        s = describe()
        if s["finished"]:
            log("sorted", at=s["at"], source=s["source"], to=s["sorted"], files=s["files"])
        for e in load(dump_file, []):
            log("deleted", at=int(e["key"]) / 1e9, path=e["original"], folder=folder_of(e))


def folder_of(e):
    return e["folder"] or os.path.dirname(os.path.relpath(e["from"], e["root"])).replace("\\", "/")
