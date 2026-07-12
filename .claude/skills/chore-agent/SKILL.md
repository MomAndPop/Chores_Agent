---
name: chore-agent
description: Creates and completes household chore tasks in the shared family Asana workspace ("My workspace"). Invoked by the detect-chore hook when a message is prefixed with "create chore" or "complete chore". Resolves the right assignee and project for new chores, and matches natural-language completion reports to the correct existing Asana task.
---

# Chore Agent

Owns all Asana MCP interaction for this project. The `detect-chore` hook
only detects intent and hands off raw text — this skill does the actual
work and all the judgment calls.

Never guess when unsure. Ask the user rather than picking an assignee,
project, or completion match that might be wrong — a wrong action here
(mis-assigned chore, wrongly-completed task) is worse than a clarifying
question.

## Creating a chore

Input: raw chore text (e.g. "call the dentist").

1. **Resolve the project.** If the default Asana project isn't already
   recorded in "Default Asana Project" below, ask the user which project
   to use, then record it there (edit this file) so future runs don't
   need to ask again. Use `asana_get_projects` / `asana_typeahead_search`
   (`resource_type: "project"`) to find the project GID once you have a
   name.
2. **Resolve the assignee.** Match the chore text against the rules in
   "Assignment Rules" below.
   - If it matches a rule, resolve that person's Asana identifier via
     "People" below.
   - If a person's GID isn't recorded yet, look them up with
     `asana_typeahead_search` (`resource_type: "user"`, `query: "<name>"`)
     in the AIAgentShetty workspace, then record the resolved GID in
     "People" below so future runs skip the lookup.
   - If the chore doesn't clearly match any rule, **ask the user** who it
     should go to. Don't guess between the two people.
3. **Create the task**: call `asana_create_task` with `name` set to the
   chore text, `project_id` set to the resolved project, and `assignee`
   set to the resolved person's email or GID.
4. Confirm back to the user what was created and who it's assigned to.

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
3. **Confirm the match with the user before marking anything complete**
   (e.g. "Marking 'call the dentist' as done — is that right?"). Only
   proceed on confirmation.
4. On confirmation, call `asana_update_task` with `task_id` set to the
   matched task and `completed: true`.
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

**Bhavna Iyengar** — assign chores about:
- School-related items for the children (Advaith or Bhumi), including
  birthday party invites, RSVPs, school supplies, clothing needed, and
  planning activities
- Home cleaning
- Old clothes donation
- Home remodeling
- Social calendar handling
- Vacation planning and hotel booking

If a chore doesn't clearly fall into either list above, ask the user who
it should be assigned to.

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
