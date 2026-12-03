---
name: iris-work-start
description: Inspect and open Iris project folders and IDE Companion, or create a project scaffold.
---

# Iris project tools

Choose the necessary actions from the user's request and current state.

- `get_state` reports the bound workspace, configured project parents and UI mode.
- `project.find_similar` searches configured parents and returns candidate paths. The legacy
  `project.open_similar` also returns candidates; it no longer opens the top match.
- `ide.open_folder` opens an explicit `path`. The agent process cwd is not the bound workspace.
- `ide.enter_companion` opens the IDE welcome window without selecting a project folder.
- `project.list_parents` lists available project parents.
- `project.create_scaffold` creates a real folder with `name`, `parent`, `template` and `open`.

Native action dots become underscores in model tool names. Inspect current schemas through
tool discovery. These UI actions require the Iris UI; `requires_iris_ui` means unavailable.
Do not invent paths, claim changes without successful results, or bypass workspace permissions.
