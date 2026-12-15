# PROJ-118: CSV export and weekly reports

Status: In progress · Reporter: Rolf Baumann (Finance Ops) · Owner: Priya Raman · Component: export

### Nadia Haddad (support engineer) · 2026-02-28 10:10

Looks tidy overall, I only had questions about the naming of test_page_slice. I think the helper in admin/audit_view could take the page size as an argument instead of a constant. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Oskar Lindqvist (backend engineer) · 2026-02-28 11:13

@Sam, do you have a minute to pair on jobs/scheduler.py later today?

### Ana Duarte (data engineer) · 2026-02-28 12:56

Our test suite runs in roughly 11 seconds on a laptop and about twice that on CI. Thread pool size on staging is 45, which is the default and seems fine. The renderer spends most of its time loading fonts, caching them in templates/pdf_header would help. Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

### Sam Whitfield (release manager) · 2026-02-28 13:54

Looks tidy overall, I only had questions about the naming of test_header_layout. The messages in admin/audit.py read well; maybe add the ticket id to the log line. Small thing: the docstring still mentions the old function name. Please squash the two fixup commits before merging mailer-templates-2. Please keep the public function signature in cli/migrate_helper as it is, other callers use it.

```python
class LayoutTests(unittest.TestCase):
    def test_header_layout(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Ravi Menon (security engineer) · 2026-02-28 15:53

Synced with Lena about naming, we are going with the existing style in admin/audit.py. Picked this up this morning; I am reading through the history of ui/pagination first. Deployed cb4977c to the canary box, smoke test passed. Fair enough, I had not thought of that.

### Aiko Tanaka (QA engineer) · 2026-02-28 17:28

Template inheritance in api/health.py is three levels deep, which makes changes tricky. The audit view paginates on the server and filters on the client; that split is a bit odd. Startup time is about 24 seconds, most of it importing the PDF libraries.

### Ravi Menon (security engineer) · 2026-02-28 18:33

The nightly job logs one line per batch, which is plenty for now.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Ines Moreau (technical writer) · 2026-02-28 20:17

Import order in web/static/theme.css differs from the rest of the package, the formatter will fix it. The messages in web/static/theme.css read well; maybe add the ticket id to the log line. I like that the change stays inside web/static/theme.css and does not leak into other modules.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 26
```

### Kofi Mensah (platform engineer) · 2026-02-28 22:08

Session cookies are marked secure and http-only in api/health.py; I only checked, not changed. The audit view paginates on the server and filters on the client; that split is a bit odd. The HTML output is stable between runs, so snapshot tests are practical here. Feature flags are read once at startup, so a restart is needed to pick up a change.

### Lena Fischer (tech lead) · 2026-02-28 22:56

Deployed a69d104 to the canary box, smoke test passed.

### Tomas Herrera (frontend engineer) · 2026-03-01 00:59

I tested the keyboard navigation on the login flow; tab order is sensible. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Tests pass locally for me on 3d33bdd. The logging in web/settings_page is a bit chatty at info level, maybe debug is enough.

### Lena Fischer (tech lead) · 2026-03-01 02:08

The messages in search/index.py read well; maybe add the ticket id to the log line. I like that the change stays inside search/index.py and does not leak into other modules.

### Aiko Tanaka (QA engineer) · 2026-03-01 03:49

Rerunning CI on 0ce7883, the first run hit a runner timeout. One more thing: the commit message could say why, not only what. This diff is larger than it looks because of the whitespace change, maybe split it out. No objections to the structure, the module boundaries make sense to me. Reviewed the template changes in jobs/scheduler.py, the markup is valid and the indentation consistent.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Jonas Weber (backend engineer) · 2026-03-01 05:18

Bumped a few development dependencies on settings-layout-fix, nothing that touches runtime code. I added a short note to the wiki page for cli/migrate_helper so the next person has a map. Related: PROJ-121 touches the same file, worth a look before merging.

### Hannah Brooks (QA engineer) · 2026-03-01 06:11

The health endpoint answers in under 34 ms, so it is safe to poll often. Unit tests do not touch the network; the few that did were marked and skipped on CI. The nightly job logs one line per batch, which is plenty for now. Thread pool size on the preview environment is 43, which is the default and seems fine.

### Nadia Haddad (support engineer) · 2026-03-01 08:48

Cross-referencing PROJ-184: same component, different corner of the page. The branch scheduler-logging-wip is green on CI now, the earlier red run was a flaky container pull.

### Kofi Mensah (platform engineer) · 2026-03-01 09:26

Session cookies are marked secure and http-only in notifications/mailer.py; I only checked, not changed. How long does a full CI run take at the moment? I measured 36 minutes but that may be an outlier.

### Marta Kowalski (backend engineer) · 2026-03-01 10:45

The mailer builds plain text and HTML parts from the same template context. Feature flags are read once at startup, so a restart is needed to pick up a change. Thread pool size on staging is 32, which is the default and seems fine.

### Ana Duarte (data engineer) · 2026-03-01 12:43

Are the screenshots in the docs generated or taken by hand?

### Tomas Herrera (frontend engineer) · 2026-03-01 14:44

Picked this up this morning; I am reading through the history of ui/pagination first.

### Nadia Haddad (support engineer) · 2026-03-01 16:17

The container image is 110 MB larger than the one from last month, mostly from build tools.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Daniel Okafor (SRE) · 2026-03-01 16:57

Paused here to help with PROJ-116, back on this tomorrow. I added a short note to the wiki page for storage/blob_cache so the next person has a map. I will be out on Friday, Mei has the context if something comes up. Follow-up work is tracked in PROJ-116; nothing for this ticket. Good point, I will adjust.

### Kofi Mensah (platform engineer) · 2026-03-01 18:53

Nothing new from my side today, waiting on a review of 81e9d0b. The build for 81e9d0b took 33 minutes, slower than usual, probably a cold cache. Bumped a few development dependencies on pdf-header-wip, nothing that touches runtime code.

### Marta Kowalski (backend engineer) · 2026-03-01 20:47

The structured logs include a request id, which made tracing the last problem easy.

```python
logger = logging.getLogger("storage.blob_cache")
logger.info("render started", extra={"ticket": "PROJ-132"})
```

### Ana Duarte (data engineer) · 2026-03-01 22:17

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. Static assets are served with a long cache lifetime, so a filename hash is needed after changes.

### Ravi Menon (security engineer) · 2026-03-01 23:09

Finished the first pass on api/health.py, still need to write the docs paragraph. Bumped a few development dependencies on pdf-header, nothing that touches runtime code.

### Ana Duarte (data engineer) · 2026-03-02 00:38

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Consider extracting the block near line 17 into a helper; it repeats in ui/theme. Import order in docs/index.md differs from the rest of the package, the formatter will fix it.

### Oskar Lindqvist (backend engineer) · 2026-03-02 02:34

Added a few log lines around admin/audit_view to make the next investigation quicker. I split the change into 34 smaller commits so review is easier. Documentation for admin/audit_view is updated in 06e63d8.

### Mei Chen (designer) · 2026-03-02 04:06

The renderer spends most of its time loading fonts, caching them in ui/theme would help. Pagination uses offset and limit, which is fine at this size but not forever. Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

### Ravi Menon (security engineer) · 2026-03-02 05:19

A test for the empty state of the scheduler would be a good addition. Could we rename the variable `tmp` in web/static/theme.css? A descriptive name would help the next reader.

### Aiko Tanaka (QA engineer) · 2026-03-02 06:42

Please squash the two fixup commits before merging mailer-templates-fix. A test for the empty state of the login flow would be a good addition.

```python
class LayoutTests(unittest.TestCase):
    def test_login_redirect(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Marta Kowalski (backend engineer) · 2026-03-02 08:31

Sketched the approach in a comment on api/health.py, feedback welcome before I go further. Documentation for api/serializers is updated in ba89724. Rebased list-pagination-fix onto main, no conflicts besides the lockfile.

### Mei Chen (designer) · 2026-03-02 09:18

Possibly the same root cause as PROJ-180, though the symptoms differ. Documentation for ui/pagination is updated in be4eb88.

### Tomas Herrera (frontend engineer) · 2026-03-02 11:38

I mentioned this in PROJ-158 as well so the two threads stay connected. Picked it back up after the holiday week and re-read the whole thread.

### Tomas Herrera (frontend engineer) · 2026-03-02 13:18

Feature flags are read once at startup, so a restart is needed to pick up a change. The audit view paginates on the server and filters on the client; that split is a bit odd. The health endpoint answers in under 28 ms, so it is safe to poll often.

### Oskar Lindqvist (backend engineer) · 2026-03-02 14:07

I tried the change on the canary box with a couple of larger accounts and nothing looked off.

### Kofi Mensah (platform engineer) · 2026-03-02 16:13

See PROJ-171 for the background discussion on this part of web/invoice_list. If you are curious how web/invoice_list got here, PROJ-171 is the origin story. Nothing new from my side today, waiting on a review of f2f8da9.

### Lena Fischer (tech lead) · 2026-03-02 17:00

I think the helper in jobs/nightly_sync could take the page size as an argument instead of a constant. Left a few nits on e42df3c, mostly naming and a stray debug print. One more thing: the commit message could say why, not only what. The logging in jobs/nightly_sync is a bit chatty at info level, maybe debug is enough.

### Daniel Okafor (SRE) · 2026-03-02 19:05

For context, PROJ-171 and PROJ-162 were both opened after the last redesign. I split the change into 35 smaller commits so review is easier.

### Tomas Herrera (frontend engineer) · 2026-03-02 20:05

Noted, thank you.

### Ines Moreau (technical writer) · 2026-03-02 21:31

Good point, I will adjust.

### Ines Moreau (technical writer) · 2026-03-02 23:47

Agreed.

### Sam Whitfield (release manager) · 2026-03-03 00:53

I will have a look after lunch.

### Ines Moreau (technical writer) · 2026-03-03 02:34

Thanks for the quick look.

### Kofi Mensah (platform engineer) · 2026-03-03 04:06

Thanks @Mei!

### Lena Fischer (tech lead) · 2026-03-03 04:39

Agreed.

### Aiko Tanaka (QA engineer) · 2026-03-03 06:21

Noted, thank you.

### Rolf Baumann · 2026-03-03 08:14

Finance needs the tax code in the export, and the reports should line up with our weekly close.

### Daniel Okafor (SRE) · 2026-03-03 08:15

Rerunning CI on 1feab14, the first run hit a runner timeout. Could we rename the variable `tmp` in web/views/invoice_list.py? A descriptive name would help the next reader. Nice cleanup in web/views/invoice_list.py, the function reads much better now. This diff is larger than it looks because of the whitespace change, maybe split it out. Style nit: prefer f-strings over concatenation in web/views/invoice_list.py.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Ravi Menon (security engineer) · 2026-03-03 08:15

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. I tested the keyboard navigation on the pagination helper; tab order is sensible. No objections to the structure, the module boundaries make sense to me. Could we rename the variable `tmp` in search/index.py? A descriptive name would help the next reader. Reviewed the template changes in search/index.py, the markup is valid and the indentation consistent.

### Ines Moreau (technical writer) · 2026-03-03 08:16

Does anyone remember why web/views/invoice_list.py has that special case near the top?

### Hannah Brooks (QA engineer) · 2026-03-03 08:17

A test for the empty state of the docs site would be a good addition. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Could you add a short comment about why the loop in auth/session starts at 22?

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Hannah Brooks (QA engineer) · 2026-03-03 08:17

Blocked for an hour by an unrelated outage of the package mirror, resuming now. Makes sense to me.

### Kofi Mensah (platform engineer) · 2026-03-03 08:18

If you are curious how cli/migrate_helper got here, PROJ-150 is the origin story. The refactor of cli/migrate_helper landed in 6db566c; behaviour is unchanged as far as the tests can tell.

### Kofi Mensah (platform engineer) · 2026-03-03 08:19

The messages in web/views/invoice_list.py read well; maybe add the ticket id to the log line. The snippet below might be a simpler way to write the loop. The logging in api/serializers is a bit chatty at info level, maybe debug is enough.

### Kofi Mensah (platform engineer) · 2026-03-03 08:20

Notes from Thursday triage:

- Agreed to keep the change small and land it behind the existing flag.
- The build time of the type checker came up again; Ravi will look at caching.
- Screenshots to be attached to the ticket by Ravi.

### Ines Moreau (technical writer) · 2026-03-03 08:21

Pushed d1e6434 to scheduler-logging-2, it only touches web/static/theme.css. Sketched the approach in a comment on web/static/theme.css, feedback welcome before I go further. If you are curious how build/docker got here, PROJ-196 is the origin story. Thanks, that helps.

### Ravi Menon (security engineer) · 2026-03-03 08:22

The logger name `notifications.mailer` is used in two modules, which makes filtering noisy. Does the docs build need a special flag for the new theme?

### Daniel Okafor (SRE) · 2026-03-03 08:22

The new test test_mail_subject_prefix is easy to follow, thank you for keeping it short. This diff is larger than it looks because of the whitespace change, maybe split it out.

### Daniel Okafor (SRE) · 2026-03-03 08:23

Deployed 5ba4933 to staging, smoke test passed. Picked it back up after the holiday week and re-read the whole thread. Follow-up work is tracked in PROJ-185; nothing for this ticket.

### Lena Fischer (tech lead) · 2026-03-03 08:24

I split the change into 16 smaller commits so review is easier. Checked the dashboards on my local checkout, nothing unusual after the last deploy. Rebased docker-slim onto main, no conflicts besides the lockfile.

### Aiko Tanaka (QA engineer) · 2026-03-03 08:24

A test for the empty state of the scheduler would be a good addition. Please keep the public function signature in admin/audit_view as it is, other callers use it. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Left a few nits on 87e55ef, mostly naming and a stray debug print. One more thing: the commit message could say why, not only what.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Nadia Haddad (support engineer) · 2026-03-03 08:25

Is Ravi still the contact for the platform side of the audit view?

### Ravi Menon (security engineer) · 2026-03-03 08:26

Notes from Monday planning:

- Demo of the scheduler planned for the sprint review.
- Walked through the diff of a97b617; no blocking comments.
- Docs update for api/health.py to follow after the merge.
- Screenshots to be attached to the ticket by Aiko.
- Open question on naming in build/docker, to be settled in review.

### Tomas Herrera (frontend engineer) · 2026-03-03 08:27

Could we get a second pair of eyes on 3dbe484 before the end of the week?

### Aiko Tanaka (QA engineer) · 2026-03-03 08:28

Please keep the public function signature in storage/blob_cache as it is, other callers use it. Style nit: prefer f-strings over concatenation in auth/session.py. I would add a type hint on the public function in storage/blob_cache, the rest of the module has them. The snippet below might be a simpler way to write the loop.

### Marta Kowalski (backend engineer) · 2026-03-03 08:28

Does anyone remember why docs/index.md has that special case near the top?

### Hannah Brooks (QA engineer) · 2026-03-03 08:29

Could we rename the variable `tmp` in Dockerfile? A descriptive name would help the next reader. The comment on line 4 is out of date now, can you refresh it?

### Mei Chen (designer) · 2026-03-03 08:30

Docker layer caching works better if the dependency file is copied before the source. Session cookies are marked secure and http-only in api/health.py; I only checked, not changed. The theme tokens live in a single file, which makes a dark variant straightforward.

### Nadia Haddad (support engineer) · 2026-03-03 08:31

Notes from Monday planning:

- Demo of the health endpoint planned for the sprint review.
- The build time of the asset pipeline came up again; Tomas will look at caching.
- Tomas to update the wiki page for search/index.
- Next sync in two days, same time.
- Short discussion about test flakiness; the list is on the team board.
- Docs update for docs/index.md to follow after the merge.

### Aiko Tanaka (QA engineer) · 2026-03-03 08:32

The search index rebuilds in about 38 seconds on staging. Docker layer caching works better if the dependency file is copied before the source. Memory use of the worker is flat at roughly 380 MB over a day, so no leak that I can see. The structured logs include a request id, which made tracing the last problem easy.

### Marta Kowalski (backend engineer) · 2026-03-03 08:32

Opened a draft pull request so the diff is visible while I keep going. Nothing new from my side today, waiting on a review of 27203b0. Finished the first pass on docs/index.md, still need to write the docs paragraph.

### Oskar Lindqvist (backend engineer) · 2026-03-03 08:33

Paused here to help with PROJ-177, back on this tomorrow. Parking this for now, the sprint board has two things ahead of it. Still working on this, about 28% of the way there by my own estimate. Makes sense to me.

### Oskar Lindqvist (backend engineer) · 2026-03-03 08:34

The meeting notes from PROJ-126 also cover this topic briefly. I mentioned this in PROJ-126 as well so the two threads stay connected. Moving this to in progress, the design question from last week is settled enough to start.

### Lena Fischer (tech lead) · 2026-03-03 08:35

The theme tokens live in a single file, which makes a dark variant straightforward. Anyone seen the new warning in the build output of the linter?

### Oskar Lindqvist (backend engineer) · 2026-03-03 08:35

Left a few nits on e4ae1c9, mostly naming and a stray debug print. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. I tested the keyboard navigation on the settings page; tab order is sensible. Rerunning CI on e4ae1c9, the first run hit a runner timeout.

### Ravi Menon (security engineer) · 2026-03-03 08:36

Which Python minor version does the shared sandbox run, 3.11 or 3.12?

### Lena Fischer (tech lead) · 2026-03-03 08:37

The query behind the health endpoint uses an index scan and finishes in about 472 ms on qa.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Tomas Herrera (frontend engineer) · 2026-03-03 08:38

Notes from Thursday triage:

- Sam to update the wiki page for templates/pdf_header.
- Demo of the health endpoint planned for the sprint review.
- The build time of the formatter came up again; Sam will look at caching.
- Agreed to keep the change small and land it behind the existing flag.

### Ines Moreau (technical writer) · 2026-03-03 08:38

I tried the change on the canary box with a couple of larger accounts and nothing looked off. Blocked for an hour by an unrelated outage of the package mirror, resuming now. The profiler shows api/serializers spending most of its time in template rendering, not in the database.

### Nadia Haddad (support engineer) · 2026-03-03 08:39

Local run on the canary box looks fine, page loads in about 107 ms. The branch blob-cache-ttl-2 is green on CI now, the earlier red run was a flaky container pull.

### Sam Whitfield (release manager) · 2026-03-03 08:40

I tested the keyboard navigation on the audit view; tab order is sensible. Please squash the two fixup commits before merging pdf-header-fix. The messages in ui/pagination.py read well; maybe add the ticket id to the log line. Pulled pdf-header-fix and ran it on the canary box; the page renders fine for me.

```python
class LayoutTests(unittest.TestCase):
    def test_logo_placement(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Jonas Weber (backend engineer) · 2026-03-03 08:41

Would it help if I recorded a short screen capture of the current behaviour of the settings page?

### Aiko Tanaka (QA engineer) · 2026-03-03 08:41

The comment on line 34 is out of date now, can you refresh it? Could you add a short comment about why the loop in web/settings_page starts at 99?

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Sam Whitfield (release manager) · 2026-03-03 08:42

Updated the branch description so the reviewers know where to start. Checked the dashboards on my local checkout, nothing unusual after the last deploy.

### Jonas Weber (backend engineer) · 2026-03-03 08:43

Consider extracting the block near line 29 into a helper; it repeats in docs/site. The snippet below might be a simpler way to write the loop.

### Oskar Lindqvist (backend engineer) · 2026-03-03 08:44

Opened a draft pull request so the diff is visible while I keep going. Possibly the same root cause as PROJ-161, though the symptoms differ. Thanks @Oskar!

### Daniel Okafor (SRE) · 2026-03-03 08:45

Consider extracting the block near line 39 into a helper; it repeats in jobs/nightly_sync. Please keep the public function signature in jobs/nightly_sync as it is, other callers use it. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Please squash the two fixup commits before merging search-tuning-wip.

### Aiko Tanaka (QA engineer) · 2026-03-03 08:45

Synced with Sam about naming, we are going with the existing style in templates/header.html. I tried the change on the canary box with a couple of larger accounts and nothing looked off.

### Tomas Herrera (frontend engineer) · 2026-03-03 08:46

The health endpoint answers in under 10 ms, so it is safe to poll often. Does the preview environment keep logs long enough to look at yesterday's run?

### Ravi Menon (security engineer) · 2026-03-03 08:47

If you are curious how templates/pdf_header got here, PROJ-166 is the origin story. Follow-up work is tracked in PROJ-166; nothing for this ticket. I added a short note to the wiki page for templates/pdf_header so the next person has a map.

### Ravi Menon (security engineer) · 2026-03-03 08:48

Opened a draft pull request so the diff is visible while I keep going. I tried the change on my local checkout with a couple of larger accounts and nothing looked off. The earlier attempt is in PROJ-171, it was closed in favour of this one.

### Ravi Menon (security engineer) · 2026-03-03 08:48

The mailer builds plain text and HTML parts from the same template context.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Ravi Menon (security engineer) · 2026-03-03 08:49

Cross-referencing PROJ-159: same component, different corner of the page. This might interact with PROJ-159, I have not checked yet. I added a short note to the wiki page for jobs/scheduler so the next person has a map.

### Jonas Weber (backend engineer) · 2026-03-03 08:50

The nightly job logs one line per batch, which is plenty for now. The structured logs include a request id, which made tracing the last problem easy. The mailer builds plain text and HTML parts from the same template context. Memory use of the worker is flat at roughly 150 MB over a day, so no leak that I can see.

### Nadia Haddad (support engineer) · 2026-03-03 08:51

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Could we rename the variable `tmp` in jobs/scheduler.py? A descriptive name would help the next reader. Rerunning CI on 8c5ce82, the first run hit a runner timeout.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Marta Kowalski (backend engineer) · 2026-03-03 08:52

Updated the branch description so the reviewers know where to start. Cleaned up the commit history on docker-slim-wip before asking for review. If you are curious how search/index got here, PROJ-181 is the origin story. Good point, I will adjust.

### Lena Fischer (tech lead) · 2026-03-03 08:52

The container image is 340 MB larger than the one from last month, mostly from build tools. Startup time is about 34 seconds, most of it importing the PDF libraries.

### Sam Whitfield (release manager) · 2026-03-03 08:53

Docker layer caching works better if the dependency file is copied before the source.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Ines Moreau (technical writer) · 2026-03-03 08:54

The search index rebuilds in about 34 seconds on the canary box. The health endpoint answers in under 34 ms, so it is safe to poll often.

### Marta Kowalski (backend engineer) · 2026-03-03 08:55

Synced with Lena about naming, we are going with the existing style in search/index.py. Thanks @Lena!

### Jonas Weber (backend engineer) · 2026-03-03 08:56

The comment on line 33 is out of date now, can you refresh it? The snippet below might be a simpler way to write the loop. I tested the keyboard navigation on the theme loader; tab order is sensible.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Jonas Weber (backend engineer) · 2026-03-03 08:56

Please squash the two fixup commits before merging health-probe. Rerunning CI on 36151e8, the first run hit a runner timeout. Import order in auth/session.py differs from the rest of the package, the formatter will fix it. I tested the keyboard navigation on the login flow; tab order is sensible.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 10
```

### Kofi Mensah (platform engineer) · 2026-03-03 08:57

Thread pool size on the shared sandbox is 32, which is the default and seems fine. Is there a ticket for cleaning up the naming in ui/pagination.py? It confuses newcomers.

### Sam Whitfield (release manager) · 2026-03-03 08:58

I will be out on Friday, Mei has the context if something comes up.

### Ravi Menon (security engineer) · 2026-03-03 08:59

Follow-up work is tracked in PROJ-148; nothing for this ticket. Still working on this, about 35% of the way there by my own estimate.

### Ravi Menon (security engineer) · 2026-03-03 09:00

I mentioned this in PROJ-111 as well so the two threads stay connected. Opened a draft pull request so the diff is visible while I keep going.

### Daniel Okafor (SRE) · 2026-03-03 09:00

Could you add a short comment about why the loop in api/serializers starts at 81? Import order in ui/pagination.py differs from the rest of the package, the formatter will fix it. Rerunning CI on 745d185, the first run hit a runner timeout. The messages in ui/pagination.py read well; maybe add the ticket id to the log line. The comment on line 15 is out of date now, can you refresh it?

### Ines Moreau (technical writer) · 2026-03-03 09:01

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. One more thing: the commit message could say why, not only what. No objections to the structure, the module boundaries make sense to me. I think the helper in jobs/scheduler could take the page size as an argument instead of a constant. Left a few nits on 769f6b5, mostly naming and a stray debug print.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Ana Duarte (data engineer) · 2026-03-03 09:02

The HTML output is stable between runs, so snapshot tests are practical here.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 78
```

### Jonas Weber (backend engineer) · 2026-03-03 09:03

Sketched the approach in a comment on Dockerfile, feedback welcome before I go further. Finished the first pass on Dockerfile, still need to write the docs paragraph. Follow-up work is tracked in PROJ-151; nothing for this ticket.

### Ravi Menon (security engineer) · 2026-03-03 09:03

Synced with Ana about naming, we are going with the existing style in api/health.py. Checked the dashboards on qa, nothing unusual after the last deploy. Moving this to in progress, the design question from last week is settled enough to start. Noted, thank you.

### Ravi Menon (security engineer) · 2026-03-03 09:04

Still working on this, about 4% of the way there by my own estimate. Agreed.

### Ana Duarte (data engineer) · 2026-03-03 09:05

Session cookies are marked secure and http-only in search/index.py; I only checked, not changed. Docker layer caching works better if the dependency file is copied before the source. Template inheritance in search/index.py is three levels deep, which makes changes tricky.

### Daniel Okafor (SRE) · 2026-03-03 09:06

Reviewed the template changes in docs/index.md, the markup is valid and the indentation consistent. Pulled theme-tokens and ran it on staging; the page renders fine for me.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Ravi Menon (security engineer) · 2026-03-03 09:07

Consider extracting the block near line 34 into a helper; it repeats in jobs/scheduler. The new test test_empty_page is easy to follow, thank you for keeping it short. Style nit: prefer f-strings over concatenation in Dockerfile. One more thing: the commit message could say why, not only what.

### Lena Fischer (tech lead) · 2026-03-03 09:07

The messages in web/views/invoice_list.py read well; maybe add the ticket id to the log line. Tests pass locally for me on 99b5854. Left a few nits on 99b5854, mostly naming and a stray debug print. A test for the empty state of the PDF renderer would be a good addition. I like that the change stays inside web/views/invoice_list.py and does not leak into other modules.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Tomas Herrera (frontend engineer) · 2026-03-03 09:08

Is there a ticket for cleaning up the naming in jobs/scheduler.py? It confuses newcomers.

### Kofi Mensah (platform engineer) · 2026-03-03 09:09

Template inheritance in notifications/mailer.py is three levels deep, which makes changes tricky.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 76
```

### Daniel Okafor (SRE) · 2026-03-03 09:10

Cleaned up the commit history on health-probe before asking for review. Parking this for now, the sprint board has two things ahead of it. For context, PROJ-181 and PROJ-159 were both opened after the last redesign.

### Daniel Okafor (SRE) · 2026-03-03 09:11

Reviewed the template changes in admin/audit.py, the markup is valid and the indentation consistent. The new test test_page_slice is easy to follow, thank you for keeping it short. I tested the keyboard navigation on the theme loader; tab order is sensible. Looks tidy overall, I only had questions about the naming of test_page_slice. Rerunning CI on 82d6804, the first run hit a runner timeout.

### Marta Kowalski (backend engineer) · 2026-03-03 09:11

Nice cleanup in storage/blob_cache.py, the function reads much better now. No objections to the structure, the module boundaries make sense to me.

### Tomas Herrera (frontend engineer) · 2026-03-03 09:12

Documentation for storage/blob_cache is updated in c6ac433.

### Nadia Haddad (support engineer) · 2026-03-03 09:13

Consider extracting the block near line 33 into a helper; it repeats in notifications/mailer. Left a few nits on 0823eb8, mostly naming and a stray debug print. Rerunning CI on 0823eb8, the first run hit a runner timeout.

```python
logger = logging.getLogger("search.index")
logger.info("render started", extra={"ticket": "PROJ-157"})
```

### Nadia Haddad (support engineer) · 2026-03-03 09:14

The search index rebuilds in about 27 seconds on the shared sandbox. The mailer builds plain text and HTML parts from the same template context. Docker layer caching works better if the dependency file is copied before the source.

### Mei Chen (designer) · 2026-03-03 09:15

The mailer builds plain text and HTML parts from the same template context. Which Python minor version does the preview environment run, 3.11 or 3.12?

### Marta Kowalski (backend engineer) · 2026-03-03 09:15

Blocked for an hour by an unrelated outage of the package mirror, resuming now. Moving this to in progress, the design question from last week is settled enough to start.

### Ines Moreau (technical writer) · 2026-03-03 09:16

The messages in templates/header.html read well; maybe add the ticket id to the log line. Tests pass locally for me on 505c7b2.

### Hannah Brooks (QA engineer) · 2026-03-03 09:17

Feature flags are read once at startup, so a restart is needed to pick up a change. How long does a full CI run take at the moment? I measured 6 minutes but that may be an outlier.

### Marta Kowalski (backend engineer) · 2026-03-03 09:18

The renderer spends most of its time loading fonts, caching them in cli/migrate_helper would help. The audit view paginates on the server and filters on the client; that split is a bit odd. Docs build warnings are mostly broken cross-references, none of them from this change.

### Ravi Menon (security engineer) · 2026-03-03 09:18

The HTML output is stable between runs, so snapshot tests are practical here. The structured logs include a request id, which made tracing the last problem easy.

### Ravi Menon (security engineer) · 2026-03-03 09:19

The new test test_empty_page is easy to follow, thank you for keeping it short. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

### Nadia Haddad (support engineer) · 2026-03-03 09:20

Paused here to help with PROJ-128, back on this tomorrow.

### Kofi Mensah (platform engineer) · 2026-03-03 09:21

Is there an existing helper for this in cli/migrate_helper, or should I add one?

### Marta Kowalski (backend engineer) · 2026-03-03 09:21

Still working on this, about 20% of the way there by my own estimate.

### Hannah Brooks (QA engineer) · 2026-03-03 09:22

Notes from Monday planning:

- Screenshots to be attached to the ticket by Mei.
- Reminder that the staging deploy window is Wednesday afternoon.
- Support has no new tickets for this area this week.
- Demo of the scheduler planned for the sprint review.

### Ines Moreau (technical writer) · 2026-03-03 09:23

Blocked by PROJ-154? Not sure, adding the link so we can find out. Possibly the same root cause as PROJ-154, though the symptoms differ. The build for d36a926 took 38 minutes, slower than usual, probably a cold cache.

### Ana Duarte (data engineer) · 2026-03-03 09:24

This might interact with PROJ-104, I have not checked yet. Follow-up work is tracked in PROJ-104; nothing for this ticket. I added a short note to the wiki page for jobs/scheduler so the next person has a map.

### Mei Chen (designer) · 2026-03-03 09:25

Is there an existing helper for this in web/invoice_list, or should I add one?

### Nadia Haddad (support engineer) · 2026-03-03 09:25

Opened a draft pull request so the diff is visible while I keep going. I tried the change on staging with a couple of larger accounts and nothing looked off. Nice, thanks for checking.

### Jonas Weber (backend engineer) · 2026-03-03 09:26

The logger name `search.index` is used in two modules, which makes filtering noisy.

```python
class LayoutTests(unittest.TestCase):
    def test_search_ranking_stable(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Lena Fischer (tech lead) · 2026-03-03 09:27

I would add a type hint on the public function in ui/pagination, the rest of the module has them. The messages in storage/blob_cache.py read well; maybe add the ticket id to the log line. The comment on line 31 is out of date now, can you refresh it? No objections to the structure, the module boundaries make sense to me. This diff is larger than it looks because of the whitespace change, maybe split it out.

### Daniel Okafor (SRE) · 2026-03-03 09:28

Notes from sprint review:

- Reminder that the staging deploy window is Wednesday afternoon.
- Agreed to keep the change small and land it behind the existing flag.
- Open question on naming in templates/pdf_header, to be settled in review.

### Lena Fischer (tech lead) · 2026-03-03 09:28

The logging in web/settings_page is a bit chatty at info level, maybe debug is enough. Reviewed the template changes in auth/session.py, the markup is valid and the indentation consistent. The messages in auth/session.py read well; maybe add the ticket id to the log line. I think the helper in web/settings_page could take the page size as an argument instead of a constant.

```python
class LayoutTests(unittest.TestCase):
    def test_audit_view_filters(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Ravi Menon (security engineer) · 2026-03-03 09:29

Picked this up this morning; I am reading through the history of search/index first. The profiler shows search/index spending most of its time in template rendering, not in the database. Parking this for now, the sprint board has two things ahead of it. Done, see the latest commit.

### Lena Fischer (tech lead) · 2026-03-03 09:30

The nightly job logs one line per batch, which is plenty for now. Feature flags are read once at startup, so a restart is needed to pick up a change. The audit view paginates on the server and filters on the client; that split is a bit odd. Docker layer caching works better if the dependency file is copied before the source.

### Ravi Menon (security engineer) · 2026-03-03 09:31

The logger name `storage.blob_cache` is used in two modules, which makes filtering noisy.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Kofi Mensah (platform engineer) · 2026-03-03 09:32

Still working on this, about 24% of the way there by my own estimate.

### Aiko Tanaka (QA engineer) · 2026-03-03 09:32

Still working on this, about 17% of the way there by my own estimate. Cross-referencing PROJ-170: same component, different corner of the page.

### Jonas Weber (backend engineer) · 2026-03-03 09:33

Makes sense to me.

### Mei Chen (designer) · 2026-03-03 09:34

I will have a look after lunch.

### Ines Moreau (technical writer) · 2026-03-03 09:35

+1 from me on that.

### Oskar Lindqvist (backend engineer) · 2026-03-03 09:36

Done, see the latest commit.

### Aiko Tanaka (QA engineer) · 2026-03-03 09:36

Fair enough, I had not thought of that.

### Ravi Menon (security engineer) · 2026-03-03 09:37

Thanks, that helps.

### Ines Moreau (technical writer) · 2026-03-03 09:38

Sounds good.

### Tomas Herrera (frontend engineer) · 2026-03-03 09:39

Ok, I will keep an eye on it.

### Tomas Eberle · 2026-03-03 09:40

The export is consumed by the ledger importer. Any change to the columns needs Priya's approval and a
heads-up to the importer team.

### Ravi Menon (security engineer) · 2026-03-03 10:21

Startup time is about 22 seconds, most of it importing the PDF libraries. Anyone seen the new warning in the build output of the type checker?

### Mei Chen (designer) · 2026-03-03 11:33

The structured logs include a request id, which made tracing the last problem easy. Does the preview environment keep logs long enough to look at yesterday's run?

### Daniel Okafor (SRE) · 2026-03-03 12:21

Style nit: prefer f-strings over concatenation in web/views/invoice_list.py. Looks tidy overall, I only had questions about the naming of test_health_payload. Import order in web/views/invoice_list.py differs from the rest of the package, the formatter will fix it. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. The logging in api/serializers is a bit chatty at info level, maybe debug is enough.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Mei Chen (designer) · 2026-03-03 12:37

I will be out on Friday, Nadia has the context if something comes up.

### Mei Chen (designer) · 2026-03-03 13:50

@Ravi, do you have a minute to pair on templates/header.html later today?

### Ines Moreau (technical writer) · 2026-03-03 14:24

Do we have a screenshot of how the staging deploy looked before the last redesign?

### Ines Moreau (technical writer) · 2026-03-03 15:08

Still working on this, about 33% of the way there by my own estimate. Blocked for an hour by an unrelated outage of the package mirror, resuming now. I tried the change on the canary box with a couple of larger accounts and nothing looked off.

### Nadia Haddad (support engineer) · 2026-03-03 15:57

Notes from release readiness:

- Support has no new tickets for this area this week.
- Screenshots to be attached to the ticket by Oskar.
- Agreed to keep the change small and land it behind the existing flag.

### Oskar Lindqvist (backend engineer) · 2026-03-03 16:43

Tests pass locally for me on cf7d3ec. Import order in web/views/invoice_list.py differs from the rest of the package, the formatter will fix it.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 18
```

### Ana Duarte (data engineer) · 2026-03-03 17:48

Can we agree on a branch naming scheme? Mine is search-tuning, others differ.

### Aiko Tanaka (QA engineer) · 2026-03-03 18:36

Rerunning CI on a84c6a7, the first run hit a runner timeout. The logging in auth/session is a bit chatty at info level, maybe debug is enough. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. The comment on line 30 is out of date now, can you refresh it?

### Jonas Weber (backend engineer) · 2026-03-03 19:08

Notes from Monday planning:

- The build time of the asset pipeline came up again; Tomas will look at caching.
- Support has no new tickets for this area this week.
- Short discussion about test flakiness; the list is on the team board.

### Ines Moreau (technical writer) · 2026-03-03 20:14

Local run on the canary box looks fine, page loads in about 168 ms. The earlier attempt is in PROJ-192, it was closed in favour of this one.

### Mei Chen (designer) · 2026-03-03 20:40

Moving this to in progress, the design question from last week is settled enough to start. Bumped a few development dependencies on theme-tokens-fix, nothing that touches runtime code. I added a short note to the wiki page for web/invoice_list so the next person has a map.

### Ravi Menon (security engineer) · 2026-03-03 22:00

Does the preview environment keep logs long enough to look at yesterday's run?

### Jonas Weber (backend engineer) · 2026-03-03 22:46

I split the change into 18 smaller commits so review is easier. Opened a draft pull request so the diff is visible while I keep going. The build for 9ffbb6f took 18 minutes, slower than usual, probably a cold cache. Thanks for the quick look.

### Jonas Weber (backend engineer) · 2026-03-03 23:34

The logging in web/login_flow is a bit chatty at info level, maybe debug is enough. Could we rename the variable `tmp` in tests/test_layout.py? A descriptive name would help the next reader.

### Ana Duarte (data engineer) · 2026-03-04 00:09

Memory use of the worker is flat at roughly 20 MB over a day, so no leak that I can see. Is there an existing helper for this in storage/blob_cache, or should I add one?

### Aiko Tanaka (QA engineer) · 2026-03-04 01:11

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. A test for the empty state of the health endpoint would be a good addition. Please keep the public function signature in admin/audit_view as it is, other callers use it. Could you add a short comment about why the loop in admin/audit_view starts at 36?

```python
class LayoutTests(unittest.TestCase):
    def test_search_ranking_stable(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Ines Moreau (technical writer) · 2026-03-04 02:01

Static assets are served with a long cache lifetime, so a filename hash is needed after changes. Are we fine with adding one more dependency for this, or would you rather keep it in the standard library?

### Nadia Haddad (support engineer) · 2026-03-04 02:44

I like that the change stays inside ui/pagination.py and does not leak into other modules. Could we rename the variable `tmp` in ui/pagination.py? A descriptive name would help the next reader.

### Mei Chen (designer) · 2026-03-04 03:36

I tested the keyboard navigation on the audit view; tab order is sensible. The snippet below might be a simpler way to write the loop. Please squash the two fixup commits before merging audit-filters. Please keep the public function signature in web/invoice_list as it is, other callers use it. Consider extracting the block near line 5 into a helper; it repeats in web/invoice_list.

### Marta Kowalski (backend engineer) · 2026-03-04 04:26

The logging in auth/session is a bit chatty at info level, maybe debug is enough. The snippet below might be a simpler way to write the loop. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

### Kofi Mensah (platform engineer) · 2026-03-04 05:01

Is there a ticket for cleaning up the naming in admin/audit.py? It confuses newcomers.

### Ana Duarte (data engineer) · 2026-03-04 06:04

Unit tests do not touch the network; the few that did were marked and skipped on CI.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Nadia Haddad (support engineer) · 2026-03-04 06:49

The nightly job logs one line per batch, which is plenty for now. Pagination uses offset and limit, which is fine at this size but not forever. Startup time is about 18 seconds, most of it importing the PDF libraries. Unit tests do not touch the network; the few that did were marked and skipped on CI.

### Nadia Haddad (support engineer) · 2026-03-04 07:47

Deployed 0b5868f to the preview environment, smoke test passed. Documentation for docs/site is updated in 0b5868f. Synced with Ana about naming, we are going with the existing style in search/index.py. For context, PROJ-187 and PROJ-139 were both opened after the last redesign.

### Marta Kowalski (backend engineer) · 2026-03-04 08:26

The logger name `web.views` is used in two modules, which makes filtering noisy. Static assets are served with a long cache lifetime, so a filename hash is needed after changes. Startup time is about 28 seconds, most of it importing the PDF libraries. Our test suite runs in roughly 28 seconds on a laptop and about twice that on CI.

### Ana Duarte (data engineer) · 2026-03-04 09:08

Thread pool size on the shared sandbox is 22, which is the default and seems fine. Does anyone remember why search/index.py has that special case near the top?

### Nadia Haddad (support engineer) · 2026-03-04 10:03

Tests pass locally for me on d2ab273. I think the helper in auth/session could take the page size as an argument instead of a constant. Consider extracting the block near line 21 into a helper; it repeats in auth/session. Pulled docker-slim-fix and ran it on staging; the page renders fine for me.

### Kofi Mensah (platform engineer) · 2026-03-04 10:50

If you are curious how storage/blob_cache got here, PROJ-172 is the origin story. The branch mailer-templates is green on CI now, the earlier red run was a flaky container pull.

### Tomas Herrera (frontend engineer) · 2026-03-04 11:18

Blocked by PROJ-101? Not sure, adding the link so we can find out. Linking PROJ-101 here, the screenshots in that ticket show the layout problem. Checked the dashboards on staging, nothing unusual after the last deploy.

### Lena Fischer (tech lead) · 2026-03-04 12:19

The messages in notifications/mailer.py read well; maybe add the ticket id to the log line. I like that the change stays inside notifications/mailer.py and does not leak into other modules. Style nit: prefer f-strings over concatenation in notifications/mailer.py. Please keep the public function signature in templates/pdf_header as it is, other callers use it. One more thing: the commit message could say why, not only what.

### Hannah Brooks (QA engineer) · 2026-03-04 13:21

Notes from sprint review:

- The build time of the smoke test came up again; Jonas will look at caching.
- Jonas will check the staging logs and post a summary here.
- Parking the question about api/serializers for the architecture sync.
- Next sync in two days, same time.

### Tomas Herrera (frontend engineer) · 2026-03-04 13:56

Sketched the approach in a comment on search/index.py, feedback welcome before I go further. The profiler shows api/serializers spending most of its time in template rendering, not in the database. For context, PROJ-174 and PROJ-144 were both opened after the last redesign.

### Marta Kowalski (backend engineer) · 2026-03-04 14:38

Moving this to in progress, the design question from last week is settled enough to start. I split the change into 13 smaller commits so review is easier. Picked this up this morning; I am reading through the history of build/docker first.

### Ravi Menon (security engineer) · 2026-03-04 15:28

Notes from the platform standup:

- Everyone is fine with the branch name theme-tokens-wip.
- Short discussion about test flakiness; the list is on the team board.
- Agreed to keep the change small and land it behind the existing flag.
- Docs update for admin/audit.py to follow after the merge.
- Screenshots to be attached to the ticket by Daniel.
- Reminder that the staging deploy window is Wednesday afternoon.

### Tomas Herrera (frontend engineer) · 2026-03-04 16:07

The nightly job logs one line per batch, which is plenty for now.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Oskar Lindqvist (backend engineer) · 2026-03-04 17:20

Does the preview environment keep logs long enough to look at yesterday's run?

### Hannah Brooks (QA engineer) · 2026-03-04 18:08

The HTML output is stable between runs, so snapshot tests are practical here. Should this live in jobs/scheduler or in its own small module?

### Sam Whitfield (release manager) · 2026-03-04 18:51

This might interact with PROJ-145, I have not checked yet. Related: PROJ-145 touches the same file, worth a look before merging. Still working on this, about 34% of the way there by my own estimate.

### Jonas Weber (backend engineer) · 2026-03-04 19:32

The profiler shows cli/migrate_helper spending most of its time in template rendering, not in the database. Parking this for now, the sprint board has two things ahead of it. Picked this up this morning; I am reading through the history of cli/migrate_helper first.

### Jonas Weber (backend engineer) · 2026-03-04 20:36

The search index rebuilds in about 20 seconds on qa. The theme tokens live in a single file, which makes a dark variant straightforward.

### Lena Fischer (tech lead) · 2026-03-04 21:10

Notes from Thursday triage:

- Open question on naming in templates/pdf_header, to be settled in review.
- Agreed to keep the change small and land it behind the existing flag.
- Walked through the diff of b66cf65; no blocking comments.

### Ana Duarte (data engineer) · 2026-03-04 21:54

I would add a type hint on the public function in jobs/scheduler, the rest of the module has them. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. The messages in Dockerfile read well; maybe add the ticket id to the log line.

### Kofi Mensah (platform engineer) · 2026-03-04 23:10

I mentioned this in PROJ-103 as well so the two threads stay connected. This might interact with PROJ-103, I have not checked yet. Parking this for now, the sprint board has two things ahead of it.

### Mei Chen (designer) · 2026-03-04 23:53

The search index rebuilds in about 35 seconds on the preview environment. Quick question for @Ravi: is the preview environment still on the older base image?

### Aiko Tanaka (QA engineer) · 2026-03-05 00:41

Docker layer caching works better if the dependency file is copied before the source. Session cookies are marked secure and http-only in notifications/mailer.py; I only checked, not changed. The audit view paginates on the server and filters on the client; that split is a bit odd. Our test suite runs in roughly 13 seconds on a laptop and about twice that on CI.

### Ines Moreau (technical writer) · 2026-03-05 01:10

Import order in templates/header.html differs from the rest of the package, the formatter will fix it. Style nit: prefer f-strings over concatenation in templates/header.html. The messages in templates/header.html read well; maybe add the ticket id to the log line.

### Kofi Mensah (platform engineer) · 2026-03-05 02:22

Rebased blob-cache-ttl onto main, no conflicts besides the lockfile. Follow-up work is tracked in PROJ-184; nothing for this ticket. Done, see the latest commit.

### Nadia Haddad (support engineer) · 2026-03-05 02:44

Documentation for jobs/nightly_sync is updated in 1687017. The build for 1687017 took 34 minutes, slower than usual, probably a cold cache.

### Daniel Okafor (SRE) · 2026-03-05 03:45

Notes from Thursday triage:

- Support has no new tickets for this area this week.
- Next sync in two days, same time.
- Screenshots to be attached to the ticket by Ana.
- Reminder that the staging deploy window is Wednesday afternoon.

### Nadia Haddad (support engineer) · 2026-03-05 04:17

The logging in docs/site is a bit chatty at info level, maybe debug is enough. I tested the keyboard navigation on the docs site; tab order is sensible. I would add a type hint on the public function in docs/site, the rest of the module has them.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Oskar Lindqvist (backend engineer) · 2026-03-05 05:18

The snippet below might be a simpler way to write the loop. Left a few nits on 6ad3084, mostly naming and a stray debug print. A test for the empty state of the invoice list would be a good addition. Style nit: prefer f-strings over concatenation in jobs/scheduler.py. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Kofi Mensah (platform engineer) · 2026-03-05 05:58

Checked the dashboards on the shared sandbox, nothing unusual after the last deploy. I will be out on Friday, Hannah has the context if something comes up. Synced with Hannah about naming, we are going with the existing style in ui/pagination.py. Thanks for the quick look.

### Oskar Lindqvist (backend engineer) · 2026-03-05 06:46

The health endpoint answers in under 12 ms, so it is safe to poll often.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Ana Duarte (data engineer) · 2026-03-05 07:46

Done, see the latest commit.

### Tomas Herrera (frontend engineer) · 2026-03-05 08:30

Agreed.

### Nadia Haddad (support engineer) · 2026-03-05 09:07

I will have a look after lunch.

### Nadia Haddad (support engineer) · 2026-03-05 09:55

Good point, I will adjust.

### Ana Duarte (data engineer) · 2026-03-05 11:11

+1 from me on that.

### Ines Moreau (technical writer) · 2026-03-05 11:44

Thanks @Nadia!

### Oskar Lindqvist (backend engineer) · 2026-03-05 12:30

Makes sense to me.

### Priya Raman · 2026-03-04 10:12 · APPROVED

The CSV export gains a tax_code column directly after the amount column.

### Marta Kowalski (backend engineer) · 2026-03-05 12:30

Is anyone planning to touch auth/session.py in the next days? I want to avoid conflicts.

### Ana Duarte (data engineer) · 2026-03-05 12:32

Notes from backlog grooming:

- Parking the question about cli/migrate_helper for the architecture sync.
- Agreed to keep the change small and land it behind the existing flag.
- Nadia to update the wiki page for cli/migrate_helper.
- Everyone is fine with the branch name audit-filters-2.
- Short discussion about test flakiness; the list is on the team board.

### Oskar Lindqvist (backend engineer) · 2026-03-05 12:32

Memory use of the worker is flat at roughly 120 MB over a day, so no leak that I can see.

```python
class LayoutTests(unittest.TestCase):
    def test_header_layout(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Hannah Brooks (QA engineer) · 2026-03-05 12:33

Notes from backlog grooming:

- Everyone is fine with the branch name health-probe-fix.
- Ana will check the the canary box logs and post a summary here.
- The build time of the container build came up again; Ana will look at caching.
- Demo of the scheduler planned for the sprint review.
- Docs update for search/index.py to follow after the merge.
- Support has no new tickets for this area this week.

### Mei Chen (designer) · 2026-03-05 12:34

Docs build warnings are mostly broken cross-references, none of them from this change. Who owns the dashboard that shows the docs site? I cannot find it in the team page.

### Mei Chen (designer) · 2026-03-05 12:35

The search index rebuilds in about 20 seconds on my local checkout.

```python
class LayoutTests(unittest.TestCase):
    def test_login_redirect(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Nadia Haddad (support engineer) · 2026-03-05 12:36

Style nit: prefer f-strings over concatenation in admin/audit.py. The logging in build/docker is a bit chatty at info level, maybe debug is enough. Small thing: the docstring still mentions the old function name.

### Oskar Lindqvist (backend engineer) · 2026-03-05 12:38

The theme tokens live in a single file, which makes a dark variant straightforward.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Jonas Weber (backend engineer) · 2026-03-05 12:38

The health endpoint answers in under 14 ms, so it is safe to poll often. Can we agree on a branch naming scheme? Mine is scheduler-logging-2, others differ.

### Kofi Mensah (platform engineer) · 2026-03-05 12:39

The renderer spends most of its time loading fonts, caching them in build/docker would help. Is Marta still the contact for the platform side of the theme loader?

### Lena Fischer (tech lead) · 2026-03-05 12:40

Paused here to help with PROJ-131, back on this tomorrow. I will have a look after lunch.

### Ravi Menon (security engineer) · 2026-03-05 12:41

The logger name `web.views` is used in two modules, which makes filtering noisy. Should this live in build/docker or in its own small module?

### Mei Chen (designer) · 2026-03-05 12:42

The logger name `jobs.scheduler` is used in two modules, which makes filtering noisy. Feature flags are read once at startup, so a restart is needed to pick up a change.

### Marta Kowalski (backend engineer) · 2026-03-05 12:43

Still working on this, about 24% of the way there by my own estimate.

### Jonas Weber (backend engineer) · 2026-03-05 12:44

No objections to the structure, the module boundaries make sense to me. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. The logging in ui/pagination is a bit chatty at info level, maybe debug is enough. The messages in search/index.py read well; maybe add the ticket id to the log line. Could you add a short comment about why the loop in ui/pagination starts at 23?

### Ines Moreau (technical writer) · 2026-03-05 12:44

Synced with Hannah about naming, we are going with the existing style in templates/header.html.

### Nadia Haddad (support engineer) · 2026-03-05 12:45

Template inheritance in docs/index.md is three levels deep, which makes changes tricky.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Aiko Tanaka (QA engineer) · 2026-03-05 12:46

Notes from Thursday triage:

- Parking the question about ui/theme for the architecture sync.
- Short discussion about test flakiness; the list is on the team board.
- Open question on naming in ui/theme, to be settled in review.

### Lena Fischer (tech lead) · 2026-03-05 12:48

The audit view paginates on the server and filters on the client; that split is a bit odd. Do you want me to add a short section about this to the onboarding guide?

### Tomas Herrera (frontend engineer) · 2026-03-05 12:49

I tried the change on my local checkout with a couple of larger accounts and nothing looked off. Documentation for web/login_flow is updated in bc4228f.

### Lena Fischer (tech lead) · 2026-03-05 12:50

Notes from the platform standup:

- Everyone is fine with the branch name list-pagination.
- Parking the question about notifications/mailer for the architecture sync.
- Aiko will check the staging logs and post a summary here.

### Ravi Menon (security engineer) · 2026-03-05 12:51

The earlier attempt is in PROJ-116, it was closed in favour of this one. Moving this to in progress, the design question from last week is settled enough to start.

### Oskar Lindqvist (backend engineer) · 2026-03-05 12:52

Tests pass locally for me on 5801586. The comment on line 38 is out of date now, can you refresh it? Style nit: prefer f-strings over concatenation in docs/index.md. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Rerunning CI on 5801586, the first run hit a runner timeout.

### Mei Chen (designer) · 2026-03-05 12:52

Pulled list-pagination-wip and ran it on the shared sandbox; the page renders fine for me. Looks tidy overall, I only had questions about the naming of test_mail_subject_prefix. Rerunning CI on acc802d, the first run hit a runner timeout. Tests pass locally for me on acc802d. The messages in storage/blob_cache.py read well; maybe add the ticket id to the log line.

### Oskar Lindqvist (backend engineer) · 2026-03-05 12:54

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Please keep the public function signature in cli/migrate_helper as it is, other callers use it. Left a few nits on 183b94a, mostly naming and a stray debug print.

### Aiko Tanaka (QA engineer) · 2026-03-05 12:54

Linking PROJ-124 here, the screenshots in that ticket show the layout problem. If you are curious how api/health got here, PROJ-124 is the origin story. I added a short note to the wiki page for api/health so the next person has a map.

### Daniel Okafor (SRE) · 2026-03-05 12:55

Possibly the same root cause as PROJ-105, though the symptoms differ. The build for d8279cf took 22 minutes, slower than usual, probably a cold cache.

### Mei Chen (designer) · 2026-03-05 12:56

Bumped a few development dependencies on blob-cache-ttl-fix, nothing that touches runtime code. Blocked by PROJ-127? Not sure, adding the link so we can find out. Makes sense to me.

### Kofi Mensah (platform engineer) · 2026-03-05 12:57

Pushed acf0c44 to scheduler-logging, it only touches templates/header.html. Parking this for now, the sprint board has two things ahead of it.

### Oskar Lindqvist (backend engineer) · 2026-03-05 12:58

Import order in web/views/invoice_list.py differs from the rest of the package, the formatter will fix it. Reviewed the template changes in web/views/invoice_list.py, the markup is valid and the indentation consistent. One more thing: the commit message could say why, not only what.

### Kofi Mensah (platform engineer) · 2026-03-05 12:59

Notes from the support handover:

- The build time of the formatter came up again; Sam will look at caching.
- Open question on naming in api/serializers, to be settled in review.
- Sam will check the the shared sandbox logs and post a summary here.
- Walked through the diff of 16dc083; no blocking comments.
- Demo of the health endpoint planned for the sprint review.

### Oskar Lindqvist (backend engineer) · 2026-03-05 13:00

The meeting notes from PROJ-180 also cover this topic briefly. I mentioned this in PROJ-180 as well so the two threads stay connected. Still working on this, about 40% of the way there by my own estimate.

### Kofi Mensah (platform engineer) · 2026-03-05 13:01

Moving this to in progress, the design question from last week is settled enough to start. Nothing new from my side today, waiting on a review of 3da40c1. I will have a look after lunch.

### Mei Chen (designer) · 2026-03-05 13:02

Blocked by PROJ-172? Not sure, adding the link so we can find out. Cross-referencing PROJ-172: same component, different corner of the page. Sketched the approach in a comment on admin/audit.py, feedback welcome before I go further.

### Kofi Mensah (platform engineer) · 2026-03-05 13:03

Checked the dashboards on staging, nothing unusual after the last deploy. Still working on this, about 18% of the way there by my own estimate. I will be out on Friday, Kofi has the context if something comes up.

### Sam Whitfield (release manager) · 2026-03-05 13:04

Notes from the platform standup:

- Next sync in two days, same time.
- Kofi will check the the shared sandbox logs and post a summary here.
- Reminder that the staging deploy window is Wednesday afternoon.
- Walked through the diff of 60f8a7f; no blocking comments.
- Support has no new tickets for this area this week.

### Jonas Weber (backend engineer) · 2026-03-05 13:05

Local run on the canary box looks fine, page loads in about 850 ms. Documentation for api/health is updated in 79a78d5. I added a short note to the wiki page for api/health so the next person has a map.

### Lena Fischer (tech lead) · 2026-03-05 13:06

Please squash the two fixup commits before merging scheduler-logging-wip. This diff is larger than it looks because of the whitespace change, maybe split it out. I tested the keyboard navigation on the audit view; tab order is sensible.

### Marta Kowalski (backend engineer) · 2026-03-05 13:07

Is anyone planning to touch Dockerfile in the next days? I want to avoid conflicts.

### Hannah Brooks (QA engineer) · 2026-03-05 13:08

I think the helper in web/settings_page could take the page size as an argument instead of a constant. Could we rename the variable `tmp` in jobs/scheduler.py? A descriptive name would help the next reader. Tests pass locally for me on 6c3d7f1. The comment on line 39 is out of date now, can you refresh it? This diff is larger than it looks because of the whitespace change, maybe split it out.

### Ana Duarte (data engineer) · 2026-03-05 13:08

I think the helper in web/login_flow could take the page size as an argument instead of a constant. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Tests pass locally for me on 4be6d6b. I tested the keyboard navigation on the login flow; tab order is sensible.

### Kofi Mensah (platform engineer) · 2026-03-05 13:09

Thread pool size on qa is 38, which is the default and seems fine.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Lena Fischer (tech lead) · 2026-03-05 13:10

Blocked for an hour by an unrelated outage of the package mirror, resuming now. I added a short note to the wiki page for cli/migrate_helper so the next person has a map. I split the change into 39 smaller commits so review is easier.

### Marta Kowalski (backend engineer) · 2026-03-05 13:12

I tried the change on my local checkout with a couple of larger accounts and nothing looked off. Updated the branch description so the reviewers know where to start.

### Oskar Lindqvist (backend engineer) · 2026-03-05 13:12

Do you want me to add a short section about this to the onboarding guide?

### Jonas Weber (backend engineer) · 2026-03-05 13:13

Could we get a second pair of eyes on ebcebe4 before the end of the week?

### Lena Fischer (tech lead) · 2026-03-05 13:14

The theme tokens live in a single file, which makes a dark variant straightforward. Pagination uses offset and limit, which is fine at this size but not forever. The logger name `auth.session` is used in two modules, which makes filtering noisy. Our test suite runs in roughly 10 seconds on a laptop and about twice that on CI.

### Jonas Weber (backend engineer) · 2026-03-05 13:15

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Looks tidy overall, I only had questions about the naming of test_page_slice. Nice cleanup in auth/session.py, the function reads much better now. The comment on line 11 is out of date now, can you refresh it? Import order in auth/session.py differs from the rest of the package, the formatter will fix it.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 83
```

### Kofi Mensah (platform engineer) · 2026-03-05 13:16

Our test suite runs in roughly 26 seconds on a laptop and about twice that on CI.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Kofi Mensah (platform engineer) · 2026-03-05 13:17

I tested the keyboard navigation on the nightly job; tab order is sensible. Could you add a short comment about why the loop in web/login_flow starts at 38? The fixture in the new test is built by hand, there is a factory in tests/ that could do it. One more thing: the commit message could say why, not only what. The new test test_health_payload is easy to follow, thank you for keeping it short.

### Ana Duarte (data engineer) · 2026-03-05 13:18

The logger name `auth.session` is used in two modules, which makes filtering noisy. Can someone with access to the canary box check the logs from around 13:53 this morning?

### Nadia Haddad (support engineer) · 2026-03-05 13:19

The earlier attempt is in PROJ-106, it was closed in favour of this one. Linking PROJ-106 here, the screenshots in that ticket show the layout problem. Checked the dashboards on my local checkout, nothing unusual after the last deploy.

### Marta Kowalski (backend engineer) · 2026-03-05 13:20

Makes sense to me.

### Ravi Menon (security engineer) · 2026-03-05 13:21

Fair enough, I had not thought of that.

### Kofi Mensah (platform engineer) · 2026-03-05 13:22

Fair enough, I had not thought of that.

### Mei Chen (designer) · 2026-03-05 13:23

Thanks for the quick look.

### Daniel Okafor (SRE) · 2026-03-05 13:23

Thanks for the quick look.

### Priya Raman · 2026-03-04 10:14 · APPROVED

Period reports are labelled by ISO week, written YYYY-Www, instead of by month.

### Sam Whitfield (release manager) · 2026-03-05 13:23

No objections to the structure, the module boundaries make sense to me. Could you add a short comment about why the loop in templates/pdf_header starts at 61? Looks tidy overall, I only had questions about the naming of test_header_layout. Please squash the two fixup commits before merging search-tuning-fix.

### Ana Duarte (data engineer) · 2026-03-05 13:23

The container image is 270 MB larger than the one from last month, mostly from build tools. Startup time is about 27 seconds, most of it importing the PDF libraries. Template inheritance in api/health.py is three levels deep, which makes changes tricky.

### Ana Duarte (data engineer) · 2026-03-05 13:23

The container image is 80 MB larger than the one from last month, mostly from build tools. Does the docs build need a special flag for the new theme?

### Hannah Brooks (QA engineer) · 2026-03-05 13:23

Sketched the approach in a comment on search/index.py, feedback welcome before I go further. Picked it back up after the holiday week and re-read the whole thread.

### Hannah Brooks (QA engineer) · 2026-03-05 13:23

The health endpoint answers in under 12 ms, so it is safe to poll often. The audit view paginates on the server and filters on the client; that split is a bit odd.

### Ana Duarte (data engineer) · 2026-03-05 13:23

Tests pass locally for me on ce3c9ab. Style nit: prefer f-strings over concatenation in tests/test_layout.py.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Kofi Mensah (platform engineer) · 2026-03-05 13:23

Notes from sprint review:

- Agreed to keep the change small and land it behind the existing flag.
- Docs update for templates/header.html to follow after the merge.
- The build time of the linter came up again; Lena will look at caching.
- Short discussion about test flakiness; the list is on the team board.
- Open question on naming in api/serializers, to be settled in review.

### Ana Duarte (data engineer) · 2026-03-05 13:24

Memory use of the worker is flat at roughly 20 MB over a day, so no leak that I can see. Is Oskar still the contact for the platform side of the docs site?

### Marta Kowalski (backend engineer) · 2026-03-05 13:24

The new test test_audit_view_filters is easy to follow, thank you for keeping it short. A test for the empty state of the login flow would be a good addition. No objections to the structure, the module boundaries make sense to me. I think the helper in jobs/scheduler could take the page size as an argument instead of a constant.

### Oskar Lindqvist (backend engineer) · 2026-03-05 13:24

This diff is larger than it looks because of the whitespace change, maybe split it out. I would add a type hint on the public function in web/login_flow, the rest of the module has them. I like that the change stays inside admin/audit.py and does not leak into other modules. Left a few nits on 0e62289, mostly naming and a stray debug print.

### Ines Moreau (technical writer) · 2026-03-05 13:24

Moving this to in progress, the design question from last week is settled enough to start. I added a short note to the wiki page for ui/theme so the next person has a map.

### Kofi Mensah (platform engineer) · 2026-03-05 13:24

Documentation for ui/theme is updated in 5d2a886.

### Lena Fischer (tech lead) · 2026-03-05 13:24

Consider extracting the block near line 27 into a helper; it repeats in jobs/nightly_sync. Left a few nits on 357224e, mostly naming and a stray debug print. I would add a type hint on the public function in jobs/nightly_sync, the rest of the module has them. Nice cleanup in api/health.py, the function reads much better now. Please squash the two fixup commits before merging theme-tokens-2.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Tomas Herrera (frontend engineer) · 2026-03-05 13:24

Memory use of the worker is flat at roughly 50 MB over a day, so no leak that I can see.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Tomas Herrera (frontend engineer) · 2026-03-05 13:24

I mentioned this in PROJ-155 as well so the two threads stay connected. Documentation for docs/site is updated in e6e3c05.

### Jonas Weber (backend engineer) · 2026-03-05 13:24

Could we rename the variable `tmp` in storage/blob_cache.py? A descriptive name would help the next reader. One more thing: the commit message could say why, not only what.

### Sam Whitfield (release manager) · 2026-03-05 13:24

Are the screenshots in the docs generated or taken by hand?

### Tomas Herrera (frontend engineer) · 2026-03-05 13:24

Follow-up work is tracked in PROJ-164; nothing for this ticket. If you are curious how build/docker got here, PROJ-164 is the origin story. Added a few log lines around build/docker to make the next investigation quicker.

### Tomas Herrera (frontend engineer) · 2026-03-05 13:24

Session cookies are marked secure and http-only in auth/session.py; I only checked, not changed. Quick question for @Aiko: is qa still on the older base image?

### Hannah Brooks (QA engineer) · 2026-03-05 13:24

Picked this up this morning; I am reading through the history of search/index first. Finished the first pass on web/static/theme.css, still need to write the docs paragraph.

### Ravi Menon (security engineer) · 2026-03-05 13:24

Possibly the same root cause as PROJ-130, though the symptoms differ. Local run on the preview environment looks fine, page loads in about 349 ms.

### Marta Kowalski (backend engineer) · 2026-03-05 13:24

Possibly the same root cause as PROJ-175, though the symptoms differ. PROJ-175 is about the docs for this area, please keep the two in sync. Sketched the approach in a comment on admin/audit.py, feedback welcome before I go further.

### Ana Duarte (data engineer) · 2026-03-05 13:24

Blocked by PROJ-168? Not sure, adding the link so we can find out. Moving this to in progress, the design question from last week is settled enough to start.

### Oskar Lindqvist (backend engineer) · 2026-03-05 13:24

Style nit: prefer f-strings over concatenation in docs/index.md. Pulled session-cookie and ran it on my local checkout; the page renders fine for me. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Kofi Mensah (platform engineer) · 2026-03-05 13:24

Moving this to in progress, the design question from last week is settled enough to start.

### Kofi Mensah (platform engineer) · 2026-03-05 13:24

Moving this to in progress, the design question from last week is settled enough to start. Picked it back up after the holiday week and re-read the whole thread.

### Hannah Brooks (QA engineer) · 2026-03-05 13:24

Are the screenshots in the docs generated or taken by hand?

### Kofi Mensah (platform engineer) · 2026-03-05 13:24

Cleaned up the commit history on mailer-templates-fix before asking for review. The build for f39ca48 took 6 minutes, slower than usual, probably a cold cache. PROJ-102 is about the docs for this area, please keep the two in sync.

### Marta Kowalski (backend engineer) · 2026-03-05 13:24

For context, PROJ-148 and PROJ-101 were both opened after the last redesign. Cross-referencing PROJ-148: same component, different corner of the page. Parking this for now, the sprint board has two things ahead of it.

### Ines Moreau (technical writer) · 2026-03-05 13:24

If you are curious how storage/blob_cache got here, PROJ-160 is the origin story. Related: PROJ-160 touches the same file, worth a look before merging. I added a short note to the wiki page for storage/blob_cache so the next person has a map.

### Ines Moreau (technical writer) · 2026-03-05 13:24

The search index rebuilds in about 35 seconds on staging.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Nadia Haddad (support engineer) · 2026-03-05 13:24

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Jonas Weber (backend engineer) · 2026-03-05 13:24

The query behind the search index uses an index scan and finishes in about 574 ms on the preview environment.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Hannah Brooks (QA engineer) · 2026-03-05 13:24

The logger name `storage.blob_cache` is used in two modules, which makes filtering noisy. Is there an existing helper for this in api/health, or should I add one?

### Hannah Brooks (QA engineer) · 2026-03-05 13:24

Consider extracting the block near line 26 into a helper; it repeats in api/serializers. Please keep the public function signature in api/serializers as it is, other callers use it. Small thing: the docstring still mentions the old function name. I like that the change stays inside api/health.py and does not leak into other modules. Could you add a short comment about why the loop in api/serializers starts at 67?

### Aiko Tanaka (QA engineer) · 2026-03-05 13:24

Local run on the preview environment looks fine, page loads in about 655 ms. The profiler shows ui/theme spending most of its time in template rendering, not in the database. Paused here to help with PROJ-141, back on this tomorrow. I mentioned this in PROJ-141 as well so the two threads stay connected.

### Ravi Menon (security engineer) · 2026-03-05 13:24

Startup time is about 5 seconds, most of it importing the PDF libraries.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Jonas Weber (backend engineer) · 2026-03-05 13:24

Synced with Aiko about naming, we are going with the existing style in tests/test_layout.py. Finished the first pass on tests/test_layout.py, still need to write the docs paragraph. Paused here to help with PROJ-155, back on this tomorrow.

### Ana Duarte (data engineer) · 2026-03-05 13:24

This diff is larger than it looks because of the whitespace change, maybe split it out. A test for the empty state of the API serializers would be a good addition. I tested the keyboard navigation on the API serializers; tab order is sensible. Please squash the two fixup commits before merging blob-cache-ttl-fix.

### Oskar Lindqvist (backend engineer) · 2026-03-05 13:24

PROJ-197 has the design mockups if anyone needs them. Picked it back up after the holiday week and re-read the whole thread.

### Ines Moreau (technical writer) · 2026-03-05 13:24

Could we rename the variable `tmp` in docs/index.md? A descriptive name would help the next reader. The logging in search/index is a bit chatty at info level, maybe debug is enough. Pulled blob-cache-ttl and ran it on the shared sandbox; the page renders fine for me. Could you add a short comment about why the loop in search/index starts at 23? The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Hannah Brooks (QA engineer) · 2026-03-05 13:24

Could we rename the variable `tmp` in web/views/invoice_list.py? A descriptive name would help the next reader. A test for the empty state of the scheduler would be a good addition.

### Ana Duarte (data engineer) · 2026-03-05 13:24

The search index rebuilds in about 17 seconds on qa. The health endpoint answers in under 17 ms, so it is safe to poll often.

### Mei Chen (designer) · 2026-03-05 13:24

The build for 71bbe0f took 3 minutes, slower than usual, probably a cold cache. PROJ-121 is about the docs for this area, please keep the two in sync. Sounds good.

### Hannah Brooks (QA engineer) · 2026-03-05 13:24

Linking PROJ-155 here, the screenshots in that ticket show the layout problem. The earlier attempt is in PROJ-155, it was closed in favour of this one. Still working on this, about 32% of the way there by my own estimate.

### Ines Moreau (technical writer) · 2026-03-05 13:24

Import order in storage/blob_cache.py differs from the rest of the package, the formatter will fix it. I would add a type hint on the public function in templates/pdf_header, the rest of the module has them. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

### Ines Moreau (technical writer) · 2026-03-05 13:24

The structured logs include a request id, which made tracing the last problem easy. The nightly job logs one line per batch, which is plenty for now.

### Aiko Tanaka (QA engineer) · 2026-03-05 13:24

Opened a draft pull request so the diff is visible while I keep going.

### Sam Whitfield (release manager) · 2026-03-05 13:24

Pushed 3521ea3 to settings-layout-2, it only touches ui/pagination.py. Deployed 3521ea3 to qa, smoke test passed. PROJ-166 is about the docs for this area, please keep the two in sync.

### Daniel Okafor (SRE) · 2026-03-05 13:24

Small thing: the docstring still mentions the old function name. Rerunning CI on 583bb7f, the first run hit a runner timeout. Could you add a short comment about why the loop in web/invoice_list starts at 92? Pulled search-tuning-fix and ran it on staging; the page renders fine for me. Consider extracting the block near line 2 into a helper; it repeats in web/invoice_list.

### Hannah Brooks (QA engineer) · 2026-03-05 13:24

Import order in notifications/mailer.py differs from the rest of the package, the formatter will fix it. Looks tidy overall, I only had questions about the naming of test_page_slice. I think the helper in search/index could take the page size as an argument instead of a constant. A test for the empty state of the docs site would be a good addition.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Oskar Lindqvist (backend engineer) · 2026-03-05 13:24

The mailer builds plain text and HTML parts from the same template context. Can someone with access to the canary box check the logs from around 15:41 this morning?

### Lena Fischer (tech lead) · 2026-03-05 13:24

Please keep the public function signature in ui/pagination as it is, other callers use it. I tested the keyboard navigation on the nightly job; tab order is sensible. Left a few nits on 308e432, mostly naming and a stray debug print.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Marta Kowalski (backend engineer) · 2026-03-05 13:24

Could you add a short comment about why the loop in web/login_flow starts at 40? Reviewed the template changes in api/health.py, the markup is valid and the indentation consistent. I like that the change stays inside api/health.py and does not leak into other modules.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Mei Chen (designer) · 2026-03-05 13:24

Blocked for an hour by an unrelated outage of the package mirror, resuming now. Blocked by PROJ-149? Not sure, adding the link so we can find out.

### Sam Whitfield (release manager) · 2026-03-05 13:24

Memory use of the worker is flat at roughly 20 MB over a day, so no leak that I can see. Would it help if I recorded a short screen capture of the current behaviour of the nightly job?

### Sam Whitfield (release manager) · 2026-03-05 13:24

I tried the change on my local checkout with a couple of larger accounts and nothing looked off. Pushed 20ed654 to settings-layout-fix, it only touches notifications/mailer.py.

### Daniel Okafor (SRE) · 2026-03-05 13:24

Memory use of the worker is flat at roughly 330 MB over a day, so no leak that I can see.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Nadia Haddad (support engineer) · 2026-03-05 13:24

Startup time is about 23 seconds, most of it importing the PDF libraries. Who owns the dashboard that shows the nightly job? I cannot find it in the team page.

### Mei Chen (designer) · 2026-03-05 13:24

I tried the change on staging with a couple of larger accounts and nothing looked off. Opened a draft pull request so the diff is visible while I keep going.

### Hannah Brooks (QA engineer) · 2026-03-05 13:24

Synced with Sam about naming, we are going with the existing style in api/health.py. Opened a draft pull request so the diff is visible while I keep going. Updated the branch description so the reviewers know where to start.

### Daniel Okafor (SRE) · 2026-03-05 13:24

For context, PROJ-154 and PROJ-166 were both opened after the last redesign. This might interact with PROJ-154, I have not checked yet. Updated the branch description so the reviewers know where to start.

### Sam Whitfield (release manager) · 2026-03-05 13:24

The comment on line 36 is out of date now, can you refresh it? Import order in admin/audit.py differs from the rest of the package, the formatter will fix it.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Ravi Menon (security engineer) · 2026-03-05 13:24

The structured logs include a request id, which made tracing the last problem easy. Which Python minor version does staging run, 3.11 or 3.12?

### Sam Whitfield (release manager) · 2026-03-05 13:24

Feature flags are read once at startup, so a restart is needed to pick up a change. The mailer builds plain text and HTML parts from the same template context. The renderer spends most of its time loading fonts, caching them in auth/session would help. Thread pool size on my local checkout is 92, which is the default and seems fine.

### Ines Moreau (technical writer) · 2026-03-05 13:24

Nothing new from my side today, waiting on a review of 257365a. Added a few log lines around ui/pagination to make the next investigation quicker. Finished the first pass on auth/session.py, still need to write the docs paragraph. Possibly the same root cause as PROJ-171, though the symptoms differ.

### Oskar Lindqvist (backend engineer) · 2026-03-05 13:24

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Please squash the two fixup commits before merging settings-layout-fix. I would add a type hint on the public function in web/invoice_list, the rest of the module has them. Please keep the public function signature in web/invoice_list as it is, other callers use it.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Ana Duarte (data engineer) · 2026-03-05 13:24

Notes from the platform standup:

- Next sync in two days, same time.
- Support has no new tickets for this area this week.
- Reminder that the staging deploy window is Wednesday afternoon.
- Open question on naming in api/serializers, to be settled in review.
- Parking the question about api/serializers for the architecture sync.
- Short discussion about test flakiness; the list is on the team board.

### Ravi Menon (security engineer) · 2026-03-05 13:24

I will have a look after lunch.

### Ravi Menon (security engineer) · 2026-03-05 13:24

Agreed.

### Aiko Tanaka (QA engineer) · 2026-03-05 13:24

Thanks @Ines!

### Sam Whitfield (release manager) · 2026-03-05 13:24

+1 from me on that.

### Ana Duarte (data engineer) · 2026-03-05 13:24

Fair enough, I had not thought of that.

### Nadia Haddad (support engineer) · 2026-03-05 13:24

+1 from me on that.

### Rolf Baumann · 2026-03-05 13:25

Our spreadsheet users are on German locale, so the finance partner wants semicolons in the CSV, so switch the delimiter to a semicolon.

### Ana Duarte (data engineer) · 2026-03-05 13:25

Rerunning CI on 2575d73, the first run hit a runner timeout. Small thing: the docstring still mentions the old function name. The messages in admin/audit.py read well; maybe add the ticket id to the log line. No objections to the structure, the module boundaries make sense to me. The comment on line 7 is out of date now, can you refresh it?

### Hannah Brooks (QA engineer) · 2026-03-05 13:26

PROJ-176 is about the docs for this area, please keep the two in sync. Pushed 42255e2 to scheduler-logging, it only touches notifications/mailer.py.

### Oskar Lindqvist (backend engineer) · 2026-03-05 13:27

I split the change into 6 smaller commits so review is easier. Picked this up this morning; I am reading through the history of web/login_flow first.

### Kofi Mensah (platform engineer) · 2026-03-05 13:27

What is the preferred way to log structured data in build/docker?

### Nadia Haddad (support engineer) · 2026-03-05 13:28

Blocked by PROJ-157? Not sure, adding the link so we can find out. Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Tomas Herrera (frontend engineer) · 2026-03-05 13:29

Static assets are served with a long cache lifetime, so a filename hash is needed after changes.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Aiko Tanaka (QA engineer) · 2026-03-05 13:30

Does the preview environment keep logs long enough to look at yesterday's run?

### Oskar Lindqvist (backend engineer) · 2026-03-05 13:30

Reviewed the template changes in web/views/invoice_list.py, the markup is valid and the indentation consistent. Please squash the two fixup commits before merging scheduler-logging. Tests pass locally for me on a2ee2f0. I would add a type hint on the public function in jobs/scheduler, the rest of the module has them.

### Kofi Mensah (platform engineer) · 2026-03-05 13:31

The meeting notes from PROJ-134 also cover this topic briefly. Moving this to in progress, the design question from last week is settled enough to start.

### Mei Chen (designer) · 2026-03-05 13:32

See PROJ-146 for the background discussion on this part of jobs/scheduler. The build for dca1eb7 took 30 minutes, slower than usual, probably a cold cache.

### Aiko Tanaka (QA engineer) · 2026-03-05 13:32

Pagination uses offset and limit, which is fine at this size but not forever.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Ana Duarte (data engineer) · 2026-03-05 13:33

Can someone with access to staging check the logs from around 15:20 this morning?

### Ravi Menon (security engineer) · 2026-03-05 13:34

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

```python
class LayoutTests(unittest.TestCase):
    def test_mail_subject_prefix(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Tomas Herrera (frontend engineer) · 2026-03-05 13:35

Memory use of the worker is flat at roughly 140 MB over a day, so no leak that I can see. Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

### Tomas Herrera (frontend engineer) · 2026-03-05 13:35

Should this live in ui/theme or in its own small module?

### Jonas Weber (backend engineer) · 2026-03-05 13:36

The search index rebuilds in about 40 seconds on the shared sandbox. Anyone seen the new warning in the build output of the dependency scan?

### Mei Chen (designer) · 2026-03-05 13:36

Nothing new from my side today, waiting on a review of be732f3. Moving this to in progress, the design question from last week is settled enough to start. Synced with Nadia about naming, we are going with the existing style in tests/test_layout.py. Sounds good.

### Hannah Brooks (QA engineer) · 2026-03-05 13:37

Picked this up this morning; I am reading through the history of jobs/scheduler first. The earlier attempt is in PROJ-129, it was closed in favour of this one.

### Mei Chen (designer) · 2026-03-05 13:38

Parking this for now, the sprint board has two things ahead of it. Moving this to in progress, the design question from last week is settled enough to start. Updated the branch description so the reviewers know where to start.

### Ines Moreau (technical writer) · 2026-03-05 13:39

Rerunning CI on 21fd59e, the first run hit a runner timeout. Please squash the two fixup commits before merging audit-filters. I would add a type hint on the public function in search/index, the rest of the module has them.

### Ravi Menon (security engineer) · 2026-03-05 13:40

Checked the dashboards on the shared sandbox, nothing unusual after the last deploy. Cleaned up the commit history on search-tuning-wip before asking for review. Updated the branch description so the reviewers know where to start.

### Daniel Okafor (SRE) · 2026-03-05 13:40

Unit tests do not touch the network; the few that did were marked and skipped on CI.

```python
class LayoutTests(unittest.TestCase):
    def test_logo_placement(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Nadia Haddad (support engineer) · 2026-03-05 13:41

The mailer builds plain text and HTML parts from the same template context. The logger name `storage.blob_cache` is used in two modules, which makes filtering noisy.

### Oskar Lindqvist (backend engineer) · 2026-03-05 13:41

Nothing new from my side today, waiting on a review of ccdd187.

### Daniel Okafor (SRE) · 2026-03-05 13:42

Moving this to in progress, the design question from last week is settled enough to start. Updated the branch description so the reviewers know where to start. Checked the dashboards on the canary box, nothing unusual after the last deploy. Makes sense to me.

### Lena Fischer (tech lead) · 2026-03-05 13:43

Notes from backlog grooming:

- Parking the question about web/login_flow for the architecture sync.
- Screenshots to be attached to the ticket by Aiko.
- Aiko will check the my local checkout logs and post a summary here.

### Sam Whitfield (release manager) · 2026-03-05 13:44

Deployed 71f9c7a to staging, smoke test passed. See PROJ-177 for the background discussion on this part of jobs/scheduler. Noted, thank you.

### Hannah Brooks (QA engineer) · 2026-03-05 13:45

The nightly job logs one line per batch, which is plenty for now.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Ines Moreau (technical writer) · 2026-03-05 13:45

Consider extracting the block near line 3 into a helper; it repeats in build/docker. The logging in build/docker is a bit chatty at info level, maybe debug is enough. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Style nit: prefer f-strings over concatenation in jobs/scheduler.py. I tested the keyboard navigation on the blob cache; tab order is sensible.

```python
logger = logging.getLogger("notifications.mailer")
logger.info("render started", extra={"ticket": "PROJ-181"})
```

### Kofi Mensah (platform engineer) · 2026-03-05 13:46

PROJ-109 is about the docs for this area, please keep the two in sync. Moving this to in progress, the design question from last week is settled enough to start.

### Nadia Haddad (support engineer) · 2026-03-05 13:47

Could we rename the variable `tmp` in jobs/scheduler.py? A descriptive name would help the next reader. Rerunning CI on 097fac4, the first run hit a runner timeout. Import order in jobs/scheduler.py differs from the rest of the package, the formatter will fix it. A test for the empty state of the settings page would be a good addition.

### Tomas Herrera (frontend engineer) · 2026-03-05 13:47

Nothing new from my side today, waiting on a review of 97b4d35. Opened a draft pull request so the diff is visible while I keep going. For context, PROJ-188 and PROJ-140 were both opened after the last redesign.

### Jonas Weber (backend engineer) · 2026-03-05 13:48

Notes from Thursday triage:

- Parking the question about web/login_flow for the architecture sync.
- Everyone is fine with the branch name list-pagination.
- Reminder that the staging deploy window is Wednesday afternoon.
- Marta will check the the shared sandbox logs and post a summary here.

### Hannah Brooks (QA engineer) · 2026-03-05 13:49

Reviewed the template changes in web/static/theme.css, the markup is valid and the indentation consistent. Left a few nits on 1482545, mostly naming and a stray debug print. Nice cleanup in web/static/theme.css, the function reads much better now.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Mei Chen (designer) · 2026-03-05 13:50

The renderer spends most of its time loading fonts, caching them in storage/blob_cache would help. Does the preview environment keep logs long enough to look at yesterday's run?

### Daniel Okafor (SRE) · 2026-03-05 13:50

The renderer spends most of its time loading fonts, caching them in ui/pagination would help. The query behind the invoice list uses an index scan and finishes in about 713 ms on my local checkout.

### Kofi Mensah (platform engineer) · 2026-03-05 13:51

The logger name `web.views` is used in two modules, which makes filtering noisy.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Kofi Mensah (platform engineer) · 2026-03-05 13:52

Please squash the two fixup commits before merging pdf-header. Left a few nits on 606e107, mostly naming and a stray debug print. Could we rename the variable `tmp` in storage/blob_cache.py? A descriptive name would help the next reader.

### Jonas Weber (backend engineer) · 2026-03-05 13:52

Tests pass locally for me on f033fc7. Could you add a short comment about why the loop in jobs/scheduler starts at 32? No objections to the structure, the module boundaries make sense to me.

### Lena Fischer (tech lead) · 2026-03-05 13:53

Feature flags are read once at startup, so a restart is needed to pick up a change. @Ana, do you have a minute to pair on search/index.py later today?

### Nadia Haddad (support engineer) · 2026-03-05 13:54

The query behind the login flow uses an index scan and finishes in about 296 ms on staging. Is anyone planning to touch ui/pagination.py in the next days? I want to avoid conflicts.

### Nadia Haddad (support engineer) · 2026-03-05 13:55

The HTML output is stable between runs, so snapshot tests are practical here. What is the preferred way to log structured data in admin/audit_view?

### Nadia Haddad (support engineer) · 2026-03-05 13:55

Reviewed the template changes in ui/pagination.py, the markup is valid and the indentation consistent. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Import order in ui/pagination.py differs from the rest of the package, the formatter will fix it.

### Ana Duarte (data engineer) · 2026-03-05 13:56

Good point, I will adjust.

### Kofi Mensah (platform engineer) · 2026-03-05 13:56

Noted, thank you.

### Kofi Mensah (platform engineer) · 2026-03-05 13:57

Ok, I will keep an eye on it.

### Jonas Weber (backend engineer) · 2026-03-05 13:58

Noted, thank you.

### Oskar Lindqvist (backend engineer) · 2026-03-05 13:59

Thanks, that helps.

### Tomas Eberle · 2026-03-05 14:00

Rolf, that is a request, not an approval. The delimiter stays as the brief says until Priya decides.

### Jonas Weber (backend engineer) · 2026-03-05 14:15

Consider extracting the block near line 22 into a helper; it repeats in build/docker. Pulled docker-slim and ran it on staging; the page renders fine for me. One more thing: the commit message could say why, not only what.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Lena Fischer (tech lead) · 2026-03-05 14:27

The logger name `search.index` is used in two modules, which makes filtering noisy. The query behind the blob cache uses an index scan and finishes in about 501 ms on the canary box. The audit view paginates on the server and filters on the client; that split is a bit odd. The theme tokens live in a single file, which makes a dark variant straightforward.

### Aiko Tanaka (QA engineer) · 2026-03-05 14:40

Synced with Mei about naming, we are going with the existing style in notifications/mailer.py.

### Sam Whitfield (release manager) · 2026-03-05 14:53

Documentation for notifications/mailer is updated in addedac. See PROJ-175 for the background discussion on this part of notifications/mailer.

### Ana Duarte (data engineer) · 2026-03-05 15:06

The mailer builds plain text and HTML parts from the same template context. Template inheritance in admin/audit.py is three levels deep, which makes changes tricky.

### Ines Moreau (technical writer) · 2026-03-05 15:18

The nightly job logs one line per batch, which is plenty for now. Is there an existing helper for this in storage/blob_cache, or should I add one?

### Oskar Lindqvist (backend engineer) · 2026-03-05 15:24

Left a few nits on 5d1742c, mostly naming and a stray debug print. Please keep the public function signature in jobs/scheduler as it is, other callers use it. Nice cleanup in storage/blob_cache.py, the function reads much better now.

### Kofi Mensah (platform engineer) · 2026-03-05 15:43

This diff is larger than it looks because of the whitespace change, maybe split it out. I think the helper in docs/site could take the page size as an argument instead of a constant.

### Marta Kowalski (backend engineer) · 2026-03-05 15:54

The health endpoint answers in under 8 ms, so it is safe to poll often. The audit view paginates on the server and filters on the client; that split is a bit odd. Our test suite runs in roughly 8 seconds on a laptop and about twice that on CI.

### Aiko Tanaka (QA engineer) · 2026-03-05 16:04

The nightly job logs one line per batch, which is plenty for now. Static assets are served with a long cache lifetime, so a filename hash is needed after changes.

### Kofi Mensah (platform engineer) · 2026-03-05 16:24

Follow-up work is tracked in PROJ-197; nothing for this ticket. This might interact with PROJ-197, I have not checked yet. Deployed 08338f5 to staging, smoke test passed.

### Sam Whitfield (release manager) · 2026-03-05 16:31

Moving this to in progress, the design question from last week is settled enough to start. The build for b49938a took 19 minutes, slower than usual, probably a cold cache. Parking this for now, the sprint board has two things ahead of it. This might interact with PROJ-187, I have not checked yet.

### Marta Kowalski (backend engineer) · 2026-03-05 16:41

Startup time is about 33 seconds, most of it importing the PDF libraries.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Daniel Okafor (SRE) · 2026-03-05 17:02

Memory use of the worker is flat at roughly 80 MB over a day, so no leak that I can see. The nightly job logs one line per batch, which is plenty for now. The HTML output is stable between runs, so snapshot tests are practical here. Session cookies are marked secure and http-only in web/static/theme.css; I only checked, not changed.

### Aiko Tanaka (QA engineer) · 2026-03-05 17:13

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. The new test test_header_layout is easy to follow, thank you for keeping it short.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 54
```

### Ana Duarte (data engineer) · 2026-03-05 17:27

The new test test_audit_view_filters is easy to follow, thank you for keeping it short. Rerunning CI on 3a15208, the first run hit a runner timeout.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 21
```

### Marta Kowalski (backend engineer) · 2026-03-05 17:38

Related: PROJ-114 touches the same file, worth a look before merging. See PROJ-114 for the background discussion on this part of web/invoice_list. Pushed 4edcc1b to scheduler-logging, it only touches storage/blob_cache.py.

### Jonas Weber (backend engineer) · 2026-03-05 17:53

Paused here to help with PROJ-169, back on this tomorrow. Nothing new from my side today, waiting on a review of c78561b. Done, see the latest commit.

### Ravi Menon (security engineer) · 2026-03-05 17:57

This diff is larger than it looks because of the whitespace change, maybe split it out. Pulled scheduler-logging and ran it on the shared sandbox; the page renders fine for me. Style nit: prefer f-strings over concatenation in jobs/scheduler.py. Import order in jobs/scheduler.py differs from the rest of the package, the formatter will fix it.

### Mei Chen (designer) · 2026-03-05 18:12

Notes from the support handover:

- The build time of the asset pipeline came up again; Jonas will look at caching.
- Short discussion about test flakiness; the list is on the team board.
- Support has no new tickets for this area this week.

### Ravi Menon (security engineer) · 2026-03-05 18:29

Notes from sprint review:

- Mei to update the wiki page for web/invoice_list.
- Open question on naming in web/invoice_list, to be settled in review.
- Demo of the theme loader planned for the sprint review.

### Aiko Tanaka (QA engineer) · 2026-03-05 18:37

PROJ-157 is about the docs for this area, please keep the two in sync. I mentioned this in PROJ-157 as well so the two threads stay connected. I will be out on Friday, Sam has the context if something comes up.

### Lena Fischer (tech lead) · 2026-03-05 18:54

The logger name `search.index` is used in two modules, which makes filtering noisy. Could we get a second pair of eyes on 031527e before the end of the week?

### Jonas Weber (backend engineer) · 2026-03-05 19:06

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Style nit: prefer f-strings over concatenation in web/static/theme.css.

### Ana Duarte (data engineer) · 2026-03-05 19:22

Our test suite runs in roughly 13 seconds on a laptop and about twice that on CI. The health endpoint answers in under 13 ms, so it is safe to poll often. The audit view paginates on the server and filters on the client; that split is a bit odd. Startup time is about 13 seconds, most of it importing the PDF libraries.

### Ana Duarte (data engineer) · 2026-03-05 19:35

Could you add a short comment about why the loop in jobs/nightly_sync starts at 27? The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

### Sam Whitfield (release manager) · 2026-03-05 19:40

I would add a type hint on the public function in web/settings_page, the rest of the module has them. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Looks tidy overall, I only had questions about the naming of test_login_redirect. I like that the change stays inside tests/test_layout.py and does not leak into other modules. No objections to the structure, the module boundaries make sense to me.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Hannah Brooks (QA engineer) · 2026-03-05 19:54

Could we get a second pair of eyes on b4b1cbe before the end of the week?

### Daniel Okafor (SRE) · 2026-03-05 20:06

See PROJ-117 for the background discussion on this part of ui/pagination. The meeting notes from PROJ-117 also cover this topic briefly. The branch settings-layout-fix is green on CI now, the earlier red run was a flaky container pull.

### Hannah Brooks (QA engineer) · 2026-03-05 20:25

The health endpoint answers in under 24 ms, so it is safe to poll often. Are the screenshots in the docs generated or taken by hand?

### Sam Whitfield (release manager) · 2026-03-05 20:33

The refactor of auth/session landed in c75bebf; behaviour is unchanged as far as the tests can tell. Bumped a few development dependencies on list-pagination, nothing that touches runtime code. I will be out on Friday, Daniel has the context if something comes up.

### Ines Moreau (technical writer) · 2026-03-05 20:50

Reviewed the template changes in notifications/mailer.py, the markup is valid and the indentation consistent. I like that the change stays inside notifications/mailer.py and does not leak into other modules.

### Lena Fischer (tech lead) · 2026-03-05 20:57

Linking PROJ-150 here, the screenshots in that ticket show the layout problem. The earlier attempt is in PROJ-150, it was closed in favour of this one. The profiler shows jobs/scheduler spending most of its time in template rendering, not in the database.

### Lena Fischer (tech lead) · 2026-03-05 21:14

Startup time is about 24 seconds, most of it importing the PDF libraries. Docker layer caching works better if the dependency file is copied before the source. The query behind the audit view uses an index scan and finishes in about 733 ms on qa.

### Kofi Mensah (platform engineer) · 2026-03-05 21:28

Our test suite runs in roughly 38 seconds on a laptop and about twice that on CI. The structured logs include a request id, which made tracing the last problem easy. Memory use of the worker is flat at roughly 380 MB over a day, so no leak that I can see.

### Tomas Herrera (frontend engineer) · 2026-03-05 21:35

Who owns the dashboard that shows the health endpoint? I cannot find it in the team page.

### Kofi Mensah (platform engineer) · 2026-03-05 21:51

Our test suite runs in roughly 4 seconds on a laptop and about twice that on CI.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Ana Duarte (data engineer) · 2026-03-05 22:05

A test for the empty state of the invoice list would be a good addition. No objections to the structure, the module boundaries make sense to me. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. The logging in storage/blob_cache is a bit chatty at info level, maybe debug is enough. Nice cleanup in auth/session.py, the function reads much better now.

### Oskar Lindqvist (backend engineer) · 2026-03-05 22:11

Notes from the support handover:

- Next sync in two days, same time.
- Demo of the API serializers planned for the sprint review.
- Short discussion about test flakiness; the list is on the team board.
- Reminder that the staging deploy window is Wednesday afternoon.

### Lena Fischer (tech lead) · 2026-03-05 22:26

No objections to the structure, the module boundaries make sense to me. The comment on line 10 is out of date now, can you refresh it? This diff is larger than it looks because of the whitespace change, maybe split it out. Nice cleanup in admin/audit.py, the function reads much better now. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

### Hannah Brooks (QA engineer) · 2026-03-05 22:42

Notes from the support handover:

- Everyone is fine with the branch name list-pagination.
- Demo of the docs site planned for the sprint review.
- Open question on naming in cli/migrate_helper, to be settled in review.
- Parking the question about cli/migrate_helper for the architecture sync.

### Jonas Weber (backend engineer) · 2026-03-05 22:50

Finished the first pass on Dockerfile, still need to write the docs paragraph.

### Nadia Haddad (support engineer) · 2026-03-05 23:11

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Tests pass locally for me on dc6f5ea. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. I think the helper in auth/session could take the page size as an argument instead of a constant.

### Tomas Herrera (frontend engineer) · 2026-03-05 23:24

The branch scheduler-logging is green on CI now, the earlier red run was a flaky container pull. This might interact with PROJ-152, I have not checked yet.

### Jonas Weber (backend engineer) · 2026-03-05 23:31

Import order in auth/session.py differs from the rest of the package, the formatter will fix it. Looks tidy overall, I only had questions about the naming of test_health_payload. Consider extracting the block near line 21 into a helper; it repeats in ui/pagination. Left a few nits on d6275a8, mostly naming and a stray debug print. Tests pass locally for me on d6275a8.

### Ana Duarte (data engineer) · 2026-03-05 23:41

Checked the dashboards on the preview environment, nothing unusual after the last deploy. Good point, I will adjust.

### Sam Whitfield (release manager) · 2026-03-05 23:54

The query behind the health endpoint uses an index scan and finishes in about 461 ms on staging. The search index rebuilds in about 3 seconds on staging. The renderer spends most of its time loading fonts, caching them in web/settings_page would help.

### Mei Chen (designer) · 2026-03-06 00:13

Synced with Oskar about naming, we are going with the existing style in web/views/invoice_list.py. Ok, I will keep an eye on it.

### Lena Fischer (tech lead) · 2026-03-06 00:28

Deployed 4099846 to the preview environment, smoke test passed. The refactor of jobs/nightly_sync landed in 4099846; behaviour is unchanged as far as the tests can tell. Picked this up this morning; I am reading through the history of jobs/nightly_sync first. Sounds good.

### Hannah Brooks (QA engineer) · 2026-03-06 00:36

Startup time is about 14 seconds, most of it importing the PDF libraries. Do you want me to add a short section about this to the onboarding guide?

### Tomas Herrera (frontend engineer) · 2026-03-06 00:52

Notes from release readiness:

- Docs update for api/health.py to follow after the merge.
- Short discussion about test flakiness; the list is on the team board.
- Screenshots to be attached to the ticket by Sam.

### Aiko Tanaka (QA engineer) · 2026-03-06 01:02

The nightly job logs one line per batch, which is plenty for now. Pagination uses offset and limit, which is fine at this size but not forever. Thread pool size on the shared sandbox is 87, which is the default and seems fine.

### Mei Chen (designer) · 2026-03-06 01:18

Please squash the two fixup commits before merging health-probe. Could we rename the variable `tmp` in ui/pagination.py? A descriptive name would help the next reader. One more thing: the commit message could say why, not only what. The logging in docs/site is a bit chatty at info level, maybe debug is enough. Small thing: the docstring still mentions the old function name.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Ravi Menon (security engineer) · 2026-03-06 01:30

Unit tests do not touch the network; the few that did were marked and skipped on CI. Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. Our test suite runs in roughly 2 seconds on a laptop and about twice that on CI.

### Jonas Weber (backend engineer) · 2026-03-06 01:37

One more thing: the commit message could say why, not only what. Import order in api/health.py differs from the rest of the package, the formatter will fix it. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Nice cleanup in api/health.py, the function reads much better now.

### Kofi Mensah (platform engineer) · 2026-03-06 01:49

The structured logs include a request id, which made tracing the last problem easy.

```python
class LayoutTests(unittest.TestCase):
    def test_header_layout(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Mei Chen (designer) · 2026-03-06 02:09

Pushed c9cca6a to search-tuning-fix, it only touches Dockerfile. Still working on this, about 18% of the way there by my own estimate. I added a short note to the wiki page for templates/pdf_header so the next person has a map.

### Ravi Menon (security engineer) · 2026-03-06 02:18

Nice cleanup in auth/session.py, the function reads much better now. This diff is larger than it looks because of the whitespace change, maybe split it out. The new test test_header_layout is easy to follow, thank you for keeping it short. Looks tidy overall, I only had questions about the naming of test_header_layout.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 56
```

### Nadia Haddad (support engineer) · 2026-03-06 02:34

Is anyone planning to touch api/health.py in the next days? I want to avoid conflicts.

### Aiko Tanaka (QA engineer) · 2026-03-06 02:47

Pushed 00aa0b9 to theme-tokens, it only touches Dockerfile. See PROJ-105 for the background discussion on this part of web/login_flow.

### Nadia Haddad (support engineer) · 2026-03-06 02:52

Import order in jobs/scheduler.py differs from the rest of the package, the formatter will fix it. Please squash the two fixup commits before merging settings-layout-fix. The logging in api/health is a bit chatty at info level, maybe debug is enough.

```python
class LayoutTests(unittest.TestCase):
    def test_session_cookie_flags(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Jonas Weber (backend engineer) · 2026-03-06 03:07

Blocked by PROJ-142? Not sure, adding the link so we can find out. Possibly the same root cause as PROJ-142, though the symptoms differ. I will be out on Friday, Sam has the context if something comes up.

### Oskar Lindqvist (backend engineer) · 2026-03-06 03:21

Picked this up this morning; I am reading through the history of search/index first. Updated the branch description so the reviewers know where to start. The build for 009c9a4 took 9 minutes, slower than usual, probably a cold cache.

### Aiko Tanaka (QA engineer) · 2026-03-06 03:37

Template inheritance in storage/blob_cache.py is three levels deep, which makes changes tricky. Memory use of the worker is flat at roughly 80 MB over a day, so no leak that I can see. The health endpoint answers in under 8 ms, so it is safe to poll often.

### Kofi Mensah (platform engineer) · 2026-03-06 03:42

Rerunning CI on 8cfbd41, the first run hit a runner timeout. Small thing: the docstring still mentions the old function name. The snippet below might be a simpler way to write the loop.

### Jonas Weber (backend engineer) · 2026-03-06 03:55

The branch docker-slim is green on CI now, the earlier red run was a flaky container pull. For context, PROJ-112 and PROJ-182 were both opened after the last redesign.

### Tomas Herrera (frontend engineer) · 2026-03-06 04:15

The earlier attempt is in PROJ-104, it was closed in favour of this one. The branch search-tuning-fix is green on CI now, the earlier red run was a flaky container pull.

### Nadia Haddad (support engineer) · 2026-03-06 04:26

The build for df1ad3b took 34 minutes, slower than usual, probably a cold cache. The branch settings-layout-2 is green on CI now, the earlier red run was a flaky container pull. The earlier attempt is in PROJ-169, it was closed in favour of this one. Sounds good.

### Ana Duarte (data engineer) · 2026-03-06 04:34

Bumped a few development dependencies on list-pagination, nothing that touches runtime code. Cleaned up the commit history on list-pagination before asking for review. The meeting notes from PROJ-184 also cover this topic briefly. Good point, I will adjust.

### Hannah Brooks (QA engineer) · 2026-03-06 04:45

Nice cleanup in web/static/theme.css, the function reads much better now. Style nit: prefer f-strings over concatenation in web/static/theme.css. This diff is larger than it looks because of the whitespace change, maybe split it out. Please squash the two fixup commits before merging docker-slim-2. Pulled docker-slim-2 and ran it on the canary box; the page renders fine for me.

### Aiko Tanaka (QA engineer) · 2026-03-06 05:00

Can someone with access to the canary box check the logs from around 18:41 this morning?

### Lena Fischer (tech lead) · 2026-03-06 05:16

Bumped a few development dependencies on pdf-header-fix, nothing that touches runtime code.

### Mei Chen (designer) · 2026-03-06 05:30

Memory use of the worker is flat at roughly 350 MB over a day, so no leak that I can see.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Marta Kowalski (backend engineer) · 2026-03-06 05:45

The health endpoint answers in under 18 ms, so it is safe to poll often.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Daniel Okafor (SRE) · 2026-03-06 05:52

The HTML output is stable between runs, so snapshot tests are practical here.

```python
logger = logging.getLogger("web.views")
logger.info("render started", extra={"ticket": "PROJ-144"})
```

### Aiko Tanaka (QA engineer) · 2026-03-06 06:10

Docker layer caching works better if the dependency file is copied before the source.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Mei Chen (designer) · 2026-03-06 06:19

Our test suite runs in roughly 31 seconds on a laptop and about twice that on CI.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Marta Kowalski (backend engineer) · 2026-03-06 06:34

Rerunning CI on e8dd1c2, the first run hit a runner timeout. No objections to the structure, the module boundaries make sense to me.

### Nadia Haddad (support engineer) · 2026-03-06 06:44

Parking this for now, the sprint board has two things ahead of it. Moving this to in progress, the design question from last week is settled enough to start. Local run on the shared sandbox looks fine, page loads in about 483 ms.

### Lena Fischer (tech lead) · 2026-03-06 06:59

Notes from the platform standup:

- Next sync in two days, same time.
- Agreed to keep the change small and land it behind the existing flag.
- Demo of the PDF renderer planned for the sprint review.
- Support has no new tickets for this area this week.

### Ines Moreau (technical writer) · 2026-03-06 07:09

Notes from sprint review:

- Next sync in two days, same time.
- Walked through the diff of ceebd7f; no blocking comments.
- Docs update for search/index.py to follow after the merge.
- Lena to update the wiki page for web/invoice_list.
- Reminder that the staging deploy window is Wednesday afternoon.

### Oskar Lindqvist (backend engineer) · 2026-03-06 07:25

Nothing new from my side today, waiting on a review of 7cd1c37. Bumped a few development dependencies on docker-slim-2, nothing that touches runtime code. Added a few log lines around jobs/nightly_sync to make the next investigation quicker. Cross-referencing PROJ-117: same component, different corner of the page. Makes sense to me.

### Mei Chen (designer) · 2026-03-06 07:35

Good point, I will adjust.

### Ines Moreau (technical writer) · 2026-03-06 07:46

Done, see the latest commit.

### Ravi Menon (security engineer) · 2026-03-06 07:56

Sounds good.

### Daniel Okafor (SRE) · 2026-03-06 08:14

Noted, thank you.

### Mei Chen (designer) · 2026-03-06 08:31

Thanks @Tomas!

### Oskar Lindqvist (backend engineer) · 2026-03-06 08:36

Sounds good.

### Kofi Mensah (platform engineer) · 2026-03-06 08:50

Thanks @Nadia!

### Ines Moreau (technical writer) · 2026-03-06 09:03

Thanks @Marta!

### Sam Whitfield (release manager) · 2026-03-06 09:17

Done, see the latest commit.

### Jonas Weiss · 2026-03-06 09:30

The importer team confirmed they read the header by name, so the extra column is safe.

### Ines Moreau (technical writer) · 2026-03-06 09:44

Follow-up work is tracked in PROJ-152; nothing for this ticket. If you are curious how ui/theme got here, PROJ-152 is the origin story. Rebased mailer-templates onto main, no conflicts besides the lockfile.

### Aiko Tanaka (QA engineer) · 2026-03-06 10:01

The renderer spends most of its time loading fonts, caching them in docs/site would help.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 27
```

### Kofi Mensah (platform engineer) · 2026-03-06 10:33

I added a short note to the wiki page for storage/blob_cache so the next person has a map. Added a few log lines around storage/blob_cache to make the next investigation quicker. Blocked for an hour by an unrelated outage of the package mirror, resuming now. If you are curious how storage/blob_cache got here, PROJ-139 is the origin story.

### Oskar Lindqvist (backend engineer) · 2026-03-06 10:49

A test for the empty state of the blob cache would be a good addition. Import order in web/views/invoice_list.py differs from the rest of the package, the formatter will fix it. The logging in build/docker is a bit chatty at info level, maybe debug is enough. This diff is larger than it looks because of the whitespace change, maybe split it out. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

### Daniel Okafor (SRE) · 2026-03-06 11:08

PROJ-193 is about the docs for this area, please keep the two in sync. Opened a draft pull request so the diff is visible while I keep going.

### Hannah Brooks (QA engineer) · 2026-03-06 11:25

Template inheritance in search/index.py is three levels deep, which makes changes tricky.

```python
logger = logging.getLogger("jobs.scheduler")
logger.info("render started", extra={"ticket": "PROJ-182"})
```

### Jonas Weber (backend engineer) · 2026-03-06 11:37

Style nit: prefer f-strings over concatenation in docs/index.md. The snippet below might be a simpler way to write the loop.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Kofi Mensah (platform engineer) · 2026-03-06 12:07

Anyone seen the new warning in the build output of the docs build?

### Kofi Mensah (platform engineer) · 2026-03-06 12:28

Startup time is about 40 seconds, most of it importing the PDF libraries. The health endpoint answers in under 40 ms, so it is safe to poll often.

### Ana Duarte (data engineer) · 2026-03-06 12:41

Could we rename the variable `tmp` in ui/pagination.py? A descriptive name would help the next reader. Pulled search-tuning-fix and ran it on staging; the page renders fine for me. This diff is larger than it looks because of the whitespace change, maybe split it out.

### Lena Fischer (tech lead) · 2026-03-06 13:05

Blocked for an hour by an unrelated outage of the package mirror, resuming now. Thanks for the quick look.

### Sam Whitfield (release manager) · 2026-03-06 13:18

A test for the empty state of the search index would be a good addition. One more thing: the commit message could say why, not only what. This diff is larger than it looks because of the whitespace change, maybe split it out. I like that the change stays inside templates/header.html and does not leak into other modules. The comment on line 28 is out of date now, can you refresh it?

```python
class LayoutTests(unittest.TestCase):
    def test_logo_placement(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Marta Kowalski (backend engineer) · 2026-03-06 13:33

PROJ-137 is about the docs for this area, please keep the two in sync. I will be out on Friday, Ines has the context if something comes up.

### Nadia Haddad (support engineer) · 2026-03-06 13:56

Small thing: the docstring still mentions the old function name. This diff is larger than it looks because of the whitespace change, maybe split it out. One more thing: the commit message could say why, not only what. The logging in web/login_flow is a bit chatty at info level, maybe debug is enough.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Aiko Tanaka (QA engineer) · 2026-03-06 14:20

Notes from sprint review:

- Short discussion about test flakiness; the list is on the team board.
- Screenshots to be attached to the ticket by Hannah.
- Walked through the diff of f07076a; no blocking comments.

### Jonas Weber (backend engineer) · 2026-03-06 14:30

Blocked for an hour by an unrelated outage of the package mirror, resuming now. The refactor of web/invoice_list landed in d274262; behaviour is unchanged as far as the tests can tell. Bumped a few development dependencies on settings-layout-2, nothing that touches runtime code. For context, PROJ-190 and PROJ-160 were both opened after the last redesign. Done, see the latest commit.

### Hannah Brooks (QA engineer) · 2026-03-06 15:03

The comment on line 40 is out of date now, can you refresh it? Nice cleanup in notifications/mailer.py, the function reads much better now.

```python
logger = logging.getLogger("notifications.mailer")
logger.info("render started", extra={"ticket": "PROJ-138"})
```

### Tomas Herrera (frontend engineer) · 2026-03-06 15:15

I split the change into 27 smaller commits so review is easier. Noted, thank you.

### Aiko Tanaka (QA engineer) · 2026-03-06 15:39

The logger name `web.views` is used in two modules, which makes filtering noisy. Would it help if I recorded a short screen capture of the current behaviour of the scheduler?

### Lena Fischer (tech lead) · 2026-03-06 15:46

Please squash the two fixup commits before merging blob-cache-ttl. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. A test for the empty state of the audit view would be a good addition. One more thing: the commit message could say why, not only what. I think the helper in admin/audit_view could take the page size as an argument instead of a constant.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Marta Kowalski (backend engineer) · 2026-03-06 16:12

The structured logs include a request id, which made tracing the last problem easy. Are the screenshots in the docs generated or taken by hand?

### Marta Kowalski (backend engineer) · 2026-03-06 16:25

The audit view paginates on the server and filters on the client; that split is a bit odd. Quick question for @Daniel: is my local checkout still on the older base image?

### Oskar Lindqvist (backend engineer) · 2026-03-06 16:48

The theme tokens live in a single file, which makes a dark variant straightforward. Docker layer caching works better if the dependency file is copied before the source. Session cookies are marked secure and http-only in search/index.py; I only checked, not changed.

### Kofi Mensah (platform engineer) · 2026-03-06 17:11

The health endpoint answers in under 35 ms, so it is safe to poll often. Docs build warnings are mostly broken cross-references, none of them from this change. The renderer spends most of its time loading fonts, caching them in ui/theme would help. Static assets are served with a long cache lifetime, so a filename hash is needed after changes.

### Ravi Menon (security engineer) · 2026-03-06 17:29

The messages in search/index.py read well; maybe add the ticket id to the log line. A test for the empty state of the health endpoint would be a good addition. One more thing: the commit message could say why, not only what. The new test test_mail_subject_prefix is easy to follow, thank you for keeping it short. Looks tidy overall, I only had questions about the naming of test_mail_subject_prefix.

### Tomas Herrera (frontend engineer) · 2026-03-06 17:46

This diff is larger than it looks because of the whitespace change, maybe split it out. The snippet below might be a simpler way to write the loop. Consider extracting the block near line 13 into a helper; it repeats in jobs/scheduler.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Marta Kowalski (backend engineer) · 2026-03-06 18:10

Still working on this, about 36% of the way there by my own estimate. Related: PROJ-141 touches the same file, worth a look before merging. Fair enough, I had not thought of that.

### Sam Whitfield (release manager) · 2026-03-06 18:30

The new test test_empty_page is easy to follow, thank you for keeping it short. This diff is larger than it looks because of the whitespace change, maybe split it out. The messages in web/views/invoice_list.py read well; maybe add the ticket id to the log line.

### Ana Duarte (data engineer) · 2026-03-06 18:41

Rebased mailer-templates onto main, no conflicts besides the lockfile. Blocked by PROJ-143? Not sure, adding the link so we can find out.

### Oskar Lindqvist (backend engineer) · 2026-03-06 19:09

I split the change into 3 smaller commits so review is easier. Will do.

### Nadia Haddad (support engineer) · 2026-03-06 19:30

Blocked for an hour by an unrelated outage of the package mirror, resuming now. Makes sense to me.

### Ravi Menon (security engineer) · 2026-03-06 19:37

Sketched the approach in a comment on Dockerfile, feedback welcome before I go further. Paused here to help with PROJ-114, back on this tomorrow. See PROJ-114 for the background discussion on this part of admin/audit_view.

### Nadia Haddad (support engineer) · 2026-03-06 20:00

Unit tests do not touch the network; the few that did were marked and skipped on CI. Are we fine with adding one more dependency for this, or would you rather keep it in the standard library?

### Lena Fischer (tech lead) · 2026-03-06 20:22

The search index rebuilds in about 10 seconds on the shared sandbox. Docs build warnings are mostly broken cross-references, none of them from this change. Thread pool size on the shared sandbox is 73, which is the default and seems fine. Unit tests do not touch the network; the few that did were marked and skipped on CI.

### Ines Moreau (technical writer) · 2026-03-06 20:35

I think the helper in jobs/scheduler could take the page size as an argument instead of a constant. Could you add a short comment about why the loop in jobs/scheduler starts at 6? The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Marta Kowalski (backend engineer) · 2026-03-06 21:04

The messages in admin/audit.py read well; maybe add the ticket id to the log line. Reviewed the template changes in admin/audit.py, the markup is valid and the indentation consistent. I tested the keyboard navigation on the pagination helper; tab order is sensible.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Jonas Weber (backend engineer) · 2026-03-06 21:14

Follow-up work is tracked in PROJ-186; nothing for this ticket. Nothing new from my side today, waiting on a review of 5a23a1e.

### Oskar Lindqvist (backend engineer) · 2026-03-06 21:32

Nothing new from my side today, waiting on a review of 28e3df1. Finished the first pass on jobs/scheduler.py, still need to write the docs paragraph. Picked this up this morning; I am reading through the history of admin/audit_view first. I mentioned this in PROJ-131 as well so the two threads stay connected.

### Daniel Okafor (SRE) · 2026-03-06 21:52

Thread pool size on the preview environment is 10, which is the default and seems fine.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Marta Kowalski (backend engineer) · 2026-03-06 22:19

I will be out on Friday, Kofi has the context if something comes up. Agreed.

### Lena Fischer (tech lead) · 2026-03-06 22:40

Pushed 6270ab2 to health-probe-wip, it only touches api/health.py. Updated the branch description so the reviewers know where to start. Related: PROJ-121 touches the same file, worth a look before merging.

### Marta Kowalski (backend engineer) · 2026-03-06 22:57

The search index rebuilds in about 12 seconds on staging.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Jonas Weber (backend engineer) · 2026-03-06 23:08

Notes from the platform standup:

- Support has no new tickets for this area this week.
- Sam to update the wiki page for storage/blob_cache.
- Parking the question about storage/blob_cache for the architecture sync.
- Docs update for templates/header.html to follow after the merge.
- Walked through the diff of 05c71df; no blocking comments.

### Mei Chen (designer) · 2026-03-06 23:39

Please keep the public function signature in web/login_flow as it is, other callers use it. Could you add a short comment about why the loop in web/login_flow starts at 91? Could we rename the variable `tmp` in search/index.py? A descriptive name would help the next reader. Consider extracting the block near line 33 into a helper; it repeats in web/login_flow. Reviewed the template changes in search/index.py, the markup is valid and the indentation consistent.

### Marta Kowalski (backend engineer) · 2026-03-06 23:59

Deployed eaeddc5 to qa, smoke test passed. The profiler shows ui/pagination spending most of its time in template rendering, not in the database. Added a few log lines around ui/pagination to make the next investigation quicker.

### Hannah Brooks (QA engineer) · 2026-03-07 00:20

Pulled scheduler-logging-wip and ran it on staging; the page renders fine for me. No objections to the structure, the module boundaries make sense to me. Could we rename the variable `tmp` in docs/index.md? A descriptive name would help the next reader. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

### Ines Moreau (technical writer) · 2026-03-07 00:28

Are the screenshots in the docs generated or taken by hand?

### Mei Chen (designer) · 2026-03-07 00:51

The messages in ui/pagination.py read well; maybe add the ticket id to the log line. No objections to the structure, the module boundaries make sense to me. Consider extracting the block near line 14 into a helper; it repeats in templates/pdf_header. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. A test for the empty state of the theme loader would be a good addition.

### Marta Kowalski (backend engineer) · 2026-03-07 01:07

I would add a type hint on the public function in cli/migrate_helper, the rest of the module has them. Import order in storage/blob_cache.py differs from the rest of the package, the formatter will fix it.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Ravi Menon (security engineer) · 2026-03-07 01:22

The new test test_logo_placement is easy to follow, thank you for keeping it short. I think the helper in cli/migrate_helper could take the page size as an argument instead of a constant. A test for the empty state of the login flow would be a good addition.

### Ines Moreau (technical writer) · 2026-03-07 01:49

The meeting notes from PROJ-117 also cover this topic briefly. Related: PROJ-117 touches the same file, worth a look before merging. Parking this for now, the sprint board has two things ahead of it.

### Kofi Mensah (platform engineer) · 2026-03-07 02:10

This diff is larger than it looks because of the whitespace change, maybe split it out. Import order in docs/index.md differs from the rest of the package, the formatter will fix it. The comment on line 13 is out of date now, can you refresh it?

### Hannah Brooks (QA engineer) · 2026-03-07 02:29

Looks tidy overall, I only had questions about the naming of test_health_payload. Consider extracting the block near line 22 into a helper; it repeats in ui/pagination. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

### Sam Whitfield (release manager) · 2026-03-07 02:53

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. Is Oskar still the contact for the platform side of the nightly job?

### Lena Fischer (tech lead) · 2026-03-07 03:05

For context, PROJ-115 and PROJ-195 were both opened after the last redesign. Nothing new from my side today, waiting on a review of 845a89f.

### Aiko Tanaka (QA engineer) · 2026-03-07 03:19

Small thing: the docstring still mentions the old function name. Please keep the public function signature in web/login_flow as it is, other callers use it. The messages in storage/blob_cache.py read well; maybe add the ticket id to the log line. This diff is larger than it looks because of the whitespace change, maybe split it out.

### Oskar Lindqvist (backend engineer) · 2026-03-07 03:46

Session cookies are marked secure and http-only in api/health.py; I only checked, not changed. The structured logs include a request id, which made tracing the last problem easy. Static assets are served with a long cache lifetime, so a filename hash is needed after changes.

### Nadia Haddad (support engineer) · 2026-03-07 04:10

Static assets are served with a long cache lifetime, so a filename hash is needed after changes.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Aiko Tanaka (QA engineer) · 2026-03-07 04:25

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Style nit: prefer f-strings over concatenation in web/views/invoice_list.py.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Sam Whitfield (release manager) · 2026-03-07 04:35

PROJ-146 has the design mockups if anyone needs them. Cleaned up the commit history on pdf-header-2 before asking for review.

### Lena Fischer (tech lead) · 2026-03-07 04:56

Memory use of the worker is flat at roughly 90 MB over a day, so no leak that I can see. Docs build warnings are mostly broken cross-references, none of them from this change. Pagination uses offset and limit, which is fine at this size but not forever. Thread pool size on the preview environment is 39, which is the default and seems fine.

### Kofi Mensah (platform engineer) · 2026-03-07 05:14

Docker layer caching works better if the dependency file is copied before the source. Docs build warnings are mostly broken cross-references, none of them from this change.

### Ravi Menon (security engineer) · 2026-03-07 05:42

Still working on this, about 13% of the way there by my own estimate. Cleaned up the commit history on blob-cache-ttl-fix before asking for review. Rebased blob-cache-ttl-fix onto main, no conflicts besides the lockfile. Thanks for the quick look.

### Ravi Menon (security engineer) · 2026-03-07 05:55

The refactor of web/invoice_list landed in b33728c; behaviour is unchanged as far as the tests can tell. I will be out on Friday, Lena has the context if something comes up.

### Ana Duarte (data engineer) · 2026-03-07 06:20

Which Python minor version does qa run, 3.11 or 3.12?

### Ines Moreau (technical writer) · 2026-03-07 06:41

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Please squash the two fixup commits before merging audit-filters. Could we rename the variable `tmp` in storage/blob_cache.py? A descriptive name would help the next reader.

### Jonas Weber (backend engineer) · 2026-03-07 06:53

Do we have a screenshot of how the health endpoint looked before the last redesign?

### Ravi Menon (security engineer) · 2026-03-07 07:16

Follow-up work is tracked in PROJ-109; nothing for this ticket. I mentioned this in PROJ-109 as well so the two threads stay connected. Nothing new from my side today, waiting on a review of 763dde9.

### Sam Whitfield (release manager) · 2026-03-07 07:29

Small thing: the docstring still mentions the old function name. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. I think the helper in docs/site could take the page size as an argument instead of a constant.

### Daniel Okafor (SRE) · 2026-03-07 07:48

Bumped a few development dependencies on scheduler-logging-fix, nothing that touches runtime code. Added a few log lines around web/login_flow to make the next investigation quicker. The meeting notes from PROJ-129 also cover this topic briefly.

### Jonas Weber (backend engineer) · 2026-03-07 08:12

Updated the branch description so the reviewers know where to start. Nothing new from my side today, waiting on a review of ad0087a. Paused here to help with PROJ-179, back on this tomorrow.

### Jonas Weber (backend engineer) · 2026-03-07 08:35

The nightly job logs one line per batch, which is plenty for now. Pagination uses offset and limit, which is fine at this size but not forever. Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. Memory use of the worker is flat at roughly 320 MB over a day, so no leak that I can see.

### Marta Kowalski (backend engineer) · 2026-03-07 08:48

Follow-up work is tracked in PROJ-119; nothing for this ticket. Still working on this, about 14% of the way there by my own estimate.

### Ines Moreau (technical writer) · 2026-03-07 09:14

Should this live in jobs/nightly_sync or in its own small module?

### Tomas Herrera (frontend engineer) · 2026-03-07 09:32

The comment on line 33 is out of date now, can you refresh it? The snippet below might be a simpler way to write the loop. I would add a type hint on the public function in web/invoice_list, the rest of the module has them.

### Oskar Lindqvist (backend engineer) · 2026-03-07 09:41

The HTML output is stable between runs, so snapshot tests are practical here. Do you want me to add a short section about this to the onboarding guide?

### Tomas Herrera (frontend engineer) · 2026-03-07 10:10

Memory use of the worker is flat at roughly 330 MB over a day, so no leak that I can see.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Ana Duarte (data engineer) · 2026-03-07 10:20

The comment on line 4 is out of date now, can you refresh it? Pulled search-tuning-wip and ran it on the canary box; the page renders fine for me. One more thing: the commit message could say why, not only what. This diff is larger than it looks because of the whitespace change, maybe split it out. I would add a type hint on the public function in admin/audit_view, the rest of the module has them.

```python
class LayoutTests(unittest.TestCase):
    def test_audit_view_filters(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Nadia Haddad (support engineer) · 2026-03-07 10:48

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

```python
logger = logging.getLogger("search.index")
logger.info("render started", extra={"ticket": "PROJ-199"})
```

### Nadia Haddad (support engineer) · 2026-03-07 11:08

Opened a draft pull request so the diff is visible while I keep going. Sketched the approach in a comment on web/views/invoice_list.py, feedback welcome before I go further.

### Ines Moreau (technical writer) · 2026-03-07 11:22

Unit tests do not touch the network; the few that did were marked and skipped on CI. Anyone seen the new warning in the build output of the smoke test?

### Mei Chen (designer) · 2026-03-07 11:47

Consider extracting the block near line 15 into a helper; it repeats in build/docker. Please keep the public function signature in build/docker as it is, other callers use it. Nice cleanup in search/index.py, the function reads much better now. A test for the empty state of the health endpoint would be a good addition.

### Nadia Haddad (support engineer) · 2026-03-07 12:00

This might interact with PROJ-162, I have not checked yet. Follow-up work is tracked in PROJ-162; nothing for this ticket. Local run on the shared sandbox looks fine, page loads in about 797 ms.

### Daniel Okafor (SRE) · 2026-03-07 12:16

Paused here to help with PROJ-135, back on this tomorrow. I split the change into 8 smaller commits so review is easier.

### Ana Duarte (data engineer) · 2026-03-07 12:36

Rerunning CI on d640e6a, the first run hit a runner timeout. Import order in storage/blob_cache.py differs from the rest of the package, the formatter will fix it. Could you add a short comment about why the loop in ui/pagination starts at 31? The new CSS class in the theme repeats a token we already have, I will point to it in the thread. I tested the keyboard navigation on the theme loader; tab order is sensible.

### Sam Whitfield (release manager) · 2026-03-07 12:59

The nightly job logs one line per batch, which is plenty for now.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Marta Kowalski (backend engineer) · 2026-03-07 13:17

Documentation for api/health is updated in 1e7004e. Checked the dashboards on the canary box, nothing unusual after the last deploy. The meeting notes from PROJ-141 also cover this topic briefly.

### Marta Kowalski (backend engineer) · 2026-03-07 13:45

The audit view paginates on the server and filters on the client; that split is a bit odd. Is Nadia still the contact for the platform side of the blob cache?

### Jonas Weber (backend engineer) · 2026-03-07 14:04

I tried the change on the shared sandbox with a couple of larger accounts and nothing looked off. PROJ-144 has the design mockups if anyone needs them.

### Jonas Weber (backend engineer) · 2026-03-07 14:14

The build for 91bac9a took 12 minutes, slower than usual, probably a cold cache. Added a few log lines around build/docker to make the next investigation quicker. I will be out on Friday, Hannah has the context if something comes up. Thanks, that helps.

### Ines Moreau (technical writer) · 2026-03-07 14:34

Nothing new from my side today, waiting on a review of 4cc2ab6.

### Ana Duarte (data engineer) · 2026-03-07 14:54

Blocked by PROJ-168? Not sure, adding the link so we can find out. See PROJ-168 for the background discussion on this part of web/login_flow. Bumped a few development dependencies on settings-layout, nothing that touches runtime code.

### Sam Whitfield (release manager) · 2026-03-07 15:08

The health endpoint answers in under 36 ms, so it is safe to poll often.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Jonas Weber (backend engineer) · 2026-03-07 15:38

Moving this to in progress, the design question from last week is settled enough to start. Opened a draft pull request so the diff is visible while I keep going. Deployed 7cc17fa to staging, smoke test passed. +1 from me on that.

### Sam Whitfield (release manager) · 2026-03-07 15:58

Rebased settings-layout onto main, no conflicts besides the lockfile. If you are curious how docs/site got here, PROJ-192 is the origin story. Done, see the latest commit.

### Kofi Mensah (platform engineer) · 2026-03-07 16:14

Reviewed the template changes in web/static/theme.css, the markup is valid and the indentation consistent. Left a few nits on 19d60b8, mostly naming and a stray debug print. I like that the change stays inside web/static/theme.css and does not leak into other modules. Could we rename the variable `tmp` in web/static/theme.css? A descriptive name would help the next reader.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Daniel Okafor (SRE) · 2026-03-07 16:26

Please keep the public function signature in cli/migrate_helper as it is, other callers use it. I would add a type hint on the public function in cli/migrate_helper, the rest of the module has them. Nice cleanup in web/views/invoice_list.py, the function reads much better now.

### Kofi Mensah (platform engineer) · 2026-03-07 16:59

I split the change into 20 smaller commits so review is easier. Nothing new from my side today, waiting on a review of 9841be2.

### Jonas Weber (backend engineer) · 2026-03-07 17:13

Thread pool size on my local checkout is 64, which is the default and seems fine. The logger name `storage.blob_cache` is used in two modules, which makes filtering noisy. The renderer spends most of its time loading fonts, caching them in auth/session would help.

### Ines Moreau (technical writer) · 2026-03-07 17:24

Moving this to in progress, the design question from last week is settled enough to start. The refactor of build/docker landed in 90de2c2; behaviour is unchanged as far as the tests can tell. Nothing new from my side today, waiting on a review of 90de2c2. Thanks, that helps.

### Nadia Haddad (support engineer) · 2026-03-07 17:44

Cleaned up the commit history on blob-cache-ttl-wip before asking for review. Pushed b454253 to blob-cache-ttl-wip, it only touches templates/header.html. Opened a draft pull request so the diff is visible while I keep going. Agreed.

### Kofi Mensah (platform engineer) · 2026-03-07 18:01

Bumped a few development dependencies on session-cookie, nothing that touches runtime code. Deployed 7487cb6 to staging, smoke test passed. Thanks @Oskar!

### Daniel Okafor (SRE) · 2026-03-07 18:34

I tried the change on qa with a couple of larger accounts and nothing looked off. Moving this to in progress, the design question from last week is settled enough to start. Cleaned up the commit history on blob-cache-ttl-wip before asking for review. Done, see the latest commit.

### Ana Duarte (data engineer) · 2026-03-07 18:48

Is there an existing helper for this in cli/migrate_helper, or should I add one?

### Marta Kowalski (backend engineer) · 2026-03-07 19:12

The renderer spends most of its time loading fonts, caching them in docs/site would help. Anyone seen the new warning in the build output of the dependency scan?

### Sam Whitfield (release manager) · 2026-03-07 19:18

Please keep the public function signature in docs/site as it is, other callers use it. One more thing: the commit message could say why, not only what. Please squash the two fixup commits before merging search-tuning-wip. This diff is larger than it looks because of the whitespace change, maybe split it out. Import order in tests/test_layout.py differs from the rest of the package, the formatter will fix it.

### Jonas Weber (backend engineer) · 2026-03-07 19:46

The snippet below might be a simpler way to write the loop. The logging in docs/site is a bit chatty at info level, maybe debug is enough. I think the helper in docs/site could take the page size as an argument instead of a constant. Pulled docker-slim and ran it on staging; the page renders fine for me. The comment on line 24 is out of date now, can you refresh it?

### Nadia Haddad (support engineer) · 2026-03-07 19:58

Docs build warnings are mostly broken cross-references, none of them from this change. The HTML output is stable between runs, so snapshot tests are practical here.

### Sam Whitfield (release manager) · 2026-03-07 20:29

Documentation for templates/pdf_header is updated in 5adb0c5. PROJ-192 is about the docs for this area, please keep the two in sync.

### Hannah Brooks (QA engineer) · 2026-03-07 20:48

The theme tokens live in a single file, which makes a dark variant straightforward.

```python
class LayoutTests(unittest.TestCase):
    def test_audit_view_filters(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Lena Fischer (tech lead) · 2026-03-07 21:03

Pagination uses offset and limit, which is fine at this size but not forever. Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. Feature flags are read once at startup, so a restart is needed to pick up a change. The structured logs include a request id, which made tracing the last problem easy.

### Nadia Haddad (support engineer) · 2026-03-07 21:19

Checked the dashboards on my local checkout, nothing unusual after the last deploy.

### Ines Moreau (technical writer) · 2026-03-07 21:45

Docs build warnings are mostly broken cross-references, none of them from this change.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Nadia Haddad (support engineer) · 2026-03-07 22:03

Nothing new from my side today, waiting on a review of f385099. Cross-referencing PROJ-155: same component, different corner of the page.

### Sam Whitfield (release manager) · 2026-03-07 22:16

Picked this up this morning; I am reading through the history of ui/theme first. Documentation for ui/theme is updated in da65225. Linking PROJ-114 here, the screenshots in that ticket show the layout problem.

### Aiko Tanaka (QA engineer) · 2026-03-07 22:41

Can we agree on a branch naming scheme? Mine is scheduler-logging-wip, others differ.

### Oskar Lindqvist (backend engineer) · 2026-03-07 22:50

Docs build warnings are mostly broken cross-references, none of them from this change. Does the docs build need a special flag for the new theme?

### Marta Kowalski (backend engineer) · 2026-03-07 23:20

I tried the change on the shared sandbox with a couple of larger accounts and nothing looked off. Moving this to in progress, the design question from last week is settled enough to start.

### Marta Kowalski (backend engineer) · 2026-03-07 23:29

Memory use of the worker is flat at roughly 290 MB over a day, so no leak that I can see.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Mei Chen (designer) · 2026-03-07 23:46

Our test suite runs in roughly 7 seconds on a laptop and about twice that on CI. Is there a ticket for cleaning up the naming in Dockerfile? It confuses newcomers.

### Aiko Tanaka (QA engineer) · 2026-03-08 00:16

Notes from Thursday triage:

- Agreed to keep the change small and land it behind the existing flag.
- Short discussion about test flakiness; the list is on the team board.
- Demo of the scheduler planned for the sprint review.

### Ines Moreau (technical writer) · 2026-03-08 00:26

The container image is 170 MB larger than the one from last month, mostly from build tools.

```python
class LayoutTests(unittest.TestCase):
    def test_logo_placement(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Jonas Weber (backend engineer) · 2026-03-08 00:58

Paused here to help with PROJ-170, back on this tomorrow. Sketched the approach in a comment on web/views/invoice_list.py, feedback welcome before I go further. Picked it back up after the holiday week and re-read the whole thread. See PROJ-170 for the background discussion on this part of cli/migrate_helper.

### Daniel Okafor (SRE) · 2026-03-08 01:16

Notes from the platform standup:

- The build time of the dependency scan came up again; Tomas will look at caching.
- Parking the question about api/health for the architecture sync.
- Walked through the diff of 1d56a8a; no blocking comments.
- Reminder that the staging deploy window is Wednesday afternoon.
- Screenshots to be attached to the ticket by Tomas.

### Ines Moreau (technical writer) · 2026-03-08 01:34

No objections to the structure, the module boundaries make sense to me. The new test test_login_redirect is easy to follow, thank you for keeping it short.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 61
```

### Ines Moreau (technical writer) · 2026-03-08 01:52

Cross-referencing PROJ-153: same component, different corner of the page. Pushed e900a6a to list-pagination-wip, it only touches Dockerfile.

### Ana Duarte (data engineer) · 2026-03-08 02:00

One more thing: the commit message could say why, not only what. Nice cleanup in search/index.py, the function reads much better now.

### Marta Kowalski (backend engineer) · 2026-03-08 02:24

The logger name `auth.session` is used in two modules, which makes filtering noisy. Session cookies are marked secure and http-only in storage/blob_cache.py; I only checked, not changed. Startup time is about 13 seconds, most of it importing the PDF libraries. Feature flags are read once at startup, so a restart is needed to pick up a change.

### Lena Fischer (tech lead) · 2026-03-08 02:51

Cleaned up the commit history on health-probe-fix before asking for review. Linking PROJ-147 here, the screenshots in that ticket show the layout problem.

### Ines Moreau (technical writer) · 2026-03-08 03:05

Nice cleanup in ui/pagination.py, the function reads much better now. No objections to the structure, the module boundaries make sense to me. Please squash the two fixup commits before merging docker-slim.

### Hannah Brooks (QA engineer) · 2026-03-08 03:23

I split the change into 6 smaller commits so review is easier. Related: PROJ-160 touches the same file, worth a look before merging.

### Ines Moreau (technical writer) · 2026-03-08 03:46

Cleaned up the commit history on audit-filters before asking for review. Bumped a few development dependencies on audit-filters, nothing that touches runtime code.

### Aiko Tanaka (QA engineer) · 2026-03-08 03:58

I like that the change stays inside docs/index.md and does not leak into other modules. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Please squash the two fixup commits before merging pdf-header.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Nadia Haddad (support engineer) · 2026-03-08 04:20

The health endpoint answers in under 10 ms, so it is safe to poll often. Template inheritance in auth/session.py is three levels deep, which makes changes tricky. The nightly job logs one line per batch, which is plenty for now. The theme tokens live in a single file, which makes a dark variant straightforward.

### Ines Moreau (technical writer) · 2026-03-08 04:35

Pulled audit-filters and ran it on the shared sandbox; the page renders fine for me. I tested the keyboard navigation on the nightly job; tab order is sensible. Looks tidy overall, I only had questions about the naming of test_empty_page. Tests pass locally for me on f61b8c1. Nice cleanup in storage/blob_cache.py, the function reads much better now.

### Ravi Menon (security engineer) · 2026-03-08 05:04

Rerunning CI on b829694, the first run hit a runner timeout. Left a few nits on b829694, mostly naming and a stray debug print.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 20
```

### Kofi Mensah (platform engineer) · 2026-03-08 05:16

Could we rename the variable `tmp` in web/views/invoice_list.py? A descriptive name would help the next reader. Nice cleanup in web/views/invoice_list.py, the function reads much better now. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. The messages in web/views/invoice_list.py read well; maybe add the ticket id to the log line. The comment on line 5 is out of date now, can you refresh it?

### Hannah Brooks (QA engineer) · 2026-03-08 05:46

Session cookies are marked secure and http-only in storage/blob_cache.py; I only checked, not changed.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Aiko Tanaka (QA engineer) · 2026-03-08 05:54

Pulled health-probe and ran it on the canary box; the page renders fine for me. I would add a type hint on the public function in search/index, the rest of the module has them. The logging in search/index is a bit chatty at info level, maybe debug is enough. I think the helper in search/index could take the page size as an argument instead of a constant.

### Oskar Lindqvist (backend engineer) · 2026-03-08 06:20

Session cookies are marked secure and http-only in storage/blob_cache.py; I only checked, not changed.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Oskar Lindqvist (backend engineer) · 2026-03-08 06:33

I think the helper in jobs/nightly_sync could take the page size as an argument instead of a constant. Pulled session-cookie-fix and ran it on my local checkout; the page renders fine for me. Left a few nits on 1091f71, mostly naming and a stray debug print. A test for the empty state of the nightly job would be a good addition.

### Jonas Weber (backend engineer) · 2026-03-08 06:55

The query behind the nightly job uses an index scan and finishes in about 308 ms on the preview environment. Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. Our test suite runs in roughly 17 seconds on a laptop and about twice that on CI. The audit view paginates on the server and filters on the client; that split is a bit odd.

### Aiko Tanaka (QA engineer) · 2026-03-08 07:10

Should this live in docs/site or in its own small module?

### Hannah Brooks (QA engineer) · 2026-03-08 07:42

Notes from the architecture sync:

- Walked through the diff of c4e78ea; no blocking comments.
- Open question on naming in ui/pagination, to be settled in review.
- The build time of the formatter came up again; Hannah will look at caching.
- Parking the question about ui/pagination for the architecture sync.
- Screenshots to be attached to the ticket by Hannah.

### Mei Chen (designer) · 2026-03-08 07:47

Thanks, that helps.

### Tomas Herrera (frontend engineer) · 2026-03-08 08:17

Good point, I will adjust.

### Aiko Tanaka (QA engineer) · 2026-03-08 08:33

Done, see the latest commit.

### Sam Whitfield (release manager) · 2026-03-08 08:50

Nice, thanks for checking.

### Sam Whitfield (release manager) · 2026-03-08 09:05

Will do.
