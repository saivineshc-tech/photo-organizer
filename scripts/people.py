"""Find the people in the sorted photos, on this computer only.

  python scripts/people.py                      # Solo / Two people / Group / Person 001, 002...
  python scripts/people.py --me "Person 001"    # adds "Me alone" and "Me with others"

Writes COPIES to "People sorted" next to the sorted folder. Nobody is named or looked up: faces are
only compared with each other. Face measurements stay in memory and are never saved.
The two face models (39 MB, from OpenCV) are downloaded once and checked before use.
Face handling adapted from kairothq/claude-photo-sorter PR 10 (MIT).
"""
import csv, filecmp, hashlib, os, shutil, sys, threading, urllib.request
from concurrent.futures import ThreadPoolExecutor

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
sys.path.insert(0, os.path.dirname(__file__))
import cv2
import numpy as np
from PIL import Image, ImageOps

import dump
from common import DATA, ROOT, load, save

try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass

MODELS = os.path.join(ROOT, "models")
ZOO = "https://github.com/opencv/opencv_zoo/raw/main/models/"
FILES = {
    "face_detection_yunet_2023mar.onnx": ("face_detection_yunet/", "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"),
    "face_recognition_sface_2021dec.onnx": ("face_recognition_sface/", "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79"),
}
SIDE, MIN_SCORE, MIN_FACE, MATCH_FACE = 1280, .83, 24, 40
NEAR = .42          # a face under 42% of the biggest one is a passer-by, unless it is very clear
SAME = .40          # how alike two groups of faces must be to count as one person
MAX_FACES = 10000   # the clearest faces make the groups; any others join the closest group
WORKERS = int(os.environ.get("PEOPLE_WORKERS", max(2, min(6, (os.cpu_count() or 4) // 2))))
CSV = "people sorted.csv"
PEOPLE = os.path.join(DATA, "people.json")
cv2.setNumThreads(1)
local = threading.local()


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def get_models():
    os.makedirs(MODELS, exist_ok=True)
    for name, (folder, want) in FILES.items():
        path = os.path.join(MODELS, name)
        if os.path.exists(path) and sha(path) == want:
            continue
        print(f"Downloading {name} (once)", flush=True)
        try:
            with urllib.request.urlopen(ZOO + folder + name, timeout=60) as r, open(path + ".part", "wb") as f:
                shutil.copyfileobj(r, f)
        except OSError as e:
            sys.exit(f"Could not download the face model. Check your internet connection and try again. ({e})")
        if sha(path + ".part") != want:
            os.remove(path + ".part")
            sys.exit("The downloaded face model is not the expected file, so it was not used. Try again later.")
        os.replace(path + ".part", path)


def read_image(path):
    with Image.open(path) as im:
        im.draft("RGB", (SIDE, SIDE))
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((SIDE, SIDE))
        return np.ascontiguousarray(np.asarray(im)[:, :, ::-1])


def models():
    if not hasattr(local, "find"):   # from memory: OpenCV cannot open some non-English folder names
        find, match = (np.fromfile(os.path.join(MODELS, f), np.uint8) for f in FILES)
        none = np.empty(0, np.uint8)
        local.find = cv2.FaceDetectorYN.create("onnx", find, none, (320, 320), MIN_SCORE, .3, 5000)
        local.match = cv2.FaceRecognizerSF.create("onnx", match, none)
    return local.find, local.match


def detect(im, side):
    k = min(1, side / max(im.shape[:2]))
    small = im if k == 1 else cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    find = models()[0]
    find.setInputSize((small.shape[1], small.shape[0]))
    _, found = find.detect(small)
    return [[float(x) / k for x in f[:14]] + [float(f[14])] for f in (found if found is not None else [])]


def overlap(a, b):
    w = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    h = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    return max(0, w) * max(0, h) / min(a[2] * a[3], b[2] * b[3])


def look(rec):
    """-> (id, people near the camera, [(quality, near?, measurements, small jpg)]) or None if unreadable"""
    try:
        im = read_image(rec["path"])
        faces = detect(im, SIDE)
        for f in detect(im, 320):   # a second look at a small size finds very close faces
            if f[3] >= .2 * im.shape[0] and all(overlap(f, g) < .3 for g in faces):
                faces.append(f)
        faces = [f for f in faces if min(f[2], f[3]) >= MIN_FACE]
        big = max((f[3] for f in faces), default=0)
        near = [f[3] >= NEAR * big or (f[14] >= .935 and f[3] >= .2 * big) for f in faces]
        out = []
        for f, close in zip(faces, near):
            if min(f[2], f[3]) < MATCH_FACE:
                continue
            crop = models()[1].alignCrop(im, np.array(f, np.float32))
            v = models()[1].feature(crop).flatten()
            out.append((f[14] * min(f[2], f[3]), close, (v / (np.linalg.norm(v) or 1)).astype(np.float32),
                        cv2.imencode(".jpg", crop)[1].tobytes()))
        return rec["id"], sum(near), out
    except Exception:
        return None


def group(E, Q):
    """Faces -> lists of face numbers, one list per person."""
    from scipy.cluster.hierarchy import fcluster, linkage
    from scipy.spatial.distance import pdist
    if len(E) < 2:
        return [[i] for i in range(len(E))]
    order = np.argsort(-Q)
    first, rest = order[:MAX_FACES], order[MAX_FACES:]
    labels = fcluster(linkage(np.clip(pdist(E[first], "cosine"), 0, 2), "average"), 1 - SAME, "distance")
    groups = {}
    for i, k in zip(first, labels):
        groups.setdefault(k, []).append(int(i))
    groups = list(groups.values())
    if len(rest):
        C = np.array([E[g].mean(0) for g in groups])
        C /= np.linalg.norm(C, axis=1, keepdims=True)
        for i in rest:
            s = C @ E[i]
            if s.max() >= SAME + .05:
                groups[int(s.argmax())].append(int(i))
    return groups


def copy_into(root, jobs, used):
    """jobs: (record, folder) -> csv rows"""
    rows = []
    for n, (rec, folder) in enumerate(jobs, 1):
        base, ext = os.path.splitext(rec["name"])
        rel = f"{folder}/{rec['name']}"
        if rel.lower() in used:
            rel = f"{folder}/{base}_{rec['id']}{ext}"
        used.add(rel.lower())
        to = os.path.join(root, *rel.split("/"))
        os.makedirs(os.path.dirname(to), exist_ok=True)
        shutil.copy2(rec["path"], to)
        rows.append([rel, rec["path"]])
        if n % 20 == 0 or n == len(jobs):
            print(f"PROGRESS {n} {len(jobs)}", flush=True)
    return rows


def write_csv(root, rows):
    path = os.path.join(root, CSV)
    with open(path + ".tmp", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["copy", "original"])
        w.writerows(rows)
    os.replace(path + ".tmp", path)


def find_people():
    sorted_to = dump.roots()[0]
    if not sorted_to:
        sys.exit("Sort your photos first, then find the people in them.")
    get_models()
    skip = dump.dumped_from(sorted_to)
    photos = [r for r in load(os.path.join(DATA, "inventory.json"), []) if r["kind"] == "photo"
              and os.path.isfile(r["path"]) and dump.norm(r["path"]) not in skip]
    print("Looking for faces", flush=True)
    near, owner, quality, close, prints, crops, unread = {}, [], [], [], [], [], 0
    with ThreadPoolExecutor(WORKERS) as ex:
        for n, res in enumerate(ex.map(look, photos), 1):
            if n % 10 == 0 or n == len(photos):
                print(f"PROGRESS {n} {len(photos)}", flush=True)
            if res is None:
                unread += 1
                continue
            near[res[0]] = res[1]
            for q, c, v, jpg in res[2]:
                owner.append(res[0]); quality.append(q); close.append(c); prints.append(v); crops.append(jpg)
    print("Grouping", flush=True)
    least = 5 if len(photos) >= 1000 else 3
    E, Q = np.array(prints, np.float32).reshape(-1, 128), np.array(quality)
    persons = [g for g in group(E, Q) if len({owner[i] for i in g}) >= least]
    persons.sort(key=lambda g: -len({owner[i] for i in g}))
    faces = os.path.join(DATA, "faces")
    shutil.rmtree(faces, ignore_errors=True)
    os.makedirs(faces)
    out = []
    for label, fits in (("Solo", lambda n: n == 1), ("Two people", lambda n: n == 2), ("Group", lambda n: n > 2)):
        ids = [i for i, n in near.items() if fits(n)]
        if ids:
            out.append({"label": label, "ids": ids, "cover": f"thumbs/{ids[len(ids) // 2]}.jpg"})
    for n, g in enumerate(persons, 1):
        with open(os.path.join(faces, f"{n}.jpg"), "wb") as f:
            f.write(crops[max(g, key=lambda i: quality[i])])
        out.append({"label": f"Person {n:03d}", "person": True, "ids": sorted({owner[i] for i in g}),
                    "near": sorted({owner[i] for i in g if close[i]}), "cover": f"faces/{n}.jpg"})
    if not out:
        sys.exit("No clear faces were found in these photos.")
    byid = {r["id"]: r for r in photos}
    jobs = [(byid[i], ("People/" if g.get("person") else "") + g["label"]) for g in out for i in g["ids"]]
    root = dump.free_name(os.path.join(os.path.dirname(sorted_to.rstrip("/\\")), "People sorted"))
    need = sum(r["bytes"] for r, _ in jobs)
    if need > shutil.disk_usage(os.path.dirname(root)).free * .95:
        sys.exit(f"Not enough free space: the copies need about {need / 1e9:.1f} GB.")
    print("Making folders", flush=True)
    os.makedirs(root)
    write_csv(root, copy_into(root, jobs, set()))
    used = {i for g in out for i in g["ids"]}
    save(PEOPLE, {"root": root, "names": {i: byid[i]["name"] for i in used}, "near": {i: near[i] for i in used}, "groups": out})
    print(f"Found {len(persons)} people. {sum(n == 0 for n in near.values())} photos have no clear face"
          + (f", {unread} could not be read." if unread else "."), flush=True)


def set_me(label):
    p = load(PEOPLE, {})
    me = next((g for g in p.get("groups", []) if g.get("person") and g["label"] == label), None)
    if not me or "near" not in p:
        sys.exit("Find the people first.")
    root, mine = p["root"], ("Me alone", "Me with others")
    with open(os.path.join(root, CSV), encoding="utf-8-sig", newline="") as f:
        rows = [[r["copy"], r["original"]] for r in csv.DictReader(f)]
    left = []
    for rel, orig in rows:   # picked someone else before: take those copies away, never an edited one
        path = os.path.join(root, *rel.split("/"))
        if rel.split("/")[0] in mine and os.path.isfile(path) and os.path.isfile(orig) and filecmp.cmp(path, orig, shallow=False):
            os.remove(path)
        elif rel.split("/")[0] not in mine or os.path.isfile(path):
            left.append([rel, orig])
    p["groups"] = [g for g in p["groups"] if g["label"] not in mine]
    byid = {r["id"]: r for r in load(os.path.join(DATA, "inventory.json"), [])}
    removed = {e["original"] for e in dump.entries() if e["folder"] == f"People/{label}" and e["root"] == root}
    ids, mine_near = [i for i in me["ids"] if os.path.isfile(byid[i]["path"]) and byid[i]["path"] not in removed], set(me["near"])
    alone = [i for i in ids if p["near"][str(i)] - (i in mine_near) <= 0]
    new = [{"label": name, "ids": got, "cover": me["cover"]} for name, got in
           ((mine[0], alone), (mine[1], [i for i in ids if i not in set(alone)])) if got]
    jobs = [(byid[i], g["label"]) for g in new for i in g["ids"]]
    print("Making folders", flush=True)
    rows = copy_into(root, jobs, {r[0].lower() for r in left})
    write_csv(root, left + rows)
    p["groups"], p["me"] = new + p["groups"], label
    save(PEOPLE, p)


if __name__ == "__main__":
    set_me(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[1] == "--me" else find_people()
