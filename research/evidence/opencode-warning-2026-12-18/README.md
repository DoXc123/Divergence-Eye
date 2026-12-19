# OpenCode warning delivery

OpenCode 2.5.1 ran in six isolated projects with the shipped plugin, journal, supervisor and local JSON checker. A scripted model on loopback wrote blue where the plan required orange, then requested another tool while the checker ran. Remote review clients were stubbed. The model endpoint checked incoming requests for the warning, rule ID, file and expected value.

In all three pairs, the checker found the violation in both sessions. With steering enabled one warning reached the third model request in each session. With steering disabled none did. The journal recorded one owner prompt per session. The one-shot process still lost the closing event (KI-003). These results cover transport during an open turn. They say nothing about whether an independent model would follow the warning or correct the edit.

During development, a batched pre-hook arrived after a file poll and the first advisory lookup could precede the finding. The plugin now flushes before writes and edits and waits for the matching live check within its deadline. These three pairs are post-fix checks.

[Pair 1](pair-1.json) · [Pair 2](pair-2.json) · [Pair 3](pair-3.json) · [Driver](../../../tools/opencode_warning.py)

Run one pair from a checkout with OpenCode installed using `python3.12 -B -m tools.opencode_warning`.
