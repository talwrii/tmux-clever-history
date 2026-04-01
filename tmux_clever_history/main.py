import sys
import subprocess
from pathlib import Path

HISTORY_FILE = Path.home() / ".tmux_clever_history"
MAX_ENTRIES = 500


# ── tmux interaction ──────────────────────────────────────────────────────────

def tmux(*args: str) -> str:
    result = subprocess.run(["tmux", *args], capture_output=True, text=True)
    return result.stdout.strip()

def notify(msg: str):
    tmux("display-message", msg)

def current_window_id() -> str:
    return tmux("display-message", "-p", "#{window_id}")

def select_window(window_id: str):
    tmux("select-window", "-t", window_id)


# ── history file ──────────────────────────────────────────────────────────────

def read_history() -> list[str]:
    if not HISTORY_FILE.exists():
        return []
    return [l for l in HISTORY_FILE.read_text().splitlines() if l.strip()]

def write_history(entries: list[str]):
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text("\n".join(entries[-MAX_ENTRIES:]) + "\n" if entries else "")

def push(value: str):
    entries = read_history()
    entries = [e for e in entries if e != value]
    entries.append(value)
    write_history(entries)

def unique_entries(entries: list[str]) -> list[str]:
    """Deduplicated, newest first."""
    seen = set()
    result = []
    for e in reversed(entries):
        if e not in seen:
            seen.add(e)
            result.append(e)
    return result

def without_current(entries: list[str]) -> list[str]:
    current = current_window_id()
    return [e for e in entries if e != current]


# ── commands ──────────────────────────────────────────────────────────────────

def cmd_hook(window_id: str):
    if not window_id:
        return
    existing = tmux("list-windows", "-a", "-F", "#{window_id}")
    if window_id in existing.splitlines():
        push(window_id)

def cmd_navigate(n: int, promote: int | None = None):
    entries = without_current(list(reversed(read_history())))
    if not entries:
        notify("tmux-clever-history: no history")
        return
    if promote is not None:
        if promote > len(entries):
            notify(f"tmux-clever-history: only {len(entries)} entries")
            return
        push(entries[promote - 1])
        entries = without_current(list(reversed(read_history())))
    if n > len(entries):
        notify(f"tmux-clever-history: only {len(entries)} entries")
        return
    select_window(entries[n - 1])

def cmd_unique(n: int, promote: int | None = None):
    entries = without_current(unique_entries(read_history()))
    if not entries:
        notify("tmux-clever-history: no history")
        return
    if promote is not None:
        if promote > len(entries):
            notify(f"tmux-clever-history: only {len(entries)} unique entries")
            return
        push(entries[promote - 1])
        entries = without_current(unique_entries(read_history()))
    if n > len(entries):
        notify(f"tmux-clever-history: only {len(entries)} unique entries")
        return
    select_window(entries[n - 1])

def cmd_list(use_unique: bool = False):
    entries = without_current(
        unique_entries(read_history()) if use_unique else list(reversed(read_history()))
    )
    if not entries:
        print("(empty)")
        return
    window_names = {}
    raw = tmux("list-windows", "-a", "-F", "#{window_id} #{session_name}:#{window_index} #{window_name}")
    for line in raw.splitlines():
        parts = line.split(" ", 2)
        if len(parts) == 3:
            window_names[parts[0]] = f"{parts[1]} ({parts[2]})"

    for i, wid in enumerate(entries, 1):
        label = window_names.get(wid, wid)
        print(f"{i:>3}  {wid}  {label}")
    print(f"\n{len(entries)} {'unique ' if use_unique else ''}entries")

def cmd_clear():
    write_history([])
    print("history cleared")


# ── entry point ───────────────────────────────────────────────────────────────

def die(msg: str):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)

def main():
    args = sys.argv[1:]

    if not args:
        print("Usage: tmux-clever-history <N> [<M>] | --unique <N> [<M>] | hook <window_id> | list | clear")
        sys.exit(0)

    if args[0] == "hook":
        window_id = args[1] if len(args) > 1 else ""
        cmd_hook(window_id)

    elif args[0] == "list":
        cmd_list("--unique" in args)

    elif args[0] == "clear":
        cmd_clear()

    elif args[0] == "--unique":
        rest = args[1:]
        if not rest:
            die("--unique requires at least one position argument")
        try:
            nums = [int(x) for x in rest[:2]]
        except ValueError:
            die("positions must be integers")
        if any(n < 1 for n in nums):
            die("positions must be >= 1")
        if len(nums) == 1:
            cmd_unique(nums[0])
        else:
            promote, go_to = nums[0], nums[1]
            cmd_unique(go_to, promote=promote)

    else:
        try:
            nums = [int(x) for x in args[:2]]
        except ValueError:
            die(f"unknown argument: {args[0]!r}")
        if any(n < 1 for n in nums):
            die("positions must be >= 1")
        if len(nums) == 1:
            cmd_navigate(nums[0])
        else:
            promote, go_to = nums[0], nums[1]
            cmd_navigate(go_to, promote=promote)