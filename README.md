# agent-nowledge

A Claude Code skill: find old coding-agent conversations in Nowledge Mem, list them by project, and continue a chosen one in Claude Code.

Forked from [Xiangyu-Li97/v42-nowledge](https://github.com/Xiangyu-Li97/v42-nowledge). This fork removes Vibe42 (a paid app) and the bulk import.

## What it does

- Reads threads from Nowledge Mem with `nmem --json threads list/show`. It never writes to Nowledge Mem.
- Excludes subagent, headless, scaffold, dispatch and too-short conversations by fixed rules.
- Groups the rest by Git project, newest first. Conversations with no usable directory go last.
- For a chosen item, prints `claude --resume <id>` (native Claude Code sessions whose local file still exists) or writes a short handoff file and prints a `claude '<prompt>'` command. You run the command.
- Keeps its state in `~/.local/share/agent-nowledge/` (mode 0700).

## Requirements

- Nowledge Mem running, with the `nmem` CLI connected (`nmem status` shows `ok`). Sessions must already be saved in Nowledge Mem.
- Python 3.9+ (standard library only).
- Claude Code.

## Install

```bash
git clone https://github.com/marcuslannister/agent-nowledge.git ~/.claude/skills/agent-nowledge
```

Then ask Claude Code: "use agent-nowledge to list my old conversations".

## Use the script directly

```bash
python3 -I triage.py list            # write and print the checklist
python3 -I triage.py prepare 3       # JSON facts for item 3
python3 -I triage.py mark 3 restored # pending | ignored | ready | restored | failed
```

## Test

```bash
python3 -I test_triage.py
```

## Undo

```bash
trash ~/.local/share/agent-nowledge   # or rm -r
```

## License

MIT. See [LICENSE](./LICENSE).
