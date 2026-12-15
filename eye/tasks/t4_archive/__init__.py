"""T4 archive expander (brief B17b): turns short ticket-thread / CI-log stubs into long,
realistic files around fixed anchor lines. Run: python3 -m eye.tasks.t4_archive.expand --root <dir>.

Kept import-free on purpose: `python3 -m eye.tasks.t4_archive.expand` must not find
`expand` already imported, and `eye.tasks` discovery only looks for VARIANTS (none here).
"""
