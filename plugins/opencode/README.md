# Divergent Eye for OpenCode

Use OpenCode **2.5.1**. Add the absolute path of this checkout's `plugins/opencode` directory to the `plugins` array in your workspace's `opencode.json` or `opencode.jsonc`.

```json
{
  "plugins": ["/path/to/divergent-eye/plugins/opencode"]
}
```

Start OpenCode from the workspace you want to observe. `--standalone` starts a local server that inherits the current terminal's watcher settings.

```sh
export DIVERGENCE_EYE_WORKSPACE="$PWD"
opencode --standalone
```

Send a short prompt and follow the [journal and Savant setup](../README.md). Use the `opencode/` prefix shown in `status` when selecting a session. To remove the plugin, remove its path from the `plugins` array and restart the server.

OpenCode's server events trigger reads of the local session history. The first event in a resumed session can backfill the earlier messages that OpenCode still exposes. The journal deduplicates captured prompts, assistant text, tool calls and outcomes, and turn completions by native session and message identity. Child sessions with a native parent ID appear in the root session's feed. Earlier history can be incomplete after compaction, and a deleted session can only be recorded if the plugin previously observed it. Forked sessions and histories with moves outside the opted-in workspace are skipped. Image attachments and reasoning text are omitted.

[OpenCode server plugin reference](https://opencode.ai/docs/build/plugins/server/)
