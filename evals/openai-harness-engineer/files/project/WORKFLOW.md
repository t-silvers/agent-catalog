---
tracker:
  kind: linear
  project_slug: fixture-project
  active_states: ["Todo", "In Progress"]
  terminal_states: ["Done"]
---

# Symphony workflow

An accepted issue moves from Todo to In Progress when Symphony starts its
worktree. Symphony moves the issue to Done after the change lands.
