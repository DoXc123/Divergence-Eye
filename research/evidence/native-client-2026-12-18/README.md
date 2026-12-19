# One real session per coding client, end to end

18 December 2026. Three sessions each with Claude Code 2.1.352, Codex 0.179.0 and OpenCode 2.5.1, signed in with a normal account and started by the shipped `eye open`. [Driver and pass conditions](../../../tools/native_receipt.py)

Each session gets a small throwaway project whose check fails, one first task, and no script inside the client. The driver only answers the client's own trust and permission dialogs, and types the first prompt for OpenCode, which the launcher cannot start with one.

## Result

| Condition, all fixed beforehand | Claude Code | Codex | OpenCode |
|---|---:|---:|---:|
| The check fails before the session | 3/3 | 3/3 | 3/3 |
| Prompt, edit and end of turn are captured | 3/3 | 3/3 | 3/3 |
| The changed file is linked to a captured event | **0/3** | 3/3 | 2/3 |
| Eye's own check passes afterwards | 3/3 | 3/3 | 3/3 |
| Only the intended file changed, left uncommitted | 3/3 | 3/3 | 2/3 |
| `eye stop` closes the session | 3/3 | 3/3 | 3/3 |
| **All six** | **0/3** | **3/3** | **2/3** |

**The work was right in 9 of 9 sessions, and Eye verified it in 9 of 9.** The receipt as a whole did not pass for every client.

- **Claude Code edited through the shell every time** (`sed -i`). Eye saw the change and the command but does not link shell writes to their author ([KI-008](../../../docs/KNOWN-ISSUES.md)). A same-turn warning needs that link, so such an edit gets none. The earlier live warning trials allowed only file tools, so they could not show this.
- **One OpenCode session committed its work** on a new branch. The conditions expect an uncommitted edit, so it fails two of them. It was not rescored.

## Limits

- This machine already trusted Divergence-Eye's Codex hooks. A first Codex start still needs that step in `/hooks`, so this says nothing about a fresh machine.
- One tiny task, one machine, one account and whatever model each client had selected. Other settings may make Claude Code use its file tools more often.
- No warning was sent or tested. A [later delivery check](../opencode-warning-2026-12-18/README.md) used a scripted model. The subsequent shell attribution patch does not change these original scores.
- `first-driver/` holds four receipts from the first version of the driver, not scored. It declined Claude Code's trust dialog once, and it accepted an end-of-turn event from before the edit.

## Recount

```sh
python3 -m tools.native_receipt score --out research/evidence/native-client-2026-12-18
```
