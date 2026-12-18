---
name: agent-nowledge
description: Find old local coding-agent conversations (Claude Code, Codex, Cursor, Antigravity, Grok, OpenCode and others) that Nowledge Mem already holds, list them by project, and continue a chosen one in Claude Code. Read-only toward Nowledge Mem. Use when the user wants to review, triage or resume old agent conversations. No Vibe42 needed.
disable-model-invocation: true
---

# agent-nowledge

Find old agent conversations in Nowledge Mem and continue the useful ones in Claude Code.

## Rules

1. Do not write to Nowledge Mem. Use only `nmem --json threads list` and `threads show` (through `triage.py`). Do not import, sync, delete or move threads.
2. Do not install hooks or plugins, and do not change agent or Nowledge Mem settings.
3. Do not start `claude` for the user. Print the command; the user runs it.
4. Write files only in `~/.local/share/agent-nowledge/` (mode 0700). Never write into a code repository.
5. Exclude only by the objective rules in `triage.py`. Do not drop conversations by your own opinion.

`triage.py` is in the same folder as this file. Below, `T` means `python3 -I <this folder>/triage.py`.

## Step 1: Check Nowledge Mem

Run `nmem status`. If the status is not `ok`, tell the user to start Nowledge Mem and stop. Do not install anything.

## Step 2: List

Run `T list`. It reads all threads, applies the exclusion rules, groups the rest by Git project (newest first), puts uncertain directories (no path, temp, home, missing) at the end, and writes `checklist.md`.

Exclusion rules (counted in the summary line):

- `self`: this skill's own sessions (`agent-nowledge`, `v42-nowledge`).
- `headless`: Antigravity sessions with no workspace.
- `scaffold`: scratchpad, temp agent folders, Grok worktrees.
- `dispatch`: titles that look like agent-to-agent task prompts.
- `short`: fewer than 4 messages, empty title, or a slash command only.

Show the user the summary line and the list of groups with counts. Do not paste the full checklist if it is long; give its path. Ask which item numbers to continue, ignore, or which group to look at.

## Step 3: Prepare one item

For each number the user picks, run `T prepare <n>`. It prints JSON with:

- `path_ok`: the original directory exists.
- `risky_files`: files in that directory that change Claude Code behavior (hooks, MCP servers, `CLAUDE.md`).
- `resume_cmd`: set only when the item is a Claude Code session and its local JSONL still exists.
- `start_cmd`: starts `claude` in that directory with a prompt that reads the handoff file.
- `handoff_file`: where to write the handoff.
- `messages`: the conversation (each message cut to 1500 characters).

Then:

1. If `resume_cmd` is set, give it to the user as the first choice. It keeps the full original context.
2. Otherwise, write the handoff file at `handoff_file`, at most 800 characters: goal, decisions, files, open questions, next steps, and the `thread_id` (so the next agent can run `nmem threads show <id>` for more). Then give `start_cmd`.
3. If `path_ok` is false, ask the user for the target directory. Make the command with that directory, quoted with single quotes. Do not guess.
4. If `risky_files` is not empty, name the files and tell the user to check them before running the command. In the user's own projects this is usually fine.
5. Run `T mark <n> ready`.

## Step 4: Track status

When the user says an item is done, ignored or failed, run `T mark <n> restored|ignored|failed`. `T list` keeps statuses by thread ID, so a new list does not lose them.

## Undo

Delete `~/.local/share/agent-nowledge/`. Nothing else was changed.

## Not in this version

- Import of sessions that Nowledge Mem does not have yet. Planned: import one session only when the user picks it, after explicit approval.
- Detection of subagent sessions by parent ID. `nmem threads list` does not return that metadata.
