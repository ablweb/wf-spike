#!/bin/bash
# PreToolUse hook on Bash (settings.json has it when a role of .claude/wf.json is marked `shell: true`). The main session's shell is the operator's own: no word from
# here. A subagent has a shell only through this hook: the role must be marked shell, its working directory an agent worktree of this project, and its command
# then runs in the jail (jail.sh: read-only filesystem, the worktree writable, no network, no home, no state folder). No `Bash` allow rule exists, so a call that
# this hook does not allow is refused by the subagent's permission mode (dontAsk): when the hook is missing or skipped, the agent has no shell, not an open one.
# Claude Code gives the hook `agent_id` and `agent_type` for a call made inside a subagent, and lets it replace the tool input (`updatedInput`).
set -uo pipefail
in=$(cat); agent=$(jq -r '.agent_id // empty' <<<"$in")
[ -n "$agent" ] || exit 0
HERE=$(dirname "$(readlink -f "${BASH_SOURCE[0]}")"); proj=$(realpath -m -- "${CLAUDE_PROJECT_DIR:-$HERE/../..}")
type=$(jq -r '.agent_type // empty' <<<"$in"); cwd=$(jq -r '.cwd // empty' <<<"$in"); cmd=$(jq -r '.tool_input.command // empty' <<<"$in")
answer() { # DECISION REASON [TOOL_INPUT]
  jq -nc --arg d "$1" --arg r "$2" --argjson i "${3:-null}" '{hookSpecificOutput: ({hookEventName: "PreToolUse", permissionDecision: $d, permissionDecisionReason: $r} + (if $i != null then {updatedInput: $i} else {} end))}'; exit 0; }
jq -e --arg t "$type" '.agents.roles[$t] | type == "object" and .shell == true' "$HERE/../wf.json" >/dev/null 2>&1 || answer deny "the role '$type' has no shell"
top=$(git -C "$cwd" rev-parse --show-toplevel 2>/dev/null) && top=$(realpath -e -- "$top") || answer deny "the working directory is not a git worktree"
case $top in "$proj"/.claude/worktrees/*) ;; *) answer deny "a shell runs only in an agent worktree of this project";; esac
[ -n "$cmd" ] || answer deny "no command"
new=$(printf '%q ' "$HERE/jail.sh" "$top" bash -c "cd $(printf '%q' "$cwd") && $cmd")
answer allow "runs in the jail: no network, no home, only the worktree writable" "$(jq -c --arg c "$new" '.tool_input + {command: $c}' <<<"$in")"
