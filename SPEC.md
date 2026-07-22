# Chores Agent — MVP Spec

## Problem

Household chores ("call the dentist," "RSVP to the party," "get school
supplies") get remembered mid-activity, away from a keyboard. Texting each
other as reminders is lossy — some get done, some get forgotten. Asana alone
is too heavyweight to reach for in the moment.

## Goal

Capture a chore the instant it's remembered — typed or dictated, from
laptop or phone — with zero setup friction, and have it land in Asana
correctly assigned. Later, report it done in natural language and have the
right task get marked complete, even if the wording doesn't match the
original.

## Success criteria (MVP)

- [ ] Say/type `create chore <text>` from the phone (via a Claude Code
      Remote cloud session) or the laptop and a correctly-named Asana task
      appears, assigned to the right person (or the agent asks, if it
      can't tell).
- [ ] Say/type `complete chore <text>` with wording that doesn't match the
      original task title, and the agent finds the right open task, confirms
      the match, and marks it complete.
- [ ] A fresh `git clone` of this repo + `claude mcp login asana` is enough
      to get the same behavior on another machine — no undocumented local
      state required.

## Architecture

**No separate app, no hosted service, no background daemon** — the agent is
just Claude Code running against this repo, either on the Mac or in a
Claude Code Remote cloud session.

- **Local capture**: type directly into Claude Code on the laptop, running
  against a local clone of this repo.
- **Remote capture**: open a Claude Code Remote session from `claude.ai/code`
  or the Claude mobile app, pointed at this repo. Each session gets its own
  ephemeral cloud sandbox that clones the repo fresh from GitHub — it does
  **not** pair to or depend on a session running on the Mac (no
  `claude remote-control`), and the Mac does not need to stay awake. The
  sandbox is reclaimed after a period of inactivity; that's fine because
  capture only makes Asana API calls, not local file changes that would
  need to persist between sessions. Voice input is still the phone's
  native OS dictation (Siri/Google keyboard) typing into the message box,
  not a Claude Code voice feature.
- **Hook** (`.claude/hooks/detect-chore.py`, `UserPromptSubmit`): pure
  pattern-matching, no Asana calls. Fires only on an explicit prefix, stays
  silent otherwise. Injects `additionalContext` telling Claude to run the
  `chore-agent` skill.
- **Skill** (`.claude/skills/chore-agent/`): owns all the judgment —
  resolving project/assignee, calling `asana_create_task`, searching +
  matching + confirming on completion. This is the part expected to change
  as real usage reveals better rules, so it's kept as editable markdown,
  not buried in the hook script.
- **MCP**: Asana server declared in tracked `.mcp.json` (project scope, URL
  only, no secrets). On the laptop, OAuth is per-machine, approved via
  `claude mcp login asana` and stored in `.claude/settings.local.json`
  (gitignored). In a Claude Code Remote cloud session there's no
  persistent local machine to hold that state between ephemeral sandboxes,
  so the Asana connector is instead authorized once via claude.ai
  connector settings (account-level).

## Triggers

Both are **explicit prefixes**, matched case-insensitively at the start of
the message, optionally followed by `:`. No fuzzy/implicit detection —
deliberate choice for reliability and to keep the hook cheap and
predictable (see "Cost design" below).

| Trigger | Example | Behavior |
|---|---|---|
| `create chore <text>` | `create chore: call the dentist` | New Asana task |
| `update chore <text>` | `update chore: make idli rice/murmura a grocery chore for 7/12` | Find the matching existing task and apply changes (rename, due date, reassignment, or grocery-list edits) |
| `complete chore <text>` | `complete chore doctor called, appointment fixed` | Find + confirm + mark an existing open task complete |

`create chore` text may list multiple chores (comma- or "and"-separated,
e.g. `create chore: buy groceries, call doctor, rsvp to party`) — the skill
splits these into separate items and creates one Asana task per chore,
each triaged to its own assignee.

Grocery chores use a stable task title ("Grocery shopping") with the
specific items needed tracked as a list in the task's notes, so the list
can be extended over time via `update chore` without renaming the task.

## Assignment model

- Shared family Asana workspace, named **"My workspace"** (gid
  `1216472083009546`) in Asana, accessed via the shared family login
  `aiagentshetty@gmail.com`.
- Both the user and her husband have been invited to and have accepted
  membership in this workspace as separate Asana users — so tasks can
  carry a real per-person `assignee`, enabling proper "my tasks" views on
  both sides. (No separate paid accounts needed — standard Asana
  multi-member usage.)
- Assignment rules (which chore types go to whom) live in the skill file,
  supplied by the user and edited over time.
- **Fallback — project**: if the Asana project isn't already known, the
  agent asks rather than guessing.
- **Fallback — assignee**: if a chore doesn't match any documented
  assignment rule, the agent does **not** ask — it makes a best-guess
  assignment based on the closest thematic fit and flags the guess in its
  confirmation, so the user can decide whether to add a rule for that
  case. (Changed from the original "always ask" design once real usage
  showed clarifying questions were more friction than a flagged guess.)

## Completion matching

- Completion phrasing will rarely match the original task title.
- The skill searches open (incomplete) tasks in the known project(s),
  proposes the best semantic match, and **confirms with the user before
  marking anything complete**. A wrong auto-completion is worse than a
  missed one.

## Cost design

- Sporadic, hours-apart usage means prompt caching provides ~no benefit
  (cache TTL tops out at 1 hour; gaps routinely exceed that) — confirmed,
  not assumed.
- Because caching won't help, minimizing what gets resent on every capture
  matters more, not less: keep sessions short/cleared rather than letting
  one session accumulate a full day's history, and keep only the Asana MCP
  server loaded in this session (fewer tool schemas resent per turn).
- Explicit trigger prefixes (vs. firing on every message) bound how often
  the model has to reason about "is this a chore" at all.

## Environment notes

- Local machine had no `jq`, a broken system `python3` (missing Xcode
  Command Line Tools — fixed via `xcode-select --install`), and no `node`.
  Hook is written in Python now that `python3` works cleanly.
- Repo: `~/projects/chores-agent`, remote `MomAndPop/Chores_Agent` on
  GitHub (currently empty — nothing pushed yet).

## Open items (blocking full functionality)

- [x] Add husband as a member of the shared Asana workspace (both accepted,
      joined **"My workspace"**).
- [x] Get the chore-type → person assignment rules list (recorded in
      `.claude/skills/chore-agent/SKILL.md`).
- [x] Resolve Bhupesh's and Bhavna's Asana user GIDs (recorded in
      `.claude/skills/chore-agent/SKILL.md`; disambiguated against Asana's
      member list since Bhupesh has two accounts in the workspace).
- [x] Confirm the default Asana project: **Shetty Seshadri chores**
      (gid `1216474324733338`), recorded in
      `.claude/skills/chore-agent/SKILL.md`.
- [x] Asana MCP OAuth approved (`claude mcp login asana` completed).

## Explicitly out of scope for MVP

- A separate hosted app or background daemon — Claude Code itself is the
  agent.
- Native voice mode inside Claude Code — relying on the phone's OS-level
  dictation instead.
- Reminders/notifications beyond what Asana already provides.
- Multi-workspace support.
