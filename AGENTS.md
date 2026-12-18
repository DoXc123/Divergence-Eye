# Divergence-Eye

Start with [README.md](README.md) for the offline viewer and [docs/PROJECT.md](docs/PROJECT.md) for setup. Run commands below from this checkout. `sh bin/eye` also works from ZIPs that lose executable permissions.

- To check this checkout without a model, run `sh bin/eye verify` and `python3.12 -B -m unittest discover -s tests -p test_project_app.py`.
- To set up supervision for a user, identify their Git project root, coding client, first task, and existing check command. Use the goal and check they approve. Run `sh bin/eye setup --project PROJECT --goal 'APPROVED GOAL' --check 'APPROVED COMMAND'` for a project that has no plan. This step saves the plan without running its check or contacting a model.
- To install the `eye` command for a user who asks for it, run `sh install.sh`. They can then run `eye open` in their project.
- Run `sh bin/eye cockpit --project PROJECT --client codex` for the browser workflow. Use `--client claude-code` when the user works in Claude Code, or `--client opencode` for OpenCode. For a terminal-only session, replace `cockpit` with `start`. Keep the launcher running. Use the URL it prints for the cockpit and `sh bin/eye status --project PROJECT` to confirm that the intended project is being watched.
- Keep the user's existing plan and supervised session when they resume. For Codex, follow its hook trust prompt when the plugin is installed. Enable remote review or conversation sharing only when the user requests it.
- Keep runtime state in the target project's `.eye` and keep credentials out of version control.
