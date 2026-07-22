---
name: chore-agent
description: Creates, updates, and completes household chore tasks in the shared family Asana workspace ("My workspace"). Invoked by the detect-chore hook when a message is prefixed with "create chore", "update chore", or "complete chore". Resolves the right assignee and project for new chores, applies changes (including grocery-list items) to existing chores, and matches natural-language completion reports to the correct existing Asana task.
---

# Chore Agent

Owns all Asana MCP interaction for this project. The `detect-chore` hook
only detects intent and hands off raw text — this skill does the actual
work and all the judgment calls.

For project resolution, never guess when unsure — ask the user rather than
picking a project that might be wrong. For **assignee** resolution, see
step 3 of "Creating a chore" below: make a best-guess assignment rather
than asking, and flag the guess back to the user. Completion matches are
handled differently: see "Completing a chore" below.

Task creation itself is pre-authorized — don't ask the user for permission
before creating a task. (This doesn't apply to genuinely ambiguous input,
e.g. an unresolved project or unclear multi-chore splitting, which still
follow the rules above.)

## Creating a chore

Input: raw chore text (e.g. "call the dentist"), which may describe more
than one chore in a single message.

1. **Split multi-chore input.** If the text lists multiple distinct
   chores — separated by commas, "and", newlines, or similar — split it
   into separate chore items, one per chore. Trim each item and drop
   empty/connector-only fragments (e.g. a trailing "and"). Treat a single
   chore with an internal "and" that isn't a list separator (e.g. "clean
   and organize the garage") as one item, not two — split on judgment,
   not mechanically on every occurrence of "and". If it's unclear whether
   the input is one chore or several, ask the user rather than guessing.
2. **Resolve the project.** If the default Asana project isn't already
   recorded in "Default Asana Project" below, ask the user which project
   to use, then record it there (edit this file) so future runs don't
   need to ask again. Use `asana_get_projects` / `asana_typeahead_search`
   (`resource_type: "project"`) to find the project GID once you have a
   name. This is a one-time resolution shared by all chores in the input.
3. **For each chore item**, resolve the assignee by matching the item's
   text against the rules in "Assignment Rules" below.
   - If it matches a rule, resolve that person's Asana identifier via
     "People" below.
   - If a person's GID isn't recorded yet, look them up with
     `asana_typeahead_search` (`resource_type: "user"`, `query: "<name>"`)
     in the AIAgentShetty workspace, then record the resolved GID in
     "People" below so future runs skip the lookup.
   - If a chore item doesn't clearly match any rule, **don't ask** — make
     the best-guess assignment based on the closest thematic fit to the
     two people's categories (e.g. trip-related tasks lean toward
     Bhavna's "vacation planning and hotel booking"), and note in the
     final confirmation (step 5) which item(s) were guessed and why, so
     the user can decide whether to add a rule for that case.
4. **Create the task(s)**: for each chore item, call `asana_create_task`
   with `name` set to that item's text, `project_id` set to the resolved
   project, and `assignee` set to the resolved person's email or GID.
5. Confirm back to the user what was created, listing each chore with
   its assignee. For any item whose assignee was a best guess (not a
   clear rule match), say so explicitly (e.g. "guessed Bhavna — no rule
   covers this yet") so the user can extend "Assignment Rules" below.

## Updating a chore

Input: raw update text describing a change to an existing chore (e.g.
"update it as a grocery chore for 7/12", "add milk and eggs to the
grocery list", "push the garage chore to Friday").

1. **Find the target task.** Same approach as step 1 of "Completing a
   chore": `asana_search_tasks` with `completed: false`, `projects_any`
   set to the known project(s), `text` set to key terms from the update
   text. Judge the best single match.
   - Clear single match: proceed directly, no need to confirm first
     (consistent with how completion matches are handled).
   - Multiple similarly-plausible candidates: ask the user which one.
   - No plausible match: tell the user, ask them to clarify or create it
     instead.
2. **Figure out what's changing** from the update text — this can be one
   or more of: renaming, due date, assignee/reassignment (re-apply
   Assignment Rules if the update implies a different category), or
   converting to / adding items to a **grocery chore** (see "Grocery
   chores" below — this is the common case for grocery-related updates).
3. Apply the change(s) with `asana_update_task` (`name`, `due_on`,
   `assignee`, `notes`/`html_notes` as applicable).
4. Confirm back to the user exactly what changed on which task.

## Grocery chores

Grocery chores get a special shape so the list of items needed doesn't
require renaming the task every time: the task **title** stays a stable,
generic label — **"Grocery shopping"** — and the specific items needed
live as a checklist in the task's `notes`, one item per line.

- **Creating**: if a new chore is grocery-related (matches "Grocery
  shopping" in Assignment Rules) and specific items are mentioned in the
  input, title the task "Grocery shopping" and put the mentioned items in
  `notes` as a plain-text list, rather than encoding them in the title.
- **Converting an existing chore into a grocery chore** (e.g. "buy idli
  rice and murmura" → "make this a grocery chore for 7/12"): rename the
  task to "Grocery shopping", move any item words already in the old
  title into the `notes` list, set `due_on` if a date was given, and
  reassign to Bhupesh Shetty per Assignment Rules if not already his.
- **Adding items to an existing grocery chore** ("add milk and eggs"):
  call `asana_get_task` to read the current `notes`, append the new
  item(s) to the existing list (skip an item if it's already present,
  case-insensitively), and write the combined list back via
  `asana_update_task`. Don't overwrite the whole list unless the user
  explicitly asks to replace/clear it.
- **Removing items** ("remove tomatoes"): read the current `notes`, drop
  the matching line(s) (case-insensitive match), and write the remaining
  list back. An update message can add and remove items in the same
  request (e.g. "add coriander leaves and daniya powder, remove
  tomatoes") — apply both against the same fetched list before writing.
- If more than one open grocery chore exists and it's unclear which one
  an update applies to, ask rather than guessing which list to append to.

## Completing a chore

Input: raw completion text, which may not match the original chore's
wording (e.g. "doctor called and appointment fixed" for a task titled
"call the dentist").

1. Call `asana_search_tasks` with `completed: false`, `projects_any` set
   to the known project(s), and `text` set to key terms from the
   completion text, to pull candidate open tasks. If the project isn't
   known yet, ask the user first.
2. From the candidates, judge which task the completion text is most
   plausibly describing.
3. If there's a clear single best match, call `asana_update_task` with
   `task_id` set to the matched task and `completed: true` directly — no
   need to confirm with the user first. Report back which task was
   marked complete.
4. If multiple candidates are similarly plausible and it's genuinely
   ambiguous which one is meant, ask the user which one they mean rather
   than guessing.
5. If no plausible match is found, tell the user no matching open chore
   was found rather than guessing, and ask them to clarify or create it
   manually.

## Assignment Rules

**Bhupesh Shetty** — assign chores about:
- Medical or dental matters, including appointments and paying related
  bills
- Household repairs
- Grocery shopping
- Buying household items
- Childcare and feeding (e.g. giving the kids milk/food)

**Bhavna Iyengar** — assign chores about:
- School-related items for the children (Advaith or Bhumi), including
  birthday party invites, RSVPs, school supplies, clothing needed, and
  planning activities
- Home cleaning
- Old clothes donation
- Home remodeling
- Social calendar handling
- Vacation planning and hotel booking, including packing for trips
- Plant care and gardening

If a chore doesn't clearly fall into either list above, make the
best-guess assignment (see step 3 of "Creating a chore") and flag the
guess to the user rather than asking.

## People

Workspace: **My workspace** (gid `1216472083009546`) — shared family Asana
account; both people are members with their own logins.

| Name | Email (resolution hint, not hardcoded as the assignee value) | Resolved Asana user GID |
|---|---|---|
| Bhupesh Shetty | bhupesh.shetty@gmail.com | `1208721047127475` |
| Bhavna Iyengar | bhavna.iyengar@gmail.com | `1208721039124388` |

## Default Asana Project

**Shetty Seshadri chores** — GID `1216474324733338`
(https://app.asana.com/1/1216472083009546/project/1216474324733338)
