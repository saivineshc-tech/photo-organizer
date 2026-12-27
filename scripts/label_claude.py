"""Label every file with Claude Code running headless in the background.

  python scripts/label_claude.py            # all batches (resumes where it stopped)
  python scripts/label_claude.py --only 1   # just the first batch, to test
  python scripts/label_claude.py --then-chatgpt   # if Claude's limit runs out, ChatGPT does the rest

Uses the `claude` command you already have (your Claude plan, no API key).
Contact sheets of 30 previews are grouped 3 per batch (about 90 files) and up to 4
batches run at once. Each batch's answer is saved to work/labels/claude_NN.json,
so the dashboard can show progress and fly those photos into their folders.
"""
import glob, json, os, re, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(__file__))
import chatgpt
from common import DATA, LABELS, WORK, categories, load, save

SHEETS_PER_BATCH = 3
WORKERS = int(os.environ.get("CLAUDE_WORKERS", 4))
MODEL = os.environ.get("CLAUDE_MODEL", "sonnet")
# The plan is used up. A short "too many requests" is not in here: that one is worth waiting for.
LIMIT = re.compile(r"(hit|reached) your .{0,60}(limit|budget)|usage limit reached|out of (extra usage|usage credits)", re.I)
BACKUP = "--then-chatgpt" in sys.argv
claude_out, chatgpt_out, say_once = threading.Event(), threading.Event(), threading.Lock()

claude = shutil.which("claude")
if not claude:
    sys.exit("The `claude` command was not found. Install Claude Code from claude.com/claude-code, "
             "or label with Jev under Advanced.")

sheet_dir = os.path.join(WORK, "sheets")
if not glob.glob(os.path.join(sheet_dir, "sheet_*.jpg")):
    subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "sheets.py")], check=True)
sheets = sorted(glob.glob(os.path.join(sheet_dir, "sheet_*.jpg")),
                key=lambda p: int(re.search(r"sheet_(\d+)\.jpg$", p).group(1)))  # numeric: sheet_100 comes after sheet_99
inv = load(os.path.join(DATA, "inventory.json"))
cats = categories()
os.makedirs(LABELS, exist_ok=True)

kinds = {c["key"]: c["kind"] for c in cats}
folders = "\n".join(f"- {c['key']} ({c['kind']}): {c['rule']}" for c in cats)
batches = [sheets[i:i + SHEETS_PER_BATCH] for i in range(0, len(sheets), SHEETS_PER_BATCH)]
if "--only" in sys.argv:
    batches = batches[:int(sys.argv[sys.argv.index("--only") + 1])]


def files_in(batch):
    first = int(re.search(r"sheet_(\d+)", batch[0]).group(1)) * 30
    last = (int(re.search(r"sheet_(\d+)", batch[-1]).group(1)) + 1) * 30
    return {str(r["id"]): r["kind"] for r in inv[first:last]}


def ask_claude(prompt):
    """Returns (answer, cost, whether the plan's limit is used up)."""
    r = subprocess.run([claude, "-p", "--model", MODEL, "--allowedTools", "Read", "--strict-mcp-config",
                        "--setting-sources", "project", "--no-session-persistence", "--output-format", "json"],
                       cwd=WORK, input=prompt, capture_output=True, text=True, encoding="utf-8", timeout=900)  # stdin: Windows cuts a multi-line argument
    try:
        res = json.loads(r.stdout)
    except ValueError:
        res = {"result": r.stdout or r.stderr}
    text = str(res.get("result", ""))
    return text or (r.stderr or "").strip(), res.get("total_cost_usd", 0) or 0, bool(LIMIT.search(text or r.stderr or ""))


def ask_chatgpt(prompt, batch):
    text, log = chatgpt.ask(prompt, batch, WORK)
    return text or " ".join(log.split())[-160:], 0, not text and bool(LIMIT.search(log))


def used_up(event, message):
    with say_once:  # several batches find out at the same time
        if not event.is_set():
            event.set()
            print(message, flush=True)


def run(n, batch):
    out = os.path.join(LABELS, f"claude_{n:02d}.json")
    want = files_in(batch)
    if os.path.exists(out) and set(want) <= set(load(out, {})):
        return n, len(want), 0.0, "cached"
    prompt = (
        "You sort a camera roll into folders. These are the folders, as key (kind): what goes in it\n"
        f"{folders}\n\n"
        "<<IMAGES>>\n\n"
        "Each sheet shows up to 30 square previews, each tagged in yellow with a number (its id). "
        "A tag with VIDEO is a video and must get a (video) folder. Every other tile is a photo and must get a "
        "(photo) folder. PNG usually means a screenshot. Give every id you see exactly one folder key from the list.\n\n"
        "Reply with only a JSON object mapping id to folder key, like {\"12\": \"food\", \"13\": \"selfies\"}. No other text.")
    read = "Use the Read tool to look at each of these contact sheet images:\n" + "\n".join(batch)
    look = "Look at the attached contact sheet images. Don't run any commands."
    t0, why, attempt = time.time(), "", 0
    while attempt < 4:  # sometimes the answer comes early (busy, rate limit): wait and ask again
        if attempt:
            time.sleep(8 * attempt)
        by_chatgpt = claude_out.is_set()
        if by_chatgpt and (not BACKUP or chatgpt_out.is_set()):
            raise RuntimeError(f"batch {n + 1} not started: no limit left")
        try:
            text, spent, limit = (ask_chatgpt(prompt.replace("<<IMAGES>>", look, 1), batch) if by_chatgpt
                                  else ask_claude(prompt.replace("<<IMAGES>>", read, 1)))
        except subprocess.TimeoutExpired:
            why = "took longer than 15 minutes"
            attempt += 1
            continue
        m = re.search(r"\{[^{}]*\}", text, re.S)
        try:
            labels = {str(k): v for k, v in json.loads(m.group(0)).items() if want.get(str(k)) and kinds.get(v) == want[str(k)]} if m else {}
        except (ValueError, TypeError):
            labels = {}
        if len(labels) >= 0.9 * len(want):
            save(out, labels)
            return n, len(labels), spent, f"{time.time() - t0:.0f}s" + (", ChatGPT" if by_chatgpt else "") + (f", try {attempt + 1}" if attempt else "")
        why = " ".join(text.split())[:160] or "empty answer"
        if limit and by_chatgpt:
            used_up(chatgpt_out, f"ChatGPT's limit is used up too ({why}). Finished photos are kept: press Start sorting again later.")
            continue
        if limit:
            used_up(claude_out, f"Claude's limit is used up ({why}). " +
                    ("ChatGPT does the rest.\nENGINE chatgpt" if BACKUP else "Finished photos are kept: press Start sorting again after it resets, or turn on ChatGPT under Advanced."))
            continue
        attempt += 1
        with open(os.path.join(WORK, f"claude_failed_{n:02d}.txt"), "w", encoding="utf-8") as f:  # keep the raw answer for debugging
            f.write(text)
        print(f"  batch {n + 1}: try {attempt} gave no usable labels ({why}), retrying", flush=True)
    raise RuntimeError(f"batch {n + 1} failed after 4 tries: {why}")


print(f"Claude is labelling {len(inv)} files in {len(batches)} batches ({WORKERS} at a time, model {MODEL})...", flush=True)
t0, done, cost, failed = time.time(), 0, 0.0, []
with ThreadPoolExecutor(WORKERS) as ex:
    futs = [ex.submit(run, n, b) for n, b in enumerate(batches)]
    for f in as_completed(futs):
        try:
            n, k, c, how = f.result()
            done += 1
            cost += c
            print(f"PROGRESS {done} {len(batches)}", flush=True)
            print(f"  batch {done}/{len(batches)} done: {k} files ({how})", flush=True)
        except Exception as e:
            failed.append(str(e))
            if "no limit left" not in str(e):  # already said once
                print(f"  {e}", flush=True)

labelled = set()
for f in glob.glob(os.path.join(LABELS, "*.json")):
    labelled |= set(load(f, {}))
missing = len(inv) - len(labelled & {str(r["id"]) for r in inv})
print(f"Done in {time.time() - t0:.0f}s: {len(inv) - missing} labelled, {missing} missing"
      + (f", {len(failed)} batches failed (run again to retry)" if failed else ""), flush=True)
sys.exit(1 if failed else 0)
