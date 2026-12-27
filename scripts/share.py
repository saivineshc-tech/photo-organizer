"""Share picked photos with another app (Windows): copies them, so Ctrl+V pastes them into a chat,
and shows a small box on top of the other windows that can be dragged there.
Files are only offered as copies, so the other app cannot move the originals.
"""
import os, subprocess, sys, tempfile, threading

BOX = r'''
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
$list = $env:PHOTO_SHARE_LIST
$files = New-Object System.Collections.Specialized.StringCollection
[IO.File]::ReadAllLines($list) | ForEach-Object { [void]$files.Add($_) }
[IO.File]::Delete($list)
$data = New-Object Windows.Forms.DataObject
$data.SetFileDropList($files)
$data.SetData("Preferred DropEffect", (New-Object IO.MemoryStream (,[byte[]](1,0,0,0))))
if (-not $env:PHOTO_SHARE_TEST) { [Windows.Forms.Clipboard]::SetDataObject($data, $true, 10, 100) }
$n = if ($files.Count -eq 1) { "1 photo" } else { "$($files.Count) photos" }
$f = New-Object Windows.Forms.Form
$f.Text = "Photo Organizer"; $f.FormBorderStyle = "FixedToolWindow"; $f.TopMost = $true; $f.ShowInTaskbar = $true
$f.StartPosition = "Manual"; $f.ClientSize = New-Object Drawing.Size 300, 130; $f.BackColor = [Drawing.Color]::White
$a = [Windows.Forms.Screen]::PrimaryScreen.WorkingArea
$f.Location = New-Object Drawing.Point ($a.Right - $f.Width - 24), ($a.Bottom - $f.Height - 24)
$l = New-Object Windows.Forms.Label
$l.Dock = "Fill"; $l.TextAlign = "MiddleCenter"; $l.Cursor = [Windows.Forms.Cursors]::Hand
$l.Font = New-Object Drawing.Font "Segoe UI", 12
$l.Text = "Drag $n from here`ninto a chat or folder`n`nor click there and press Ctrl+V"
$l.Add_MouseDown({ [void]$l.DoDragDrop($data, [Windows.Forms.DragDropEffects]::Copy) })
$f.Controls.Add($l)
$f.Add_Shown({ [Console]::Out.WriteLine("ready $($files.Count)"); [Console]::Out.Flush(); if ($env:PHOTO_SHARE_TEST) { $f.Close() } })
[void]$f.ShowDialog()
'''
AVAILABLE = sys.platform.startswith("win")
box, lock = None, threading.Lock()


def share(paths):
    global box
    if not AVAILABLE:
        raise ValueError("Sharing from here works on Windows only.")
    here = [os.path.normpath(p) for p in paths if os.path.isfile(p)]
    if not here:
        raise ValueError("Those photos are not in their folder any more.")
    with lock:
        if box and box.poll() is None:
            box.terminate()   # one box at a time
        fd, name = tempfile.mkstemp(suffix=".txt")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write("\n".join(here))
        box = subprocess.Popen(["powershell", "-NoProfile", "-STA", "-Command", BOX], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                               text=True, env={**os.environ, "PHOTO_SHARE_LIST": name}, creationflags=0x08000000)
        if not box.stdout.readline().startswith("ready"):
            if os.path.exists(name):
                os.remove(name)
            raise ValueError("Windows could not get the photos ready to share. Try again.")
    return len(here)
