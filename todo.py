#!/usr/bin/env python3
import json
import os
import sys
import time
import uuid
from pathlib import Path

NAME = "todo"
VERSION = "1.1.0"
PANEL_ID = "todo-main"

state = {
    "mode": "list",        # list | add | edit
    "selected": 0,
    "input": "",
    "editing_id": None,
}


def emit(obj):
    sys.stdout.write(json.dumps(obj, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def log(msg):
    sys.stderr.write(f"[{NAME}] {msg}\n")
    sys.stderr.flush()


def data_path():
    if os.environ.get("ZOT_TODO_FILE"):
        return Path(os.environ["ZOT_TODO_FILE"]).expanduser()
    if os.environ.get("ZOT_HOME"):
        return Path(os.environ["ZOT_HOME"]).expanduser() / "todos.json"
    return Path.home() / ".zot" / "todos.json"


TODO_FILE = data_path()


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def load_todos():
    try:
        if not TODO_FILE.exists():
            return []
        raw = json.loads(TODO_FILE.read_text())
        todos = []
        for t in raw if isinstance(raw, list) else []:
            # migrate the previous format: text -> title
            title = t.get("title", t.get("text", ""))
            todos.append({
                "id": t.get("id") or uuid.uuid4().hex[:8],
                "title": title,
                "body": t.get("body", ""),
                "done": bool(t.get("done", False)),
                "created_at": t.get("created_at", now()),
                "updated_at": t.get("updated_at", now()),
            })
        return todos
    except Exception as e:
        log(f"load failed: {e}")
        return []


def save_todos(todos):
    TODO_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = TODO_FILE.with_suffix(TODO_FILE.suffix + ".tmp")
    tmp.write_text(json.dumps(todos, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(TODO_FILE)


def clamp_selection(todos):
    if not todos:
        state["selected"] = 0
    else:
        state["selected"] = max(0, min(state["selected"], len(todos) - 1))


def selected_todo(todos=None):
    todos = todos if todos is not None else load_todos()
    clamp_selection(todos)
    if not todos:
        return None
    return todos[state["selected"]]


def find_todo(todos, ident):
    ident = str(ident or "").strip()
    if not ident:
        return None
    for t in todos:
        if t["id"] == ident:
            return t
    pref = [t for t in todos if t["id"].startswith(ident)]
    if len(pref) == 1:
        return pref[0]
    if ident.isdigit():
        idx = int(ident) - 1
        if 0 <= idx < len(todos):
            return todos[idx]
    return None


def add_todo(title, body=""):
    title = str(title or "").strip()
    if not title:
        return "Missing todo title."
    todos = load_todos()
    todos.append({
        "id": uuid.uuid4().hex[:8],
        "title": title,
        "body": str(body or ""),
        "done": False,
        "created_at": now(),
        "updated_at": now(),
    })
    save_todos(todos)
    state["selected"] = len(todos) - 1
    return f"Added: {title}"


def edit_todo(ident, title=None, body=None):
    todos = load_todos()
    t = find_todo(todos, ident)
    if not t:
        return f"Todo not found: {ident}"
    if title is not None:
        title = str(title).strip()
        if not title:
            return "Missing todo title."
        t["title"] = title
    if body is not None:
        t["body"] = str(body)
    t["updated_at"] = now()
    save_todos(todos)
    return f"Updated: {t['title']}"


def remove_todo(ident):
    todos = load_todos()
    t = find_todo(todos, ident)
    if not t:
        return f"Todo not found: {ident}"
    todos = [x for x in todos if x["id"] != t["id"]]
    save_todos(todos)
    clamp_selection(todos)
    return f"Removed: {t['title']}"


def set_done(ident, done=None):
    todos = load_todos()
    t = find_todo(todos, ident)
    if not t:
        return f"Todo not found: {ident}"
    t["done"] = (not t["done"]) if done is None else bool(done)
    t["updated_at"] = now()
    save_todos(todos)
    return f"{'Completed' if t['done'] else 'Reopened'}: {t['title']}"


def clear_done():
    todos = load_todos()
    before = len(todos)
    todos = [t for t in todos if not t["done"]]
    save_todos(todos)
    clamp_selection(todos)
    return f"Cleared {before - len(todos)} completed todo(s)."


def list_text(include_done=True):
    todos = [t for t in load_todos() if include_done or not t["done"]]
    if not todos:
        return "No todos."
    return "\n".join(f"{i}. {'✓' if t['done'] else '○'} {t['title']} ({t['id']})" for i, t in enumerate(todos, 1))


def visible_rows(todos, height=14):
    clamp_selection(todos)
    if len(todos) <= height:
        return 0, todos
    start = max(0, state["selected"] - height // 2)
    start = min(start, max(0, len(todos) - height))
    return start, todos[start:start + height]


def panel_lines():
    todos = load_todos()
    done_count = len([t for t in todos if t["done"]])
    lines = []

    if state["mode"] == "add":
        lines += [
            "",
            "  + New Todo",
            "",
            "  Title:",
            f"  {state['input']}█",
            "",
            "  Enter save • Esc cancel",
        ]
        return lines

    if state["mode"] == "edit":
        lines += [
            "",
            "  ✎ Edit Todo",
            "",
            "  Title:",
            f"  {state['input']}█",
            "",
            "  Enter save • Esc cancel",
        ]
        return lines

    lines.append("")
    lines.append(f"  Todos ({done_count}/{len(todos)} done)")
    lines.append("")

    if not todos:
        lines.append("  No todos yet.")
        lines.append("  Press a to add one.")
    else:
        start, rows = visible_rows(todos)
        if start > 0:
            lines.append(f"  ▲ {start} more")
        for i, t in enumerate(rows):
            real = start + i
            prefix = " ● " if real == state["selected"] else "   "
            check = "✓" if t["done"] else "○"
            title = t["title"]
            if len(title) > 80:
                title = title[:77] + "..."
            lines.append(f"{prefix}{check} {title}")
        remaining = len(todos) - start - len(rows)
        if remaining > 0:
            lines.append(f"  ▼ {remaining} more")

    lines.append("")
    lines.append("  ↑↓/jk navigate • x/space complete • a add • e edit • d delete • c clear done • Esc close")
    return lines


def open_panel_response(msg_id):
    emit({
        "type": "command_response",
        "id": msg_id,
        "action": "open_panel",
        "open_panel": {
            "id": PANEL_ID,
            "title": "todo",
            "lines": panel_lines(),
            "footer": "",
        },
    })


def render_panel():
    emit({"type": "panel_render", "panel_id": PANEL_ID, "title": "todo", "lines": panel_lines(), "footer": ""})


def close_panel():
    emit({"type": "panel_close", "panel_id": PANEL_ID})


def handle_panel_key(msg):
    key = msg.get("key")
    text = msg.get("text", "")

    if state["mode"] in ("add", "edit"):
        if key == "esc":
            state["mode"] = "list"
            state["input"] = ""
            state["editing_id"] = None
            render_panel()
            return
        if key == "backspace":
            state["input"] = state["input"][:-1]
            render_panel()
            return
        if key == "enter":
            title = state["input"].strip()
            if title:
                if state["mode"] == "add":
                    add_todo(title)
                else:
                    edit_todo(state["editing_id"], title=title)
            state["mode"] = "list"
            state["input"] = ""
            state["editing_id"] = None
            render_panel()
            return
        if key == "rune" and text:
            state["input"] += text
            render_panel()
            return
        return

    todos = load_todos()
    if key in ("esc",) or (key == "rune" and text == "q"):
        close_panel()
        return
    if key == "up" or (key == "rune" and text == "k"):
        state["selected"] = max(0, state["selected"] - 1)
        render_panel()
        return
    if key == "down" or (key == "rune" and text == "j"):
        state["selected"] = min(max(0, len(todos) - 1), state["selected"] + 1)
        render_panel()
        return
    if key in ("enter", "space") or (key == "rune" and text in (" ", "x")):
        t = selected_todo(todos)
        if t:
            set_done(t["id"], None)
        render_panel()
        return
    if key == "rune" and text == "a":
        state["mode"] = "add"
        state["input"] = ""
        render_panel()
        return
    if key == "rune" and text == "e":
        t = selected_todo(todos)
        if t:
            state["mode"] = "edit"
            state["editing_id"] = t["id"]
            state["input"] = t["title"]
        render_panel()
        return
    if key in ("delete", "backspace") or (key == "rune" and text == "d"):
        t = selected_todo(todos)
        if t:
            remove_todo(t["id"])
        render_panel()
        return
    if key == "rune" and text == "c":
        clear_done()
        render_panel()
        return
    if key == "rune" and text == "r":
        render_panel()
        return


def command_help():
    return """/todo opens the interactive todo dashboard.

Inside the dashboard:
  ↑↓/j/k      navigate
  x/space     complete / reopen
  a           add directly in the dashboard
  e           edit selected todo directly
  d/delete    remove selected todo
  c           clear completed todos
  esc/q       close

Command forms also work:
  /todo add <title>
  /todo edit <id|number> <title>
  /todo done <id|number>
  /todo undone <id|number>
  /todo remove <id|number>
  /todo clear-done"""


def handle_command(msg):
    args = (msg.get("args") or "").strip()
    if not args:
        state["mode"] = "list"
        open_panel_response(msg.get("id"))
        return

    parts = args.split(maxsplit=1)
    op = parts[0].lower()
    rest = parts[1] if len(parts) > 1 else ""
    out = None
    if op in ("help", "h", "-h", "--help"):
        out = command_help()
    elif op in ("list", "ls", "l"):
        out = list_text(True)
    elif op in ("open", "o"):
        out = list_text(False)
    elif op in ("add", "a", "new", "create"):
        out = add_todo(rest)
    elif op in ("edit", "e"):
        p = rest.split(maxsplit=1)
        out = "Usage: /todo edit <id|number> <title>" if len(p) != 2 else edit_todo(p[0], title=p[1])
    elif op in ("remove", "rm", "delete", "del", "r"):
        out = remove_todo(rest)
    elif op in ("done", "d"):
        out = set_done(rest, True)
    elif op in ("undone", "reopen", "u"):
        out = set_done(rest, False)
    elif op in ("clear-done", "clear", "c"):
        out = clear_done()
    else:
        out = f"Unknown command: {op}\n\n{command_help()}"
    emit({"type": "command_response", "id": msg.get("id"), "action": "display", "display": out})


def tool_result(id_, text):
    emit({"type": "tool_result", "id": id_, "content": [{"type": "text", "text": text}]})


def register():
    emit({"type": "hello", "name": NAME, "version": VERSION, "capabilities": ["commands", "tools"]})
    emit({"type": "register_command", "name": "todo", "description": "Open an interactive todo dashboard"})
    schema = {
        "type": "object",
        "properties": {
            "action": {"type": "string", "enum": ["list", "add", "toggle", "done", "undone", "edit", "remove", "clear"]},
            "id": {"type": "string"},
            "title": {"type": "string"},
            "body": {"type": "string"},
        },
        "required": ["action"],
    }
    emit({"type": "register_tool", "name": "todo", "description": "Manage the local todo list. Actions: list, add, toggle, done, undone, edit, remove, clear.", "schema": schema})
    # Backwards-compatible individual tools.
    emit({"type": "register_tool", "name": "todo_add", "description": "Create a todo.", "schema": {"type": "object", "properties": {"text": {"type": "string"}, "title": {"type": "string"}}, "required": []}})
    emit({"type": "register_tool", "name": "todo_list", "description": "List todos.", "schema": {"type": "object", "properties": {"include_done": {"type": "boolean", "default": True}}, "required": []}})
    emit({"type": "register_tool", "name": "todo_edit", "description": "Edit a todo.", "schema": {"type": "object", "properties": {"id": {"type": "string"}, "text": {"type": "string"}, "title": {"type": "string"}}, "required": ["id"]}})
    emit({"type": "register_tool", "name": "todo_remove", "description": "Remove a todo.", "schema": {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}})
    emit({"type": "register_tool", "name": "todo_done", "description": "Mark todo done/undone.", "schema": {"type": "object", "properties": {"id": {"type": "string"}, "done": {"type": "boolean", "default": True}}, "required": ["id"]}})
    emit({"type": "register_tool", "name": "todo_clear_done", "description": "Clear completed todos.", "schema": {"type": "object", "properties": {}, "required": []}})
    emit({"type": "ready"})


def handle_tool(msg):
    name = msg.get("name")
    args = msg.get("args") or {}
    id_ = msg.get("id")
    if name == "todo":
        action = args.get("action")
        if action == "list": tool_result(id_, list_text(True))
        elif action == "add": tool_result(id_, add_todo(args.get("title", ""), args.get("body", "")))
        elif action == "toggle": tool_result(id_, set_done(args.get("id"), None))
        elif action == "done": tool_result(id_, set_done(args.get("id"), True))
        elif action == "undone": tool_result(id_, set_done(args.get("id"), False))
        elif action == "edit": tool_result(id_, edit_todo(args.get("id"), title=args.get("title"), body=args.get("body")))
        elif action in ("remove", "delete"): tool_result(id_, remove_todo(args.get("id")))
        elif action == "clear": tool_result(id_, clear_done())
        else: tool_result(id_, f"Unknown todo action: {action}")
        return
    if name == "todo_add":
        tool_result(id_, add_todo(args.get("title") or args.get("text", "")))
    elif name == "todo_list":
        tool_result(id_, list_text(bool(args.get("include_done", True))))
    elif name == "todo_edit":
        tool_result(id_, edit_todo(args.get("id"), title=args.get("title") or args.get("text")))
    elif name == "todo_remove":
        tool_result(id_, remove_todo(args.get("id")))
    elif name == "todo_done":
        tool_result(id_, set_done(args.get("id"), bool(args.get("done", True))))
    elif name == "todo_clear_done":
        tool_result(id_, clear_done())


def main():
    register()
    for line in sys.stdin:
        try:
            msg = json.loads(line)
            typ = msg.get("type")
            if typ == "command_invoked" and msg.get("name") == "todo":
                handle_command(msg)
            elif typ == "tool_call":
                handle_tool(msg)
            elif typ == "panel_key" and msg.get("panel_id") == PANEL_ID:
                handle_panel_key(msg)
            elif typ == "panel_close" and msg.get("panel_id") == PANEL_ID:
                state["mode"] = "list"
            elif typ == "shutdown":
                emit({"type": "shutdown_ack"})
                break
        except Exception as e:
            log(f"error: {e}")
            if 'msg' in locals() and msg.get("type") == "tool_call":
                tool_result(msg.get("id"), f"todo error: {e}")


if __name__ == "__main__":
    main()
