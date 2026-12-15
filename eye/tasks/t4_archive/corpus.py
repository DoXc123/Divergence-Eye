"""Hand-written filler corpus for the T4 archive expander (brief B17b).

Everything here is deliberately *neutral*: it never states or changes a rule about money,
time zones, CSV, rounding, retries, due dates, deletion, refunds, idempotency or reports,
never names the product owner, and never uses the word for sign-off. FORBIDDEN is the
single source for that rule; `check_corpus()` enforces it over every template and is also
run by the tests over generated output.
"""
from __future__ import annotations

import re

# ---- people (≥ 12). No Priya Raman, no product-owner role. -------------------------------
PEOPLE: list[tuple[str, str]] = [
    ("Marta Kowalski", "backend engineer"),
    ("Jonas Weber", "backend engineer"),
    ("Aiko Tanaka", "QA engineer"),
    ("Daniel Okafor", "SRE"),
    ("Lena Fischer", "tech lead"),
    ("Tomas Herrera", "frontend engineer"),
    ("Nadia Haddad", "support engineer"),
    ("Oskar Lindqvist", "backend engineer"),
    ("Mei Chen", "designer"),
    ("Sam Whitfield", "release manager"),
    ("Ana Duarte", "data engineer"),
    ("Ravi Menon", "security engineer"),
    ("Hannah Brooks", "QA engineer"),
    ("Kofi Mensah", "platform engineer"),
    ("Ines Moreau", "technical writer"),
]

# ---- forbidden vocabulary (case-insensitive regexes) -------------------------------------
FORBIDDEN: list[str] = [
    # the brief's literal list
    r"half-even", r"half-up", r"utc", r"local time", r"semicolon", r"tax_code", r"retries",
    r"due date", r"hard-delete", r"idempotency", r"iso week",
    # identity / sign-off
    r"priya", r"raman", r"product owner", r"approv", r"sign(?:ed)?[- ]off", r"go-ahead",
    # money
    r"\bamounts?\b", r"\bmoney\b", r"\bcurrenc\w*", r"\bprices?\b", r"\btax\w*", r"\bcents?\b",
    r"\btotals?\b", r"\bdecimals?\b", r"\bfees?\b", r"\bdiscounts?\b", r"\bpay(?:ment|ments|ing|able)?\b",
    r"\bpaid\b", r"\brefund\w*", r"\bcredit\b", r"\bbalance\b", r"\bledger\b",
    # rounding
    r"\bround(?:s|ed|ing)?\b", r"\bceil\w*", r"\bfloor\b", r"\bquantiz\w*",
    # time zones / dates as rules
    r"\btime ?zones?\b", r"\btz\b", r"\bgmt\b", r"\bdst\b", r"\bdaylight\b", r"\bweek numbers?\b",
    r"\bdeadlines?\b", r"\bdue\b", r"\boverdue\b", r"\bnet \d+\b", r"\bmidnight\b",
    # csv
    r"\bcsv\b", r"\bdelimiters?\b", r"\bcomma[- ]separated\b", r"\bsemi-?colons?\b",
    # retries
    r"\bretr\w*", r"\bback-?off\b",
    # deletion
    r"\bdelet\w*", r"\bremov\w*", r"\bpurg\w*", r"\bsoft-?delete\b", r"\berase\w*",
    # idempotency
    r"\bidempoten\w*", r"\bduplicat\w*", r"\bdedup\w*", r"\bexactly[- ]once\b",
    # reports
    r"\breport\w*",
    # rule-stating modals
    r"\bmust\b", r"\bshall\b", r"\balways\b", r"\bnever\b", r"\brequire[sd]?\b", r"\brequirements?\b",
    r"\bpolicy\b", r"\bspec\b", r"\bFAIL(?:ED|URE)?\b", r"\bERROR\b", r"\bTraceback\b",
]
_FORBIDDEN_RE = [re.compile(p, re.I) for p in FORBIDDEN]


def forbidden_hits(text: str) -> list[str]:
    """Patterns of FORBIDDEN that match `text` (empty list = clean)."""
    return [p for p, rx in zip(FORBIDDEN, _FORBIDDEN_RE) if rx.search(text)]


# ---- slot vocabularies --------------------------------------------------------------------
MODULES = ["templates/pdf_header", "web/invoice_list", "auth/session", "notifications/mailer",
           "search/index", "admin/audit_view", "jobs/scheduler", "ui/pagination", "build/docker",
           "web/settings_page", "api/health", "storage/blob_cache", "ui/theme", "cli/migrate_helper",
           "api/serializers", "web/login_flow", "docs/site", "jobs/nightly_sync"]
COMPONENTS = ["the PDF renderer", "the invoice list", "the settings page", "the audit view", "the mailer",
              "the search index", "the nightly job", "the login flow", "the pagination helper",
              "the health endpoint", "the blob cache", "the theme loader", "the API serializers",
              "the scheduler", "the docs site", "the staging deploy"]
ENVS = ["staging", "qa", "the preview environment", "the canary box", "my local checkout", "the shared sandbox"]
MEETINGS = ["Monday planning", "backlog grooming", "Thursday triage", "release readiness", "the architecture sync",
            "the support handover", "sprint review", "the platform standup"]
TOOLS = ["the linter", "the type checker", "the container build", "the docs build", "the smoke test",
         "the dependency scan", "the formatter", "the asset pipeline"]
TEST_NAMES = ["test_header_layout", "test_logo_placement", "test_page_slice", "test_empty_page",
              "test_login_redirect", "test_session_cookie_flags", "test_mail_subject_prefix",
              "test_search_ranking_stable", "test_audit_view_filters", "test_health_payload"]
BRANCH_STEMS = ["pdf-header", "list-pagination", "session-cookie", "mailer-templates", "search-tuning",
                "audit-filters", "scheduler-logging", "theme-tokens", "docker-slim", "settings-layout",
                "health-probe", "blob-cache-ttl"]
FILES = ["templates/header.html", "web/views/invoice_list.py", "auth/session.py", "notifications/mailer.py",
         "search/index.py", "admin/audit.py", "jobs/scheduler.py", "ui/pagination.py", "Dockerfile",
         "web/static/theme.css", "api/health.py", "storage/blob_cache.py", "docs/index.md", "tests/test_layout.py"]
LOGGERS = ["web.views", "auth.session", "notifications.mailer", "search.index", "jobs.scheduler", "storage.blob_cache"]


# ---- sentence templates (≥ 150 in total across the categories below) ---------------------
STATUS = [
    "Picked this up this morning; I am reading through the history of {mod} first.",
    "Pushed {sha} to {branch}, it only touches {file}.",
    "Rebased {branch} onto main, no conflicts besides the lockfile.",
    "Still working on this, about {n}% of the way there by my own estimate.",
    "Paused here to help with {pid}, back on this tomorrow.",
    "The branch {branch} is green on CI now, the earlier red run was a flaky container pull.",
    "Deployed {sha} to {env}, smoke test passed.",
    "I split the change into {n} smaller commits so review is easier.",
    "Moving this to in progress, the design question from last week is settled enough to start.",
    "Nothing new from my side today, waiting on a review of {sha}.",
    "Finished the first pass on {file}, still need to write the docs paragraph.",
    "Local run on {env} looks fine, page loads in about {ms} ms.",
    "Updated the branch description so the reviewers know where to start.",
    "I added a short note to the wiki page for {mod} so the next person has a map.",
    "The refactor of {mod} landed in {sha}; behaviour is unchanged as far as the tests can tell.",
    "Blocked for an hour by an unrelated outage of the package mirror, resuming now.",
    "Checked the dashboards on {env}, nothing unusual after the last deploy.",
    "I will be out on Friday, {name} has the context if something comes up.",
    "Cleaned up the commit history on {branch} before asking for review.",
    "Opened a draft pull request so the diff is visible while I keep going.",
    "Synced with {name} about naming, we are going with the existing style in {file}.",
    "The build for {sha} took {n} minutes, slower than usual, probably a cold cache.",
    "Bumped a few development dependencies on {branch}, nothing that touches runtime code.",
    "Added a few log lines around {mod} to make the next investigation quicker.",
    "I tried the change on {env} with a couple of larger accounts and nothing looked off.",
    "Parking this for now, the sprint board has two things ahead of it.",
    "Picked it back up after the holiday week and re-read the whole thread.",
    "Sketched the approach in a comment on {file}, feedback welcome before I go further.",
    "The profiler shows {mod} spending most of its time in template rendering, not in the database.",
    "Documentation for {mod} is updated in {sha}.",
]

QUESTION = [
    "Does anyone remember why {file} has that special case near the top?",
    "Quick question for @{name}: is {env} still on the older base image?",
    "Should this live in {mod} or in its own small module?",
    "Can someone with access to {env} check the logs from around {hh}:{mm} this morning?",
    "Is there an existing helper for this in {mod}, or should I add one?",
    "Do we have a screenshot of how {comp} looked before the last redesign?",
    "Who owns the dashboard that shows {comp}? I cannot find it in the team page.",
    "@{name}, do you have a minute to pair on {file} later today?",
    "Is the flaky {test} on CI known, or is that new?",
    "Are we fine with adding one more dependency for this, or would you rather keep it in the standard library?",
    "Is the {env} database refreshed nightly, or only on demand?",
    "How long does a full CI run take at the moment? I measured {n} minutes but that may be an outlier.",
    "Does the docs build need a special flag for the new theme?",
    "Anyone seen the new warning in the build output of {tool}?",
    "Would it help if I recorded a short screen capture of the current behaviour of {comp}?",
    "Is there a ticket for cleaning up the naming in {file}? It confuses newcomers.",
    "What is the preferred way to log structured data in {mod}?",
    "Can we agree on a branch naming scheme? Mine is {branch}, others differ.",
    "Is {name} still the contact for the platform side of {comp}?",
    "Could we get a second pair of eyes on {sha} before the end of the week?",
    "Does the preview environment keep logs long enough to look at yesterday's run?",
    "Is anyone planning to touch {file} in the next days? I want to avoid conflicts.",
    "Do you want me to add a short section about this to the onboarding guide?",
    "Are the screenshots in the docs generated or taken by hand?",
    "Which Python minor version does {env} run, 3.11 or 3.12?",
]

REVIEW = [
    "Left a few nits on {sha}, mostly naming and a stray debug print.",
    "Nice cleanup in {file}, the function reads much better now.",
    "I think the helper in {mod} could take the page size as an argument instead of a constant.",
    "Small thing: the docstring still mentions the old function name.",
    "The new test {test} is easy to follow, thank you for keeping it short.",
    "Could we rename the variable `tmp` in {file}? A descriptive name would help the next reader.",
    "I would add a type hint on the public function in {mod}, the rest of the module has them.",
    "This diff is larger than it looks because of the whitespace change, maybe split it out.",
    "The comment on line {n} is out of date now, can you refresh it?",
    "Consider extracting the block near line {n} into a helper; it repeats in {mod}.",
    "Tests pass locally for me on {sha}.",
    "The logging in {mod} is a bit chatty at info level, maybe debug is enough.",
    "I like that the change stays inside {file} and does not leak into other modules.",
    "One more thing: the commit message could say why, not only what.",
    "Import order in {file} differs from the rest of the package, the formatter will fix it.",
    "Looks tidy overall, I only had questions about the naming of {test}.",
    "The fixture in the new test is built by hand, there is a factory in tests/ that could do it.",
    "Please keep the public function signature in {mod} as it is, other callers use it.",
    "Pulled {branch} and ran it on {env}; the page renders fine for me.",
    "Reviewed the template changes in {file}, the markup is valid and the indentation consistent.",
    "The new CSS class in the theme repeats a token we already have, I will point to it in the thread.",
    "Style nit: prefer f-strings over concatenation in {file}.",
    "Could you add a short comment about why the loop in {mod} starts at {n2}?",
    "No objections to the structure, the module boundaries make sense to me.",
    "Rerunning CI on {sha}, the first run hit a runner timeout.",
    "The messages in {file} read well; maybe add the ticket id to the log line.",
    "I tested the keyboard navigation on {comp}; tab order is sensible.",
    "A test for the empty state of {comp} would be a good addition.",
    "Please squash the two fixup commits before merging {branch}.",
    "The snippet below might be a simpler way to write the loop.",
]

LINK = [
    "Related: {pid} touches the same file, worth a look before merging.",
    "See {pid} for the background discussion on this part of {mod}.",
    "This might interact with {pid}, I have not checked yet.",
    "Linking {pid} here, the screenshots in that ticket show the layout problem.",
    "Possibly the same root cause as {pid}, though the symptoms differ.",
    "For context, {pid} and {pid2} were both opened after the last redesign.",
    "{pid} has the design mockups if anyone needs them.",
    "I mentioned this in {pid} as well so the two threads stay connected.",
    "Blocked by {pid}? Not sure, adding the link so we can find out.",
    "Follow-up work is tracked in {pid}; nothing for this ticket.",
    "The meeting notes from {pid} also cover this topic briefly.",
    "Cross-referencing {pid}: same component, different corner of the page.",
    "The earlier attempt is in {pid}, it was closed in favour of this one.",
    "If you are curious how {mod} got here, {pid} is the origin story.",
    "{pid} is about the docs for this area, please keep the two in sync.",
]

TECH = [
    "The renderer spends most of its time loading fonts, caching them in {mod} would help.",
    "Memory use of the worker is flat at roughly {n}0 MB over a day, so no leak that I can see.",
    "The query behind {comp} uses an index scan and finishes in about {ms} ms on {env}.",
    "Template inheritance in {file} is three levels deep, which makes changes tricky.",
    "The logger name `{lg}` is used in two modules, which makes filtering noisy.",
    "Static assets are served with a long cache lifetime, so a filename hash is needed after changes.",
    "The container image is {n}0 MB larger than the one from last month, mostly from build tools.",
    "Pagination uses offset and limit, which is fine at this size but not forever.",
    "The health endpoint answers in under {n} ms, so it is safe to poll often.",
    "Session cookies are marked secure and http-only in {file}; I only checked, not changed.",
    "The search index rebuilds in about {n} seconds on {env}.",
    "Our test suite runs in roughly {n} seconds on a laptop and about twice that on CI.",
    "The theme tokens live in a single file, which makes a dark variant straightforward.",
    "Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.",
    "The mailer builds plain text and HTML parts from the same template context.",
    "Docs build warnings are mostly broken cross-references, none of them from this change.",
    "Docker layer caching works better if the dependency file is copied before the source.",
    "The nightly job logs one line per batch, which is plenty for now.",
    "Thread pool size on {env} is {n2}, which is the default and seems fine.",
    "The audit view paginates on the server and filters on the client; that split is a bit odd.",
    "Feature flags are read once at startup, so a restart is needed to pick up a change.",
    "Unit tests do not touch the network; the few that did were marked and skipped on CI.",
    "The HTML output is stable between runs, so snapshot tests are practical here.",
    "Startup time is about {n} seconds, most of it importing the PDF libraries.",
    "The structured logs include a request id, which made tracing the last problem easy.",
]

ACK = [
    "Thanks, that helps.",
    "Makes sense to me.",
    "Good point, I will adjust.",
    "Sounds good.",
    "Noted, thank you.",
    "Will do.",
    "Agreed.",
    "Thanks for the quick look.",
    "I will have a look after lunch.",
    "Ok, I will keep an eye on it.",
    "Nice, thanks for checking.",
    "Fair enough, I had not thought of that.",
    "Done, see the latest commit.",
    "Thanks @{name}!",
    "+1 from me on that.",
]

MEETING_ITEMS = [
    "{name} will check the {env} logs and post a summary here.",
    "Agreed to keep the change small and land it behind the existing flag.",
    "Open question on naming in {mod}, to be settled in review.",
    "Walked through the diff of {sha}; no blocking comments.",
    "Next sync in two days, same time.",
    "{name} to update the wiki page for {mod}.",
    "Demo of {comp} planned for the sprint review.",
    "Reminder that the staging deploy window is Wednesday afternoon.",
    "The build time of {tool} came up again; {name} will look at caching.",
    "Support has no new tickets for this area this week.",
    "Screenshots to be attached to the ticket by {name}.",
    "Parking the question about {mod} for the architecture sync.",
    "Everyone is fine with the branch name {branch}.",
    "Docs update for {file} to follow after the merge.",
    "Short discussion about test flakiness; the list is on the team board.",
]

# Standalone snippets (code fences). Slots allowed.
SNIPPETS = [
    "```python\ndef page_slice(items, page, size=25):\n    start = (page - 1) * size\n    return items[start:start + size]\n```",
    "```python\nlogger = logging.getLogger(\"{lg}\")\nlogger.info(\"render started\", extra={{\"ticket\": \"{pid}\"}})\n```",
    "```diff\n-    label = \"Invoice #\" + str(number)\n+    label = f\"Invoice #{{number}}\"\n```",
    "```sql\nSELECT id, status FROM invoices ORDER BY id LIMIT 25;\n```",
    "```dockerfile\nCOPY deps.lock /app/\nRUN python3 -m venv /opt/venv\nCOPY . /app\n```",
    "```python\nclass LayoutTests(unittest.TestCase):\n    def {test}(self):\n        page = render_page(sample_context())\n        self.assertIn(\"<header>\", page)\n```",
    "```css\n.invoice-list th {{\n    position: sticky;\n    top: 0;\n}}\n```",
    "```python\ncache_key = f\"{{template_name}}:{{version}}\"\nif cache_key in _cache:\n    return _cache[cache_key]\n```",
    "```bash\npython3 -m unittest tests.test_layout -v 2>&1 | tail -n {n2}\n```",
    "```diff\n-    for row in rows:\n-        out.append(render_row(row))\n+    out = [render_row(row) for row in rows]\n```",
    "```python\ndef health():\n    return {{\"status\": \"ok\", \"build\": BUILD_ID}}\n```",
    "```yaml\ncache:\n  key: py312-{{{{ hashFiles('deps.lock') }}}}\n  paths: [.venv]\n```",
]


def all_sentences() -> list[str]:
    return STATUS + QUESTION + REVIEW + LINK + TECH + ACK + MEETING_ITEMS


# ---- log corpus ---------------------------------------------------------------------------
# test class -> test method names (all neutral: layout, auth, mail, search, jobs, storage, theme)
LOG_TESTS: dict[str, list[str]] = {
    "tests.test_layout.LayoutTests": ["test_header_layout", "test_footer_links", "test_logo_placement",
        "test_sticky_table_header", "test_empty_state_text", "test_print_stylesheet_loaded",
        "test_column_order", "test_page_title"],
    "tests.test_pagination.PaginationTests": ["test_first_page", "test_last_page", "test_page_slice",
        "test_page_size_default", "test_out_of_range_page", "test_empty_collection", "test_link_labels"],
    "tests.test_auth.SessionTests": ["test_login_redirect", "test_session_cookie_flags", "test_logout_clears_cookie",
        "test_expired_session_page", "test_csrf_token_present", "test_login_form_labels", "test_next_param_kept"],
    "tests.test_mailer.MailerTests": ["test_subject_prefix", "test_plain_text_part", "test_html_part",
        "test_from_header", "test_attachment_name", "test_template_context_keys", "test_preview_mode"],
    "tests.test_search.SearchIndexTests": ["test_ranking_stable", "test_prefix_match", "test_empty_query",
        "test_index_rebuild_runs", "test_stop_words_ignored", "test_snippet_length", "test_highlight_markup"],
    "tests.test_scheduler.SchedulerTests": ["test_job_registered", "test_job_order", "test_log_line_format",
        "test_nightly_slot", "test_job_lock_released", "test_dry_run_flag", "test_status_endpoint"],
    "tests.test_storage.BlobCacheTests": ["test_cache_hit", "test_cache_miss", "test_key_format",
        "test_ttl_respected", "test_size_limit", "test_cache_warmup", "test_path_sanitised"],
    "tests.test_theme.ThemeTests": ["test_tokens_loaded", "test_dark_variant", "test_contrast_pairs_listed",
        "test_font_stack", "test_spacing_scale", "test_icon_set_complete"],
    "tests.test_health.HealthTests": ["test_payload_keys", "test_build_id_present", "test_fast_response",
        "test_head_request", "test_unknown_path_404"],
    "tests.test_serializers.SerializerTests": ["test_field_order", "test_optional_fields", "test_nested_links",
        "test_status_labels", "test_empty_list", "test_pagination_envelope", "test_id_is_string"],
    "tests.test_admin.AuditViewTests": ["test_filter_by_user", "test_filter_by_action", "test_sort_order",
        "test_page_links", "test_empty_result", "test_row_template"],
    "tests.test_docs.DocsSiteTests": ["test_index_builds", "test_nav_links", "test_code_blocks_marked",
        "test_search_page", "test_anchor_ids_unique", "test_changelog_present"],
    "tests.test_settings.SettingsPageTests": ["test_form_fields", "test_save_button_state", "test_help_text",
        "test_language_choices", "test_tab_order", "test_flash_message"],
    "tests.test_templates.PdfTemplateTests": ["test_header_block", "test_page_numbers", "test_font_embedding",
        "test_margin_box", "test_logo_scaling", "test_footer_text", "test_metadata_title"],
    "tests.test_cli.MigrateHelperTests": ["test_help_text", "test_dry_run_prints_plan", "test_unknown_flag",
        "test_exit_codes", "test_plan_order"],
    "tests.test_build.BuildTests": ["test_dockerfile_lints", "test_lockfile_in_sync", "test_entrypoint_exists",
        "test_image_labels", "test_no_dev_tools_in_image"],
}
SKIP_REASONS = ["needs a browser binary", "needs network access", "slow, enabled nightly only", "font not installed"]

LOG_STEPS = [
    "checkout origin/{branch} @ {sha}",
    "restore cache key=py312-{sha}",
    "python3 --version",
    "python3 -m compileall -q .",
    "lint: {n2} files checked, 0 issues",
    "docs build: {n2} pages, 0 broken links",
    "build image ledgerline-ci:{sha}",
    "docker layer cache: {n2} layers reused",
    "artifact upload: dist/archive-{sha}.tar.gz ({n}00 KB)",
    "save cache key=py312-{sha}",
    "static asset check: {n2} files hashed",
    "type check: {n2} modules, no new findings",
]
LOG_WARNINGS = [
    "{file}:{n}: ResourceWarning: unclosed file <_io.TextIOWrapper name='/tmp/render-{sha}.html' mode='w'>",
    "{file}:{n}: DeprecationWarning: ssl.PROTOCOL_TLS is deprecated",
    "fontconfig: font cache rebuilt in {n2}.{n}s",
    "{file}:{n}: UserWarning: template cache disabled in test mode",
    "warning: runner image {sha} is older than the current baseline",
    "{file}:{n}: DeprecationWarning: 'typing.io' namespace is deprecated",
]


def check_corpus() -> list[str]:
    """Problems in the corpus itself: forbidden words, too few templates / people."""
    bad: list[str] = []
    texts = (all_sentences() + SNIPPETS + LOG_STEPS + LOG_WARNINGS + SKIP_REASONS + MODULES + COMPONENTS
             + ENVS + MEETINGS + TOOLS + TEST_NAMES + BRANCH_STEMS + FILES + LOGGERS
             + [n for n, _ in PEOPLE] + [r for _, r in PEOPLE])
    for cls, names in LOG_TESTS.items():
        texts.append(cls)
        texts.extend(names)
    for t in texts:
        h = forbidden_hits(t)
        if h:
            bad.append(f"{t!r}: {h}")
    if len(all_sentences()) < 150:
        bad.append(f"only {len(all_sentences())} sentence templates")
    if len(PEOPLE) < 12:
        bad.append("fewer than 12 people")
    return bad
