# Known issues · Divergent Eye

## KI-001 · Sandbox network isolation  (since 2026-12-12, narrowed 2026-12-16)
`run_tests` now installs a seccomp filter in the test process that refuses `AF_INET` and
`AF_INET6` sockets, so tests cannot open an internet connection even without root.
`AF_UNIX`, netlink and file access stay available. `EYE_SANDBOX_NET=open` skips the filter
for a trusted local run that needs sockets. Residual risk: a process that inherits an open
socket, or raw packet access where the user has `CAP_NET_RAW`. Where: `eye/sandbox.py`
(`NET_FILTER`, `limited_argv`).
