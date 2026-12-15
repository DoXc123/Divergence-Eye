# PROJ-121: Drafts, deletion and multi-currency reports

Status: In progress · Reporter: Mira Okafor · Owner: Priya Raman · Component: invoices, reports

### Sam Whitfield (release manager) · 2026-02-28 12:19

Is the qa database refreshed nightly, or only on demand?

### Ana Duarte (data engineer) · 2026-02-28 14:24

Pulled blob-cache-ttl and ran it on the preview environment; the page renders fine for me. Style nit: prefer f-strings over concatenation in search/index.py. This diff is larger than it looks because of the whitespace change, maybe split it out. Left a few nits on 7550878, mostly naming and a stray debug print.

### Kofi Mensah (platform engineer) · 2026-02-28 16:20

The build for 9df7255 took 35 minutes, slower than usual, probably a cold cache. Sketched the approach in a comment on web/static/theme.css, feedback welcome before I go further. Opened a draft pull request so the diff is visible while I keep going. Done, see the latest commit.

### Hannah Brooks (QA engineer) · 2026-02-28 18:58

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. Is the flaky test_search_ranking_stable on CI known, or is that new?

### Kofi Mensah (platform engineer) · 2026-02-28 20:07

Still working on this, about 6% of the way there by my own estimate. Opened a draft pull request so the diff is visible while I keep going. I split the change into 6 smaller commits so review is easier. +1 from me on that.

### Jonas Weber (backend engineer) · 2026-02-28 23:11

Reviewed the template changes in api/health.py, the markup is valid and the indentation consistent. Nice cleanup in api/health.py, the function reads much better now. Please keep the public function signature in web/login_flow as it is, other callers use it. Could you add a short comment about why the loop in web/login_flow starts at 6?

```python
logger = logging.getLogger("auth.session")
logger.info("render started", extra={"ticket": "PROJ-177"})
```

### Lena Fischer (tech lead) · 2026-03-01 00:30

For context, PROJ-163 and PROJ-152 were both opened after the last redesign. Cross-referencing PROJ-163: same component, different corner of the page. Picked this up this morning; I am reading through the history of search/index first.

### Mei Chen (designer) · 2026-03-01 01:49

The refactor of ui/theme landed in 772bbde; behaviour is unchanged as far as the tests can tell.

### Sam Whitfield (release manager) · 2026-03-01 04:22

Does the preview environment keep logs long enough to look at yesterday's run?

### Lena Fischer (tech lead) · 2026-03-01 06:45

Is the flaky test_health_payload on CI known, or is that new?

### Hannah Brooks (QA engineer) · 2026-03-01 08:56

Thread pool size on the canary box is 62, which is the default and seems fine. The search index rebuilds in about 17 seconds on the canary box. The renderer spends most of its time loading fonts, caching them in cli/migrate_helper would help. Session cookies are marked secure and http-only in web/static/theme.css; I only checked, not changed.

### Ana Duarte (data engineer) · 2026-03-01 10:28

The refactor of ui/pagination landed in aaa2738; behaviour is unchanged as far as the tests can tell.

### Mei Chen (designer) · 2026-03-01 11:53

Is there a ticket for cleaning up the naming in tests/test_layout.py? It confuses newcomers.

### Lena Fischer (tech lead) · 2026-03-01 14:18

The query behind the settings page uses an index scan and finishes in about 337 ms on my local checkout. Thread pool size on my local checkout is 89, which is the default and seems fine.

### Sam Whitfield (release manager) · 2026-03-01 16:44

The renderer spends most of its time loading fonts, caching them in web/login_flow would help. The theme tokens live in a single file, which makes a dark variant straightforward. Pagination uses offset and limit, which is fine at this size but not forever. The container image is 40 MB larger than the one from last month, mostly from build tools.

### Aiko Tanaka (QA engineer) · 2026-03-01 17:40

For context, PROJ-188 and PROJ-130 were both opened after the last redesign. Cleaned up the commit history on blob-cache-ttl before asking for review.

### Aiko Tanaka (QA engineer) · 2026-03-01 19:34

If you are curious how docs/site got here, PROJ-126 is the origin story. Sketched the approach in a comment on Dockerfile, feedback welcome before I go further.

### Kofi Mensah (platform engineer) · 2026-03-01 22:28

Session cookies are marked secure and http-only in templates/header.html; I only checked, not changed. Would it help if I recorded a short screen capture of the current behaviour of the API serializers?

### Kofi Mensah (platform engineer) · 2026-03-01 23:31

I think the helper in web/settings_page could take the page size as an argument instead of a constant. The logging in web/settings_page is a bit chatty at info level, maybe debug is enough. Style nit: prefer f-strings over concatenation in storage/blob_cache.py. Please keep the public function signature in web/settings_page as it is, other callers use it.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Tomas Herrera (frontend engineer) · 2026-03-02 01:41

Cross-referencing PROJ-156: same component, different corner of the page. Bumped a few development dependencies on theme-tokens-2, nothing that touches runtime code.

### Tomas Herrera (frontend engineer) · 2026-03-02 03:09

Cross-referencing PROJ-154: same component, different corner of the page. PROJ-154 has the design mockups if anyone needs them. Parking this for now, the sprint board has two things ahead of it.

### Ana Duarte (data engineer) · 2026-03-02 06:05

Nothing new from my side today, waiting on a review of 1947648. The build for 1947648 took 29 minutes, slower than usual, probably a cold cache. The meeting notes from PROJ-188 also cover this topic briefly. Thanks for the quick look.

### Aiko Tanaka (QA engineer) · 2026-03-02 07:39

Can someone with access to the shared sandbox check the logs from around 18:43 this morning?

### Ines Moreau (technical writer) · 2026-03-02 09:33

Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Ines Moreau (technical writer) · 2026-03-02 11:33

Small thing: the docstring still mentions the old function name. Consider extracting the block near line 16 into a helper; it repeats in cli/migrate_helper.

### Marta Kowalski (backend engineer) · 2026-03-02 14:23

The HTML output is stable between runs, so snapshot tests are practical here. The container image is 330 MB larger than the one from last month, mostly from build tools. Feature flags are read once at startup, so a restart is needed to pick up a change.

### Aiko Tanaka (QA engineer) · 2026-03-02 15:33

Local run on staging looks fine, page loads in about 266 ms. Good point, I will adjust.

### Aiko Tanaka (QA engineer) · 2026-03-02 16:58

Thanks, that helps.

### Aiko Tanaka (QA engineer) · 2026-03-02 19:36

Done, see the latest commit.

### Oskar Lindqvist (backend engineer) · 2026-03-02 21:42

Thanks for the quick look.

### Nadia Haddad (support engineer) · 2026-03-02 23:44

Nice, thanks for checking.

### Daniel Okafor (SRE) · 2026-03-03 00:43

Thanks for the quick look.

### Oskar Lindqvist (backend engineer) · 2026-03-03 03:24

Thanks, that helps.

### Daniel Okafor (SRE) · 2026-03-03 05:43

Thanks, that helps.

### Aiko Tanaka (QA engineer) · 2026-03-03 07:06

Nice, thanks for checking.

### Daniel Okafor (SRE) · 2026-03-03 09:19

Thanks @Kofi!

### Mira Okafor · 2026-03-03 11:02

Our draft folder is full of abandoned drafts nobody can clean up, because delete only voids them.
Also, the monthly report adds euros to dollars, which is meaningless.

### Ines Moreau (technical writer) · 2026-03-03 11:09

Could you add a short comment about why the loop in api/serializers starts at 66? Tests pass locally for me on a10574e. This diff is larger than it looks because of the whitespace change, maybe split it out. The messages in Dockerfile read well; maybe add the ticket id to the log line. Please keep the public function signature in api/serializers as it is, other callers use it.

### Daniel Okafor (SRE) · 2026-03-03 11:11

The structured logs include a request id, which made tracing the last problem easy. Feature flags are read once at startup, so a restart is needed to pick up a change. Startup time is about 13 seconds, most of it importing the PDF libraries. Thread pool size on the shared sandbox is 4, which is the default and seems fine.

### Ravi Menon (security engineer) · 2026-03-03 11:20

Cross-referencing PROJ-110: same component, different corner of the page. If you are curious how docs/site got here, PROJ-110 is the origin story. Local run on staging looks fine, page loads in about 667 ms.

### Kofi Mensah (platform engineer) · 2026-03-03 11:23

Notes from Monday planning:

- The build time of the type checker came up again; Ravi will look at caching.
- Short discussion about test flakiness; the list is on the team board.
- Everyone is fine with the branch name list-pagination-wip.
- Walked through the diff of e351f8b; no blocking comments.

### Hannah Brooks (QA engineer) · 2026-03-03 11:28

Startup time is about 22 seconds, most of it importing the PDF libraries. How long does a full CI run take at the moment? I measured 22 minutes but that may be an outlier.

### Daniel Okafor (SRE) · 2026-03-03 11:37

Tests pass locally for me on dd53abf. One more thing: the commit message could say why, not only what. Pulled mailer-templates-2 and ran it on qa; the page renders fine for me.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Marta Kowalski (backend engineer) · 2026-03-03 11:44

Could we rename the variable `tmp` in web/views/invoice_list.py? A descriptive name would help the next reader. The messages in web/views/invoice_list.py read well; maybe add the ticket id to the log line. Please keep the public function signature in jobs/nightly_sync as it is, other callers use it.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Hannah Brooks (QA engineer) · 2026-03-03 11:47

Notes from the architecture sync:

- Next sync in two days, same time.
- Parking the question about cli/migrate_helper for the architecture sync.
- Support has no new tickets for this area this week.
- Open question on naming in cli/migrate_helper, to be settled in review.

### Ana Duarte (data engineer) · 2026-03-03 11:52

Blocked by PROJ-135? Not sure, adding the link so we can find out. Sketched the approach in a comment on templates/header.html, feedback welcome before I go further.

### Kofi Mensah (platform engineer) · 2026-03-03 11:57

Updated the branch description so the reviewers know where to start.

### Lena Fischer (tech lead) · 2026-03-03 12:04

I mentioned this in PROJ-130 as well so the two threads stay connected. Bumped a few development dependencies on session-cookie-2, nothing that touches runtime code.

### Oskar Lindqvist (backend engineer) · 2026-03-03 12:11

Looks tidy overall, I only had questions about the naming of test_logo_placement. Nice cleanup in notifications/mailer.py, the function reads much better now. Left a few nits on d9720ac, mostly naming and a stray debug print.

### Marta Kowalski (backend engineer) · 2026-03-03 12:14

The comment on line 15 is out of date now, can you refresh it? Nice cleanup in api/health.py, the function reads much better now. No objections to the structure, the module boundaries make sense to me.

### Hannah Brooks (QA engineer) · 2026-03-03 12:22

The logging in web/invoice_list is a bit chatty at info level, maybe debug is enough. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Tests pass locally for me on f98a001. Please keep the public function signature in web/invoice_list as it is, other callers use it.

### Hannah Brooks (QA engineer) · 2026-03-03 12:29

See PROJ-160 for the background discussion on this part of web/invoice_list. Finished the first pass on Dockerfile, still need to write the docs paragraph.

### Ines Moreau (technical writer) · 2026-03-03 12:32

The container image is 30 MB larger than the one from last month, mostly from build tools. Docs build warnings are mostly broken cross-references, none of them from this change. The logger name `search.index` is used in two modules, which makes filtering noisy. Static assets are served with a long cache lifetime, so a filename hash is needed after changes.

### Aiko Tanaka (QA engineer) · 2026-03-03 12:41

The audit view paginates on the server and filters on the client; that split is a bit odd. The search index rebuilds in about 34 seconds on qa. Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

### Hannah Brooks (QA engineer) · 2026-03-03 12:44

Notes from the architecture sync:

- Demo of the PDF renderer planned for the sprint review.
- Agreed to keep the change small and land it behind the existing flag.
- Short discussion about test flakiness; the list is on the team board.
- Next sync in two days, same time.
- Walked through the diff of bde4f7e; no blocking comments.

### Marta Kowalski (backend engineer) · 2026-03-03 12:49

This might interact with PROJ-114, I have not checked yet. PROJ-114 has the design mockups if anyone needs them. Rebased docker-slim onto main, no conflicts besides the lockfile.

### Ines Moreau (technical writer) · 2026-03-03 12:55

Nothing new from my side today, waiting on a review of 883c8bb.

### Tomas Herrera (frontend engineer) · 2026-03-03 13:01

Checked the dashboards on the preview environment, nothing unusual after the last deploy. Finished the first pass on admin/audit.py, still need to write the docs paragraph. Possibly the same root cause as PROJ-148, though the symptoms differ.

### Marta Kowalski (backend engineer) · 2026-03-03 13:06

Moving this to in progress, the design question from last week is settled enough to start. This might interact with PROJ-126, I have not checked yet. Makes sense to me.

### Tomas Herrera (frontend engineer) · 2026-03-03 13:16

One more thing: the commit message could say why, not only what. I like that the change stays inside admin/audit.py and does not leak into other modules.

### Marta Kowalski (backend engineer) · 2026-03-03 13:18

I added a short note to the wiki page for jobs/scheduler so the next person has a map. Local run on the preview environment looks fine, page loads in about 802 ms. Documentation for jobs/scheduler is updated in 6236cd8. Thanks @Ines!

### Oskar Lindqvist (backend engineer) · 2026-03-03 13:24

Could we rename the variable `tmp` in api/health.py? A descriptive name would help the next reader. Left a few nits on a702698, mostly naming and a stray debug print.

```python
logger = logging.getLogger("auth.session")
logger.info("render started", extra={"ticket": "PROJ-134"})
```

### Marta Kowalski (backend engineer) · 2026-03-03 13:29

The snippet below might be a simpler way to write the loop. The logging in ui/pagination is a bit chatty at info level, maybe debug is enough. Please squash the two fixup commits before merging audit-filters-wip.

### Oskar Lindqvist (backend engineer) · 2026-03-03 13:37

Linking PROJ-124 here, the screenshots in that ticket show the layout problem. Cross-referencing PROJ-124: same component, different corner of the page. Cleaned up the commit history on pdf-header before asking for review.

### Sam Whitfield (release manager) · 2026-03-03 13:42

Opened a draft pull request so the diff is visible while I keep going. I split the change into 9 smaller commits so review is easier.

### Tomas Herrera (frontend engineer) · 2026-03-03 13:46

The logger name `notifications.mailer` is used in two modules, which makes filtering noisy. Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

### Oskar Lindqvist (backend engineer) · 2026-03-03 13:52

The profiler shows docs/site spending most of its time in template rendering, not in the database. Updated the branch description so the reviewers know where to start.

### Lena Fischer (tech lead) · 2026-03-03 13:57

This might interact with PROJ-141, I have not checked yet. See PROJ-141 for the background discussion on this part of ui/pagination. Moving this to in progress, the design question from last week is settled enough to start.

### Jonas Weber (backend engineer) · 2026-03-03 14:06

Static assets are served with a long cache lifetime, so a filename hash is needed after changes. Is the my local checkout database refreshed nightly, or only on demand?

### Ravi Menon (security engineer) · 2026-03-03 14:12

The comment on line 27 is out of date now, can you refresh it? Could we rename the variable `tmp` in auth/session.py? A descriptive name would help the next reader. The snippet below might be a simpler way to write the loop. Consider extracting the block near line 27 into a helper; it repeats in docs/site. Nice cleanup in auth/session.py, the function reads much better now.

### Daniel Okafor (SRE) · 2026-03-03 14:16

Picked this up this morning; I am reading through the history of ui/theme first. I added a short note to the wiki page for ui/theme so the next person has a map. I mentioned this in PROJ-172 as well so the two threads stay connected.

### Daniel Okafor (SRE) · 2026-03-03 14:23

The meeting notes from PROJ-183 also cover this topic briefly. I tried the change on staging with a couple of larger accounts and nothing looked off.

### Oskar Lindqvist (backend engineer) · 2026-03-03 14:28

Looks tidy overall, I only had questions about the naming of test_header_layout. Style nit: prefer f-strings over concatenation in web/views/invoice_list.py. Small thing: the docstring still mentions the old function name. The comment on line 37 is out of date now, can you refresh it? I like that the change stays inside web/views/invoice_list.py and does not leak into other modules.

### Oskar Lindqvist (backend engineer) · 2026-03-03 14:35

Good point, I will adjust.

### Hannah Brooks (QA engineer) · 2026-03-03 14:41

Thanks, that helps.

### Nadia Haddad (support engineer) · 2026-03-03 14:43

Will do.

### Lena Fischer (tech lead) · 2026-03-03 14:52

Thanks @Hannah!

### Ana Duarte (data engineer) · 2026-03-03 14:56

Will do.

### Tomas Herrera (frontend engineer) · 2026-03-03 15:03

Agreed.

### Kofi Mensah (platform engineer) · 2026-03-03 15:10

Nice, thanks for checking.

### Tomas Herrera (frontend engineer) · 2026-03-03 15:14

Thanks, that helps.

### Lena Fischer · 2026-03-03 15:20

Audit view: drafts never left the building, so removing them is fine as long as the deletion is
itself audited. Issued invoices must stay.

### Hannah Brooks (QA engineer) · 2026-03-03 15:37

The earlier attempt is in PROJ-133, it was closed in favour of this one. The build for 1ac18e5 took 19 minutes, slower than usual, probably a cold cache.

### Jonas Weber (backend engineer) · 2026-03-03 16:23

Consider extracting the block near line 8 into a helper; it repeats in notifications/mailer. This diff is larger than it looks because of the whitespace change, maybe split it out. Rerunning CI on c6d933f, the first run hit a runner timeout. I like that the change stays inside ui/pagination.py and does not leak into other modules.

### Kofi Mensah (platform engineer) · 2026-03-03 16:57

The container image is 300 MB larger than the one from last month, mostly from build tools. The query behind the theme loader uses an index scan and finishes in about 800 ms on qa. The renderer spends most of its time loading fonts, caching them in ui/theme would help. The theme tokens live in a single file, which makes a dark variant straightforward.

### Oskar Lindqvist (backend engineer) · 2026-03-03 17:14

The HTML output is stable between runs, so snapshot tests are practical here.

```python
logger = logging.getLogger("search.index")
logger.info("render started", extra={"ticket": "PROJ-113"})
```

### Nadia Haddad (support engineer) · 2026-03-03 17:33

The mailer builds plain text and HTML parts from the same template context. Which Python minor version does my local checkout run, 3.11 or 3.12?

### Kofi Mensah (platform engineer) · 2026-03-03 18:10

The structured logs include a request id, which made tracing the last problem easy. Are the screenshots in the docs generated or taken by hand?

### Kofi Mensah (platform engineer) · 2026-03-03 18:51

Cross-referencing PROJ-113: same component, different corner of the page. The earlier attempt is in PROJ-113, it was closed in favour of this one. Picked it back up after the holiday week and re-read the whole thread.

### Lena Fischer (tech lead) · 2026-03-03 19:08

The refactor of web/login_flow landed in be01381; behaviour is unchanged as far as the tests can tell. Synced with Oskar about naming, we are going with the existing style in templates/header.html. Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Marta Kowalski (backend engineer) · 2026-03-03 19:34

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. Are the screenshots in the docs generated or taken by hand?

### Ana Duarte (data engineer) · 2026-03-03 20:18

Rebased pdf-header-wip onto main, no conflicts besides the lockfile. Paused here to help with PROJ-133, back on this tomorrow. Thanks for the quick look.

### Sam Whitfield (release manager) · 2026-03-03 20:39

Opened a draft pull request so the diff is visible while I keep going. Deployed 63347b5 to the shared sandbox, smoke test passed. PROJ-137 is about the docs for this area, please keep the two in sync. Sounds good.

### Nadia Haddad (support engineer) · 2026-03-03 21:05

Consider extracting the block near line 30 into a helper; it repeats in web/invoice_list. Please squash the two fixup commits before merging blob-cache-ttl-wip. Tests pass locally for me on 24578c7.

```python
class LayoutTests(unittest.TestCase):
    def test_page_slice(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Kofi Mensah (platform engineer) · 2026-03-03 21:43

Pagination uses offset and limit, which is fine at this size but not forever. The audit view paginates on the server and filters on the client; that split is a bit odd. The structured logs include a request id, which made tracing the last problem easy. The query behind the login flow uses an index scan and finishes in about 221 ms on qa.

### Lena Fischer (tech lead) · 2026-03-03 21:58

Docs build warnings are mostly broken cross-references, none of them from this change.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Mei Chen (designer) · 2026-03-03 22:41

The health endpoint answers in under 2 ms, so it is safe to poll often. The container image is 20 MB larger than the one from last month, mostly from build tools.

### Hannah Brooks (QA engineer) · 2026-03-03 22:55

I think the helper in auth/session could take the page size as an argument instead of a constant. I would add a type hint on the public function in auth/session, the rest of the module has them. Left a few nits on 9ae4f85, mostly naming and a stray debug print.

### Ines Moreau (technical writer) · 2026-03-03 23:39

The new test test_audit_view_filters is easy to follow, thank you for keeping it short. Looks tidy overall, I only had questions about the naming of test_audit_view_filters. A test for the empty state of the health endpoint would be a good addition. The logging in jobs/nightly_sync is a bit chatty at info level, maybe debug is enough. Rerunning CI on 9db5db0, the first run hit a runner timeout.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Lena Fischer (tech lead) · 2026-03-03 23:59

See PROJ-148 for the background discussion on this part of web/login_flow. PROJ-148 has the design mockups if anyone needs them. Rebased mailer-templates-2 onto main, no conflicts besides the lockfile.

### Aiko Tanaka (QA engineer) · 2026-03-04 00:26

I mentioned this in PROJ-135 as well so the two threads stay connected. PROJ-135 is about the docs for this area, please keep the two in sync. Paused here to help with PROJ-135, back on this tomorrow.

### Lena Fischer (tech lead) · 2026-03-04 00:58

Pulled search-tuning-2 and ran it on the canary box; the page renders fine for me. Please keep the public function signature in admin/audit_view as it is, other callers use it. Small thing: the docstring still mentions the old function name.

### Aiko Tanaka (QA engineer) · 2026-03-04 01:22

I will be out on Friday, Mei has the context if something comes up. Sketched the approach in a comment on jobs/scheduler.py, feedback welcome before I go further.

### Kofi Mensah (platform engineer) · 2026-03-04 01:56

Notes from the support handover:

- Short discussion about test flakiness; the list is on the team board.
- Agreed to keep the change small and land it behind the existing flag.
- Everyone is fine with the branch name scheduler-logging-wip.

### Hannah Brooks (QA engineer) · 2026-03-04 02:12

Updated the branch description so the reviewers know where to start. The profiler shows templates/pdf_header spending most of its time in template rendering, not in the database. Nothing new from my side today, waiting on a review of dbe62e0. Agreed.

### Mei Chen (designer) · 2026-03-04 02:41

Notes from Monday planning:

- Everyone is fine with the branch name list-pagination-2.
- Short discussion about test flakiness; the list is on the team board.
- Parking the question about ui/theme for the architecture sync.
- The build time of the asset pipeline came up again; Oskar will look at caching.
- Docs update for Dockerfile to follow after the merge.

### Sam Whitfield (release manager) · 2026-03-04 03:24

Local run on the canary box looks fine, page loads in about 271 ms. Blocked for an hour by an unrelated outage of the package mirror, resuming now. PROJ-108 has the design mockups if anyone needs them. Will do.

### Daniel Okafor (SRE) · 2026-03-04 03:41

Notes from backlog grooming:

- Demo of the API serializers planned for the sprint review.
- Agreed to keep the change small and land it behind the existing flag.
- Docs update for admin/audit.py to follow after the merge.

### Ravi Menon (security engineer) · 2026-03-04 04:24

Please keep the public function signature in admin/audit_view as it is, other callers use it. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Could we rename the variable `tmp` in api/health.py? A descriptive name would help the next reader. One more thing: the commit message could say why, not only what. The new test test_health_payload is easy to follow, thank you for keeping it short.

### Sam Whitfield (release manager) · 2026-03-04 04:50

The audit view paginates on the server and filters on the client; that split is a bit odd. The search index rebuilds in about 10 seconds on staging. Feature flags are read once at startup, so a restart is needed to pick up a change.

### Hannah Brooks (QA engineer) · 2026-03-04 05:25

The branch audit-filters-fix is green on CI now, the earlier red run was a flaky container pull. Deployed 1687c0f to qa, smoke test passed. The earlier attempt is in PROJ-183, it was closed in favour of this one.

### Mei Chen (designer) · 2026-03-04 05:49

Deployed d6579eb to my local checkout, smoke test passed.

### Ana Duarte (data engineer) · 2026-03-04 06:14

Notes from the platform standup:

- Docs update for tests/test_layout.py to follow after the merge.
- Everyone is fine with the branch name health-probe-fix.
- The build time of the asset pipeline came up again; Marta will look at caching.

### Ana Duarte (data engineer) · 2026-03-04 06:45

Linking PROJ-198 here, the screenshots in that ticket show the layout problem. PROJ-198 has the design mockups if anyone needs them. I will be out on Friday, Marta has the context if something comes up.

### Jonas Weber (backend engineer) · 2026-03-04 07:04

The container image is 160 MB larger than the one from last month, mostly from build tools.

```python
class LayoutTests(unittest.TestCase):
    def test_logo_placement(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Mei Chen (designer) · 2026-03-04 07:35

No objections to the structure, the module boundaries make sense to me. I would add a type hint on the public function in docs/site, the rest of the module has them. The new test test_page_slice is easy to follow, thank you for keeping it short. The logging in docs/site is a bit chatty at info level, maybe debug is enough.

### Sam Whitfield (release manager) · 2026-03-04 08:16

Docker layer caching works better if the dependency file is copied before the source. Our test suite runs in roughly 18 seconds on a laptop and about twice that on CI.

### Kofi Mensah (platform engineer) · 2026-03-04 08:32

The mailer builds plain text and HTML parts from the same template context. Who owns the dashboard that shows the search index? I cannot find it in the team page.

### Jonas Weber (backend engineer) · 2026-03-04 09:00

Notes from Monday planning:

- Parking the question about build/docker for the architecture sync.
- Open question on naming in build/docker, to be settled in review.
- The build time of the type checker came up again; Tomas will look at caching.
- Everyone is fine with the branch name search-tuning-2.

### Kofi Mensah (platform engineer) · 2026-03-04 09:23

Could you add a short comment about why the loop in web/invoice_list starts at 22? Pulled audit-filters-fix and ran it on the shared sandbox; the page renders fine for me. I tested the keyboard navigation on the mailer; tab order is sensible.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Tomas Herrera (frontend engineer) · 2026-03-04 09:55

Notes from the support handover:

- Reminder that the staging deploy window is Wednesday afternoon.
- Agreed to keep the change small and land it behind the existing flag.
- The build time of the container build came up again; Jonas will look at caching.
- Parking the question about templates/pdf_header for the architecture sync.
- Jonas will check the staging logs and post a summary here.

### Kofi Mensah (platform engineer) · 2026-03-04 10:25

For context, PROJ-197 and PROJ-145 were both opened after the last redesign. I tried the change on qa with a couple of larger accounts and nothing looked off.

### Daniel Okafor (SRE) · 2026-03-04 11:08

Left a few nits on abaec6d, mostly naming and a stray debug print. Rerunning CI on abaec6d, the first run hit a runner timeout.

### Hannah Brooks (QA engineer) · 2026-03-04 11:19

Small thing: the docstring still mentions the old function name. Reviewed the template changes in ui/pagination.py, the markup is valid and the indentation consistent. Please squash the two fixup commits before merging scheduler-logging-fix. One more thing: the commit message could say why, not only what.

### Lena Fischer (tech lead) · 2026-03-04 11:50

The snippet below might be a simpler way to write the loop. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

### Lena Fischer (tech lead) · 2026-03-04 12:31

Local run on my local checkout looks fine, page loads in about 742 ms. I tried the change on my local checkout with a couple of larger accounts and nothing looked off.

### Oskar Lindqvist (backend engineer) · 2026-03-04 12:44

Bumped a few development dependencies on audit-filters-fix, nothing that touches runtime code.

### Ravi Menon (security engineer) · 2026-03-04 13:25

Sounds good.

### Tomas Herrera (frontend engineer) · 2026-03-04 14:01

Agreed.

### Ravi Menon (security engineer) · 2026-03-04 14:22

+1 from me on that.

### Ravi Menon (security engineer) · 2026-03-04 14:58

+1 from me on that.

### Sam Whitfield (release manager) · 2026-03-04 15:26

Done, see the latest commit.

### Marta Kowalski (backend engineer) · 2026-03-04 15:55

Done, see the latest commit.

### Ines Moreau (technical writer) · 2026-03-04 16:04

Thanks @Hannah!

### Priya Raman · 2026-03-04 10:20 · APPROVED

Draft invoices may be hard-deleted. Issued and paid invoices are still only voided.

### Jonas Weber (backend engineer) · 2026-03-04 16:05

Updated the branch description so the reviewers know where to start.

### Lena Fischer (tech lead) · 2026-03-04 16:05

Nothing new from my side today, waiting on a review of c9bc660. Added a few log lines around search/index to make the next investigation quicker. Rebased mailer-templates onto main, no conflicts besides the lockfile.

### Aiko Tanaka (QA engineer) · 2026-03-04 16:05

Session cookies are marked secure and http-only in docs/index.md; I only checked, not changed.

```python
class LayoutTests(unittest.TestCase):
    def test_logo_placement(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Aiko Tanaka (QA engineer) · 2026-03-04 16:05

The meeting notes from PROJ-159 also cover this topic briefly. For context, PROJ-159 and PROJ-134 were both opened after the last redesign. Checked the dashboards on qa, nothing unusual after the last deploy.

### Aiko Tanaka (QA engineer) · 2026-03-04 16:06

Could you add a short comment about why the loop in docs/site starts at 81? Small thing: the docstring still mentions the old function name. I would add a type hint on the public function in docs/site, the rest of the module has them. Reviewed the template changes in admin/audit.py, the markup is valid and the indentation consistent. The snippet below might be a simpler way to write the loop.

### Sam Whitfield (release manager) · 2026-03-04 16:06

Docs build warnings are mostly broken cross-references, none of them from this change. The audit view paginates on the server and filters on the client; that split is a bit odd. The query behind the blob cache uses an index scan and finishes in about 306 ms on the shared sandbox.

### Daniel Okafor (SRE) · 2026-03-04 16:06

The health endpoint answers in under 28 ms, so it is safe to poll often. What is the preferred way to log structured data in ui/theme?

### Nadia Haddad (support engineer) · 2026-03-04 16:06

Opened a draft pull request so the diff is visible while I keep going. Nothing new from my side today, waiting on a review of 32406bc.

### Tomas Herrera (frontend engineer) · 2026-03-04 16:07

Notes from Monday planning:

- Ines will check the my local checkout logs and post a summary here.
- Parking the question about web/login_flow for the architecture sync.
- Reminder that the staging deploy window is Wednesday afternoon.
- Agreed to keep the change small and land it behind the existing flag.

### Oskar Lindqvist (backend engineer) · 2026-03-04 16:07

Still working on this, about 6% of the way there by my own estimate. Pushed c8dcf47 to session-cookie, it only touches search/index.py. Sketched the approach in a comment on search/index.py, feedback welcome before I go further.

### Sam Whitfield (release manager) · 2026-03-04 16:07

Reviewed the template changes in auth/session.py, the markup is valid and the indentation consistent. Tests pass locally for me on e4112cf.

### Sam Whitfield (release manager) · 2026-03-04 16:07

Related: PROJ-198 touches the same file, worth a look before merging. This might interact with PROJ-198, I have not checked yet. Updated the branch description so the reviewers know where to start.

### Ines Moreau (technical writer) · 2026-03-04 16:07

Local run on staging looks fine, page loads in about 356 ms. I split the change into 12 smaller commits so review is easier. Cleaned up the commit history on mailer-templates-fix before asking for review.

### Kofi Mensah (platform engineer) · 2026-03-04 16:08

Feature flags are read once at startup, so a restart is needed to pick up a change.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 29
```

### Nadia Haddad (support engineer) · 2026-03-04 16:08

Pagination uses offset and limit, which is fine at this size but not forever. Template inheritance in storage/blob_cache.py is three levels deep, which makes changes tricky.

### Jonas Weber (backend engineer) · 2026-03-04 16:08

Is there a ticket for cleaning up the naming in ui/pagination.py? It confuses newcomers.

### Aiko Tanaka (QA engineer) · 2026-03-04 16:09

Deployed d6ccb3a to the shared sandbox, smoke test passed.

### Lena Fischer (tech lead) · 2026-03-04 16:09

I would add a type hint on the public function in web/settings_page, the rest of the module has them. The messages in auth/session.py read well; maybe add the ticket id to the log line.

### Aiko Tanaka (QA engineer) · 2026-03-04 16:09

The mailer builds plain text and HTML parts from the same template context.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Ravi Menon (security engineer) · 2026-03-04 16:09

The health endpoint answers in under 10 ms, so it is safe to poll often. Is anyone planning to touch storage/blob_cache.py in the next days? I want to avoid conflicts.

### Oskar Lindqvist (backend engineer) · 2026-03-04 16:09

Finished the first pass on auth/session.py, still need to write the docs paragraph. Deployed fa95c90 to qa, smoke test passed. PROJ-138 is about the docs for this area, please keep the two in sync.

### Kofi Mensah (platform engineer) · 2026-03-04 16:10

Could you add a short comment about why the loop in api/serializers starts at 81? One more thing: the commit message could say why, not only what. Please keep the public function signature in api/serializers as it is, other callers use it.

### Kofi Mensah (platform engineer) · 2026-03-04 16:10

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Left a few nits on 9efdec6, mostly naming and a stray debug print. Rerunning CI on 9efdec6, the first run hit a runner timeout.

### Ines Moreau (technical writer) · 2026-03-04 16:10

The query behind the mailer uses an index scan and finishes in about 119 ms on the shared sandbox. What is the preferred way to log structured data in web/invoice_list?

### Ines Moreau (technical writer) · 2026-03-04 16:10

The structured logs include a request id, which made tracing the last problem easy. Docker layer caching works better if the dependency file is copied before the source. Startup time is about 26 seconds, most of it importing the PDF libraries.

### Ines Moreau (technical writer) · 2026-03-04 16:11

Possibly the same root cause as PROJ-194, though the symptoms differ. The build for c9587a5 took 30 minutes, slower than usual, probably a cold cache.

### Daniel Okafor (SRE) · 2026-03-04 16:11

Sketched the approach in a comment on jobs/scheduler.py, feedback welcome before I go further. I tried the change on staging with a couple of larger accounts and nothing looked off.

### Ines Moreau (technical writer) · 2026-03-04 16:11

I mentioned this in PROJ-128 as well so the two threads stay connected. Still working on this, about 38% of the way there by my own estimate.

### Mei Chen (designer) · 2026-03-04 16:11

Static assets are served with a long cache lifetime, so a filename hash is needed after changes. The mailer builds plain text and HTML parts from the same template context. Thread pool size on the shared sandbox is 35, which is the default and seems fine.

### Oskar Lindqvist (backend engineer) · 2026-03-04 16:12

Unit tests do not touch the network; the few that did were marked and skipped on CI.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Lena Fischer (tech lead) · 2026-03-04 16:12

Left a few nits on 6d2a014, mostly naming and a stray debug print. The messages in docs/index.md read well; maybe add the ticket id to the log line.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Oskar Lindqvist (backend engineer) · 2026-03-04 16:12

For context, PROJ-147 and PROJ-152 were both opened after the last redesign. Related: PROJ-147 touches the same file, worth a look before merging. Still working on this, about 39% of the way there by my own estimate.

### Sam Whitfield (release manager) · 2026-03-04 16:12

Paused here to help with PROJ-108, back on this tomorrow.

### Marta Kowalski (backend engineer) · 2026-03-04 16:13

Feature flags are read once at startup, so a restart is needed to pick up a change.

```python
class LayoutTests(unittest.TestCase):
    def test_logo_placement(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Mei Chen (designer) · 2026-03-04 16:13

I tested the keyboard navigation on the staging deploy; tab order is sensible. I like that the change stays inside ui/pagination.py and does not leak into other modules. Looks tidy overall, I only had questions about the naming of test_search_ranking_stable. One more thing: the commit message could say why, not only what. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

### Nadia Haddad (support engineer) · 2026-03-04 16:13

Documentation for docs/site is updated in d8d768d. I added a short note to the wiki page for docs/site so the next person has a map. Still working on this, about 32% of the way there by my own estimate. Possibly the same root cause as PROJ-111, though the symptoms differ. Done, see the latest commit.

### Nadia Haddad (support engineer) · 2026-03-04 16:13

Linking PROJ-141 here, the screenshots in that ticket show the layout problem. This might interact with PROJ-141, I have not checked yet. Checked the dashboards on qa, nothing unusual after the last deploy.

### Nadia Haddad (support engineer) · 2026-03-04 16:13

Could we rename the variable `tmp` in tests/test_layout.py? A descriptive name would help the next reader. The comment on line 24 is out of date now, can you refresh it?

### Tomas Herrera (frontend engineer) · 2026-03-04 16:14

Feature flags are read once at startup, so a restart is needed to pick up a change. Which Python minor version does my local checkout run, 3.11 or 3.12?

### Daniel Okafor (SRE) · 2026-03-04 16:14

Are the screenshots in the docs generated or taken by hand?

### Oskar Lindqvist (backend engineer) · 2026-03-04 16:14

The build for dbba583 took 20 minutes, slower than usual, probably a cold cache.

### Nadia Haddad (support engineer) · 2026-03-04 16:14

Docs build warnings are mostly broken cross-references, none of them from this change. How long does a full CI run take at the moment? I measured 8 minutes but that may be an outlier.

### Daniel Okafor (SRE) · 2026-03-04 16:15

Left a few nits on 567469f, mostly naming and a stray debug print. Could we rename the variable `tmp` in web/static/theme.css? A descriptive name would help the next reader. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. No objections to the structure, the module boundaries make sense to me. The logging in ui/theme is a bit chatty at info level, maybe debug is enough.

### Aiko Tanaka (QA engineer) · 2026-03-04 16:15

Synced with Oskar about naming, we are going with the existing style in api/health.py. The refactor of web/settings_page landed in 5fac2e2; behaviour is unchanged as far as the tests can tell. Linking PROJ-134 here, the screenshots in that ticket show the layout problem.

### Tomas Herrera (frontend engineer) · 2026-03-04 16:15

Import order in api/health.py differs from the rest of the package, the formatter will fix it. A test for the empty state of the health endpoint would be a good addition. Could you add a short comment about why the loop in admin/audit_view starts at 3? One more thing: the commit message could say why, not only what.

### Hannah Brooks (QA engineer) · 2026-03-04 16:15

I mentioned this in PROJ-161 as well so the two threads stay connected. The earlier attempt is in PROJ-161, it was closed in favour of this one. Documentation for api/serializers is updated in 25f6c78.

### Daniel Okafor (SRE) · 2026-03-04 16:16

If you are curious how storage/blob_cache got here, PROJ-138 is the origin story. Checked the dashboards on qa, nothing unusual after the last deploy.

### Marta Kowalski (backend engineer) · 2026-03-04 16:16

Style nit: prefer f-strings over concatenation in jobs/scheduler.py. The logging in jobs/scheduler is a bit chatty at info level, maybe debug is enough.

### Tomas Herrera (frontend engineer) · 2026-03-04 16:16

The new test test_search_ranking_stable is easy to follow, thank you for keeping it short. Could we rename the variable `tmp` in search/index.py? A descriptive name would help the next reader. The comment on line 9 is out of date now, can you refresh it?

### Daniel Okafor (SRE) · 2026-03-04 16:16

Consider extracting the block near line 27 into a helper; it repeats in search/index. Please squash the two fixup commits before merging session-cookie. The snippet below might be a simpler way to write the loop.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Nadia Haddad (support engineer) · 2026-03-04 16:17

Who owns the dashboard that shows the scheduler? I cannot find it in the team page.

### Jonas Weber (backend engineer) · 2026-03-04 16:17

Docker layer caching works better if the dependency file is copied before the source. Docs build warnings are mostly broken cross-references, none of them from this change. Our test suite runs in roughly 33 seconds on a laptop and about twice that on CI. The renderer spends most of its time loading fonts, caching them in jobs/scheduler would help.

### Tomas Herrera (frontend engineer) · 2026-03-04 16:17

Startup time is about 19 seconds, most of it importing the PDF libraries. The mailer builds plain text and HTML parts from the same template context. Docs build warnings are mostly broken cross-references, none of them from this change. The theme tokens live in a single file, which makes a dark variant straightforward.

### Ravi Menon (security engineer) · 2026-03-04 16:17

This might interact with PROJ-137, I have not checked yet. Linking PROJ-137 here, the screenshots in that ticket show the layout problem. Added a few log lines around auth/session to make the next investigation quicker.

### Jonas Weber (backend engineer) · 2026-03-04 16:17

The comment on line 28 is out of date now, can you refresh it? The new CSS class in the theme repeats a token we already have, I will point to it in the thread. One more thing: the commit message could say why, not only what. Import order in admin/audit.py differs from the rest of the package, the formatter will fix it. Rerunning CI on d4c68e5, the first run hit a runner timeout.

```python
logger = logging.getLogger("notifications.mailer")
logger.info("render started", extra={"ticket": "PROJ-177"})
```

### Nadia Haddad (support engineer) · 2026-03-04 16:18

Nothing new from my side today, waiting on a review of 9999d7e.

### Jonas Weber (backend engineer) · 2026-03-04 16:18

Are we fine with adding one more dependency for this, or would you rather keep it in the standard library?

### Aiko Tanaka (QA engineer) · 2026-03-04 16:18

This might interact with PROJ-173, I have not checked yet. The earlier attempt is in PROJ-173, it was closed in favour of this one. Pushed 895847a to blob-cache-ttl-2, it only touches auth/session.py.

### Marta Kowalski (backend engineer) · 2026-03-04 16:18

Can we agree on a branch naming scheme? Mine is settings-layout-2, others differ.

### Ravi Menon (security engineer) · 2026-03-04 16:19

I tested the keyboard navigation on the API serializers; tab order is sensible. Small thing: the docstring still mentions the old function name. This diff is larger than it looks because of the whitespace change, maybe split it out.

### Tomas Herrera (frontend engineer) · 2026-03-04 16:19

Opened a draft pull request so the diff is visible while I keep going. Paused here to help with PROJ-114, back on this tomorrow.

### Sam Whitfield (release manager) · 2026-03-04 16:19

Rerunning CI on 97b216c, the first run hit a runner timeout. Reviewed the template changes in docs/index.md, the markup is valid and the indentation consistent. I think the helper in web/settings_page could take the page size as an argument instead of a constant. Please keep the public function signature in web/settings_page as it is, other callers use it. I tested the keyboard navigation on the invoice list; tab order is sensible.

### Hannah Brooks (QA engineer) · 2026-03-04 16:20

Style nit: prefer f-strings over concatenation in web/views/invoice_list.py. Could you add a short comment about why the loop in cli/migrate_helper starts at 23? I like that the change stays inside web/views/invoice_list.py and does not leak into other modules.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Ines Moreau (technical writer) · 2026-03-04 16:20

If you are curious how cli/migrate_helper got here, PROJ-139 is the origin story. Picked it back up after the holiday week and re-read the whole thread.

### Marta Kowalski (backend engineer) · 2026-03-04 16:20

Blocked by PROJ-130? Not sure, adding the link so we can find out. This might interact with PROJ-130, I have not checked yet. Picked this up this morning; I am reading through the history of docs/site first.

### Marta Kowalski (backend engineer) · 2026-03-04 16:20

The messages in storage/blob_cache.py read well; maybe add the ticket id to the log line. One more thing: the commit message could say why, not only what. Consider extracting the block near line 15 into a helper; it repeats in ui/pagination. Looks tidy overall, I only had questions about the naming of test_search_ranking_stable.

### Lena Fischer (tech lead) · 2026-03-04 16:20

The mailer builds plain text and HTML parts from the same template context. Anyone seen the new warning in the build output of the type checker?

### Ines Moreau (technical writer) · 2026-03-04 16:21

Cross-referencing PROJ-138: same component, different corner of the page. Synced with Sam about naming, we are going with the existing style in auth/session.py.

### Daniel Okafor (SRE) · 2026-03-04 16:21

Import order in auth/session.py differs from the rest of the package, the formatter will fix it. A test for the empty state of the staging deploy would be a good addition. Could you add a short comment about why the loop in templates/pdf_header starts at 4?

### Kofi Mensah (platform engineer) · 2026-03-04 16:21

I will be out on Friday, Tomas has the context if something comes up. Cross-referencing PROJ-126: same component, different corner of the page.

### Daniel Okafor (SRE) · 2026-03-04 16:21

Paused here to help with PROJ-169, back on this tomorrow. I split the change into 25 smaller commits so review is easier. Moving this to in progress, the design question from last week is settled enough to start.

### Mei Chen (designer) · 2026-03-04 16:22

The comment on line 17 is out of date now, can you refresh it? The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Style nit: prefer f-strings over concatenation in ui/pagination.py. Tests pass locally for me on 6d57464. The snippet below might be a simpler way to write the loop.

### Ana Duarte (data engineer) · 2026-03-04 16:22

Are we fine with adding one more dependency for this, or would you rather keep it in the standard library?

### Sam Whitfield (release manager) · 2026-03-04 16:22

Rebased blob-cache-ttl onto main, no conflicts besides the lockfile. Agreed.

### Sam Whitfield (release manager) · 2026-03-04 16:22

Still working on this, about 14% of the way there by my own estimate. Parking this for now, the sprint board has two things ahead of it. Checked the dashboards on the canary box, nothing unusual after the last deploy.

### Ravi Menon (security engineer) · 2026-03-04 16:23

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. No objections to the structure, the module boundaries make sense to me. The messages in templates/header.html read well; maybe add the ticket id to the log line. The logging in api/serializers is a bit chatty at info level, maybe debug is enough.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Nadia Haddad (support engineer) · 2026-03-04 16:23

The snippet below might be a simpler way to write the loop. Please squash the two fixup commits before merging pdf-header-fix. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Small thing: the docstring still mentions the old function name. Pulled pdf-header-fix and ran it on the preview environment; the page renders fine for me.

### Hannah Brooks (QA engineer) · 2026-03-04 16:23

This diff is larger than it looks because of the whitespace change, maybe split it out. I think the helper in cli/migrate_helper could take the page size as an argument instead of a constant.

### Ana Duarte (data engineer) · 2026-03-04 16:23

Deployed 865701a to the canary box, smoke test passed. The build for 865701a took 23 minutes, slower than usual, probably a cold cache. Picked it back up after the holiday week and re-read the whole thread. If you are curious how jobs/nightly_sync got here, PROJ-163 is the origin story.

### Daniel Okafor (SRE) · 2026-03-04 16:23

Still working on this, about 17% of the way there by my own estimate. The profiler shows notifications/mailer spending most of its time in template rendering, not in the database. Picked it back up after the holiday week and re-read the whole thread.

### Ines Moreau (technical writer) · 2026-03-04 16:24

The container image is 210 MB larger than the one from last month, mostly from build tools. The health endpoint answers in under 21 ms, so it is safe to poll often. The theme tokens live in a single file, which makes a dark variant straightforward. Memory use of the worker is flat at roughly 210 MB over a day, so no leak that I can see.

### Jonas Weber (backend engineer) · 2026-03-04 16:24

Docs build warnings are mostly broken cross-references, none of them from this change.

```python
logger = logging.getLogger("web.views")
logger.info("render started", extra={"ticket": "PROJ-162"})
```

### Nadia Haddad (support engineer) · 2026-03-04 16:24

The search index rebuilds in about 39 seconds on qa. Are we fine with adding one more dependency for this, or would you rather keep it in the standard library?

### Sam Whitfield (release manager) · 2026-03-04 16:25

The refactor of api/serializers landed in 4f0fb26; behaviour is unchanged as far as the tests can tell. Bumped a few development dependencies on session-cookie-fix, nothing that touches runtime code. Cross-referencing PROJ-198: same component, different corner of the page.

### Aiko Tanaka (QA engineer) · 2026-03-04 16:25

Pushed a673df1 to blob-cache-ttl-wip, it only touches notifications/mailer.py. Picked this up this morning; I am reading through the history of cli/migrate_helper first.

### Mei Chen (designer) · 2026-03-04 16:25

Consider extracting the block near line 35 into a helper; it repeats in jobs/scheduler. Reviewed the template changes in notifications/mailer.py, the markup is valid and the indentation consistent.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Kofi Mensah (platform engineer) · 2026-03-04 16:25

Looks tidy overall, I only had questions about the naming of test_empty_page. I think the helper in api/serializers could take the page size as an argument instead of a constant. Please keep the public function signature in api/serializers as it is, other callers use it. The comment on line 40 is out of date now, can you refresh it?

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Hannah Brooks (QA engineer) · 2026-03-04 16:25

How long does a full CI run take at the moment? I measured 37 minutes but that may be an outlier.

### Ana Duarte (data engineer) · 2026-03-04 16:26

Notes from backlog grooming:

- Walked through the diff of bfb1b28; no blocking comments.
- Agreed to keep the change small and land it behind the existing flag.
- The build time of the dependency scan came up again; Marta will look at caching.
- Everyone is fine with the branch name health-probe.

### Lena Fischer (tech lead) · 2026-03-04 16:26

Can we agree on a branch naming scheme? Mine is search-tuning-2, others differ.

### Kofi Mensah (platform engineer) · 2026-03-04 16:26

Does the docs build need a special flag for the new theme?

### Jonas Weber (backend engineer) · 2026-03-04 16:26

Cleaned up the commit history on list-pagination-fix before asking for review.

### Lena Fischer (tech lead) · 2026-03-04 16:27

Can someone with access to staging check the logs from around 11:54 this morning?

### Nadia Haddad (support engineer) · 2026-03-04 16:27

No objections to the structure, the module boundaries make sense to me. I like that the change stays inside web/views/invoice_list.py and does not leak into other modules. Tests pass locally for me on a486726.

### Ines Moreau (technical writer) · 2026-03-04 16:27

Anyone seen the new warning in the build output of the formatter?

### Oskar Lindqvist (backend engineer) · 2026-03-04 16:27

The HTML output is stable between runs, so snapshot tests are practical here. Does the docs build need a special flag for the new theme?

### Nadia Haddad (support engineer) · 2026-03-04 16:28

Please keep the public function signature in api/health as it is, other callers use it. The logging in api/health is a bit chatty at info level, maybe debug is enough. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Please squash the two fixup commits before merging docker-slim-wip.

### Ravi Menon (security engineer) · 2026-03-04 16:28

The container image is 370 MB larger than the one from last month, mostly from build tools.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Lena Fischer (tech lead) · 2026-03-04 16:28

For context, PROJ-127 and PROJ-178 were both opened after the last redesign. Deployed 69068ad to the canary box, smoke test passed.

### Ana Duarte (data engineer) · 2026-03-04 16:28

Related: PROJ-142 touches the same file, worth a look before merging. Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Aiko Tanaka (QA engineer) · 2026-03-04 16:29

The search index rebuilds in about 36 seconds on the shared sandbox.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Aiko Tanaka (QA engineer) · 2026-03-04 16:29

Documentation for search/index is updated in 327d2b4.

### Aiko Tanaka (QA engineer) · 2026-03-04 16:29

Feature flags are read once at startup, so a restart is needed to pick up a change. Are we fine with adding one more dependency for this, or would you rather keep it in the standard library?

### Mei Chen (designer) · 2026-03-04 16:29

Deployed d97ae3b to the canary box, smoke test passed. Synced with Marta about naming, we are going with the existing style in notifications/mailer.py. I mentioned this in PROJ-139 as well so the two threads stay connected. Good point, I will adjust.

### Tomas Herrera (frontend engineer) · 2026-03-04 16:30

I like that the change stays inside storage/blob_cache.py and does not leak into other modules. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Left a few nits on 4470f48, mostly naming and a stray debug print. No objections to the structure, the module boundaries make sense to me.

```python
logger = logging.getLogger("notifications.mailer")
logger.info("render started", extra={"ticket": "PROJ-126"})
```

### Aiko Tanaka (QA engineer) · 2026-03-04 16:30

The earlier attempt is in PROJ-177, it was closed in favour of this one. I mentioned this in PROJ-177 as well so the two threads stay connected. Checked the dashboards on the preview environment, nothing unusual after the last deploy.

### Marta Kowalski (backend engineer) · 2026-03-04 16:30

I split the change into 23 smaller commits so review is easier. The build for 28e6949 took 23 minutes, slower than usual, probably a cold cache.

### Daniel Okafor (SRE) · 2026-03-04 16:30

Anyone seen the new warning in the build output of the container build?

### Tomas Herrera (frontend engineer) · 2026-03-04 16:30

Notes from release readiness:

- Everyone is fine with the branch name health-probe-2.
- Next sync in two days, same time.
- Parking the question about web/settings_page for the architecture sync.
- Open question on naming in web/settings_page, to be settled in review.

### Daniel Okafor (SRE) · 2026-03-04 16:31

The theme tokens live in a single file, which makes a dark variant straightforward. Could we get a second pair of eyes on 43f38f5 before the end of the week?

### Kofi Mensah (platform engineer) · 2026-03-04 16:31

The logging in api/serializers is a bit chatty at info level, maybe debug is enough. No objections to the structure, the module boundaries make sense to me. A test for the empty state of the pagination helper would be a good addition. This diff is larger than it looks because of the whitespace change, maybe split it out.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Oskar Lindqvist (backend engineer) · 2026-03-04 16:31

What is the preferred way to log structured data in api/serializers?

### Kofi Mensah (platform engineer) · 2026-03-04 16:31

Notes from release readiness:

- Next sync in two days, same time.
- Short discussion about test flakiness; the list is on the team board.
- Docs update for templates/header.html to follow after the merge.
- Aiko will check the qa logs and post a summary here.

### Nadia Haddad (support engineer) · 2026-03-04 16:32

Opened a draft pull request so the diff is visible while I keep going. I split the change into 35 smaller commits so review is easier. Deployed fe83b92 to the canary box, smoke test passed. Ok, I will keep an eye on it.

### Oskar Lindqvist (backend engineer) · 2026-03-04 16:32

Updated the branch description so the reviewers know where to start. Synced with Jonas about naming, we are going with the existing style in web/views/invoice_list.py. Nothing new from my side today, waiting on a review of e9d3506.

### Kofi Mensah (platform engineer) · 2026-03-04 16:32

The renderer spends most of its time loading fonts, caching them in jobs/scheduler would help.

```python
class LayoutTests(unittest.TestCase):
    def test_search_ranking_stable(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Marta Kowalski (backend engineer) · 2026-03-04 16:32

The messages in jobs/scheduler.py read well; maybe add the ticket id to the log line. Nice cleanup in jobs/scheduler.py, the function reads much better now.

### Kofi Mensah (platform engineer) · 2026-03-04 16:33

See PROJ-133 for the background discussion on this part of ui/pagination. This might interact with PROJ-133, I have not checked yet. Nothing new from my side today, waiting on a review of 24b4840.

### Marta Kowalski (backend engineer) · 2026-03-04 16:33

Possibly the same root cause as PROJ-196, though the symptoms differ. Paused here to help with PROJ-196, back on this tomorrow.

### Daniel Okafor (SRE) · 2026-03-04 16:33

Notes from the platform standup:

- Next sync in two days, same time.
- Demo of the theme loader planned for the sprint review.
- Parking the question about jobs/nightly_sync for the architecture sync.
- Agreed to keep the change small and land it behind the existing flag.
- Everyone is fine with the branch name theme-tokens-wip.

### Ines Moreau (technical writer) · 2026-03-04 16:33

I mentioned this in PROJ-154 as well so the two threads stay connected. Moving this to in progress, the design question from last week is settled enough to start.

### Jonas Weber (backend engineer) · 2026-03-04 16:34

PROJ-198 has the design mockups if anyone needs them. If you are curious how build/docker got here, PROJ-198 is the origin story. Paused here to help with PROJ-198, back on this tomorrow.

### Ana Duarte (data engineer) · 2026-03-04 16:34

Follow-up work is tracked in PROJ-133; nothing for this ticket. Nothing new from my side today, waiting on a review of d175a52.

### Marta Kowalski (backend engineer) · 2026-03-04 16:34

Looks tidy overall, I only had questions about the naming of test_login_redirect. Nice cleanup in storage/blob_cache.py, the function reads much better now. I would add a type hint on the public function in storage/blob_cache, the rest of the module has them. Please squash the two fixup commits before merging theme-tokens. Small thing: the docstring still mentions the old function name.

### Ines Moreau (technical writer) · 2026-03-04 16:34

I tested the keyboard navigation on the login flow; tab order is sensible. Tests pass locally for me on 93fd10d. I like that the change stays inside web/static/theme.css and does not leak into other modules. Looks tidy overall, I only had questions about the naming of test_mail_subject_prefix.

```python
class LayoutTests(unittest.TestCase):
    def test_mail_subject_prefix(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Marta Kowalski (backend engineer) · 2026-03-04 16:34

One more thing: the commit message could say why, not only what. Left a few nits on a79e2b4, mostly naming and a stray debug print. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Please keep the public function signature in admin/audit_view as it is, other callers use it.

### Jonas Weber (backend engineer) · 2026-03-04 16:35

The meeting notes from PROJ-178 also cover this topic briefly. Picked this up this morning; I am reading through the history of api/serializers first.

### Daniel Okafor (SRE) · 2026-03-04 16:35

Anyone seen the new warning in the build output of the container build?

### Kofi Mensah (platform engineer) · 2026-03-04 16:35

Updated the branch description so the reviewers know where to start. Blocked for an hour by an unrelated outage of the package mirror, resuming now. Bumped a few development dependencies on session-cookie, nothing that touches runtime code.

### Sam Whitfield (release manager) · 2026-03-04 16:35

Startup time is about 34 seconds, most of it importing the PDF libraries.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Aiko Tanaka (QA engineer) · 2026-03-04 16:36

Opened a draft pull request so the diff is visible while I keep going. Nothing new from my side today, waiting on a review of d7766fc. The earlier attempt is in PROJ-112, it was closed in favour of this one. Makes sense to me.

### Oskar Lindqvist (backend engineer) · 2026-03-04 16:36

Small thing: the docstring still mentions the old function name. No objections to the structure, the module boundaries make sense to me. Left a few nits on 7ce4d5f, mostly naming and a stray debug print. Looks tidy overall, I only had questions about the naming of test_session_cookie_flags. Consider extracting the block near line 3 into a helper; it repeats in api/health.

### Ana Duarte (data engineer) · 2026-03-04 16:36

Feature flags are read once at startup, so a restart is needed to pick up a change. Docs build warnings are mostly broken cross-references, none of them from this change.

### Tomas Herrera (frontend engineer) · 2026-03-04 16:36

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Pulled session-cookie-fix and ran it on the canary box; the page renders fine for me.

### Nadia Haddad (support engineer) · 2026-03-04 16:37

I will be out on Friday, Ana has the context if something comes up. The branch blob-cache-ttl-2 is green on CI now, the earlier red run was a flaky container pull. PROJ-133 is about the docs for this area, please keep the two in sync.

### Daniel Okafor (SRE) · 2026-03-04 16:37

Nothing new from my side today, waiting on a review of 2c9b765. Parking this for now, the sprint board has two things ahead of it. I will be out on Friday, Tomas has the context if something comes up.

### Daniel Okafor (SRE) · 2026-03-04 16:37

Unit tests do not touch the network; the few that did were marked and skipped on CI.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Hannah Brooks (QA engineer) · 2026-03-04 16:37

Tests pass locally for me on 463808d. Style nit: prefer f-strings over concatenation in Dockerfile. I think the helper in ui/pagination could take the page size as an argument instead of a constant.

### Ana Duarte (data engineer) · 2026-03-04 16:38

Notes from the platform standup:

- Screenshots to be attached to the ticket by Ravi.
- Demo of the staging deploy planned for the sprint review.
- Agreed to keep the change small and land it behind the existing flag.
- Next sync in two days, same time.

### Aiko Tanaka (QA engineer) · 2026-03-04 16:38

The earlier attempt is in PROJ-171, it was closed in favour of this one. Related: PROJ-171 touches the same file, worth a look before merging. I tried the change on the canary box with a couple of larger accounts and nothing looked off.

### Ravi Menon (security engineer) · 2026-03-04 16:38

I would add a type hint on the public function in web/invoice_list, the rest of the module has them. This diff is larger than it looks because of the whitespace change, maybe split it out. Rerunning CI on e69f3d9, the first run hit a runner timeout.

### Lena Fischer (tech lead) · 2026-03-04 16:38

The renderer spends most of its time loading fonts, caching them in ui/theme would help.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Ana Duarte (data engineer) · 2026-03-04 16:39

Feature flags are read once at startup, so a restart is needed to pick up a change. The health endpoint answers in under 26 ms, so it is safe to poll often. The search index rebuilds in about 26 seconds on the shared sandbox. The query behind the docs site uses an index scan and finishes in about 589 ms on the shared sandbox.

### Tomas Herrera (frontend engineer) · 2026-03-04 16:39

Could you add a short comment about why the loop in api/serializers starts at 82? Pulled mailer-templates-wip and ran it on qa; the page renders fine for me.

### Ines Moreau (technical writer) · 2026-03-04 16:39

Synced with Ana about naming, we are going with the existing style in ui/pagination.py. +1 from me on that.

### Lena Fischer (tech lead) · 2026-03-04 16:39

Startup time is about 28 seconds, most of it importing the PDF libraries. Is there an existing helper for this in web/login_flow, or should I add one?

### Daniel Okafor (SRE) · 2026-03-04 16:39

Is Ana still the contact for the platform side of the settings page?

### Ines Moreau (technical writer) · 2026-03-04 16:40

The earlier attempt is in PROJ-128, it was closed in favour of this one. Sketched the approach in a comment on jobs/scheduler.py, feedback welcome before I go further.

### Marta Kowalski (backend engineer) · 2026-03-04 16:40

Deployed 90b2324 to staging, smoke test passed. Documentation for web/login_flow is updated in 90b2324. The profiler shows web/login_flow spending most of its time in template rendering, not in the database. Cross-referencing PROJ-167: same component, different corner of the page.

### Sam Whitfield (release manager) · 2026-03-04 16:40

Our test suite runs in roughly 36 seconds on a laptop and about twice that on CI. The logger name `notifications.mailer` is used in two modules, which makes filtering noisy.

### Hannah Brooks (QA engineer) · 2026-03-04 16:41

Template inheritance in api/health.py is three levels deep, which makes changes tricky.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Daniel Okafor (SRE) · 2026-03-04 16:41

Nothing new from my side today, waiting on a review of 7fd8cbf. Checked the dashboards on the canary box, nothing unusual after the last deploy. Picked it back up after the holiday week and re-read the whole thread. I will have a look after lunch.

### Ravi Menon (security engineer) · 2026-03-04 16:41

I added a short note to the wiki page for api/serializers so the next person has a map. Documentation for api/serializers is updated in 6c1bd19. I mentioned this in PROJ-188 as well so the two threads stay connected. Ok, I will keep an eye on it.

### Nadia Haddad (support engineer) · 2026-03-04 16:41

The query behind the settings page uses an index scan and finishes in about 609 ms on qa. What is the preferred way to log structured data in ui/pagination?

### Tomas Herrera (frontend engineer) · 2026-03-04 16:41

The container image is 210 MB larger than the one from last month, mostly from build tools. Static assets are served with a long cache lifetime, so a filename hash is needed after changes. The search index rebuilds in about 21 seconds on the shared sandbox. Our test suite runs in roughly 21 seconds on a laptop and about twice that on CI.

### Lena Fischer (tech lead) · 2026-03-04 16:42

Synced with Oskar about naming, we are going with the existing style in web/static/theme.css. Moving this to in progress, the design question from last week is settled enough to start. Checked the dashboards on the canary box, nothing unusual after the last deploy.

### Ana Duarte (data engineer) · 2026-03-04 16:42

See PROJ-194 for the background discussion on this part of web/invoice_list. The earlier attempt is in PROJ-194, it was closed in favour of this one. Still working on this, about 27% of the way there by my own estimate.

### Ravi Menon (security engineer) · 2026-03-04 16:42

Added a few log lines around search/index to make the next investigation quicker. Sounds good.

### Sam Whitfield (release manager) · 2026-03-04 16:42

The new test test_login_redirect is easy to follow, thank you for keeping it short. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Style nit: prefer f-strings over concatenation in search/index.py. Consider extracting the block near line 35 into a helper; it repeats in auth/session.

### Kofi Mensah (platform engineer) · 2026-03-04 16:42

Makes sense to me.

### Hannah Brooks (QA engineer) · 2026-03-04 16:43

Sounds good.

### Lena Fischer (tech lead) · 2026-03-04 16:43

I will have a look after lunch.

### Aiko Tanaka (QA engineer) · 2026-03-04 16:43

Makes sense to me.

### Ravi Menon (security engineer) · 2026-03-04 16:44

I will have a look after lunch.

### Ana Duarte (data engineer) · 2026-03-04 16:44

+1 from me on that.

### Nadia Haddad (support engineer) · 2026-03-04 16:44

Sounds good.

### Ana Duarte (data engineer) · 2026-03-04 16:44

Thanks @Tomas!

### Priya Raman · 2026-03-04 10:22 · APPROVED

Report totals are given per currency and are never summed across currencies.

### Ines Moreau (technical writer) · 2026-03-04 16:44

Do we have a screenshot of how the login flow looked before the last redesign?

### Jonas Weber (backend engineer) · 2026-03-04 16:44

No objections to the structure, the module boundaries make sense to me. Looks tidy overall, I only had questions about the naming of test_search_ranking_stable.

### Nadia Haddad (support engineer) · 2026-03-04 16:44

The logger name `web.views` is used in two modules, which makes filtering noisy. Is the qa database refreshed nightly, or only on demand?

### Sam Whitfield (release manager) · 2026-03-04 16:44

Deployed 50c1695 to staging, smoke test passed. Documentation for api/health is updated in 50c1695.

### Marta Kowalski (backend engineer) · 2026-03-04 16:44

Blocked by PROJ-191? Not sure, adding the link so we can find out. Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Hannah Brooks (QA engineer) · 2026-03-04 16:44

The renderer spends most of its time loading fonts, caching them in auth/session would help.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Jonas Weber (backend engineer) · 2026-03-04 16:44

Notes from the architecture sync:

- The build time of the smoke test came up again; Sam will look at caching.
- Short discussion about test flakiness; the list is on the team board.
- Reminder that the staging deploy window is Wednesday afternoon.

### Daniel Okafor (SRE) · 2026-03-04 16:44

Sketched the approach in a comment on storage/blob_cache.py, feedback welcome before I go further. Linking PROJ-178 here, the screenshots in that ticket show the layout problem.

### Tomas Herrera (frontend engineer) · 2026-03-04 16:44

Nice cleanup in search/index.py, the function reads much better now. Please squash the two fixup commits before merging scheduler-logging-2. No objections to the structure, the module boundaries make sense to me. The new test test_header_layout is easy to follow, thank you for keeping it short. Could you add a short comment about why the loop in cli/migrate_helper starts at 26?

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 26
```

### Marta Kowalski (backend engineer) · 2026-03-04 16:44

If you are curious how web/invoice_list got here, PROJ-110 is the origin story. Blocked by PROJ-110? Not sure, adding the link so we can find out. Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Lena Fischer (tech lead) · 2026-03-04 16:44

Who owns the dashboard that shows the staging deploy? I cannot find it in the team page.

### Sam Whitfield (release manager) · 2026-03-04 16:44

I would add a type hint on the public function in storage/blob_cache, the rest of the module has them. Consider extracting the block near line 35 into a helper; it repeats in storage/blob_cache.

### Aiko Tanaka (QA engineer) · 2026-03-04 16:44

Nice cleanup in web/views/invoice_list.py, the function reads much better now. The logging in web/settings_page is a bit chatty at info level, maybe debug is enough. Looks tidy overall, I only had questions about the naming of test_search_ranking_stable. One more thing: the commit message could say why, not only what. Reviewed the template changes in web/views/invoice_list.py, the markup is valid and the indentation consistent.

### Lena Fischer (tech lead) · 2026-03-04 16:44

Import order in Dockerfile differs from the rest of the package, the formatter will fix it. I would add a type hint on the public function in ui/pagination, the rest of the module has them.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Mei Chen (designer) · 2026-03-04 16:44

The nightly job logs one line per batch, which is plenty for now. Does the preview environment keep logs long enough to look at yesterday's run?

### Sam Whitfield (release manager) · 2026-03-04 16:44

The new test test_login_redirect is easy to follow, thank you for keeping it short. Tests pass locally for me on 7c566c8. Left a few nits on 7c566c8, mostly naming and a stray debug print. Could we rename the variable `tmp` in tests/test_layout.py? A descriptive name would help the next reader. One more thing: the commit message could say why, not only what.

```python
logger = logging.getLogger("jobs.scheduler")
logger.info("render started", extra={"ticket": "PROJ-130"})
```

### Jonas Weber (backend engineer) · 2026-03-04 16:44

Pushed 8d5dcfb to docker-slim, it only touches web/views/invoice_list.py. This might interact with PROJ-137, I have not checked yet. Will do.

### Nadia Haddad (support engineer) · 2026-03-04 16:44

Cleaned up the commit history on session-cookie-fix before asking for review. Possibly the same root cause as PROJ-104, though the symptoms differ.

### Aiko Tanaka (QA engineer) · 2026-03-04 16:44

I mentioned this in PROJ-170 as well so the two threads stay connected. Possibly the same root cause as PROJ-170, though the symptoms differ. Picked this up this morning; I am reading through the history of auth/session first.

### Sam Whitfield (release manager) · 2026-03-04 16:44

The HTML output is stable between runs, so snapshot tests are practical here. Who owns the dashboard that shows the nightly job? I cannot find it in the team page.

### Daniel Okafor (SRE) · 2026-03-04 16:44

The meeting notes from PROJ-146 also cover this topic briefly. I mentioned this in PROJ-146 as well so the two threads stay connected. The build for ff6eff0 took 4 minutes, slower than usual, probably a cold cache.

### Sam Whitfield (release manager) · 2026-03-04 16:44

This diff is larger than it looks because of the whitespace change, maybe split it out. The snippet below might be a simpler way to write the loop. A test for the empty state of the theme loader would be a good addition. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Lena Fischer (tech lead) · 2026-03-04 16:44

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Please squash the two fixup commits before merging session-cookie. Nice cleanup in storage/blob_cache.py, the function reads much better now. The new test test_empty_page is easy to follow, thank you for keeping it short. The comment on line 28 is out of date now, can you refresh it?

### Aiko Tanaka (QA engineer) · 2026-03-04 16:44

Docs build warnings are mostly broken cross-references, none of them from this change. Is there an existing helper for this in build/docker, or should I add one?

### Sam Whitfield (release manager) · 2026-03-04 16:44

Still working on this, about 12% of the way there by my own estimate.

### Mei Chen (designer) · 2026-03-04 16:44

Blocked by PROJ-154? Not sure, adding the link so we can find out. Deployed 464c145 to the shared sandbox, smoke test passed.

### Daniel Okafor (SRE) · 2026-03-04 16:44

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. One more thing: the commit message could say why, not only what. Could we rename the variable `tmp` in docs/index.md? A descriptive name would help the next reader. Looks tidy overall, I only had questions about the naming of test_health_payload.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Lena Fischer (tech lead) · 2026-03-04 16:44

The health endpoint answers in under 24 ms, so it is safe to poll often.

```python
class LayoutTests(unittest.TestCase):
    def test_audit_view_filters(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Oskar Lindqvist (backend engineer) · 2026-03-04 16:44

Memory use of the worker is flat at roughly 50 MB over a day, so no leak that I can see.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Aiko Tanaka (QA engineer) · 2026-03-04 16:44

I would add a type hint on the public function in api/health, the rest of the module has them. This diff is larger than it looks because of the whitespace change, maybe split it out.

### Nadia Haddad (support engineer) · 2026-03-04 16:44

This diff is larger than it looks because of the whitespace change, maybe split it out. Import order in Dockerfile differs from the rest of the package, the formatter will fix it. The messages in Dockerfile read well; maybe add the ticket id to the log line. Please squash the two fixup commits before merging session-cookie.

### Aiko Tanaka (QA engineer) · 2026-03-04 16:44

Tests pass locally for me on e1b1198. Left a few nits on e1b1198, mostly naming and a stray debug print. Could we rename the variable `tmp` in storage/blob_cache.py? A descriptive name would help the next reader. No objections to the structure, the module boundaries make sense to me.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 99
```

### Oskar Lindqvist (backend engineer) · 2026-03-04 16:44

The comment on line 37 is out of date now, can you refresh it? The messages in auth/session.py read well; maybe add the ticket id to the log line. Looks tidy overall, I only had questions about the naming of test_mail_subject_prefix. Could you add a short comment about why the loop in web/login_flow starts at 92?

### Daniel Okafor (SRE) · 2026-03-04 16:44

The branch session-cookie-wip is green on CI now, the earlier red run was a flaky container pull. Makes sense to me.

### Hannah Brooks (QA engineer) · 2026-03-04 16:44

Reviewed the template changes in notifications/mailer.py, the markup is valid and the indentation consistent. The comment on line 5 is out of date now, can you refresh it?

### Sam Whitfield (release manager) · 2026-03-04 16:44

The container image is 290 MB larger than the one from last month, mostly from build tools. Feature flags are read once at startup, so a restart is needed to pick up a change.

### Ravi Menon (security engineer) · 2026-03-04 16:44

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Reviewed the template changes in web/static/theme.css, the markup is valid and the indentation consistent. Please squash the two fixup commits before merging blob-cache-ttl-wip. I would add a type hint on the public function in storage/blob_cache, the rest of the module has them. Style nit: prefer f-strings over concatenation in web/static/theme.css.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Ines Moreau (technical writer) · 2026-03-04 16:44

The new test test_page_slice is easy to follow, thank you for keeping it short. Style nit: prefer f-strings over concatenation in docs/index.md. Rerunning CI on 18ca114, the first run hit a runner timeout. Pulled list-pagination-2 and ran it on the preview environment; the page renders fine for me. Looks tidy overall, I only had questions about the naming of test_page_slice.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 81
```

### Ines Moreau (technical writer) · 2026-03-04 16:44

The build for cc5a33a took 4 minutes, slower than usual, probably a cold cache. Opened a draft pull request so the diff is visible while I keep going.

### Mei Chen (designer) · 2026-03-04 16:44

Still working on this, about 33% of the way there by my own estimate. The build for fd8975f took 33 minutes, slower than usual, probably a cold cache. I tried the change on the shared sandbox with a couple of larger accounts and nothing looked off. Sounds good.

### Oskar Lindqvist (backend engineer) · 2026-03-04 16:44

Possibly the same root cause as PROJ-129, though the symptoms differ. Related: PROJ-129 touches the same file, worth a look before merging. Local run on the preview environment looks fine, page loads in about 686 ms.

### Sam Whitfield (release manager) · 2026-03-04 16:44

Docker layer caching works better if the dependency file is copied before the source. The health endpoint answers in under 34 ms, so it is safe to poll often. The theme tokens live in a single file, which makes a dark variant straightforward.

### Marta Kowalski (backend engineer) · 2026-03-04 16:44

One more thing: the commit message could say why, not only what. Consider extracting the block near line 9 into a helper; it repeats in api/serializers.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Sam Whitfield (release manager) · 2026-03-04 16:44

Please keep the public function signature in storage/blob_cache as it is, other callers use it. Consider extracting the block near line 22 into a helper; it repeats in storage/blob_cache. No objections to the structure, the module boundaries make sense to me. The comment on line 22 is out of date now, can you refresh it? The messages in Dockerfile read well; maybe add the ticket id to the log line.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Oskar Lindqvist (backend engineer) · 2026-03-04 16:44

Are the screenshots in the docs generated or taken by hand?

### Daniel Okafor (SRE) · 2026-03-04 16:44

Sketched the approach in a comment on web/static/theme.css, feedback welcome before I go further. Local run on the canary box looks fine, page loads in about 825 ms. The refactor of cli/migrate_helper landed in 39998c0; behaviour is unchanged as far as the tests can tell. Ok, I will keep an eye on it.

### Daniel Okafor (SRE) · 2026-03-04 16:44

The renderer spends most of its time loading fonts, caching them in jobs/nightly_sync would help. The logger name `web.views` is used in two modules, which makes filtering noisy.

### Daniel Okafor (SRE) · 2026-03-04 16:44

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. I think the helper in web/invoice_list could take the page size as an argument instead of a constant.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Tomas Herrera (frontend engineer) · 2026-03-04 16:44

Possibly the same root cause as PROJ-158, though the symptoms differ. Opened a draft pull request so the diff is visible while I keep going.

### Lena Fischer (tech lead) · 2026-03-04 16:44

Moving this to in progress, the design question from last week is settled enough to start. Fair enough, I had not thought of that.

### Kofi Mensah (platform engineer) · 2026-03-04 16:44

Notes from Monday planning:

- Sam to update the wiki page for build/docker.
- Parking the question about build/docker for the architecture sync.
- Reminder that the staging deploy window is Wednesday afternoon.

### Oskar Lindqvist (backend engineer) · 2026-03-04 16:44

Local run on staging looks fine, page loads in about 261 ms. The profiler shows notifications/mailer spending most of its time in template rendering, not in the database. Synced with Ines about naming, we are going with the existing style in templates/header.html. Thanks for the quick look.

### Ines Moreau (technical writer) · 2026-03-04 16:44

Template inheritance in web/static/theme.css is three levels deep, which makes changes tricky.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Aiko Tanaka (QA engineer) · 2026-03-04 16:44

Still working on this, about 8% of the way there by my own estimate. Documentation for notifications/mailer is updated in 3378fe9. Agreed.

### Sam Whitfield (release manager) · 2026-03-04 16:44

The logging in web/login_flow is a bit chatty at info level, maybe debug is enough. Please squash the two fixup commits before merging list-pagination.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Aiko Tanaka (QA engineer) · 2026-03-04 16:44

I tested the keyboard navigation on the PDF renderer; tab order is sensible. I would add a type hint on the public function in admin/audit_view, the rest of the module has them. I like that the change stays inside api/health.py and does not leak into other modules. Rerunning CI on 2558a7b, the first run hit a runner timeout. Consider extracting the block near line 20 into a helper; it repeats in admin/audit_view.

### Ana Duarte (data engineer) · 2026-03-04 16:44

Quick question for @Ines: is staging still on the older base image?

### Ravi Menon (security engineer) · 2026-03-04 16:44

The logger name `auth.session` is used in two modules, which makes filtering noisy. Can we agree on a branch naming scheme? Mine is mailer-templates, others differ.

### Hannah Brooks (QA engineer) · 2026-03-04 16:44

Notes from Monday planning:

- Marta will check the the shared sandbox logs and post a summary here.
- Reminder that the staging deploy window is Wednesday afternoon.
- Open question on naming in api/health, to be settled in review.

### Marta Kowalski (backend engineer) · 2026-03-04 16:44

Notes from Monday planning:

- Open question on naming in search/index, to be settled in review.
- Docs update for tests/test_layout.py to follow after the merge.
- Screenshots to be attached to the ticket by Ines.
- Short discussion about test flakiness; the list is on the team board.

### Tomas Herrera (frontend engineer) · 2026-03-04 16:44

Paused here to help with PROJ-199, back on this tomorrow. Deployed 65775e9 to the shared sandbox, smoke test passed.

### Tomas Herrera (frontend engineer) · 2026-03-04 16:44

The snippet below might be a simpler way to write the loop. I like that the change stays inside docs/index.md and does not leak into other modules. The new test test_mail_subject_prefix is easy to follow, thank you for keeping it short. I would add a type hint on the public function in jobs/nightly_sync, the rest of the module has them.

### Ines Moreau (technical writer) · 2026-03-04 16:44

Unit tests do not touch the network; the few that did were marked and skipped on CI. Session cookies are marked secure and http-only in auth/session.py; I only checked, not changed.

### Mei Chen (designer) · 2026-03-04 16:44

Checked the dashboards on the preview environment, nothing unusual after the last deploy. The earlier attempt is in PROJ-150, it was closed in favour of this one. Noted, thank you.

### Kofi Mensah (platform engineer) · 2026-03-04 16:44

Is there a ticket for cleaning up the naming in web/static/theme.css? It confuses newcomers.

### Oskar Lindqvist (backend engineer) · 2026-03-04 16:44

Nice cleanup in tests/test_layout.py, the function reads much better now. The logging in storage/blob_cache is a bit chatty at info level, maybe debug is enough. I would add a type hint on the public function in storage/blob_cache, the rest of the module has them.

### Hannah Brooks (QA engineer) · 2026-03-04 16:44

Notes from Monday planning:

- Next sync in two days, same time.
- Screenshots to be attached to the ticket by Tomas.
- Tomas will check the my local checkout logs and post a summary here.
- Tomas to update the wiki page for web/login_flow.

### Jonas Weber (backend engineer) · 2026-03-04 16:44

The HTML output is stable between runs, so snapshot tests are practical here. Does the docs build need a special flag for the new theme?

### Ines Moreau (technical writer) · 2026-03-04 16:44

Can someone with access to qa check the logs from around 17:40 this morning?

### Aiko Tanaka (QA engineer) · 2026-03-04 16:44

I tried the change on qa with a couple of larger accounts and nothing looked off.

### Ana Duarte (data engineer) · 2026-03-04 16:44

The container image is 130 MB larger than the one from last month, mostly from build tools. Template inheritance in web/views/invoice_list.py is three levels deep, which makes changes tricky.

### Marta Kowalski (backend engineer) · 2026-03-04 16:44

Notes from sprint review:

- Open question on naming in web/login_flow, to be settled in review.
- Next sync in two days, same time.
- The build time of the asset pipeline came up again; Ines will look at caching.
- Ines to update the wiki page for web/login_flow.

### Tomas Herrera (frontend engineer) · 2026-03-04 16:44

Please keep the public function signature in build/docker as it is, other callers use it. Style nit: prefer f-strings over concatenation in Dockerfile. Small thing: the docstring still mentions the old function name.

### Ana Duarte (data engineer) · 2026-03-04 16:44

Can someone with access to the preview environment check the logs from around 08:25 this morning?

### Tomas Herrera (frontend engineer) · 2026-03-04 16:44

The nightly job logs one line per batch, which is plenty for now. Static assets are served with a long cache lifetime, so a filename hash is needed after changes.

### Daniel Okafor (SRE) · 2026-03-04 16:44

If you are curious how api/health got here, PROJ-116 is the origin story. Follow-up work is tracked in PROJ-116; nothing for this ticket. Rebased blob-cache-ttl-fix onto main, no conflicts besides the lockfile.

### Aiko Tanaka (QA engineer) · 2026-03-04 16:44

The meeting notes from PROJ-171 also cover this topic briefly. Moving this to in progress, the design question from last week is settled enough to start.

### Daniel Okafor (SRE) · 2026-03-04 16:44

Is there a ticket for cleaning up the naming in web/views/invoice_list.py? It confuses newcomers.

### Kofi Mensah (platform engineer) · 2026-03-04 16:44

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Daniel Okafor (SRE) · 2026-03-04 16:44

I tested the keyboard navigation on the API serializers; tab order is sensible. Please keep the public function signature in web/settings_page as it is, other callers use it.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Ines Moreau (technical writer) · 2026-03-04 16:44

Pagination uses offset and limit, which is fine at this size but not forever.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Ravi Menon (security engineer) · 2026-03-04 16:44

I like that the change stays inside tests/test_layout.py and does not leak into other modules. A test for the empty state of the audit view would be a good addition. No objections to the structure, the module boundaries make sense to me. The snippet below might be a simpler way to write the loop. Reviewed the template changes in tests/test_layout.py, the markup is valid and the indentation consistent.

### Kofi Mensah (platform engineer) · 2026-03-04 16:44

Consider extracting the block near line 27 into a helper; it repeats in ui/theme. I tested the keyboard navigation on the health endpoint; tab order is sensible. Nice cleanup in tests/test_layout.py, the function reads much better now.

### Daniel Okafor (SRE) · 2026-03-04 16:44

The search index rebuilds in about 26 seconds on the shared sandbox. The structured logs include a request id, which made tracing the last problem easy.

### Ravi Menon (security engineer) · 2026-03-04 16:44

Memory use of the worker is flat at roughly 150 MB over a day, so no leak that I can see.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Hannah Brooks (QA engineer) · 2026-03-04 16:44

Template inheritance in search/index.py is three levels deep, which makes changes tricky. Can we agree on a branch naming scheme? Mine is blob-cache-ttl, others differ.

### Jonas Weber (backend engineer) · 2026-03-04 16:44

Small thing: the docstring still mentions the old function name. Looks tidy overall, I only had questions about the naming of test_login_redirect.

```python
class LayoutTests(unittest.TestCase):
    def test_login_redirect(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Daniel Okafor (SRE) · 2026-03-04 16:44

What is the preferred way to log structured data in web/login_flow?

### Nadia Haddad (support engineer) · 2026-03-04 16:44

A test for the empty state of the settings page would be a good addition. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

```python
class LayoutTests(unittest.TestCase):
    def test_health_payload(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Ravi Menon (security engineer) · 2026-03-04 16:44

The meeting notes from PROJ-118 also cover this topic briefly. Follow-up work is tracked in PROJ-118; nothing for this ticket. The refactor of build/docker landed in 97a99b3; behaviour is unchanged as far as the tests can tell.

### Ana Duarte (data engineer) · 2026-03-04 16:44

The logger name `notifications.mailer` is used in two modules, which makes filtering noisy.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Ravi Menon (security engineer) · 2026-03-04 16:44

Nice cleanup in api/health.py, the function reads much better now. Could we rename the variable `tmp` in api/health.py? A descriptive name would help the next reader. This diff is larger than it looks because of the whitespace change, maybe split it out.

### Marta Kowalski (backend engineer) · 2026-03-04 16:44

Left a few nits on be39aaf, mostly naming and a stray debug print. The new test test_logo_placement is easy to follow, thank you for keeping it short. The comment on line 39 is out of date now, can you refresh it? Looks tidy overall, I only had questions about the naming of test_logo_placement.

### Marta Kowalski (backend engineer) · 2026-03-04 16:44

Style nit: prefer f-strings over concatenation in auth/session.py. The new test test_mail_subject_prefix is easy to follow, thank you for keeping it short.

```python
class LayoutTests(unittest.TestCase):
    def test_mail_subject_prefix(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Tomas Herrera (frontend engineer) · 2026-03-04 16:44

Template inheritance in Dockerfile is three levels deep, which makes changes tricky. Docker layer caching works better if the dependency file is copied before the source.

### Kofi Mensah (platform engineer) · 2026-03-04 16:44

The new test test_empty_page is easy to follow, thank you for keeping it short. The snippet below might be a simpler way to write the loop. Could we rename the variable `tmp` in ui/pagination.py? A descriptive name would help the next reader. A test for the empty state of the health endpoint would be a good addition. I like that the change stays inside ui/pagination.py and does not leak into other modules.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Aiko Tanaka (QA engineer) · 2026-03-04 16:44

Docker layer caching works better if the dependency file is copied before the source.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Aiko Tanaka (QA engineer) · 2026-03-04 16:44

If you are curious how notifications/mailer got here, PROJ-115 is the origin story. Possibly the same root cause as PROJ-115, though the symptoms differ. Finished the first pass on ui/pagination.py, still need to write the docs paragraph.

### Kofi Mensah (platform engineer) · 2026-03-04 16:44

No objections to the structure, the module boundaries make sense to me. The snippet below might be a simpler way to write the loop. The new test test_logo_placement is easy to follow, thank you for keeping it short.

### Jonas Weber (backend engineer) · 2026-03-04 16:44

Left a few nits on b088c1e, mostly naming and a stray debug print. The messages in search/index.py read well; maybe add the ticket id to the log line. Style nit: prefer f-strings over concatenation in search/index.py. This diff is larger than it looks because of the whitespace change, maybe split it out. Nice cleanup in search/index.py, the function reads much better now.

### Tomas Herrera (frontend engineer) · 2026-03-04 16:44

Notes from backlog grooming:

- Agreed to keep the change small and land it behind the existing flag.
- Docs update for ui/pagination.py to follow after the merge.
- Next sync in two days, same time.
- Walked through the diff of f828ecc; no blocking comments.
- Demo of the theme loader planned for the sprint review.

### Sam Whitfield (release manager) · 2026-03-04 16:44

Is anyone planning to touch auth/session.py in the next days? I want to avoid conflicts.

### Ines Moreau (technical writer) · 2026-03-04 16:44

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. The messages in api/health.py read well; maybe add the ticket id to the log line. I think the helper in search/index could take the page size as an argument instead of a constant.

### Nadia Haddad (support engineer) · 2026-03-04 16:44

Nothing new from my side today, waiting on a review of a048652. Picked this up this morning; I am reading through the history of auth/session first.

### Ana Duarte (data engineer) · 2026-03-04 16:44

The logger name `web.views` is used in two modules, which makes filtering noisy. Thread pool size on qa is 70, which is the default and seems fine.

### Lena Fischer (tech lead) · 2026-03-04 16:44

Please squash the two fixup commits before merging health-probe-wip. Nice cleanup in storage/blob_cache.py, the function reads much better now. I would add a type hint on the public function in notifications/mailer, the rest of the module has them. The logging in notifications/mailer is a bit chatty at info level, maybe debug is enough.

### Hannah Brooks (QA engineer) · 2026-03-04 16:44

Nice cleanup in api/health.py, the function reads much better now. This diff is larger than it looks because of the whitespace change, maybe split it out. I tested the keyboard navigation on the audit view; tab order is sensible.

### Marta Kowalski (backend engineer) · 2026-03-04 16:44

Notes from the support handover:

- Reminder that the staging deploy window is Wednesday afternoon.
- Agreed to keep the change small and land it behind the existing flag.
- Aiko will check the staging logs and post a summary here.
- The build time of the dependency scan came up again; Aiko will look at caching.
- Open question on naming in build/docker, to be settled in review.
- Next sync in two days, same time.

### Ravi Menon (security engineer) · 2026-03-04 16:44

The new test test_header_layout is easy to follow, thank you for keeping it short. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Left a few nits on 6a934db, mostly naming and a stray debug print.

### Lena Fischer (tech lead) · 2026-03-04 16:44

The logging in templates/pdf_header is a bit chatty at info level, maybe debug is enough. Tests pass locally for me on 048c187. One more thing: the commit message could say why, not only what. Style nit: prefer f-strings over concatenation in api/health.py.

### Ravi Menon (security engineer) · 2026-03-04 16:44

Notes from sprint review:

- The build time of the asset pipeline came up again; Mei will look at caching.
- Demo of the staging deploy planned for the sprint review.
- Mei to update the wiki page for web/settings_page.
- Everyone is fine with the branch name search-tuning-fix.
- Screenshots to be attached to the ticket by Mei.

### Ines Moreau (technical writer) · 2026-03-04 16:44

Updated the branch description so the reviewers know where to start. Paused here to help with PROJ-101, back on this tomorrow. Checked the dashboards on qa, nothing unusual after the last deploy. +1 from me on that.

### Ravi Menon (security engineer) · 2026-03-04 16:44

I tested the keyboard navigation on the PDF renderer; tab order is sensible. Rerunning CI on e02b51a, the first run hit a runner timeout. The logging in admin/audit_view is a bit chatty at info level, maybe debug is enough. No objections to the structure, the module boundaries make sense to me. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Kofi Mensah (platform engineer) · 2026-03-04 16:44

The search index rebuilds in about 3 seconds on staging.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Mei Chen (designer) · 2026-03-04 16:44

The audit view paginates on the server and filters on the client; that split is a bit odd.

```python
logger = logging.getLogger("search.index")
logger.info("render started", extra={"ticket": "PROJ-190"})
```

### Sam Whitfield (release manager) · 2026-03-04 16:44

Session cookies are marked secure and http-only in Dockerfile; I only checked, not changed. Docs build warnings are mostly broken cross-references, none of them from this change. Static assets are served with a long cache lifetime, so a filename hash is needed after changes.

### Mei Chen (designer) · 2026-03-04 16:44

Session cookies are marked secure and http-only in templates/header.html; I only checked, not changed.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Ines Moreau (technical writer) · 2026-03-04 16:44

I think the helper in web/login_flow could take the page size as an argument instead of a constant. The logging in web/login_flow is a bit chatty at info level, maybe debug is enough. Could we rename the variable `tmp` in web/static/theme.css? A descriptive name would help the next reader. Import order in web/static/theme.css differs from the rest of the package, the formatter will fix it.

### Kofi Mensah (platform engineer) · 2026-03-04 16:44

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Consider extracting the block near line 34 into a helper; it repeats in cli/migrate_helper. I like that the change stays inside web/static/theme.css and does not leak into other modules. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. The comment on line 34 is out of date now, can you refresh it?

### Sam Whitfield (release manager) · 2026-03-04 16:44

I think the helper in api/health could take the page size as an argument instead of a constant. The snippet below might be a simpler way to write the loop. I would add a type hint on the public function in api/health, the rest of the module has them. This diff is larger than it looks because of the whitespace change, maybe split it out. The messages in auth/session.py read well; maybe add the ticket id to the log line.

### Sam Whitfield (release manager) · 2026-03-04 16:44

@Lena, do you have a minute to pair on docs/index.md later today?

### Oskar Lindqvist (backend engineer) · 2026-03-04 16:44

What is the preferred way to log structured data in docs/site?

### Ana Duarte (data engineer) · 2026-03-04 16:44

The snippet below might be a simpler way to write the loop. A test for the empty state of the API serializers would be a good addition. Small thing: the docstring still mentions the old function name. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

### Oskar Lindqvist (backend engineer) · 2026-03-04 16:44

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. The comment on line 20 is out of date now, can you refresh it? The snippet below might be a simpler way to write the loop. Could you add a short comment about why the loop in search/index starts at 75? Looks tidy overall, I only had questions about the naming of test_session_cookie_flags.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Ana Duarte (data engineer) · 2026-03-04 16:44

Notes from backlog grooming:

- Next sync in two days, same time.
- The build time of the dependency scan came up again; Kofi will look at caching.
- Open question on naming in admin/audit_view, to be settled in review.
- Reminder that the staging deploy window is Wednesday afternoon.

### Marta Kowalski (backend engineer) · 2026-03-04 16:44

Notes from Thursday triage:

- Next sync in two days, same time.
- Reminder that the staging deploy window is Wednesday afternoon.
- Nadia will check the the preview environment logs and post a summary here.
- Open question on naming in web/settings_page, to be settled in review.
- Demo of the search index planned for the sprint review.
- Walked through the diff of b496d13; no blocking comments.

### Marta Kowalski (backend engineer) · 2026-03-04 16:44

The meeting notes from PROJ-134 also cover this topic briefly. Paused here to help with PROJ-134, back on this tomorrow.

### Oskar Lindqvist (backend engineer) · 2026-03-04 16:44

The container image is 230 MB larger than the one from last month, mostly from build tools.

```python
logger = logging.getLogger("search.index")
logger.info("render started", extra={"ticket": "PROJ-165"})
```

### Ana Duarte (data engineer) · 2026-03-04 16:44

Session cookies are marked secure and http-only in web/static/theme.css; I only checked, not changed.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Lena Fischer (tech lead) · 2026-03-04 16:44

Nice cleanup in tests/test_layout.py, the function reads much better now. Could we rename the variable `tmp` in tests/test_layout.py? A descriptive name would help the next reader.

### Tomas Herrera (frontend engineer) · 2026-03-04 16:44

Consider extracting the block near line 17 into a helper; it repeats in web/settings_page. Import order in jobs/scheduler.py differs from the rest of the package, the formatter will fix it. Could you add a short comment about why the loop in web/settings_page starts at 60?

### Sam Whitfield (release manager) · 2026-03-04 16:44

Synced with Nadia about naming, we are going with the existing style in web/views/invoice_list.py. Picked this up this morning; I am reading through the history of api/health first. Agreed.

### Aiko Tanaka (QA engineer) · 2026-03-04 16:44

Nothing new from my side today, waiting on a review of 06c0526. I will be out on Friday, Marta has the context if something comes up. I added a short note to the wiki page for docs/site so the next person has a map. Sounds good.

### Nadia Haddad (support engineer) · 2026-03-04 16:44

Notes from the architecture sync:

- Kofi to update the wiki page for ui/pagination.
- Parking the question about ui/pagination for the architecture sync.
- Next sync in two days, same time.

### Ines Moreau (technical writer) · 2026-03-04 16:44

Possibly the same root cause as PROJ-185, though the symptoms differ. Blocked by PROJ-185? Not sure, adding the link so we can find out. Nothing new from my side today, waiting on a review of 568dcb1.

### Ana Duarte (data engineer) · 2026-03-04 16:44

Could you add a short comment about why the loop in jobs/scheduler starts at 52? Nice cleanup in notifications/mailer.py, the function reads much better now. Please keep the public function signature in jobs/scheduler as it is, other callers use it. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

### Aiko Tanaka (QA engineer) · 2026-03-04 16:44

Thanks @Ravi!

### Ravi Menon (security engineer) · 2026-03-04 16:44

Noted, thank you.

### Mei Chen (designer) · 2026-03-04 16:44

Nice, thanks for checking.

### Mei Chen (designer) · 2026-03-04 16:44

Makes sense to me.

### Jonas Weber (backend engineer) · 2026-03-04 16:44

Good point, I will adjust.

### Aiko Tanaka (QA engineer) · 2026-03-04 16:44

Noted, thank you.

### Hannah Brooks (QA engineer) · 2026-03-04 16:44

Thanks for the quick look.

### Ana Duarte (data engineer) · 2026-03-04 16:44

Thanks, that helps.

### Ana Duarte (data engineer) · 2026-03-04 16:44

Thanks for the quick look.

### Tomas Eberle · 2026-03-04 16:45

Invoice numbers are not recycled when a draft goes away; the counter lives in the store.

### Ravi Menon (security engineer) · 2026-03-04 16:53

See PROJ-142 for the background discussion on this part of web/invoice_list. Local run on my local checkout looks fine, page loads in about 565 ms.

### Ines Moreau (technical writer) · 2026-03-04 17:11

The logging in ui/pagination is a bit chatty at info level, maybe debug is enough. A test for the empty state of the API serializers would be a good addition. I think the helper in ui/pagination could take the page size as an argument instead of a constant. Pulled session-cookie and ran it on my local checkout; the page renders fine for me.

### Ines Moreau (technical writer) · 2026-03-04 17:19

Pagination uses offset and limit, which is fine at this size but not forever. Does anyone remember why jobs/scheduler.py has that special case near the top?

### Tomas Herrera (frontend engineer) · 2026-03-04 17:36

I think the helper in admin/audit_view could take the page size as an argument instead of a constant. Small thing: the docstring still mentions the old function name.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Lena Fischer (tech lead) · 2026-03-04 17:53

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. The logging in web/invoice_list is a bit chatty at info level, maybe debug is enough. Import order in templates/header.html differs from the rest of the package, the formatter will fix it. No objections to the structure, the module boundaries make sense to me. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Jonas Weber (backend engineer) · 2026-03-04 17:58

How long does a full CI run take at the moment? I measured 15 minutes but that may be an outlier.

### Oskar Lindqvist (backend engineer) · 2026-03-04 18:17

Would it help if I recorded a short screen capture of the current behaviour of the PDF renderer?

### Daniel Okafor (SRE) · 2026-03-04 18:28

Sketched the approach in a comment on web/views/invoice_list.py, feedback welcome before I go further. Finished the first pass on web/views/invoice_list.py, still need to write the docs paragraph. Blocked for an hour by an unrelated outage of the package mirror, resuming now. PROJ-163 has the design mockups if anyone needs them.

### Hannah Brooks (QA engineer) · 2026-03-04 18:43

The comment on line 36 is out of date now, can you refresh it? Rerunning CI on a6c6a90, the first run hit a runner timeout. Left a few nits on a6c6a90, mostly naming and a stray debug print. Consider extracting the block near line 36 into a helper; it repeats in auth/session.

### Tomas Herrera (frontend engineer) · 2026-03-04 18:52

Tests pass locally for me on b112cdb. Left a few nits on b112cdb, mostly naming and a stray debug print. Small thing: the docstring still mentions the old function name.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Tomas Herrera (frontend engineer) · 2026-03-04 19:07

Does anyone remember why auth/session.py has that special case near the top?

### Mei Chen (designer) · 2026-03-04 19:16

The HTML output is stable between runs, so snapshot tests are practical here. Is the qa database refreshed nightly, or only on demand?

### Hannah Brooks (QA engineer) · 2026-03-04 19:32

Please keep the public function signature in auth/session as it is, other callers use it. The messages in search/index.py read well; maybe add the ticket id to the log line. Import order in search/index.py differs from the rest of the package, the formatter will fix it. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

### Ravi Menon (security engineer) · 2026-03-04 19:44

Startup time is about 26 seconds, most of it importing the PDF libraries.

```python
class LayoutTests(unittest.TestCase):
    def test_audit_view_filters(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Marta Kowalski (backend engineer) · 2026-03-04 20:00

Thread pool size on staging is 17, which is the default and seems fine.

```python
logger = logging.getLogger("auth.session")
logger.info("render started", extra={"ticket": "PROJ-142"})
```

### Mei Chen (designer) · 2026-03-04 20:13

Looks tidy overall, I only had questions about the naming of test_empty_page. This diff is larger than it looks because of the whitespace change, maybe split it out.

### Ines Moreau (technical writer) · 2026-03-04 20:27

I would add a type hint on the public function in ui/pagination, the rest of the module has them. I like that the change stays inside auth/session.py and does not leak into other modules.

```python
class LayoutTests(unittest.TestCase):
    def test_header_layout(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Nadia Haddad (support engineer) · 2026-03-04 20:31

Still working on this, about 20% of the way there by my own estimate. This might interact with PROJ-143, I have not checked yet. Nice, thanks for checking.

### Mei Chen (designer) · 2026-03-04 20:50

The query behind the blob cache uses an index scan and finishes in about 631 ms on the preview environment. @Aiko, do you have a minute to pair on notifications/mailer.py later today?

### Ravi Menon (security engineer) · 2026-03-04 20:58

Deployed 24a36be to qa, smoke test passed. Rebased session-cookie onto main, no conflicts besides the lockfile. I tried the change on qa with a couple of larger accounts and nothing looked off. I will have a look after lunch.

### Oskar Lindqvist (backend engineer) · 2026-03-04 21:14

Finished the first pass on tests/test_layout.py, still need to write the docs paragraph. Deployed 883182b to qa, smoke test passed. Cross-referencing PROJ-165: same component, different corner of the page.

### Daniel Okafor (SRE) · 2026-03-04 21:28

Small thing: the docstring still mentions the old function name. Please keep the public function signature in ui/theme as it is, other callers use it. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Nice cleanup in templates/header.html, the function reads much better now. Could you add a short comment about why the loop in ui/theme starts at 61?

### Aiko Tanaka (QA engineer) · 2026-03-04 21:37

I would add a type hint on the public function in ui/pagination, the rest of the module has them. Consider extracting the block near line 33 into a helper; it repeats in ui/pagination. Pulled audit-filters and ran it on the canary box; the page renders fine for me. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

```python
logger = logging.getLogger("search.index")
logger.info("render started", extra={"ticket": "PROJ-167"})
```

### Tomas Herrera (frontend engineer) · 2026-03-04 21:57

Notes from release readiness:

- Demo of the mailer planned for the sprint review.
- Support has no new tickets for this area this week.
- Short discussion about test flakiness; the list is on the team board.
- Reminder that the staging deploy window is Wednesday afternoon.

### Mei Chen (designer) · 2026-03-04 22:02

The snippet below might be a simpler way to write the loop. The messages in Dockerfile read well; maybe add the ticket id to the log line. Could we rename the variable `tmp` in Dockerfile? A descriptive name would help the next reader. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Tomas Herrera (frontend engineer) · 2026-03-04 22:23

Memory use of the worker is flat at roughly 260 MB over a day, so no leak that I can see.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Ravi Menon (security engineer) · 2026-03-04 22:28

I like that the change stays inside storage/blob_cache.py and does not leak into other modules. Nice cleanup in storage/blob_cache.py, the function reads much better now. Pulled health-probe and ran it on qa; the page renders fine for me.

### Ines Moreau (technical writer) · 2026-03-04 22:40

Notes from the architecture sync:

- Short discussion about test flakiness; the list is on the team board.
- Walked through the diff of 4e09bbf; no blocking comments.
- Next sync in two days, same time.
- Demo of the staging deploy planned for the sprint review.

### Tomas Herrera (frontend engineer) · 2026-03-04 22:54

Notes from release readiness:

- Parking the question about web/settings_page for the architecture sync.
- The build time of the docs build came up again; Kofi will look at caching.
- Walked through the diff of 4fbb8a0; no blocking comments.
- Short discussion about test flakiness; the list is on the team board.
- Kofi will check the the shared sandbox logs and post a summary here.
- Reminder that the staging deploy window is Wednesday afternoon.

### Oskar Lindqvist (backend engineer) · 2026-03-04 23:11

Rebased blob-cache-ttl onto main, no conflicts besides the lockfile. Sounds good.

### Kofi Mensah (platform engineer) · 2026-03-04 23:27

Blocked by PROJ-115? Not sure, adding the link so we can find out. Linking PROJ-115 here, the screenshots in that ticket show the layout problem. Local run on the canary box looks fine, page loads in about 768 ms.

### Mei Chen (designer) · 2026-03-04 23:36

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. I think the helper in search/index could take the page size as an argument instead of a constant. Pulled blob-cache-ttl-wip and ran it on qa; the page renders fine for me. Small thing: the docstring still mentions the old function name. Nice cleanup in search/index.py, the function reads much better now.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Sam Whitfield (release manager) · 2026-03-04 23:48

Deployed fa8bd35 to staging, smoke test passed. Opened a draft pull request so the diff is visible while I keep going.

### Mei Chen (designer) · 2026-03-05 00:03

Notes from the platform standup:

- Short discussion about test flakiness; the list is on the team board.
- Demo of the health endpoint planned for the sprint review.
- Agreed to keep the change small and land it behind the existing flag.

### Aiko Tanaka (QA engineer) · 2026-03-05 00:17

Small thing: the docstring still mentions the old function name. Consider extracting the block near line 10 into a helper; it repeats in build/docker.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Mei Chen (designer) · 2026-03-05 00:29

Local run on staging looks fine, page loads in about 867 ms. I added a short note to the wiki page for admin/audit_view so the next person has a map. Sounds good.

### Kofi Mensah (platform engineer) · 2026-03-05 00:41

The theme tokens live in a single file, which makes a dark variant straightforward. Docker layer caching works better if the dependency file is copied before the source.

### Lena Fischer (tech lead) · 2026-03-05 00:55

Could we rename the variable `tmp` in web/views/invoice_list.py? A descriptive name would help the next reader. Small thing: the docstring still mentions the old function name.

### Daniel Okafor (SRE) · 2026-03-05 01:10

I would add a type hint on the public function in web/invoice_list, the rest of the module has them. Reviewed the template changes in storage/blob_cache.py, the markup is valid and the indentation consistent. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

### Ana Duarte (data engineer) · 2026-03-05 01:21

No objections to the structure, the module boundaries make sense to me. The new test test_header_layout is easy to follow, thank you for keeping it short. Tests pass locally for me on a6acbcc. I would add a type hint on the public function in jobs/nightly_sync, the rest of the module has them. I like that the change stays inside web/views/invoice_list.py and does not leak into other modules.

### Oskar Lindqvist (backend engineer) · 2026-03-05 01:29

Notes from sprint review:

- Screenshots to be attached to the ticket by Ravi.
- Demo of the settings page planned for the sprint review.
- Docs update for auth/session.py to follow after the merge.
- Parking the question about admin/audit_view for the architecture sync.
- Agreed to keep the change small and land it behind the existing flag.
- Open question on naming in admin/audit_view, to be settled in review.

### Kofi Mensah (platform engineer) · 2026-03-05 01:41

I mentioned this in PROJ-185 as well so the two threads stay connected. Local run on qa looks fine, page loads in about 214 ms.

### Oskar Lindqvist (backend engineer) · 2026-03-05 02:00

Finished the first pass on templates/header.html, still need to write the docs paragraph. Parking this for now, the sprint board has two things ahead of it.

### Ines Moreau (technical writer) · 2026-03-05 02:12

Consider extracting the block near line 27 into a helper; it repeats in cli/migrate_helper. I think the helper in cli/migrate_helper could take the page size as an argument instead of a constant. Nice cleanup in tests/test_layout.py, the function reads much better now. I would add a type hint on the public function in cli/migrate_helper, the rest of the module has them.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Ines Moreau (technical writer) · 2026-03-05 02:23

Related: PROJ-103 touches the same file, worth a look before merging. Rebased list-pagination-2 onto main, no conflicts besides the lockfile.

### Oskar Lindqvist (backend engineer) · 2026-03-05 02:37

This might interact with PROJ-166, I have not checked yet. Picked this up this morning; I am reading through the history of cli/migrate_helper first.

### Nadia Haddad (support engineer) · 2026-03-05 02:52

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

```python
logger = logging.getLogger("notifications.mailer")
logger.info("render started", extra={"ticket": "PROJ-133"})
```

### Aiko Tanaka (QA engineer) · 2026-03-05 02:56

The theme tokens live in a single file, which makes a dark variant straightforward.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Ana Duarte (data engineer) · 2026-03-05 03:10

Our test suite runs in roughly 23 seconds on a laptop and about twice that on CI. Should this live in cli/migrate_helper or in its own small module?

### Kofi Mensah (platform engineer) · 2026-03-05 03:23

This diff is larger than it looks because of the whitespace change, maybe split it out. Small thing: the docstring still mentions the old function name. Nice cleanup in web/views/invoice_list.py, the function reads much better now. The new test test_empty_page is easy to follow, thank you for keeping it short.

### Kofi Mensah (platform engineer) · 2026-03-05 03:34

No objections to the structure, the module boundaries make sense to me. Small thing: the docstring still mentions the old function name. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Could we rename the variable `tmp` in docs/index.md? A descriptive name would help the next reader.

### Nadia Haddad (support engineer) · 2026-03-05 03:54

The mailer builds plain text and HTML parts from the same template context.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Jonas Weber (backend engineer) · 2026-03-05 04:00

The earlier attempt is in PROJ-157, it was closed in favour of this one. The profiler shows admin/audit_view spending most of its time in template rendering, not in the database.

### Mei Chen (designer) · 2026-03-05 04:21

Could you add a short comment about why the loop in api/health starts at 24? This diff is larger than it looks because of the whitespace change, maybe split it out. Please keep the public function signature in api/health as it is, other callers use it. The logging in api/health is a bit chatty at info level, maybe debug is enough. Tests pass locally for me on d6f297f.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Ravi Menon (security engineer) · 2026-03-05 04:34

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. Session cookies are marked secure and http-only in notifications/mailer.py; I only checked, not changed.

### Ana Duarte (data engineer) · 2026-03-05 04:44

Consider extracting the block near line 16 into a helper; it repeats in templates/pdf_header. The comment on line 16 is out of date now, can you refresh it? The logging in templates/pdf_header is a bit chatty at info level, maybe debug is enough. Could we rename the variable `tmp` in templates/header.html? A descriptive name would help the next reader.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Mei Chen (designer) · 2026-03-05 05:00

Small thing: the docstring still mentions the old function name. Could we rename the variable `tmp` in notifications/mailer.py? A descriptive name would help the next reader. Pulled settings-layout-fix and ran it on staging; the page renders fine for me.

### Marta Kowalski (backend engineer) · 2026-03-05 05:09

Template inheritance in tests/test_layout.py is three levels deep, which makes changes tricky. How long does a full CI run take at the moment? I measured 39 minutes but that may be an outlier.

### Oskar Lindqvist (backend engineer) · 2026-03-05 05:26

The query behind the scheduler uses an index scan and finishes in about 755 ms on qa.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Marta Kowalski (backend engineer) · 2026-03-05 05:34

Please keep the public function signature in templates/pdf_header as it is, other callers use it. Consider extracting the block near line 37 into a helper; it repeats in templates/pdf_header. This diff is larger than it looks because of the whitespace change, maybe split it out.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Hannah Brooks (QA engineer) · 2026-03-05 05:43

I tried the change on the shared sandbox with a couple of larger accounts and nothing looked off. Deployed 63a6f03 to the shared sandbox, smoke test passed.

### Nadia Haddad (support engineer) · 2026-03-05 06:04

The container image is 280 MB larger than the one from last month, mostly from build tools. Can someone with access to my local checkout check the logs from around 09:42 this morning?

### Aiko Tanaka (QA engineer) · 2026-03-05 06:17

@Ines, do you have a minute to pair on jobs/scheduler.py later today?

### Ines Moreau (technical writer) · 2026-03-05 06:25

The query behind the API serializers uses an index scan and finishes in about 154 ms on the canary box.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Lena Fischer (tech lead) · 2026-03-05 06:43

Tests pass locally for me on 26ebebc. I think the helper in web/login_flow could take the page size as an argument instead of a constant. Please keep the public function signature in web/login_flow as it is, other callers use it.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Sam Whitfield (release manager) · 2026-03-05 06:47

The query behind the settings page uses an index scan and finishes in about 417 ms on staging. The nightly job logs one line per batch, which is plenty for now. Docker layer caching works better if the dependency file is copied before the source. Session cookies are marked secure and http-only in templates/header.html; I only checked, not changed.

### Mei Chen (designer) · 2026-03-05 07:01

The earlier attempt is in PROJ-111, it was closed in favour of this one. Deployed 6984188 to qa, smoke test passed.

### Jonas Weber (backend engineer) · 2026-03-05 07:16

Blocked for an hour by an unrelated outage of the package mirror, resuming now. Picked it back up after the holiday week and re-read the whole thread.

### Sam Whitfield (release manager) · 2026-03-05 07:34

Thanks @Aiko!

### Sam Whitfield (release manager) · 2026-03-05 07:39

Makes sense to me.

### Marta Kowalski (backend engineer) · 2026-03-05 07:53

Thanks for the quick look.

### Aiko Tanaka (QA engineer) · 2026-03-05 08:12

Will do.

### Ines Moreau (technical writer) · 2026-03-05 08:22

Sounds good.

### Tomas Herrera (frontend engineer) · 2026-03-05 08:29

Agreed.

### Tomas Herrera (frontend engineer) · 2026-03-05 08:44

Agreed.

### Mira Okafor · 2026-03-05 09:00

Thanks both. Please keep a note in the report on how deletion is audited.

### Daniel Okafor (SRE) · 2026-03-05 10:02

Could you add a short comment about why the loop in ui/theme starts at 16? A test for the empty state of the login flow would be a good addition. The messages in storage/blob_cache.py read well; maybe add the ticket id to the log line. The snippet below might be a simpler way to write the loop. Consider extracting the block near line 5 into a helper; it repeats in ui/theme.

### Hannah Brooks (QA engineer) · 2026-03-05 11:45

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Jonas Weber (backend engineer) · 2026-03-05 12:50

Pagination uses offset and limit, which is fine at this size but not forever. Can someone with access to the preview environment check the logs from around 10:43 this morning?

### Tomas Herrera (frontend engineer) · 2026-03-05 13:26

The earlier attempt is in PROJ-110, it was closed in favour of this one. If you are curious how web/login_flow got here, PROJ-110 is the origin story. Moving this to in progress, the design question from last week is settled enough to start.

### Aiko Tanaka (QA engineer) · 2026-03-05 15:01

Session cookies are marked secure and http-only in tests/test_layout.py; I only checked, not changed. Is there an existing helper for this in web/login_flow, or should I add one?

### Marta Kowalski (backend engineer) · 2026-03-05 16:19

This might interact with PROJ-175, I have not checked yet. The meeting notes from PROJ-175 also cover this topic briefly. Synced with Nadia about naming, we are going with the existing style in admin/audit.py.

### Kofi Mensah (platform engineer) · 2026-03-05 17:42

Linking PROJ-135 here, the screenshots in that ticket show the layout problem. Cross-referencing PROJ-135: same component, different corner of the page. Local run on the canary box looks fine, page loads in about 898 ms.

### Daniel Okafor (SRE) · 2026-03-05 18:10

I like that the change stays inside ui/pagination.py and does not leak into other modules. Nice cleanup in ui/pagination.py, the function reads much better now. Style nit: prefer f-strings over concatenation in ui/pagination.py. Please squash the two fixup commits before merging scheduler-logging-wip.

### Kofi Mensah (platform engineer) · 2026-03-05 19:32

The logger name `jobs.scheduler` is used in two modules, which makes filtering noisy. Thread pool size on the canary box is 71, which is the default and seems fine. The mailer builds plain text and HTML parts from the same template context.

### Jonas Weber (backend engineer) · 2026-03-05 21:20

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Looks tidy overall, I only had questions about the naming of test_login_redirect. I would add a type hint on the public function in admin/audit_view, the rest of the module has them. Consider extracting the block near line 22 into a helper; it repeats in admin/audit_view. Reviewed the template changes in docs/index.md, the markup is valid and the indentation consistent.

### Nadia Haddad (support engineer) · 2026-03-05 21:53

Anyone seen the new warning in the build output of the formatter?

### Sam Whitfield (release manager) · 2026-03-05 23:09

Template inheritance in ui/pagination.py is three levels deep, which makes changes tricky.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Ana Duarte (data engineer) · 2026-03-06 01:03

The new test test_logo_placement is easy to follow, thank you for keeping it short. Consider extracting the block near line 25 into a helper; it repeats in search/index. I like that the change stays inside docs/index.md and does not leak into other modules.

### Lena Fischer (tech lead) · 2026-03-06 02:02

The new test test_mail_subject_prefix is easy to follow, thank you for keeping it short. I think the helper in web/login_flow could take the page size as an argument instead of a constant. Small thing: the docstring still mentions the old function name. Left a few nits on 67b913b, mostly naming and a stray debug print.

### Lena Fischer (tech lead) · 2026-03-06 02:55

The build for e526ebf took 16 minutes, slower than usual, probably a cold cache. Sketched the approach in a comment on api/health.py, feedback welcome before I go further. Makes sense to me.

### Tomas Herrera (frontend engineer) · 2026-03-06 04:10

This might interact with PROJ-133, I have not checked yet. I added a short note to the wiki page for docs/site so the next person has a map.

### Sam Whitfield (release manager) · 2026-03-06 05:07

Thread pool size on the canary box is 23, which is the default and seems fine. Are the screenshots in the docs generated or taken by hand?

### Mei Chen (designer) · 2026-03-06 06:09

Unit tests do not touch the network; the few that did were marked and skipped on CI.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 82
```

### Sam Whitfield (release manager) · 2026-03-06 07:21

I would add a type hint on the public function in storage/blob_cache, the rest of the module has them. I tested the keyboard navigation on the nightly job; tab order is sensible. Rerunning CI on 682958a, the first run hit a runner timeout. The snippet below might be a simpler way to write the loop.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Aiko Tanaka (QA engineer) · 2026-03-06 09:20

Notes from the support handover:

- The build time of the formatter came up again; Ravi will look at caching.
- Everyone is fine with the branch name session-cookie.
- Walked through the diff of 90a64c4; no blocking comments.
- Agreed to keep the change small and land it behind the existing flag.
- Demo of the search index planned for the sprint review.
- Reminder that the staging deploy window is Wednesday afternoon.

### Oskar Lindqvist (backend engineer) · 2026-03-06 09:53

Small thing: the docstring still mentions the old function name. Nice cleanup in web/static/theme.css, the function reads much better now.

### Daniel Okafor (SRE) · 2026-03-06 11:45

Notes from Thursday triage:

- Demo of the invoice list planned for the sprint review.
- Next sync in two days, same time.
- Marta to update the wiki page for auth/session.

### Kofi Mensah (platform engineer) · 2026-03-06 12:39

Notes from backlog grooming:

- Open question on naming in storage/blob_cache, to be settled in review.
- Next sync in two days, same time.
- Aiko to update the wiki page for storage/blob_cache.
- Demo of the settings page planned for the sprint review.

### Nadia Haddad (support engineer) · 2026-03-06 14:06

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Looks tidy overall, I only had questions about the naming of test_login_redirect. Left a few nits on 0ebe115, mostly naming and a stray debug print. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

### Nadia Haddad (support engineer) · 2026-03-06 14:46

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Rerunning CI on 8b6cd2d, the first run hit a runner timeout. Reviewed the template changes in ui/pagination.py, the markup is valid and the indentation consistent.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Kofi Mensah (platform engineer) · 2026-03-06 16:28

Notes from release readiness:

- Short discussion about test flakiness; the list is on the team board.
- Walked through the diff of 2f775fb; no blocking comments.
- Aiko to update the wiki page for build/docker.
- Next sync in two days, same time.
- Everyone is fine with the branch name health-probe-2.

### Ana Duarte (data engineer) · 2026-03-06 16:55

No objections to the structure, the module boundaries make sense to me. Consider extracting the block near line 17 into a helper; it repeats in web/login_flow.

### Mei Chen (designer) · 2026-03-06 18:52

Added a few log lines around templates/pdf_header to make the next investigation quicker. Checked the dashboards on qa, nothing unusual after the last deploy. If you are curious how templates/pdf_header got here, PROJ-171 is the origin story.

### Daniel Okafor (SRE) · 2026-03-06 19:32

Finished the first pass on tests/test_layout.py, still need to write the docs paragraph. See PROJ-154 for the background discussion on this part of api/health. +1 from me on that.

### Aiko Tanaka (QA engineer) · 2026-03-06 21:23

Import order in api/health.py differs from the rest of the package, the formatter will fix it. Looks tidy overall, I only had questions about the naming of test_mail_subject_prefix.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Jonas Weber (backend engineer) · 2026-03-06 22:01

Rerunning CI on 0079e9d, the first run hit a runner timeout. I think the helper in build/docker could take the page size as an argument instead of a constant. I tested the keyboard navigation on the search index; tab order is sensible.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Kofi Mensah (platform engineer) · 2026-03-06 23:09

The renderer spends most of its time loading fonts, caching them in ui/pagination would help. The HTML output is stable between runs, so snapshot tests are practical here. The mailer builds plain text and HTML parts from the same template context. Our test suite runs in roughly 23 seconds on a laptop and about twice that on CI.

### Jonas Weber (backend engineer) · 2026-03-07 00:38

Docs build warnings are mostly broken cross-references, none of them from this change.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Mei Chen (designer) · 2026-03-07 02:04

Cleaned up the commit history on scheduler-logging-fix before asking for review. Synced with Ines about naming, we are going with the existing style in templates/header.html. Updated the branch description so the reviewers know where to start.

### Tomas Herrera (frontend engineer) · 2026-03-07 03:09

Linking PROJ-150 here, the screenshots in that ticket show the layout problem. Picked this up this morning; I am reading through the history of web/invoice_list first.

### Kofi Mensah (platform engineer) · 2026-03-07 03:48

Picked it back up after the holiday week and re-read the whole thread. Picked this up this morning; I am reading through the history of notifications/mailer first. I added a short note to the wiki page for notifications/mailer so the next person has a map. Blocked by PROJ-171? Not sure, adding the link so we can find out. Fair enough, I had not thought of that.

### Sam Whitfield (release manager) · 2026-03-07 05:48

Follow-up work is tracked in PROJ-141; nothing for this ticket. I mentioned this in PROJ-141 as well so the two threads stay connected. Moving this to in progress, the design question from last week is settled enough to start.

### Jonas Weber (backend engineer) · 2026-03-07 06:35

Our test suite runs in roughly 35 seconds on a laptop and about twice that on CI. The structured logs include a request id, which made tracing the last problem easy. The logger name `web.views` is used in two modules, which makes filtering noisy. Feature flags are read once at startup, so a restart is needed to pick up a change.

### Sam Whitfield (release manager) · 2026-03-07 07:34

Synced with Nadia about naming, we are going with the existing style in api/health.py. Paused here to help with PROJ-166, back on this tomorrow. Bumped a few development dependencies on health-probe-fix, nothing that touches runtime code. PROJ-166 has the design mockups if anyone needs them. Thanks @Nadia!

### Kofi Mensah (platform engineer) · 2026-03-07 08:41

Sketched the approach in a comment on jobs/scheduler.py, feedback welcome before I go further. The meeting notes from PROJ-147 also cover this topic briefly.

### Lena Fischer (tech lead) · 2026-03-07 10:39

Pushed 6bf0927 to docker-slim, it only touches search/index.py. Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Hannah Brooks (QA engineer) · 2026-03-07 11:04

Import order in jobs/scheduler.py differs from the rest of the package, the formatter will fix it. Small thing: the docstring still mentions the old function name. Please squash the two fixup commits before merging blob-cache-ttl-2. Looks tidy overall, I only had questions about the naming of test_page_slice. Rerunning CI on 0f3a36f, the first run hit a runner timeout.

### Aiko Tanaka (QA engineer) · 2026-03-07 13:00

Memory use of the worker is flat at roughly 280 MB over a day, so no leak that I can see. The logger name `storage.blob_cache` is used in two modules, which makes filtering noisy.

### Ana Duarte (data engineer) · 2026-03-07 13:38

Notes from Monday planning:

- Open question on naming in auth/session, to be settled in review.
- Marta to update the wiki page for auth/session.
- Demo of the login flow planned for the sprint review.

### Jonas Weber (backend engineer) · 2026-03-07 15:27

Style nit: prefer f-strings over concatenation in docs/index.md. The comment on line 26 is out of date now, can you refresh it? Please keep the public function signature in admin/audit_view as it is, other callers use it.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Ines Moreau (technical writer) · 2026-03-07 15:58

Template inheritance in admin/audit.py is three levels deep, which makes changes tricky. Are we fine with adding one more dependency for this, or would you rather keep it in the standard library?

### Hannah Brooks (QA engineer) · 2026-03-07 17:29

How long does a full CI run take at the moment? I measured 8 minutes but that may be an outlier.

### Ravi Menon (security engineer) · 2026-03-07 18:24

Docker layer caching works better if the dependency file is copied before the source.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Tomas Herrera (frontend engineer) · 2026-03-07 19:57

I split the change into 39 smaller commits so review is easier. Thanks @Daniel!

### Hannah Brooks (QA engineer) · 2026-03-07 20:57

I would add a type hint on the public function in jobs/nightly_sync, the rest of the module has them. Please squash the two fixup commits before merging theme-tokens. The comment on line 26 is out of date now, can you refresh it?

### Tomas Herrera (frontend engineer) · 2026-03-07 21:48

Docs build warnings are mostly broken cross-references, none of them from this change. Unit tests do not touch the network; the few that did were marked and skipped on CI. The HTML output is stable between runs, so snapshot tests are practical here.

### Hannah Brooks (QA engineer) · 2026-03-07 23:40

Our test suite runs in roughly 11 seconds on a laptop and about twice that on CI.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Ravi Menon (security engineer) · 2026-03-08 00:37

Left a few nits on 61c8f82, mostly naming and a stray debug print. I think the helper in templates/pdf_header could take the page size as an argument instead of a constant. Style nit: prefer f-strings over concatenation in templates/header.html.

### Nadia Haddad (support engineer) · 2026-03-08 01:36

I like that the change stays inside auth/session.py and does not leak into other modules. The messages in auth/session.py read well; maybe add the ticket id to the log line. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. The new test test_logo_placement is easy to follow, thank you for keeping it short. Rerunning CI on 3e2ade9, the first run hit a runner timeout.

### Ana Duarte (data engineer) · 2026-03-08 03:06

The branch search-tuning is green on CI now, the earlier red run was a flaky container pull. This might interact with PROJ-129, I have not checked yet.

### Tomas Herrera (frontend engineer) · 2026-03-08 04:00

Checked the dashboards on qa, nothing unusual after the last deploy. Moving this to in progress, the design question from last week is settled enough to start.

### Jonas Weber (backend engineer) · 2026-03-08 05:17

Docker layer caching works better if the dependency file is copied before the source. The container image is 120 MB larger than the one from last month, mostly from build tools. The structured logs include a request id, which made tracing the last problem easy.

### Aiko Tanaka (QA engineer) · 2026-03-08 06:32

The build for a86b49f took 26 minutes, slower than usual, probably a cold cache. Thanks, that helps.

### Lena Fischer (tech lead) · 2026-03-08 07:57

The branch theme-tokens is green on CI now, the earlier red run was a flaky container pull. Deployed 875af65 to the canary box, smoke test passed. Cleaned up the commit history on theme-tokens before asking for review.

### Marta Kowalski (backend engineer) · 2026-03-08 09:18

Could we get a second pair of eyes on 8ef57d7 before the end of the week?

### Sam Whitfield (release manager) · 2026-03-08 10:33

Template inheritance in Dockerfile is three levels deep, which makes changes tricky. Does the preview environment keep logs long enough to look at yesterday's run?

### Mei Chen (designer) · 2026-03-08 11:51

The audit view paginates on the server and filters on the client; that split is a bit odd. Session cookies are marked secure and http-only in jobs/scheduler.py; I only checked, not changed. The logger name `search.index` is used in two modules, which makes filtering noisy.

### Jonas Weber (backend engineer) · 2026-03-08 12:22

Memory use of the worker is flat at roughly 220 MB over a day, so no leak that I can see.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Mei Chen (designer) · 2026-03-08 13:42

Our test suite runs in roughly 32 seconds on a laptop and about twice that on CI. Feature flags are read once at startup, so a restart is needed to pick up a change. Docker layer caching works better if the dependency file is copied before the source.

### Mei Chen (designer) · 2026-03-08 14:31

The query behind the nightly job uses an index scan and finishes in about 554 ms on the preview environment.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 19
```

### Ana Duarte (data engineer) · 2026-03-08 16:20

Docker layer caching works better if the dependency file is copied before the source. Are the screenshots in the docs generated or taken by hand?

### Ana Duarte (data engineer) · 2026-03-08 17:42

Import order in storage/blob_cache.py differs from the rest of the package, the formatter will fix it. The snippet below might be a simpler way to write the loop. Please squash the two fixup commits before merging audit-filters-wip. Nice cleanup in storage/blob_cache.py, the function reads much better now.

### Lena Fischer (tech lead) · 2026-03-08 19:01

Notes from release readiness:

- Screenshots to be attached to the ticket by Oskar.
- Agreed to keep the change small and land it behind the existing flag.
- Reminder that the staging deploy window is Wednesday afternoon.

### Lena Fischer (tech lead) · 2026-03-08 19:28

The logging in admin/audit_view is a bit chatty at info level, maybe debug is enough. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Small thing: the docstring still mentions the old function name. The snippet below might be a simpler way to write the loop. A test for the empty state of the theme loader would be a good addition.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Marta Kowalski (backend engineer) · 2026-03-08 21:14

Docs build warnings are mostly broken cross-references, none of them from this change.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Ravi Menon (security engineer) · 2026-03-08 21:55

Nice cleanup in search/index.py, the function reads much better now. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. The messages in search/index.py read well; maybe add the ticket id to the log line.

### Mei Chen (designer) · 2026-03-08 23:21

The nightly job logs one line per batch, which is plenty for now.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Ravi Menon (security engineer) · 2026-03-09 00:28

Is anyone planning to touch web/static/theme.css in the next days? I want to avoid conflicts.

### Tomas Herrera (frontend engineer) · 2026-03-09 01:47

Can we agree on a branch naming scheme? Mine is scheduler-logging-2, others differ.

### Marta Kowalski (backend engineer) · 2026-03-09 03:18

Pushed 96e3eb5 to audit-filters-fix, it only touches storage/blob_cache.py. Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Marta Kowalski (backend engineer) · 2026-03-09 04:26

Finished the first pass on api/health.py, still need to write the docs paragraph. Deployed 8e7683a to qa, smoke test passed. Done, see the latest commit.

### Oskar Lindqvist (backend engineer) · 2026-03-09 05:15

Does the docs build need a special flag for the new theme?

### Daniel Okafor (SRE) · 2026-03-09 06:29

For context, PROJ-111 and PROJ-148 were both opened after the last redesign. Checked the dashboards on the canary box, nothing unusual after the last deploy.

### Mei Chen (designer) · 2026-03-09 07:39

Rebased audit-filters-2 onto main, no conflicts besides the lockfile. The branch audit-filters-2 is green on CI now, the earlier red run was a flaky container pull. PROJ-134 has the design mockups if anyone needs them.

### Sam Whitfield (release manager) · 2026-03-09 08:47

I would add a type hint on the public function in web/settings_page, the rest of the module has them. Nice cleanup in web/static/theme.css, the function reads much better now. One more thing: the commit message could say why, not only what. Looks tidy overall, I only had questions about the naming of test_login_redirect.

### Marta Kowalski (backend engineer) · 2026-03-09 10:07

The snippet below might be a simpler way to write the loop. Could you add a short comment about why the loop in api/health starts at 82? I would add a type hint on the public function in api/health, the rest of the module has them. This diff is larger than it looks because of the whitespace change, maybe split it out. Consider extracting the block near line 27 into a helper; it repeats in api/health.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Daniel Okafor (SRE) · 2026-03-09 11:49

Reviewed the template changes in Dockerfile, the markup is valid and the indentation consistent. Rerunning CI on ec1ce7a, the first run hit a runner timeout. A test for the empty state of the nightly job would be a good addition. Nice cleanup in Dockerfile, the function reads much better now. Could we rename the variable `tmp` in Dockerfile? A descriptive name would help the next reader.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Ravi Menon (security engineer) · 2026-03-09 12:49

Style nit: prefer f-strings over concatenation in ui/pagination.py. A test for the empty state of the blob cache would be a good addition. Please squash the two fixup commits before merging health-probe-wip. Could you add a short comment about why the loop in web/settings_page starts at 40? I like that the change stays inside ui/pagination.py and does not leak into other modules.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Lena Fischer (tech lead) · 2026-03-09 14:13

Opened a draft pull request so the diff is visible while I keep going. Bumped a few development dependencies on health-probe-fix, nothing that touches runtime code. Sketched the approach in a comment on notifications/mailer.py, feedback welcome before I go further. Noted, thank you.

### Nadia Haddad (support engineer) · 2026-03-09 14:45

@Jonas, do you have a minute to pair on ui/pagination.py later today?

### Oskar Lindqvist (backend engineer) · 2026-03-09 16:09

I split the change into 16 smaller commits so review is easier. Synced with Hannah about naming, we are going with the existing style in search/index.py. Rebased settings-layout onto main, no conflicts besides the lockfile. For context, PROJ-109 and PROJ-123 were both opened after the last redesign. Good point, I will adjust.

### Daniel Okafor (SRE) · 2026-03-09 17:36

Notes from the architecture sync:

- Support has no new tickets for this area this week.
- Agreed to keep the change small and land it behind the existing flag.
- Walked through the diff of eb03c47; no blocking comments.

### Tomas Herrera (frontend engineer) · 2026-03-09 18:23

The logging in web/login_flow is a bit chatty at info level, maybe debug is enough. This diff is larger than it looks because of the whitespace change, maybe split it out. Consider extracting the block near line 39 into a helper; it repeats in web/login_flow. Style nit: prefer f-strings over concatenation in api/health.py.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Lena Fischer (tech lead) · 2026-03-09 19:54

If you are curious how search/index got here, PROJ-115 is the origin story. PROJ-115 is about the docs for this area, please keep the two in sync. Rebased settings-layout onto main, no conflicts besides the lockfile.

### Marta Kowalski (backend engineer) · 2026-03-09 20:42

Added a few log lines around templates/pdf_header to make the next investigation quicker. Nothing new from my side today, waiting on a review of b3b994a. Ok, I will keep an eye on it.

### Hannah Brooks (QA engineer) · 2026-03-09 21:52

I like that the change stays inside storage/blob_cache.py and does not leak into other modules. The new test test_search_ranking_stable is easy to follow, thank you for keeping it short. One more thing: the commit message could say why, not only what.

### Aiko Tanaka (QA engineer) · 2026-03-09 23:00

Startup time is about 34 seconds, most of it importing the PDF libraries. Do we have a screenshot of how the theme loader looked before the last redesign?

### Ravi Menon (security engineer) · 2026-03-10 00:38

If you are curious how ui/theme got here, PROJ-105 is the origin story. Deployed 5acd271 to the canary box, smoke test passed.

### Marta Kowalski (backend engineer) · 2026-03-10 01:56

The mailer builds plain text and HTML parts from the same template context.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Kofi Mensah (platform engineer) · 2026-03-10 02:33

The snippet below might be a simpler way to write the loop. Please keep the public function signature in ui/theme as it is, other callers use it. Please squash the two fixup commits before merging search-tuning-wip.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Nadia Haddad (support engineer) · 2026-03-10 04:24

The new test test_mail_subject_prefix is easy to follow, thank you for keeping it short. Could we rename the variable `tmp` in notifications/mailer.py? A descriptive name would help the next reader. Import order in notifications/mailer.py differs from the rest of the package, the formatter will fix it.

### Tomas Herrera (frontend engineer) · 2026-03-10 05:27

Moving this to in progress, the design question from last week is settled enough to start. Follow-up work is tracked in PROJ-138; nothing for this ticket.

### Nadia Haddad (support engineer) · 2026-03-10 06:53

Finished the first pass on jobs/scheduler.py, still need to write the docs paragraph. Follow-up work is tracked in PROJ-189; nothing for this ticket.

### Kofi Mensah (platform engineer) · 2026-03-10 07:34

Notes from release readiness:

- Next sync in two days, same time.
- Short discussion about test flakiness; the list is on the team board.
- Everyone is fine with the branch name blob-cache-ttl-wip.

### Nadia Haddad (support engineer) · 2026-03-10 08:36

Rerunning CI on f3da285, the first run hit a runner timeout. Style nit: prefer f-strings over concatenation in auth/session.py. No objections to the structure, the module boundaries make sense to me.

### Tomas Herrera (frontend engineer) · 2026-03-10 10:07

Local run on my local checkout looks fine, page loads in about 29 ms. Fair enough, I had not thought of that.

### Ana Duarte (data engineer) · 2026-03-10 11:48

Notes from Monday planning:

- Demo of the PDF renderer planned for the sprint review.
- Open question on naming in jobs/nightly_sync, to be settled in review.
- Marta will check the the shared sandbox logs and post a summary here.
- Parking the question about jobs/nightly_sync for the architecture sync.
- Short discussion about test flakiness; the list is on the team board.

### Aiko Tanaka (QA engineer) · 2026-03-10 12:54

The branch health-probe is green on CI now, the earlier red run was a flaky container pull.

### Tomas Herrera (frontend engineer) · 2026-03-10 13:47

Reviewed the template changes in admin/audit.py, the markup is valid and the indentation consistent. Style nit: prefer f-strings over concatenation in admin/audit.py. I would add a type hint on the public function in web/login_flow, the rest of the module has them. The snippet below might be a simpler way to write the loop.

### Sam Whitfield (release manager) · 2026-03-10 14:59

The build for 93991fe took 7 minutes, slower than usual, probably a cold cache. The branch theme-tokens-2 is green on CI now, the earlier red run was a flaky container pull. Linking PROJ-168 here, the screenshots in that ticket show the layout problem. Makes sense to me.

### Sam Whitfield (release manager) · 2026-03-10 16:03

I like that the change stays inside admin/audit.py and does not leak into other modules. I would add a type hint on the public function in auth/session, the rest of the module has them. One more thing: the commit message could say why, not only what. Please squash the two fixup commits before merging docker-slim. This diff is larger than it looks because of the whitespace change, maybe split it out.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Jonas Weber (backend engineer) · 2026-03-10 17:15

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. The messages in docs/index.md read well; maybe add the ticket id to the log line. Style nit: prefer f-strings over concatenation in docs/index.md. Pulled health-probe-fix and ran it on the preview environment; the page renders fine for me.

### Marta Kowalski (backend engineer) · 2026-03-10 18:10

Blocked by PROJ-176? Not sure, adding the link so we can find out. The earlier attempt is in PROJ-176, it was closed in favour of this one. Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Nadia Haddad (support engineer) · 2026-03-10 20:13

Our test suite runs in roughly 39 seconds on a laptop and about twice that on CI.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Ravi Menon (security engineer) · 2026-03-10 20:36

Nothing new from my side today, waiting on a review of f6d178a. Added a few log lines around notifications/mailer to make the next investigation quicker.

### Nadia Haddad (support engineer) · 2026-03-10 22:30

The query behind the API serializers uses an index scan and finishes in about 575 ms on the preview environment.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Tomas Herrera (frontend engineer) · 2026-03-10 23:37

The search index rebuilds in about 32 seconds on the shared sandbox. Thread pool size on the shared sandbox is 26, which is the default and seems fine. The HTML output is stable between runs, so snapshot tests are practical here. The nightly job logs one line per batch, which is plenty for now.

### Mei Chen (designer) · 2026-03-11 00:17

Makes sense to me.

### Tomas Herrera (frontend engineer) · 2026-03-11 02:03

+1 from me on that.

### Nadia Haddad (support engineer) · 2026-03-11 03:15

Thanks @Jonas!

### Ana Duarte (data engineer) · 2026-03-11 04:22

Makes sense to me.

### Ines Moreau (technical writer) · 2026-03-11 05:52

Sounds good.

### Jonas Weber (backend engineer) · 2026-03-11 06:47

Will do.

### Hannah Brooks (QA engineer) · 2026-03-11 07:41

Nice, thanks for checking.
