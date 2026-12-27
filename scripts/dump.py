"""Deleting from the dashboard: move the sorted COPY to a "Photo dump" folder, and put it back.

Original photos are never touched, and nothing is ever erased or overwritten here.
history/dump.json remembers what was moved, so it can be put back and so a
later sort does not make the same copy again.
"""
import csv, os, shutil, sys, threading, time

sys.path.insert(0, os.path.dirname(__file__))
import history
from common import DATA, load, save

DUMP = os.path.join(history.HIST, "dump.json")
lock = threading.Lock()


def norm(p):
    return os.path.normcase(os.path.realpath(p))


def entries():
    return load(DUMP, [])


def write(rows):  # whole file or nothing
    save(DUMP + ".tmp", rows)
    os.replace(DUMP + ".tmp", DUMP)


def roots():
    """sorted folder, people folder (either can be missing)"""
    return load(os.path.join(DATA, "source.json"), {}).get("sorted"), load(os.path.join(DATA, "people.json"), {}).get("root")


def dump_dir():
    root = roots()[0]
    if not root:
        raise ValueError("Sort first, then photos can be deleted from the folders.")
    return os.path.join(os.path.dirname(root.rstrip("/\\")), "Photo dump")


def index(root, people):
    """original photo -> its copies, from the list written next to the folders"""
    name, enc, a, b = ("people sorted.csv", "utf-8-sig", "copy", "original") if people else ("sorted.csv", "utf-8", "file", "original_path")
    out = {}
    with open(os.path.join(root, name), encoding=enc, newline="") as f:
        for row in csv.DictReader(f):
            out.setdefault(norm(row[b]), []).append(row[a].replace("\\", "/"))
    return out


def find_copy(original, folder, table=None):
    """The copy of this photo in the sorted folder (folder None) or in one people folder."""
    root = roots()[1 if folder else 0]
    if not root or not os.path.isdir(root):
        raise ValueError("The sorted folder is not there any more.")
    table = index(root, bool(folder)) if table is None else table
    for rel in table.get(norm(original), []):
        p = os.path.join(root, *rel.split("/"))
        if (not folder or os.path.dirname(rel) == folder) and os.path.isfile(p) \
                and norm(p).startswith(os.path.join(norm(root), "")) and norm(p) != norm(original):
            return root, p
    raise ValueError("That file is not in the folder any more.")


def free_name(path):
    b, e = os.path.splitext(path)
    n = 2
    while os.path.exists(path):
        path, n = f"{b} ({n}){e}", n + 1
    return path


def dump(original, folder, table=None):
    with lock:
        root, p = find_copy(original, folder, table)
        rel = os.path.relpath(p, root)
        to = free_name(os.path.join(dump_dir(), "People sorted" if folder else "", rel))
        rows = entries()
        os.makedirs(os.path.dirname(to), exist_ok=True)
        shutil.move(p, to)
        try:
            e = {"key": str(time.time_ns()), "original": original, "folder": folder, "root": root, "from": p, "to": to}
            write(rows + [e])
        except Exception:
            shutil.move(to, p)
            raise
        history.log("deleted", path=original, folder=history.folder_of(e))


def restore(key, tables=None):
    tables = {} if tables is None else tables
    with lock:
        rows = entries()
        e = next((x for x in rows if x["key"] == key), None)
        if not e:
            raise ValueError("That photo is not in the dump any more.")
        if not os.path.isfile(e["to"]):
            raise ValueError("That file was removed from the Photo dump folder, so it can't be put back.")
        p = free_name(e["from"])
        os.makedirs(os.path.dirname(p), exist_ok=True)
        shutil.move(e["to"], p)
        rel = os.path.relpath(p, e["root"])
        at = (e["root"], bool(e["folder"]))
        if at not in tables:
            tables[at] = index(*at)
        if rel.replace("\\", "/") not in tables[at].get(norm(e["original"]), []):  # the folders were rebuilt meanwhile, or the name was taken
            with open(os.path.join(e["root"], "people sorted.csv" if e["folder"] else "sorted.csv"), "a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow([rel, e["original"]] if e["folder"] else [rel, os.path.dirname(rel), e["original"]])
        write([x for x in rows if x["key"] != key])
        history.log("restored", path=e["original"], folder=history.folder_of(e))


def many(work, things):
    """Do each one; one bad file does not stop the rest. Returns what could not be done."""
    failed = []
    for t in things:
        try:
            work(t)
        except (ValueError, OSError) as e:
            failed.append({"what": t, "why": str(e)})
    return failed


def dump_many(originals, folder):
    root = roots()[1 if folder else 0]
    if not root or not os.path.isdir(root):
        raise ValueError("The sorted folder is not there any more.")
    table = index(root, bool(folder))
    return many(lambda o: dump(o, folder, table), originals)


def restore_many(keys):
    tables = {}
    return many(lambda k: restore(k, tables), keys)


def dumped_from(root):
    """Originals whose copy was deleted from this sorted folder: apply.py leaves them out."""
    return {norm(e["original"]) for e in entries() if not e["folder"] and norm(e["root"]) == norm(root)}
