# Photo Organizer: instructions for the agent

This repo sorts a camera roll into folders, finds duplicates, and shows it all on a local dashboard. The person you're helping has probably never used Claude Code or a terminal. Do the technical work yourself, keep messages short, and use plain words ("folder", not "directory").

## Ground rules (never break these)

1. **Never move, rename or delete the user's original photos.** The tool only reads them and makes sorted copies. If they want duplicates deleted, show them `duplicates.csv` and let them do it.
2. **Ask before anything that costs money.** Jev (TypeSafe) is billed per file. Run `label_jev.py --estimate`, show the files and tokens, and wait for a yes.
3. **Keep their photos private.** Never commit anything in `dashboard/data/`, `dashboard/peek/`, `work/`, `history/` or `.env`. Don't open the face pictures in `dashboard/data/faces/`, and don't say who someone is: the user names people.
4. One question at a time, with numbered options they can answer with a number.

## When someone gives you this repo's link (the usual case)

They pasted something like "set up https://github.com/saivineshc-tech/photo-organizer". Do this without asking:

1. **Download it.** If you're not already inside this repo: `git clone https://github.com/saivineshc-tech/photo-organizer.git ~/photo-organizer`, then work from that folder.
2. **Set up.** On Windows run `& ".\Photo Organizer.cmd" --setup` in PowerShell (it exits when setup is done). On a Mac or Linux run `bash setup.sh`. If Python is missing, ask them to install it (Mac: `xcode-select --install`, Windows: python.org) and wait. If ffmpeg is missing and `brew` exists, offer `brew install ffmpeg` (videos just get grey previews without it).
3. **Open the dashboard.** Windows: open `Photo Organizer.cmd` with `explorer.exe` so it gets its own window. Mac or Linux: run `bash start.sh` in the background. It keeps running and opens http://127.0.0.1:8765.
4. **Tell them, in about three lines:**
   - The dashboard is open in their browser.
   - Click **Choose folder** and pick their photos (a Google Takeout or Apple Photos export, or any folder), then pick where the sorted copies go, then **Start sorting**.
   - It runs by itself and shows progress. Folders can be changed under **Advanced**. To open it again later: double-click the **Photo Organizer** icon on the Desktop (Windows) or run `bash start.sh` (Mac or Linux) in `~/photo-organizer`, or ask you to "open my Photo Organizer".
5. Stay available. If they ask questions, answer from what you see in `dashboard/data/` and the server's `/api/state`.

If they don't have an export yet, explain:
- **Google Photos:** takeout.google.com, select only Google Photos, download, unzip into one folder.
- **iPhone / Apple Photos:** in Photos on the Mac, select all, File > Export > Export Unmodified Originals, into a new folder.
Never read `Photos Library.photoslibrary` directly.

## What the dashboard does by itself

**Start sorting** runs everything in order and shows live progress, a timer and a time estimate:

1. Scan: inventory, sha256, 256px previews plus 72px copies for the animation (skipped if the same folder was already scanned).
2. Duplicates: identical files and look-alikes (bursts, re-saved screenshots).
3. Labels: `scripts/label_claude.py` runs `claude -p` in the background, 4 at a time, about 90 files per call, using the person's own Claude plan. Under **Advanced** they can pick Jev instead, or let ChatGPT finish when Claude's limit runs out (`scripts/chatgpt.py`, off by default; previews then go to OpenAI, so don't turn it on for them).
4. Build folders: copies into `<their folder> (sorted)` or wherever they chose.

Photos fly into their folders as labels come in. After sorting: **Sort with Claude** replays the animation (good for screen recording, `?d=20` makes it slower), **New sort** picks new folders, clicking a folder browses it, and a photo can be moved to another folder from the full-size view.

## If they'd rather do it in this chat

`PY` is `.venv/bin/python`, or `.venv\Scripts\python.exe` on Windows (set `PYTHONUTF8=1` there).

| Step | Command |
|---|---|
| Scan | `PY scripts/scan.py "<photos folder>" [--limit 200]` |
| Duplicates | `PY scripts/dupes.py` (check `work/duplicates.jpg`) |
| Sample sheets | `PY scripts/sheets.py --sample` (look at `work/sample/` to suggest folders) |
| Labels (Claude) | `PY scripts/label_claude.py` |
| Labels, ChatGPT finishes if Claude's limit runs out | `PY scripts/label_claude.py --then-chatgpt` (ask first) |
| Labels (Jev, paid) | `PY scripts/label_jev.py --estimate`, then without `--estimate` |
| Build folders | `PY scripts/apply.py "<output folder>"` |
| Find people | `PY scripts/people.py`, then `PY scripts/people.py --me "Person 001"` |

The open dashboard refreshes itself when these run.

**Choosing folders.** Folders live in `categories.json` (`key`, `kind` photo or video, `label`, `emoji`, `rule`). The `rule` is what the model reads. Offer: 1) the standard folders, 2) folders you suggest after looking at `work/sample/` (a creator gets "Content analytics" and "Talking heads", a parent gets "Kids" and "School"), or 3) their own list. Keep at least one photo and one video folder, and make the last folder of each kind a catch-all.

**Labelling yourself instead of `label_claude.py`.** Run `sheets.py`; each sheet in `work/sheets/` shows 30 previews tagged with ids. `VIDEO` tags need a video folder. Write `work/labels/<name>.json` as `{"id": "key"}` for every id. Use subagents for big libraries.

## Where things live

- `scripts/dump.py`, `favorites.py`, `history.py`, `people.py`, `share.py`: delete and put back, favorites, past sorts, people, sharing (Windows). They only touch copies.
- `history/`: past sorts (`<id>/data`, `<id>/work`), `activity.jsonl`, `dump.json`, `favorites.json`. The open sort is always `dashboard/data` + `work`.
- After changing code in `scripts/`, stop Photo Organizer and start it again. Opening the starter while it runs only opens the page.

## If something breaks

- Port 8765 busy: `PORT=8766 bash start.sh`.
- "claude command not found" during sorting: Claude Code isn't on PATH for the server. Restart it from a terminal where `claude` works, or pick Jev under Advanced.
- A batch failed: press Start sorting again. Finished batches are kept.
- ChatGPT not found or not signed in: it needs the ChatGPT desktop app or `codex`, with `codex login status` saying "Logged in using ChatGPT". API keys are not used.
- HEIC photos fail to open: `PY -m pip install -U pillow-heif`.
- Jev 401: the key in `.env` is wrong. Jev 400 "Invalid image dimensions": leave `JEV_MODEL` unset.
