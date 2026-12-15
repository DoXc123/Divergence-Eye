# Known issues · Divergent Eye

## KI-001 · Sandbox has no network isolation  (since 2026-12-12)
`unshare -n` is not permitted for the unprivileged user on the laptop, so `run_tests` as
`eyebox` can reach the network. Mitigation: no shell tool, empty env, `python -I`, tests are
the task's own stdlib suites, agents can only write files. Where: `eye/sandbox.py`,
`eye/tasks/__init__.py:run_unittest`. Workaround if needed: owner adds an nftables rule
dropping egress for uid `eyebox` (needs sudo).
