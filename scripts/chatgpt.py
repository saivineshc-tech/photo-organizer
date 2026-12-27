"""ChatGPT as a backup for sorting, through OpenAI's Codex tool and the ChatGPT plan it is signed in to.
Only used when the person turned it on and Claude's limit ran out.
"""
import glob, os, shutil, subprocess, tempfile


def find():
    """The codex command, or the copy that comes with the ChatGPT desktop app on Windows."""
    found = shutil.which("codex")
    if not found and os.environ.get("LOCALAPPDATA"):
        found = max(glob.glob(os.path.join(os.environ["LOCALAPPDATA"], "OpenAI", "Codex", "bin", "*", "codex.exe")),
                    key=os.path.getmtime, default=None)
    return found


def _env():  # an API key would be billed per use, so only the ChatGPT sign-in is used
    return {k: v for k, v in os.environ.items() if k not in ("OPENAI_API_KEY", "CODEX_API_KEY")}


def problem():
    """Why ChatGPT can't be used, or None when it is ready."""
    tool = find()
    if not tool:
        return "ChatGPT's Codex tool was not found. Install the ChatGPT app or Codex, and sign in."
    try:
        r = subprocess.run([tool, "login", "status"], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=30, env=_env())
    except (OSError, subprocess.TimeoutExpired):
        return "ChatGPT's Codex tool did not start."
    if "using ChatGPT" not in r.stdout + r.stderr:
        return "Codex is not signed in with ChatGPT. Open Codex and sign in with your ChatGPT account."
    return None


def ask(prompt, images, cwd):
    """Returns (answer, everything else it printed). It can't run commands, and nothing is kept in Codex's history."""
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "answer.txt")
        cmd = [find(), "exec", "--ephemeral", "--ignore-user-config", "--ignore-rules", "--skip-git-repo-check",
               "-s", "read-only", "-c", "features.shell_tool=false", "-c", "features.apps=false", "-c", "features.plugins=false",
               "-c", "web_search=disabled", "-c", "project_doc_max_bytes=0",
               "-c", "model_reasoning_effort=" + os.environ.get("CHATGPT_EFFORT", "low"), "-o", out]
        if os.environ.get("CHATGPT_MODEL"):
            cmd += ["-m", os.environ["CHATGPT_MODEL"]]
        for p in images:
            cmd += ["-i", os.path.relpath(p, cwd)]
        r = subprocess.run(cmd + ["-"], cwd=cwd, input=prompt, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=900, env=_env())
        answer = open(out, encoding="utf-8").read() if os.path.exists(out) else ""
        return answer, r.stderr + r.stdout
