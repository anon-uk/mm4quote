# "Workspace offline" (Codex), 2026-10-30: what was checked and how to recover

## Symptom
The user reported that Codex shows the project workspace as offline.

## What Claude checked (from Claude's own cloud session)
| Check | Command | Result |
|---|---|---|
| Codex's workspace visible here? | `ls -la /workspace /workspace/.mm4quote-env` | No such directory |
| Where Codex keeps its setup | `grep -n workspace docs/ACTIONS.md` | Codex's own notes: `/workspace/mm4quote`, venv and tools in `/workspace/.mm4quote-env/` |
| GitHub reachable, latest work there? | `git ls-remote origin` | `refs/heads/main` = `9bbfb0c`, the latest commit; nothing unpushed |
| Remote | `git remote -v` | `https://github.com/anon-uk/mm4quote` |

## Findings
- **Fact:** Claude and Codex run in separate environments. Claude's session is a cloud
  container with the repo at `/home/user/mm4quote`. Codex's notes place its checkout and
  tools under `/workspace/`, which does not exist in Claude's container. Neither assistant
  can see or restart the other's machine.
- **Fact:** the GitHub repo is reachable and holds all work up to `9bbfb0c`. Nothing was
  lost.
- **Inference (not verified):** Codex's environment most likely stopped, or was reclaimed
  after inactivity. Cloud workspaces of this kind are typically shut down when idle,
  taking their local files (venv, extracted assets, uncommitted edits) with them.
  Claude cannot see Codex's error message or status, so the exact cause is unknown.

## Recovery (for Codex or anyone starting fresh)
1. Start a new workspace and clone `https://github.com/anon-uk/mm4quote`.
2. Run `tools/setup.sh`. It builds `tools/bin/xkas` and installs the patched cynes emulator
   and, on Linux, Mesen 2 into `tools/mesen/`.
3. Run `./build.sh` and then `tools/check.sh`. The check must report the vanilla build as
   identical to MM4 (U).
4. Read `docs/HANDOFF_GPT.md`, then `CLAUDE.md` and the end of `docs/ACTIONS.md`.
5. Anything that lived only in the old workspace is gone, and must be re-supplied by the
   user if needed. This covers the user's source art, NSF and WAV files, and any edits
   that were never committed. These were deliberately never committed.

## How to diagnose this next time
1. Check that GitHub has the latest work: `git ls-remote origin` should match the local
   `git log -1`. If it does, nothing is lost.
2. Remember that each assistant's environment is its own. A workspace "offline" in one
   tool says nothing about the repo or the other assistant's session.
3. Ask for the exact message or status screen from the tool reporting offline. Without
   it, the cause can only be guessed.
4. Recover by re-cloning and running `tools/setup.sh`, as above. Keep everything
   important committed and pushed, so a lost workspace costs only setup time.
