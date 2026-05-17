# zot-todo

Interactive local todo dashboard for zot. Written in Python.

## Install

```bash
zot ext install https://github.com/patriceckhart/zot-todo
```

Restart zot after installing.

## Usage

Type:

```text
/todo
```

This opens an interactive dashboard.

```text
  Todos (1/3 done)

 ▸ ○ Fix login bug
   ○ Refactor auth module
   ✓ Set up CI pipeline

  ↑↓/jk navigate • x/space complete • a add • e edit • d delete • c clear done • Esc close
```

Keys:

| Key | Action |
|-----|--------|
| `↑` / `k` | Move up |
| `↓` / `j` | Move down |
| `x` / `Space` / `Enter` | Toggle done/undone |
| `a` | Add directly in the dashboard |
| `e` | Edit selected todo directly |
| `d` / `Delete` | Delete selected todo |
| `c` | Clear completed todos |
| `Esc` / `q` | Close |

Command forms also work:

```text
/todo add buy milk
/todo edit 1 buy oat milk
/todo done 1
/todo undone 1
/todo remove 1
/todo clear-done
```

Todos are stored locally in `$ZOT_HOME/todos.json`, or `~/.zot/todos.json` if `ZOT_HOME` is not set. Override with `ZOT_TODO_FILE=/path/to/todos.json`.

## License

MIT
