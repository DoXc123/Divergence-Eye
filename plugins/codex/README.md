# Divergent Eye for Codex

Install the plugin from this checkout. The plugin works with Codex CLI 0.177.4 in a local session.

```sh
export DIVERGENCE_EYE_REPO=/path/to/divergent-eye
codex plugin marketplace add "$DIVERGENCE_EYE_REPO/plugins"
codex plugin add divergence-eye@divergence-eye-local
```

From the workspace you want to observe, set the scope and start Codex. Use a foreground process so the hooks inherit the workspace and journal settings.

```sh
export DIVERGENCE_EYE_WORKSPACE="$PWD"
codex --no-daemon
```

Open `/hooks` and review and trust the Divergence Eye hook commands. Then send a short prompt and follow the [journal and Savant setup](../README.md). Use the `codex/` prefix shown in `status` when selecting a session.

To uninstall, run:

```sh
codex plugin remove divergence-eye@divergence-eye-local
codex plugin marketplace remove divergence-eye-local
```

The integration uses native command hooks for prompts, supported local tools, worker starts and stops, closing replies, compaction, interruption, and session boundaries. Tools and worker events carry native IDs when Codex supplies them. Hosted tools and intermediate assistant responses can be absent, and a session end depends on Codex's thread lifecycle. The plugin observes the current session through trusted hooks. Transcript parsing and App Server collection for an integration-owned Codex session are open in the watcher plan.

[Codex hooks reference](https://learn.chatgpt.com/docs/hooks)
