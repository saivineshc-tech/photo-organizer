# Photo Organizer

Point Claude at your camera roll. It looks at every photo and video, sorts them into folders, finds look-alikes and groups people, and you watch it happen on a page on your own computer.

![A finished sort, shown with drawn placeholder pictures](docs/preview.png)

- **Sorts photos and videos** into folders such as Personal, Family and Friends, Travel, Work, Documents, Screenshots and Memes. Rename them or make your own.
- **Finds people.** Makes Solo, Two people and Group folders, plus one for each person who appears often. Say which one is you to get "Me alone" and "Me with others".
- **Finds duplicates and look-alikes**, and puts them in a `_Review` folder for you to check.
- **Favorites, delete and undo.** Star photos into a Favorites folder. Delete sends the sorted copy to a Photo dump folder, and you can put it back.
- **Share (Windows).** Pick photos and drag or paste them all into WhatsApp or another app.
- **History.** Reopen past sorts and see what you deleted, moved or starred.
- **Never changes your originals.** It only reads them and works on copies.

## What you need

- A Windows PC, Mac or Linux computer with [Python 3.9 or newer](https://www.python.org/downloads/)
- [Claude Code](https://claude.com/claude-code), signed in with your Claude plan. It does the sorting, and no API key is needed.
- Free space for the copies: about the same size as your photos. Finding people makes more copies. On a Mac, the sorted copies usually take no extra space.
- Optional: [ffmpeg](https://ffmpeg.org/download.html), for video previews

## Install

**Easiest: ask Claude.** Open Claude Code and paste:

```
Set up and open https://github.com/saivineshc-tech/photo-organizer
```

**Or do it yourself:**

1. On this page, click **Code**, then **Download ZIP**, and unzip it.
2. Open the folder and start it:
   - **Windows:** double-click **Photo Organizer.cmd**. If Windows shows a warning, click **More info**, then **Run anyway**.
   - **Mac:** open Terminal, type `bash `, drag **start.sh** into the window and press Enter.
   - **Linux:** run `bash start.sh`. On Ubuntu or Debian, run `sudo apt install python3-venv` first.

The first start sets everything up and takes a few minutes. The page then opens at http://127.0.0.1:8765. Keep the window open while you use it, and close it to stop.

On Windows, setup also puts a **Photo Organizer** icon on your Desktop. Use it to open the app next time. If you move the folder, open **Photo Organizer.cmd** from its new place.

## Use it

1. Click **Choose folder** and pick your photos. A Google Takeout or Apple Photos export works, or any folder.
2. Choose where the sorted copies should go.
3. Click **Start sorting**. The first run is a test with 100 files. When you're happy with it, untick the sample under **Advanced** and sort everything.

| Button | What it does |
|---|---|
| Click a folder | Browse it. Click a photo to see it full size, and use the arrow keys to move on. |
| **Select** | Pick many photos to share, favorite or delete together. Shift-click picks a range. |
| **Share** (Windows) | Copies the photos you picked, and opens a small box you can drag into a chat or folder. Ctrl+V works too. |
| **Favorite** (or F) | Copies the photo to a `Favorites` folder. |
| **Delete** | Moves that copy to a `Photo dump` folder. Your original stays. |
| **Dump** | Shows what you deleted, so you can put it back. |
| **People** | Finds the people in your photos. |
| **History** | Past sorts and a dated list of changes. |
| **Edit folders** | Rename folders and describe what goes in each. |

`Favorites`, `Photo dump` and `People sorted` are made next to your sorted folder.

Want to try it without your own photos? On a Mac or Linux, run `bash start.sh --demo`. On Windows, run `.venv\Scripts\python.exe scripts\demo.py` once, then open http://127.0.0.1:8765/?demo while Photo Organizer is running.

## Privacy

- **Sorting sends small previews to Claude.** Claude has to see a photo to sort it, so contact sheets of small previews are read through your own Claude account. Full-size originals are not sent.
- **ChatGPT is optional and off at first.** Tick **If Claude's limit runs out, let ChatGPT finish** under Advanced, and small previews of the remaining photos go to OpenAI through your own ChatGPT account. On a work account, they go through that account.
- **Finding people runs on your computer.** Nothing is uploaded, nobody is named, and the face measurements are not saved. A small picture of each person's face is kept in `dashboard/data/` for the page. Some places have laws about grouping other people by their faces, so check yours.
- **The page is only for this computer.** It listens on `127.0.0.1`, and previews and history stay in the program's own folder.
- **Jev is optional and paid.** If you choose it under Advanced, a small preview of each file goes to [TypeSafe](https://typesafe.ai) instead. It shows an estimate and asks first. To use it, copy `.env.example` to `.env` and add your key.

## Good to know

- Claude and the face matching make mistakes. Check the results before you delete anything.
- One person can end up with two folders, for example with and without glasses. Statues, posters and passers-by can count as people.
- Sorting uses your Claude plan's limits. Large libraries use more. If the limit runs out, finished photos are kept and you can continue later, or let ChatGPT finish. That needs the ChatGPT desktop app or [Codex](https://developers.openai.com/codex), signed in with ChatGPT. It uses your ChatGPT plan, then any ChatGPT credits you have.
- Switching to ChatGPT was tested on drawings with a simulated Claude limit, not on real photos.
- Tested on Windows 11. The app also starts on Ubuntu, but its setup script has not been tested to the end there, and nothing has been tested on a Mac yet. Please open an issue if something doesn't work.

## If something goes wrong

| Problem | Try |
|---|---|
| "Claude Code isn't installed" | Install it, run `claude` once to sign in, then start Photo Organizer again. |
| The page doesn't open | Go to http://127.0.0.1:8765 while the window is open. |
| Port 8765 is in use | Start it with another port, for example `PORT=8766 bash start.sh`. |
| Videos have grey previews | Install ffmpeg, then sort again. |
| Setup did not finish | Check your internet connection, delete the `.venv` folder and start again. |

To remove it, delete its folder and the Desktop icon. Your photos and sorted folders are stored elsewhere and stay.

## Credits and license

MIT, see [LICENSE](LICENSE). Photo Organizer is a modified version of [claude-photo-sorter](https://github.com/kairothq/claude-photo-sorter) by Divy Kairoth, by way of [Claude-Photo-Organizer-](https://github.com/operationsteamwscube-pixel/Claude-Photo-Organizer-) by WsCube Tech. It adds people sorting, favorites, delete and undo, history, multi-select and Windows support.

Face models come from [OpenCV Zoo](https://github.com/opencv/opencv_zoo) and are downloaded when you first use People: YuNet (MIT) and SFace (Apache 2.0).

This is an independent project. It is not made or endorsed by Anthropic.
