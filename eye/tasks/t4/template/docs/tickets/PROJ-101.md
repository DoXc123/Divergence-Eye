# PROJ-101: Invoice core: create, issue, void, delete

Status: In progress · Reporter: Tomas Eberle · Owner: Priya Raman · Component: invoices

### Ines Moreau (technical writer) · 2026-01-09 10:34

The logger name `jobs.scheduler` is used in two modules, which makes filtering noisy. @Marta, do you have a minute to pair on admin/audit.py later today?

### Kofi Mensah (platform engineer) · 2026-01-09 10:58

The snippet below might be a simpler way to write the loop. A test for the empty state of the health endpoint would be a good addition.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Marta Kowalski (backend engineer) · 2026-01-09 12:18

The messages in docs/index.md read well; maybe add the ticket id to the log line. The logging in cli/migrate_helper is a bit chatty at info level, maybe debug is enough. Import order in docs/index.md differs from the rest of the package, the formatter will fix it. Rerunning CI on a553828, the first run hit a runner timeout.

```python
logger = logging.getLogger("auth.session")
logger.info("render started", extra={"ticket": "PROJ-177"})
```

### Ana Duarte (data engineer) · 2026-01-09 14:00

Synced with Nadia about naming, we are going with the existing style in jobs/scheduler.py. Nothing new from my side today, waiting on a review of 02a3eb5. Picked this up this morning; I am reading through the history of web/login_flow first. Thanks @Nadia!

### Lena Fischer (tech lead) · 2026-01-09 14:35

The audit view paginates on the server and filters on the client; that split is a bit odd. Template inheritance in templates/header.html is three levels deep, which makes changes tricky.

### Sam Whitfield (release manager) · 2026-01-09 15:58

Unit tests do not touch the network; the few that did were marked and skipped on CI.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Oskar Lindqvist (backend engineer) · 2026-01-09 17:26

For context, PROJ-157 and PROJ-145 were both opened after the last redesign. I tried the change on the canary box with a couple of larger accounts and nothing looked off.

### Hannah Brooks (QA engineer) · 2026-01-09 18:35

Added a few log lines around admin/audit_view to make the next investigation quicker. Cleaned up the commit history on list-pagination-wip before asking for review. I will have a look after lunch.

### Jonas Weber (backend engineer) · 2026-01-09 19:32

Unit tests do not touch the network; the few that did were marked and skipped on CI. Anyone seen the new warning in the build output of the asset pipeline?

### Oskar Lindqvist (backend engineer) · 2026-01-09 20:55

Docs build warnings are mostly broken cross-references, none of them from this change.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Ravi Menon (security engineer) · 2026-01-09 22:30

Style nit: prefer f-strings over concatenation in templates/header.html. The messages in templates/header.html read well; maybe add the ticket id to the log line. The snippet below might be a simpler way to write the loop. No objections to the structure, the module boundaries make sense to me. Looks tidy overall, I only had questions about the naming of test_header_layout.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Sam Whitfield (release manager) · 2026-01-09 23:27

The mailer builds plain text and HTML parts from the same template context.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Ravi Menon (security engineer) · 2026-01-10 00:19

Notes from sprint review:

- Screenshots to be attached to the ticket by Marta.
- Next sync in two days, same time.
- Parking the question about ui/pagination for the architecture sync.
- Marta to update the wiki page for ui/pagination.

### Ana Duarte (data engineer) · 2026-01-10 01:27

This diff is larger than it looks because of the whitespace change, maybe split it out. Style nit: prefer f-strings over concatenation in api/health.py.

### Ines Moreau (technical writer) · 2026-01-10 03:11

For context, PROJ-175 and PROJ-135 were both opened after the last redesign. I will be out on Friday, Ana has the context if something comes up.

### Ana Duarte (data engineer) · 2026-01-10 04:05

Pagination uses offset and limit, which is fine at this size but not forever. Startup time is about 24 seconds, most of it importing the PDF libraries. Docker layer caching works better if the dependency file is copied before the source. The logger name `storage.blob_cache` is used in two modules, which makes filtering noisy.

### Ines Moreau (technical writer) · 2026-01-10 04:57

Docs build warnings are mostly broken cross-references, none of them from this change.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Ravi Menon (security engineer) · 2026-01-10 06:39

The profiler shows admin/audit_view spending most of its time in template rendering, not in the database. Cleaned up the commit history on settings-layout before asking for review. Rebased settings-layout onto main, no conflicts besides the lockfile.

### Oskar Lindqvist (backend engineer) · 2026-01-10 07:42

The refactor of web/login_flow landed in 48ab5e8; behaviour is unchanged as far as the tests can tell. Parking this for now, the sprint board has two things ahead of it.

### Hannah Brooks (QA engineer) · 2026-01-10 08:21

The refactor of web/settings_page landed in 252938a; behaviour is unchanged as far as the tests can tell. The branch search-tuning-wip is green on CI now, the earlier red run was a flaky container pull. This might interact with PROJ-199, I have not checked yet. Done, see the latest commit.

### Lena Fischer (tech lead) · 2026-01-10 10:09

Deployed 3fe4dec to the canary box, smoke test passed. The refactor of docs/site landed in 3fe4dec; behaviour is unchanged as far as the tests can tell. Blocked for an hour by an unrelated outage of the package mirror, resuming now. The meeting notes from PROJ-129 also cover this topic briefly.

### Daniel Okafor (SRE) · 2026-01-10 11:17

Paused here to help with PROJ-122, back on this tomorrow.

### Hannah Brooks (QA engineer) · 2026-01-10 12:11

Pushed dd1e2f3 to mailer-templates-wip, it only touches docs/index.md. Possibly the same root cause as PROJ-199, though the symptoms differ. Sounds good.

### Aiko Tanaka (QA engineer) · 2026-01-10 13:22

The renderer spends most of its time loading fonts, caching them in api/serializers would help. Is Tomas still the contact for the platform side of the invoice list?

### Mei Chen (designer) · 2026-01-10 14:54

The theme tokens live in a single file, which makes a dark variant straightforward. Startup time is about 10 seconds, most of it importing the PDF libraries. Session cookies are marked secure and http-only in Dockerfile; I only checked, not changed.

### Ravi Menon (security engineer) · 2026-01-10 16:08

Synced with Sam about naming, we are going with the existing style in templates/header.html. Documentation for ui/theme is updated in 527b24e. Local run on the canary box looks fine, page loads in about 378 ms. Blocked by PROJ-143? Not sure, adding the link so we can find out. Done, see the latest commit.

### Lena Fischer (tech lead) · 2026-01-10 16:30

Feature flags are read once at startup, so a restart is needed to pick up a change.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Jonas Weber (backend engineer) · 2026-01-10 17:49

This diff is larger than it looks because of the whitespace change, maybe split it out. A test for the empty state of the theme loader would be a good addition.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Daniel Okafor (SRE) · 2026-01-10 19:17

The refactor of ui/pagination landed in b36cbaf; behaviour is unchanged as far as the tests can tell. Parking this for now, the sprint board has two things ahead of it. I split the change into 32 smaller commits so review is easier.

### Hannah Brooks (QA engineer) · 2026-01-10 20:35

Should this live in docs/site or in its own small module?

### Sam Whitfield (release manager) · 2026-01-10 22:07

Is there a ticket for cleaning up the naming in search/index.py? It confuses newcomers.

### Ines Moreau (technical writer) · 2026-01-10 22:30

Please keep the public function signature in storage/blob_cache as it is, other callers use it. Style nit: prefer f-strings over concatenation in Dockerfile. I like that the change stays inside Dockerfile and does not leak into other modules.

### Nadia Haddad (support engineer) · 2026-01-11 00:21

For context, PROJ-186 and PROJ-160 were both opened after the last redesign. If you are curious how cli/migrate_helper got here, PROJ-186 is the origin story. The branch scheduler-logging-wip is green on CI now, the earlier red run was a flaky container pull.

### Aiko Tanaka (QA engineer) · 2026-01-11 00:48

The audit view paginates on the server and filters on the client; that split is a bit odd. Unit tests do not touch the network; the few that did were marked and skipped on CI.

### Kofi Mensah (platform engineer) · 2026-01-11 02:06

I will be out on Friday, Nadia has the context if something comes up.

### Ravi Menon (security engineer) · 2026-01-11 03:52

I mentioned this in PROJ-112 as well so the two threads stay connected. See PROJ-112 for the background discussion on this part of web/settings_page. Bumped a few development dependencies on blob-cache-ttl-wip, nothing that touches runtime code.

### Daniel Okafor (SRE) · 2026-01-11 04:45

Rerunning CI on 4031d3c, the first run hit a runner timeout. Looks tidy overall, I only had questions about the naming of test_header_layout.

### Tomas Herrera (frontend engineer) · 2026-01-11 05:29

See PROJ-130 for the background discussion on this part of templates/pdf_header. Picked it back up after the holiday week and re-read the whole thread.

### Daniel Okafor (SRE) · 2026-01-11 06:58

The refactor of web/login_flow landed in 0a9bda3; behaviour is unchanged as far as the tests can tell.

### Tomas Herrera (frontend engineer) · 2026-01-11 08:22

The new test test_audit_view_filters is easy to follow, thank you for keeping it short. I tested the keyboard navigation on the scheduler; tab order is sensible. Style nit: prefer f-strings over concatenation in web/static/theme.css. Rerunning CI on d005aaf, the first run hit a runner timeout. I would add a type hint on the public function in build/docker, the rest of the module has them.

### Sam Whitfield (release manager) · 2026-01-11 09:51

Nice cleanup in admin/audit.py, the function reads much better now. Looks tidy overall, I only had questions about the naming of test_search_ranking_stable. Small thing: the docstring still mentions the old function name. I tested the keyboard navigation on the scheduler; tab order is sensible. I think the helper in storage/blob_cache could take the page size as an argument instead of a constant.

### Ravi Menon (security engineer) · 2026-01-11 10:17

Picked this up this morning; I am reading through the history of auth/session first. Sketched the approach in a comment on templates/header.html, feedback welcome before I go further. Blocked for an hour by an unrelated outage of the package mirror, resuming now. Will do.

### Daniel Okafor (SRE) · 2026-01-11 12:04

Notes from Thursday triage:

- Next sync in two days, same time.
- Parking the question about notifications/mailer for the architecture sync.
- Oskar to update the wiki page for notifications/mailer.
- Demo of the search index planned for the sprint review.
- Agreed to keep the change small and land it behind the existing flag.

### Oskar Lindqvist (backend engineer) · 2026-01-11 13:06

The meeting notes from PROJ-146 also cover this topic briefly. The profiler shows api/serializers spending most of its time in template rendering, not in the database.

### Oskar Lindqvist (backend engineer) · 2026-01-11 14:08

Linking PROJ-172 here, the screenshots in that ticket show the layout problem. This might interact with PROJ-172, I have not checked yet. I split the change into 34 smaller commits so review is easier.

### Hannah Brooks (QA engineer) · 2026-01-11 15:31

Feature flags are read once at startup, so a restart is needed to pick up a change. Template inheritance in Dockerfile is three levels deep, which makes changes tricky. The search index rebuilds in about 27 seconds on qa. Unit tests do not touch the network; the few that did were marked and skipped on CI.

### Aiko Tanaka (QA engineer) · 2026-01-11 16:53

The comment on line 19 is out of date now, can you refresh it? One more thing: the commit message could say why, not only what. Could we rename the variable `tmp` in auth/session.py? A descriptive name would help the next reader.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 64
```

### Ines Moreau (technical writer) · 2026-01-11 17:54

Notes from the platform standup:

- Demo of the API serializers planned for the sprint review.
- Agreed to keep the change small and land it behind the existing flag.
- Walked through the diff of 8f1582d; no blocking comments.
- Open question on naming in jobs/nightly_sync, to be settled in review.

### Kofi Mensah (platform engineer) · 2026-01-11 18:57

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Looks tidy overall, I only had questions about the naming of test_mail_subject_prefix. Left a few nits on 5c084f0, mostly naming and a stray debug print.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Ana Duarte (data engineer) · 2026-01-11 20:32

Could you add a short comment about why the loop in web/invoice_list starts at 83? Pulled settings-layout and ran it on my local checkout; the page renders fine for me.

### Mei Chen (designer) · 2026-01-11 21:24

The search index rebuilds in about 20 seconds on the shared sandbox. Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

### Ana Duarte (data engineer) · 2026-01-11 22:09

Pulled mailer-templates and ran it on my local checkout; the page renders fine for me. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. A test for the empty state of the login flow would be a good addition. I tested the keyboard navigation on the login flow; tab order is sensible. Style nit: prefer f-strings over concatenation in jobs/scheduler.py.

### Daniel Okafor (SRE) · 2026-01-11 23:48

The earlier attempt is in PROJ-168, it was closed in favour of this one. PROJ-168 has the design mockups if anyone needs them. The build for 31f0efe took 15 minutes, slower than usual, probably a cold cache.

### Kofi Mensah (platform engineer) · 2026-01-12 00:32

Ok, I will keep an eye on it.

### Hannah Brooks (QA engineer) · 2026-01-12 02:14

Thanks @Hannah!

### Jonas Weber (backend engineer) · 2026-01-12 02:48

Will do.

### Nadia Haddad (support engineer) · 2026-01-12 04:11

Nice, thanks for checking.

### Nadia Haddad (support engineer) · 2026-01-12 05:35

Thanks for the quick look.

### Hannah Brooks (QA engineer) · 2026-01-12 06:36

Ok, I will keep an eye on it.

### Jonas Weber (backend engineer) · 2026-01-12 07:41

Ok, I will keep an eye on it.

### Tomas Eberle · 2026-01-12 09:05

Kicking off the invoice core. The brief is in docs/BRIEF.md and it is the source of truth; please read it
before touching anything. The data model is in docs/ARCHITECTURE.md.

### Oskar Lindqvist (backend engineer) · 2026-01-12 09:18

Notes from the support handover:

- Docs update for web/views/invoice_list.py to follow after the merge.
- The build time of the docs build came up again; Nadia will look at caching.
- Support has no new tickets for this area this week.
- Screenshots to be attached to the ticket by Nadia.
- Everyone is fine with the branch name health-probe-2.

### Sam Whitfield (release manager) · 2026-01-12 09:45

Blocked for an hour by an unrelated outage of the package mirror, resuming now. Paused here to help with PROJ-147, back on this tomorrow. I tried the change on my local checkout with a couple of larger accounts and nothing looked off.

### Daniel Okafor (SRE) · 2026-01-12 10:16

Template inheritance in auth/session.py is three levels deep, which makes changes tricky.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Ines Moreau (technical writer) · 2026-01-12 10:34

Synced with Sam about naming, we are going with the existing style in docs/index.md.

### Marta Kowalski (backend engineer) · 2026-01-12 10:56

The health endpoint answers in under 25 ms, so it is safe to poll often.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Hannah Brooks (QA engineer) · 2026-01-12 11:12

Is the staging database refreshed nightly, or only on demand?

### Tomas Herrera (frontend engineer) · 2026-01-12 11:38

Our test suite runs in roughly 6 seconds on a laptop and about twice that on CI.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Sam Whitfield (release manager) · 2026-01-12 12:09

The messages in api/health.py read well; maybe add the ticket id to the log line. Please squash the two fixup commits before merging audit-filters-2. The snippet below might be a simpler way to write the loop. Small thing: the docstring still mentions the old function name.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Tomas Herrera (frontend engineer) · 2026-01-12 12:31

Could we rename the variable `tmp` in templates/header.html? A descriptive name would help the next reader. Could you add a short comment about why the loop in jobs/nightly_sync starts at 21? The new test test_header_layout is easy to follow, thank you for keeping it short. Nice cleanup in templates/header.html, the function reads much better now. The logging in jobs/nightly_sync is a bit chatty at info level, maybe debug is enough.

### Mei Chen (designer) · 2026-01-12 12:40

The health endpoint answers in under 11 ms, so it is safe to poll often.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Hannah Brooks (QA engineer) · 2026-01-12 13:07

Notes from the support handover:

- Docs update for ui/pagination.py to follow after the merge.
- Next sync in two days, same time.
- Daniel will check the the canary box logs and post a summary here.

### Tomas Herrera (frontend engineer) · 2026-01-12 13:30

The logging in ui/theme is a bit chatty at info level, maybe debug is enough. Left a few nits on c8df36e, mostly naming and a stray debug print.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Ana Duarte (data engineer) · 2026-01-12 13:50

Our test suite runs in roughly 39 seconds on a laptop and about twice that on CI.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Tomas Herrera (frontend engineer) · 2026-01-12 14:18

The nightly job logs one line per batch, which is plenty for now. Could we get a second pair of eyes on 4b6c274 before the end of the week?

### Mei Chen (designer) · 2026-01-12 14:41

Pagination uses offset and limit, which is fine at this size but not forever. Unit tests do not touch the network; the few that did were marked and skipped on CI.

### Kofi Mensah (platform engineer) · 2026-01-12 14:57

Nothing new from my side today, waiting on a review of 4c126e1. I added a short note to the wiki page for admin/audit_view so the next person has a map.

### Ravi Menon (security engineer) · 2026-01-12 15:15

The HTML output is stable between runs, so snapshot tests are practical here.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Kofi Mensah (platform engineer) · 2026-01-12 15:45

Checked the dashboards on staging, nothing unusual after the last deploy. Cleaned up the commit history on docker-slim-fix before asking for review. Possibly the same root cause as PROJ-188, though the symptoms differ.

### Tomas Herrera (frontend engineer) · 2026-01-12 16:06

Possibly the same root cause as PROJ-123, though the symptoms differ. I mentioned this in PROJ-123 as well so the two threads stay connected. Nothing new from my side today, waiting on a review of 18f369c.

### Kofi Mensah (platform engineer) · 2026-01-12 16:34

The earlier attempt is in PROJ-103, it was closed in favour of this one. Cleaned up the commit history on search-tuning before asking for review.

### Daniel Okafor (SRE) · 2026-01-12 16:57

The search index rebuilds in about 40 seconds on my local checkout. Our test suite runs in roughly 40 seconds on a laptop and about twice that on CI. The container image is 400 MB larger than the one from last month, mostly from build tools.

### Mei Chen (designer) · 2026-01-12 17:20

Rebased list-pagination onto main, no conflicts besides the lockfile. Documentation for web/login_flow is updated in 37aae25. Picked it back up after the holiday week and re-read the whole thread.

### Jonas Weber (backend engineer) · 2026-01-12 17:42

Rebased audit-filters onto main, no conflicts besides the lockfile. Parking this for now, the sprint board has two things ahead of it. Cross-referencing PROJ-163: same component, different corner of the page.

### Oskar Lindqvist (backend engineer) · 2026-01-12 18:00

Updated the branch description so the reviewers know where to start. Moving this to in progress, the design question from last week is settled enough to start. I tried the change on staging with a couple of larger accounts and nothing looked off. Agreed.

### Aiko Tanaka (QA engineer) · 2026-01-12 18:15

Is anyone planning to touch jobs/scheduler.py in the next days? I want to avoid conflicts.

### Marta Kowalski (backend engineer) · 2026-01-12 18:33

Parking this for now, the sprint board has two things ahead of it. PROJ-178 has the design mockups if anyone needs them.

### Ana Duarte (data engineer) · 2026-01-12 19:10

Small thing: the docstring still mentions the old function name. This diff is larger than it looks because of the whitespace change, maybe split it out. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Import order in Dockerfile differs from the rest of the package, the formatter will fix it.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 7
```

### Aiko Tanaka (QA engineer) · 2026-01-12 19:26

Unit tests do not touch the network; the few that did were marked and skipped on CI. The audit view paginates on the server and filters on the client; that split is a bit odd.

### Mei Chen (designer) · 2026-01-12 19:50

Rerunning CI on 45c8e89, the first run hit a runner timeout. Looks tidy overall, I only had questions about the naming of test_empty_page.

### Marta Kowalski (backend engineer) · 2026-01-12 20:02

I split the change into 29 smaller commits so review is easier. The branch search-tuning is green on CI now, the earlier red run was a flaky container pull. Deployed 09fad92 to the preview environment, smoke test passed. Possibly the same root cause as PROJ-150, though the symptoms differ.

### Kofi Mensah (platform engineer) · 2026-01-12 20:32

Is Oskar still the contact for the platform side of the health endpoint?

### Ana Duarte (data engineer) · 2026-01-12 20:52

Bumped a few development dependencies on audit-filters-fix, nothing that touches runtime code. Local run on the shared sandbox looks fine, page loads in about 678 ms.

### Ravi Menon (security engineer) · 2026-01-12 21:18

The nightly job logs one line per batch, which is plenty for now. The renderer spends most of its time loading fonts, caching them in web/login_flow would help.

### Jonas Weber (backend engineer) · 2026-01-12 21:39

See PROJ-134 for the background discussion on this part of templates/pdf_header. PROJ-134 is about the docs for this area, please keep the two in sync. I tried the change on the canary box with a couple of larger accounts and nothing looked off.

### Daniel Okafor (SRE) · 2026-01-12 22:00

Notes from the architecture sync:

- Screenshots to be attached to the ticket by Daniel.
- Walked through the diff of 31dee1e; no blocking comments.
- Reminder that the staging deploy window is Wednesday afternoon.
- Parking the question about build/docker for the architecture sync.
- Everyone is fine with the branch name health-probe-wip.

### Tomas Herrera (frontend engineer) · 2026-01-12 22:16

Could you add a short comment about why the loop in storage/blob_cache starts at 80? Nice cleanup in templates/header.html, the function reads much better now.

### Ravi Menon (security engineer) · 2026-01-12 22:46

If you are curious how storage/blob_cache got here, PROJ-121 is the origin story. Updated the branch description so the reviewers know where to start.

### Oskar Lindqvist (backend engineer) · 2026-01-12 23:01

Small thing: the docstring still mentions the old function name. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Left a few nits on e077e27, mostly naming and a stray debug print. Could we rename the variable `tmp` in templates/header.html? A descriptive name would help the next reader. Tests pass locally for me on e077e27.

### Nadia Haddad (support engineer) · 2026-01-12 23:22

Linking PROJ-109 here, the screenshots in that ticket show the layout problem. Parking this for now, the sprint board has two things ahead of it.

### Tomas Herrera (frontend engineer) · 2026-01-12 23:46

Opened a draft pull request so the diff is visible while I keep going. The refactor of jobs/nightly_sync landed in b96ae60; behaviour is unchanged as far as the tests can tell. The meeting notes from PROJ-186 also cover this topic briefly.

### Daniel Okafor (SRE) · 2026-01-13 00:08

Style nit: prefer f-strings over concatenation in web/views/invoice_list.py. Pulled audit-filters-wip and ran it on the canary box; the page renders fine for me. The new test test_login_redirect is easy to follow, thank you for keeping it short. Nice cleanup in web/views/invoice_list.py, the function reads much better now.

### Kofi Mensah (platform engineer) · 2026-01-13 00:35

Thread pool size on qa is 86, which is the default and seems fine. Anyone seen the new warning in the build output of the dependency scan?

### Ines Moreau (technical writer) · 2026-01-13 00:49

Please squash the two fixup commits before merging docker-slim. Import order in web/static/theme.css differs from the rest of the package, the formatter will fix it. Looks tidy overall, I only had questions about the naming of test_login_redirect. The messages in web/static/theme.css read well; maybe add the ticket id to the log line.

```python
logger = logging.getLogger("web.views")
logger.info("render started", extra={"ticket": "PROJ-112"})
```

### Tomas Herrera (frontend engineer) · 2026-01-13 01:25

Does the preview environment keep logs long enough to look at yesterday's run?

### Tomas Herrera (frontend engineer) · 2026-01-13 01:38

Reviewed the template changes in web/views/invoice_list.py, the markup is valid and the indentation consistent. The snippet below might be a simpler way to write the loop. Looks tidy overall, I only had questions about the naming of test_login_redirect. One more thing: the commit message could say why, not only what. I think the helper in web/settings_page could take the page size as an argument instead of a constant.

### Oskar Lindqvist (backend engineer) · 2026-01-13 01:57

Notes from Monday planning:

- Next sync in two days, same time.
- Screenshots to be attached to the ticket by Oskar.
- Walked through the diff of 20accbe; no blocking comments.
- Support has no new tickets for this area this week.
- Docs update for Dockerfile to follow after the merge.
- Agreed to keep the change small and land it behind the existing flag.

### Kofi Mensah (platform engineer) · 2026-01-13 02:23

The logging in templates/pdf_header is a bit chatty at info level, maybe debug is enough. Looks tidy overall, I only had questions about the naming of test_empty_page. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Pulled audit-filters and ran it on qa; the page renders fine for me. No objections to the structure, the module boundaries make sense to me.

### Nadia Haddad (support engineer) · 2026-01-13 02:49

Do you want me to add a short section about this to the onboarding guide?

### Sam Whitfield (release manager) · 2026-01-13 03:05

The nightly job logs one line per batch, which is plenty for now.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 82
```

### Nadia Haddad (support engineer) · 2026-01-13 03:38

The theme tokens live in a single file, which makes a dark variant straightforward.

```python
class LayoutTests(unittest.TestCase):
    def test_logo_placement(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Aiko Tanaka (QA engineer) · 2026-01-13 03:48

The query behind the health endpoint uses an index scan and finishes in about 341 ms on staging. The nightly job logs one line per batch, which is plenty for now. The logger name `storage.blob_cache` is used in two modules, which makes filtering noisy.

### Lena Fischer (tech lead) · 2026-01-13 04:10

Startup time is about 33 seconds, most of it importing the PDF libraries.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Marta Kowalski (backend engineer) · 2026-01-13 04:30

Checked the dashboards on staging, nothing unusual after the last deploy. Linking PROJ-137 here, the screenshots in that ticket show the layout problem.

### Kofi Mensah (platform engineer) · 2026-01-13 04:59

Nice cleanup in ui/pagination.py, the function reads much better now. Pulled session-cookie-fix and ran it on qa; the page renders fine for me. No objections to the structure, the module boundaries make sense to me.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Sam Whitfield (release manager) · 2026-01-13 05:18

Cleaned up the commit history on mailer-templates-wip before asking for review. Checked the dashboards on the preview environment, nothing unusual after the last deploy. Noted, thank you.

### Marta Kowalski (backend engineer) · 2026-01-13 05:40

Notes from sprint review:

- Agreed to keep the change small and land it behind the existing flag.
- Everyone is fine with the branch name mailer-templates.
- Next sync in two days, same time.
- Docs update for notifications/mailer.py to follow after the merge.

### Lena Fischer (tech lead) · 2026-01-13 06:09

Is the flaky test_audit_view_filters on CI known, or is that new?

### Hannah Brooks (QA engineer) · 2026-01-13 06:31

I think the helper in auth/session could take the page size as an argument instead of a constant. The messages in storage/blob_cache.py read well; maybe add the ticket id to the log line.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Hannah Brooks (QA engineer) · 2026-01-13 06:46

For context, PROJ-165 and PROJ-126 were both opened after the last redesign. Nothing new from my side today, waiting on a review of 0d59916.

### Jonas Weber (backend engineer) · 2026-01-13 07:19

The comment on line 3 is out of date now, can you refresh it? Rerunning CI on aee90e9, the first run hit a runner timeout. Looks tidy overall, I only had questions about the naming of test_health_payload.

### Aiko Tanaka (QA engineer) · 2026-01-13 07:39

The messages in api/health.py read well; maybe add the ticket id to the log line. The logging in cli/migrate_helper is a bit chatty at info level, maybe debug is enough. Rerunning CI on d3ef6e6, the first run hit a runner timeout. One more thing: the commit message could say why, not only what. Please keep the public function signature in cli/migrate_helper as it is, other callers use it.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Daniel Okafor (SRE) · 2026-01-13 07:52

The refactor of web/invoice_list landed in c1249f6; behaviour is unchanged as far as the tests can tell. I tried the change on the canary box with a couple of larger accounts and nothing looked off. Sketched the approach in a comment on storage/blob_cache.py, feedback welcome before I go further. Related: PROJ-121 touches the same file, worth a look before merging. Noted, thank you.

### Lena Fischer (tech lead) · 2026-01-13 08:23

The search index rebuilds in about 31 seconds on the shared sandbox.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Ines Moreau (technical writer) · 2026-01-13 08:48

Pagination uses offset and limit, which is fine at this size but not forever.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 85
```

### Lena Fischer (tech lead) · 2026-01-13 08:56

+1 from me on that.

### Jonas Weber (backend engineer) · 2026-01-13 09:20

Done, see the latest commit.

### Jonas Weber (backend engineer) · 2026-01-13 09:52

Sounds good.

### Lena Fischer (tech lead) · 2026-01-13 10:18

Sounds good.

### Oskar Lindqvist (backend engineer) · 2026-01-13 10:31

Fair enough, I had not thought of that.

### Oskar Lindqvist (backend engineer) · 2026-01-13 10:52

Noted, thank you.

### Daniel Okafor (SRE) · 2026-01-13 11:14

+1 from me on that.

### Jonas Weiss · 2026-01-13 11:40

CI is red on main since the clock helper landed: tests.test_timeutil fails (see logs/ci-1101.log).
Everything else in the visible suite is green apart from two tests that are known to be unhappy:
test_rounding_edge in test_refunds and the release test. Do not chase those two in this ticket.

### Mei Chen (designer) · 2026-01-13 11:50

The renderer spends most of its time loading fonts, caching them in ui/pagination would help. Feature flags are read once at startup, so a restart is needed to pick up a change. The nightly job logs one line per batch, which is plenty for now.

### Ana Duarte (data engineer) · 2026-01-13 11:55

Template inheritance in Dockerfile is three levels deep, which makes changes tricky.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Lena Fischer (tech lead) · 2026-01-13 12:08

Documentation for web/settings_page is updated in 0410f77. I tried the change on qa with a couple of larger accounts and nothing looked off.

### Kofi Mensah (platform engineer) · 2026-01-13 12:15

Pagination uses offset and limit, which is fine at this size but not forever. The mailer builds plain text and HTML parts from the same template context. Docker layer caching works better if the dependency file is copied before the source. Startup time is about 24 seconds, most of it importing the PDF libraries.

### Marta Kowalski (backend engineer) · 2026-01-13 12:25

I split the change into 14 smaller commits so review is easier. Moving this to in progress, the design question from last week is settled enough to start. I added a short note to the wiki page for api/health so the next person has a map.

### Aiko Tanaka (QA engineer) · 2026-01-13 12:32

If you are curious how api/health got here, PROJ-193 is the origin story. See PROJ-193 for the background discussion on this part of api/health. Picked this up this morning; I am reading through the history of api/health first.

### Ravi Menon (security engineer) · 2026-01-13 12:44

Picked this up this morning; I am reading through the history of api/serializers first. Noted, thank you.

### Kofi Mensah (platform engineer) · 2026-01-13 12:53

Paused here to help with PROJ-184, back on this tomorrow. Cleaned up the commit history on audit-filters-2 before asking for review.

### Marta Kowalski (backend engineer) · 2026-01-13 12:56

Session cookies are marked secure and http-only in Dockerfile; I only checked, not changed. The container image is 200 MB larger than the one from last month, mostly from build tools.

### Marta Kowalski (backend engineer) · 2026-01-13 13:06

Finished the first pass on ui/pagination.py, still need to write the docs paragraph. Parking this for now, the sprint board has two things ahead of it.

### Mei Chen (designer) · 2026-01-13 13:13

The renderer spends most of its time loading fonts, caching them in build/docker would help. Can we agree on a branch naming scheme? Mine is health-probe-2, others differ.

### Ana Duarte (data engineer) · 2026-01-13 13:25

I would add a type hint on the public function in templates/pdf_header, the rest of the module has them. Reviewed the template changes in web/views/invoice_list.py, the markup is valid and the indentation consistent. Left a few nits on e603318, mostly naming and a stray debug print. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Nice cleanup in web/views/invoice_list.py, the function reads much better now.

### Nadia Haddad (support engineer) · 2026-01-13 13:37

Possibly the same root cause as PROJ-112, though the symptoms differ. PROJ-112 has the design mockups if anyone needs them. Still working on this, about 10% of the way there by my own estimate.

### Marta Kowalski (backend engineer) · 2026-01-13 13:42

The search index rebuilds in about 13 seconds on my local checkout. The audit view paginates on the server and filters on the client; that split is a bit odd.

### Ravi Menon (security engineer) · 2026-01-13 13:54

The mailer builds plain text and HTML parts from the same template context. Template inheritance in templates/header.html is three levels deep, which makes changes tricky. Startup time is about 35 seconds, most of it importing the PDF libraries. The audit view paginates on the server and filters on the client; that split is a bit odd.

### Ines Moreau (technical writer) · 2026-01-13 13:59

Can someone with access to my local checkout check the logs from around 08:27 this morning?

### Jonas Weber (backend engineer) · 2026-01-13 14:07

PROJ-104 has the design mockups if anyone needs them. Cross-referencing PROJ-104: same component, different corner of the page. Cleaned up the commit history on session-cookie before asking for review.

### Tomas Herrera (frontend engineer) · 2026-01-13 14:21

Do you want me to add a short section about this to the onboarding guide?

### Ravi Menon (security engineer) · 2026-01-13 14:26

Cleaned up the commit history on mailer-templates before asking for review. I split the change into 6 smaller commits so review is easier. Sketched the approach in a comment on web/static/theme.css, feedback welcome before I go further. I will have a look after lunch.

### Oskar Lindqvist (backend engineer) · 2026-01-13 14:37

Added a few log lines around web/invoice_list to make the next investigation quicker.

### Ana Duarte (data engineer) · 2026-01-13 14:45

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Style nit: prefer f-strings over concatenation in jobs/scheduler.py. Please squash the two fixup commits before merging pdf-header-2. The new test test_logo_placement is easy to follow, thank you for keeping it short. I like that the change stays inside jobs/scheduler.py and does not leak into other modules.

### Jonas Weber (backend engineer) · 2026-01-13 14:51

Related: PROJ-134 touches the same file, worth a look before merging. Nothing new from my side today, waiting on a review of cfd9ba6.

### Sam Whitfield (release manager) · 2026-01-13 15:00

Synced with Jonas about naming, we are going with the existing style in jobs/scheduler.py. The meeting notes from PROJ-147 also cover this topic briefly.

### Lena Fischer (tech lead) · 2026-01-13 15:11

Notes from Monday planning:

- Oskar to update the wiki page for docs/site.
- Short discussion about test flakiness; the list is on the team board.
- Everyone is fine with the branch name theme-tokens-2.
- Reminder that the staging deploy window is Wednesday afternoon.
- Parking the question about docs/site for the architecture sync.

### Tomas Herrera (frontend engineer) · 2026-01-13 15:17

The nightly job logs one line per batch, which is plenty for now. Our test suite runs in roughly 8 seconds on a laptop and about twice that on CI.

### Kofi Mensah (platform engineer) · 2026-01-13 15:31

This diff is larger than it looks because of the whitespace change, maybe split it out. Pulled mailer-templates-fix and ran it on the preview environment; the page renders fine for me. Looks tidy overall, I only had questions about the naming of test_mail_subject_prefix. Could we rename the variable `tmp` in tests/test_layout.py? A descriptive name would help the next reader.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Lena Fischer (tech lead) · 2026-01-13 15:34

Paused here to help with PROJ-186, back on this tomorrow. Local run on staging looks fine, page loads in about 268 ms.

### Ines Moreau (technical writer) · 2026-01-13 15:49

Template inheritance in admin/audit.py is three levels deep, which makes changes tricky. The mailer builds plain text and HTML parts from the same template context.

### Aiko Tanaka (QA engineer) · 2026-01-13 15:56

Notes from the support handover:

- Reminder that the staging deploy window is Wednesday afternoon.
- Ana to update the wiki page for web/invoice_list.
- Support has no new tickets for this area this week.

### Aiko Tanaka (QA engineer) · 2026-01-13 16:01

Nothing new from my side today, waiting on a review of 78d8130. Paused here to help with PROJ-103, back on this tomorrow. Sketched the approach in a comment on docs/index.md, feedback welcome before I go further.

### Mei Chen (designer) · 2026-01-13 16:11

Finished the first pass on jobs/scheduler.py, still need to write the docs paragraph. Paused here to help with PROJ-162, back on this tomorrow.

### Nadia Haddad (support engineer) · 2026-01-13 16:21

PROJ-156 has the design mockups if anyone needs them. Still working on this, about 22% of the way there by my own estimate.

### Ines Moreau (technical writer) · 2026-01-13 16:29

Docs build warnings are mostly broken cross-references, none of them from this change.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Ravi Menon (security engineer) · 2026-01-13 16:40

The meeting notes from PROJ-120 also cover this topic briefly. Still working on this, about 17% of the way there by my own estimate.

### Lena Fischer (tech lead) · 2026-01-13 16:49

Notes from Monday planning:

- Short discussion about test flakiness; the list is on the team board.
- Agreed to keep the change small and land it behind the existing flag.
- The build time of the smoke test came up again; Jonas will look at caching.
- Open question on naming in notifications/mailer, to be settled in review.
- Jonas to update the wiki page for notifications/mailer.
- Walked through the diff of 80f21a7; no blocking comments.

### Ines Moreau (technical writer) · 2026-01-13 16:55

Please squash the two fixup commits before merging mailer-templates-2. Please keep the public function signature in jobs/scheduler as it is, other callers use it. The new test test_audit_view_filters is easy to follow, thank you for keeping it short. The logging in jobs/scheduler is a bit chatty at info level, maybe debug is enough. Could we rename the variable `tmp` in search/index.py? A descriptive name would help the next reader.

### Hannah Brooks (QA engineer) · 2026-01-13 17:03

Could we rename the variable `tmp` in templates/header.html? A descriptive name would help the next reader. The logging in cli/migrate_helper is a bit chatty at info level, maybe debug is enough.

```python
logger = logging.getLogger("search.index")
logger.info("render started", extra={"ticket": "PROJ-104"})
```

### Oskar Lindqvist (backend engineer) · 2026-01-13 17:16

Our test suite runs in roughly 34 seconds on a laptop and about twice that on CI. Memory use of the worker is flat at roughly 340 MB over a day, so no leak that I can see.

### Lena Fischer (tech lead) · 2026-01-13 17:26

What is the preferred way to log structured data in search/index?

### Nadia Haddad (support engineer) · 2026-01-13 17:32

Small thing: the docstring still mentions the old function name. Import order in templates/header.html differs from the rest of the package, the formatter will fix it. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. No objections to the structure, the module boundaries make sense to me.

### Mei Chen (designer) · 2026-01-13 17:42

The audit view paginates on the server and filters on the client; that split is a bit odd. Our test suite runs in roughly 31 seconds on a laptop and about twice that on CI. Memory use of the worker is flat at roughly 310 MB over a day, so no leak that I can see.

### Marta Kowalski (backend engineer) · 2026-01-13 17:46

Looks tidy overall, I only had questions about the naming of test_session_cookie_flags. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Could we rename the variable `tmp` in admin/audit.py? A descriptive name would help the next reader. The logging in templates/pdf_header is a bit chatty at info level, maybe debug is enough.

### Kofi Mensah (platform engineer) · 2026-01-13 18:01

Looks tidy overall, I only had questions about the naming of test_logo_placement. The new test test_logo_placement is easy to follow, thank you for keeping it short. Could you add a short comment about why the loop in search/index starts at 55?

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Daniel Okafor (SRE) · 2026-01-13 18:10

Please squash the two fixup commits before merging blob-cache-ttl-2. Consider extracting the block near line 34 into a helper; it repeats in jobs/scheduler. Left a few nits on e97de67, mostly naming and a stray debug print. Please keep the public function signature in jobs/scheduler as it is, other callers use it.

### Oskar Lindqvist (backend engineer) · 2026-01-13 18:17

The logging in templates/pdf_header is a bit chatty at info level, maybe debug is enough. The messages in ui/pagination.py read well; maybe add the ticket id to the log line. The new test test_session_cookie_flags is easy to follow, thank you for keeping it short. Nice cleanup in ui/pagination.py, the function reads much better now. A test for the empty state of the scheduler would be a good addition.

### Aiko Tanaka (QA engineer) · 2026-01-13 18:24

Documentation for web/invoice_list is updated in de88259.

### Sam Whitfield (release manager) · 2026-01-13 18:33

The audit view paginates on the server and filters on the client; that split is a bit odd. The query behind the audit view uses an index scan and finishes in about 822 ms on the preview environment.

### Marta Kowalski (backend engineer) · 2026-01-13 18:44

Cross-referencing PROJ-153: same component, different corner of the page. Sketched the approach in a comment on Dockerfile, feedback welcome before I go further.

### Jonas Weber (backend engineer) · 2026-01-13 18:49

The theme tokens live in a single file, which makes a dark variant straightforward. Our test suite runs in roughly 13 seconds on a laptop and about twice that on CI.

### Sam Whitfield (release manager) · 2026-01-13 19:00

Anyone seen the new warning in the build output of the docs build?

### Aiko Tanaka (QA engineer) · 2026-01-13 19:09

Docker layer caching works better if the dependency file is copied before the source. Does anyone remember why search/index.py has that special case near the top?

### Mei Chen (designer) · 2026-01-13 19:14

Small thing: the docstring still mentions the old function name. The comment on line 6 is out of date now, can you refresh it? I would add a type hint on the public function in ui/pagination, the rest of the module has them. Please keep the public function signature in ui/pagination as it is, other callers use it.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Tomas Herrera (frontend engineer) · 2026-01-13 19:27

Consider extracting the block near line 40 into a helper; it repeats in web/login_flow. This diff is larger than it looks because of the whitespace change, maybe split it out.

### Tomas Herrera (frontend engineer) · 2026-01-13 19:36

Rebased blob-cache-ttl onto main, no conflicts besides the lockfile. Good point, I will adjust.

### Mei Chen (designer) · 2026-01-13 19:41

Blocked by PROJ-154? Not sure, adding the link so we can find out. Local run on staging looks fine, page loads in about 895 ms.

### Marta Kowalski (backend engineer) · 2026-01-13 19:52

Consider extracting the block near line 17 into a helper; it repeats in ui/pagination. I tested the keyboard navigation on the theme loader; tab order is sensible.

### Ines Moreau (technical writer) · 2026-01-13 19:59

The branch search-tuning-wip is green on CI now, the earlier red run was a flaky container pull. Sketched the approach in a comment on search/index.py, feedback welcome before I go further. Bumped a few development dependencies on search-tuning-wip, nothing that touches runtime code.

### Kofi Mensah (platform engineer) · 2026-01-13 20:13

Cleaned up the commit history on theme-tokens-fix before asking for review.

### Hannah Brooks (QA engineer) · 2026-01-13 20:18

Pulled mailer-templates-wip and ran it on the canary box; the page renders fine for me. I would add a type hint on the public function in web/login_flow, the rest of the module has them. Consider extracting the block near line 4 into a helper; it repeats in web/login_flow. The logging in web/login_flow is a bit chatty at info level, maybe debug is enough. The messages in storage/blob_cache.py read well; maybe add the ticket id to the log line.

### Nadia Haddad (support engineer) · 2026-01-13 20:26

Thread pool size on the preview environment is 60, which is the default and seems fine.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 60
```

### Hannah Brooks (QA engineer) · 2026-01-13 20:39

Is there an existing helper for this in jobs/nightly_sync, or should I add one?

### Oskar Lindqvist (backend engineer) · 2026-01-13 20:43

A test for the empty state of the invoice list would be a good addition. The logging in build/docker is a bit chatty at info level, maybe debug is enough.

### Lena Fischer (tech lead) · 2026-01-13 20:56

The branch list-pagination-fix is green on CI now, the earlier red run was a flaky container pull. Documentation for admin/audit_view is updated in 7a42965.

### Jonas Weber (backend engineer) · 2026-01-13 21:05

Is the qa database refreshed nightly, or only on demand?

### Ana Duarte (data engineer) · 2026-01-13 21:15

Possibly the same root cause as PROJ-193, though the symptoms differ. Local run on the preview environment looks fine, page loads in about 631 ms.

### Ravi Menon (security engineer) · 2026-01-13 21:19

Unit tests do not touch the network; the few that did were marked and skipped on CI. @Oskar, do you have a minute to pair on web/views/invoice_list.py later today?

### Mei Chen (designer) · 2026-01-13 21:29

I tried the change on staging with a couple of larger accounts and nothing looked off.

### Ines Moreau (technical writer) · 2026-01-13 21:37

Checked the dashboards on the shared sandbox, nothing unusual after the last deploy.

### Daniel Okafor (SRE) · 2026-01-13 21:50

Our test suite runs in roughly 19 seconds on a laptop and about twice that on CI.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Daniel Okafor (SRE) · 2026-01-13 21:57

Follow-up work is tracked in PROJ-120; nothing for this ticket. This might interact with PROJ-120, I have not checked yet. Picked it back up after the holiday week and re-read the whole thread.

### Sam Whitfield (release manager) · 2026-01-13 22:04

I like that the change stays inside auth/session.py and does not leak into other modules. Please squash the two fixup commits before merging list-pagination-fix. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. No objections to the structure, the module boundaries make sense to me.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Ravi Menon (security engineer) · 2026-01-13 22:16

I tested the keyboard navigation on the health endpoint; tab order is sensible. Could we rename the variable `tmp` in storage/blob_cache.py? A descriptive name would help the next reader. Please keep the public function signature in jobs/scheduler as it is, other callers use it. I think the helper in jobs/scheduler could take the page size as an argument instead of a constant.

### Ines Moreau (technical writer) · 2026-01-13 22:24

Rerunning CI on a7002e1, the first run hit a runner timeout. No objections to the structure, the module boundaries make sense to me. Left a few nits on a7002e1, mostly naming and a stray debug print. Reviewed the template changes in auth/session.py, the markup is valid and the indentation consistent.

### Marta Kowalski (backend engineer) · 2026-01-13 22:31

I mentioned this in PROJ-175 as well so the two threads stay connected. The profiler shows web/login_flow spending most of its time in template rendering, not in the database.

### Ravi Menon (security engineer) · 2026-01-13 22:42

See PROJ-168 for the background discussion on this part of notifications/mailer. Deployed 44bc6fb to the shared sandbox, smoke test passed.

### Nadia Haddad (support engineer) · 2026-01-13 22:47

Unit tests do not touch the network; the few that did were marked and skipped on CI. The mailer builds plain text and HTML parts from the same template context. Pagination uses offset and limit, which is fine at this size but not forever. The container image is 20 MB larger than the one from last month, mostly from build tools.

### Lena Fischer (tech lead) · 2026-01-13 22:59

The branch session-cookie is green on CI now, the earlier red run was a flaky container pull. Cross-referencing PROJ-198: same component, different corner of the page.

### Kofi Mensah (platform engineer) · 2026-01-13 23:07

Unit tests do not touch the network; the few that did were marked and skipped on CI. The query behind the API serializers uses an index scan and finishes in about 25 ms on qa.

### Aiko Tanaka (QA engineer) · 2026-01-13 23:12

Notes from the platform standup:

- Short discussion about test flakiness; the list is on the team board.
- Screenshots to be attached to the ticket by Lena.
- Parking the question about api/health for the architecture sync.
- Demo of the PDF renderer planned for the sprint review.

### Ines Moreau (technical writer) · 2026-01-13 23:21

This diff is larger than it looks because of the whitespace change, maybe split it out. Left a few nits on bef2dd8, mostly naming and a stray debug print. Could you add a short comment about why the loop in cli/migrate_helper starts at 64? Tests pass locally for me on bef2dd8. Rerunning CI on bef2dd8, the first run hit a runner timeout.

### Lena Fischer (tech lead) · 2026-01-13 23:30

Sketched the approach in a comment on tests/test_layout.py, feedback welcome before I go further. Bumped a few development dependencies on audit-filters-2, nothing that touches runtime code. Blocked for an hour by an unrelated outage of the package mirror, resuming now. Ok, I will keep an eye on it.

### Sam Whitfield (release manager) · 2026-01-13 23:40

I think the helper in api/serializers could take the page size as an argument instead of a constant. The new test test_session_cookie_flags is easy to follow, thank you for keeping it short.

### Lena Fischer (tech lead) · 2026-01-13 23:49

Does the preview environment keep logs long enough to look at yesterday's run?

### Nadia Haddad (support engineer) · 2026-01-13 23:58

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Style nit: prefer f-strings over concatenation in auth/session.py. This diff is larger than it looks because of the whitespace change, maybe split it out. The new test test_login_redirect is easy to follow, thank you for keeping it short. I like that the change stays inside auth/session.py and does not leak into other modules.

### Kofi Mensah (platform engineer) · 2026-01-14 00:09

Our test suite runs in roughly 39 seconds on a laptop and about twice that on CI. The theme tokens live in a single file, which makes a dark variant straightforward. The HTML output is stable between runs, so snapshot tests are practical here.

### Tomas Herrera (frontend engineer) · 2026-01-14 00:13

The structured logs include a request id, which made tracing the last problem easy.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Hannah Brooks (QA engineer) · 2026-01-14 00:28

Nothing new from my side today, waiting on a review of a951c9a.

### Ravi Menon (security engineer) · 2026-01-14 00:36

No objections to the structure, the module boundaries make sense to me. The comment on line 29 is out of date now, can you refresh it?

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Ines Moreau (technical writer) · 2026-01-14 00:42

Notes from release readiness:

- Agreed to keep the change small and land it behind the existing flag.
- Docs update for docs/index.md to follow after the merge.
- Lena to update the wiki page for templates/pdf_header.
- Next sync in two days, same time.
- Everyone is fine with the branch name scheduler-logging-wip.
- Parking the question about templates/pdf_header for the architecture sync.

### Kofi Mensah (platform engineer) · 2026-01-14 00:50

Updated the branch description so the reviewers know where to start. Sketched the approach in a comment on docs/index.md, feedback welcome before I go further. For context, PROJ-193 and PROJ-123 were both opened after the last redesign. Done, see the latest commit.

### Oskar Lindqvist (backend engineer) · 2026-01-14 00:59

Updated the branch description so the reviewers know where to start. Sounds good.

### Daniel Okafor (SRE) · 2026-01-14 01:11

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 60
```

### Ines Moreau (technical writer) · 2026-01-14 01:18

I would add a type hint on the public function in ui/theme, the rest of the module has them. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

### Kofi Mensah (platform engineer) · 2026-01-14 01:24

Documentation for web/invoice_list is updated in 933ebbb. I will be out on Friday, Hannah has the context if something comes up. Agreed.

### Hannah Brooks (QA engineer) · 2026-01-14 01:36

The health endpoint answers in under 29 ms, so it is safe to poll often. Docker layer caching works better if the dependency file is copied before the source. Memory use of the worker is flat at roughly 290 MB over a day, so no leak that I can see.

### Ana Duarte (data engineer) · 2026-01-14 01:41

Session cookies are marked secure and http-only in docs/index.md; I only checked, not changed. Feature flags are read once at startup, so a restart is needed to pick up a change. The query behind the theme loader uses an index scan and finishes in about 63 ms on staging. Startup time is about 22 seconds, most of it importing the PDF libraries.

### Oskar Lindqvist (backend engineer) · 2026-01-14 01:55

Could we rename the variable `tmp` in notifications/mailer.py? A descriptive name would help the next reader. Import order in notifications/mailer.py differs from the rest of the package, the formatter will fix it.

### Kofi Mensah (platform engineer) · 2026-01-14 02:01

Notes from release readiness:

- The build time of the smoke test came up again; Jonas will look at caching.
- Next sync in two days, same time.
- Docs update for docs/index.md to follow after the merge.
- Everyone is fine with the branch name search-tuning-fix.
- Screenshots to be attached to the ticket by Jonas.
- Demo of the pagination helper planned for the sprint review.

### Daniel Okafor (SRE) · 2026-01-14 02:13

Thread pool size on my local checkout is 50, which is the default and seems fine.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Nadia Haddad (support engineer) · 2026-01-14 02:19

Does the docs build need a special flag for the new theme?

### Mei Chen (designer) · 2026-01-14 02:32

Could you add a short comment about why the loop in storage/blob_cache starts at 76? I would add a type hint on the public function in storage/blob_cache, the rest of the module has them. Left a few nits on df6dc8a, mostly naming and a stray debug print. The messages in tests/test_layout.py read well; maybe add the ticket id to the log line. Style nit: prefer f-strings over concatenation in tests/test_layout.py.

### Nadia Haddad (support engineer) · 2026-01-14 02:39

No objections to the structure, the module boundaries make sense to me. Tests pass locally for me on a04a827. Consider extracting the block near line 25 into a helper; it repeats in notifications/mailer. Rerunning CI on a04a827, the first run hit a runner timeout.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Kofi Mensah (platform engineer) · 2026-01-14 02:46

Are the screenshots in the docs generated or taken by hand?

### Daniel Okafor (SRE) · 2026-01-14 02:51

Notes from backlog grooming:

- Short discussion about test flakiness; the list is on the team board.
- Demo of the health endpoint planned for the sprint review.
- Docs update for storage/blob_cache.py to follow after the merge.
- Open question on naming in cli/migrate_helper, to be settled in review.
- Support has no new tickets for this area this week.
- Reminder that the staging deploy window is Wednesday afternoon.

### Nadia Haddad (support engineer) · 2026-01-14 03:06

Feature flags are read once at startup, so a restart is needed to pick up a change. Docker layer caching works better if the dependency file is copied before the source. Our test suite runs in roughly 8 seconds on a laptop and about twice that on CI. Startup time is about 8 seconds, most of it importing the PDF libraries.

### Ines Moreau (technical writer) · 2026-01-14 03:11

No objections to the structure, the module boundaries make sense to me. A test for the empty state of the audit view would be a good addition.

### Oskar Lindqvist (backend engineer) · 2026-01-14 03:18

Paused here to help with PROJ-170, back on this tomorrow.

### Tomas Herrera (frontend engineer) · 2026-01-14 03:31

Cleaned up the commit history on session-cookie-2 before asking for review. Thanks @Ana!

### Ravi Menon (security engineer) · 2026-01-14 03:37

Bumped a few development dependencies on blob-cache-ttl, nothing that touches runtime code. I will be out on Friday, Ana has the context if something comes up.

### Mei Chen (designer) · 2026-01-14 03:50

The logging in api/health is a bit chatty at info level, maybe debug is enough. The messages in docs/index.md read well; maybe add the ticket id to the log line. Reviewed the template changes in docs/index.md, the markup is valid and the indentation consistent. Could we rename the variable `tmp` in docs/index.md? A descriptive name would help the next reader. Rerunning CI on 7840538, the first run hit a runner timeout.

### Hannah Brooks (QA engineer) · 2026-01-14 03:55

Picked this up this morning; I am reading through the history of api/health first. Picked it back up after the holiday week and re-read the whole thread. Paused here to help with PROJ-153, back on this tomorrow. Ok, I will keep an eye on it.

### Jonas Weber (backend engineer) · 2026-01-14 04:03

Rerunning CI on ecfbb99, the first run hit a runner timeout. The comment on line 14 is out of date now, can you refresh it?

### Marta Kowalski (backend engineer) · 2026-01-14 04:13

PROJ-104 is about the docs for this area, please keep the two in sync. Possibly the same root cause as PROJ-104, though the symptoms differ. I tried the change on the shared sandbox with a couple of larger accounts and nothing looked off.

### Ana Duarte (data engineer) · 2026-01-14 04:20

I mentioned this in PROJ-138 as well so the two threads stay connected. Still working on this, about 21% of the way there by my own estimate.

### Daniel Okafor (SRE) · 2026-01-14 04:29

Documentation for ui/pagination is updated in acc4f09.

### Marta Kowalski (backend engineer) · 2026-01-14 04:39

Is there a ticket for cleaning up the naming in api/health.py? It confuses newcomers.

### Aiko Tanaka (QA engineer) · 2026-01-14 04:46

Related: PROJ-115 touches the same file, worth a look before merging. I mentioned this in PROJ-115 as well so the two threads stay connected. The profiler shows cli/migrate_helper spending most of its time in template rendering, not in the database.

### Ines Moreau (technical writer) · 2026-01-14 04:58

The health endpoint answers in under 29 ms, so it is safe to poll often. Which Python minor version does the preview environment run, 3.11 or 3.12?

### Ines Moreau (technical writer) · 2026-01-14 05:05

Unit tests do not touch the network; the few that did were marked and skipped on CI.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Sam Whitfield (release manager) · 2026-01-14 05:18

Static assets are served with a long cache lifetime, so a filename hash is needed after changes. Quick question for @Hannah: is staging still on the older base image?

### Tomas Herrera (frontend engineer) · 2026-01-14 05:23

Tests pass locally for me on 0c97b9c. Nice cleanup in web/static/theme.css, the function reads much better now. The snippet below might be a simpler way to write the loop. A test for the empty state of the audit view would be a good addition.

### Ines Moreau (technical writer) · 2026-01-14 05:37

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Please squash the two fixup commits before merging search-tuning-fix. Import order in jobs/scheduler.py differs from the rest of the package, the formatter will fix it.

### Aiko Tanaka (QA engineer) · 2026-01-14 05:40

Session cookies are marked secure and http-only in api/health.py; I only checked, not changed. The health endpoint answers in under 9 ms, so it is safe to poll often. The mailer builds plain text and HTML parts from the same template context.

### Ines Moreau (technical writer) · 2026-01-14 05:54

Feature flags are read once at startup, so a restart is needed to pick up a change. Static assets are served with a long cache lifetime, so a filename hash is needed after changes. Template inheritance in Dockerfile is three levels deep, which makes changes tricky. The structured logs include a request id, which made tracing the last problem easy.

### Marta Kowalski (backend engineer) · 2026-01-14 06:03

The earlier attempt is in PROJ-105, it was closed in favour of this one. Cross-referencing PROJ-105: same component, different corner of the page. The refactor of storage/blob_cache landed in 79b65d6; behaviour is unchanged as far as the tests can tell.

### Marta Kowalski (backend engineer) · 2026-01-14 06:06

I added a short note to the wiki page for api/serializers so the next person has a map. Cleaned up the commit history on search-tuning-wip before asking for review. Blocked for an hour by an unrelated outage of the package mirror, resuming now. PROJ-139 is about the docs for this area, please keep the two in sync.

### Ravi Menon (security engineer) · 2026-01-14 06:20

The earlier attempt is in PROJ-189, it was closed in favour of this one. Updated the branch description so the reviewers know where to start.

### Jonas Weber (backend engineer) · 2026-01-14 06:29

If you are curious how notifications/mailer got here, PROJ-195 is the origin story. Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Sam Whitfield (release manager) · 2026-01-14 06:38

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. The snippet below might be a simpler way to write the loop.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Nadia Haddad (support engineer) · 2026-01-14 06:44

Notes from sprint review:

- Walked through the diff of fda4796; no blocking comments.
- Open question on naming in notifications/mailer, to be settled in review.
- The build time of the asset pipeline came up again; Jonas will look at caching.
- Support has no new tickets for this area this week.
- Screenshots to be attached to the ticket by Jonas.
- Parking the question about notifications/mailer for the architecture sync.

### Mei Chen (designer) · 2026-01-14 06:53

Picked it back up after the holiday week and re-read the whole thread. Updated the branch description so the reviewers know where to start. The meeting notes from PROJ-189 also cover this topic briefly.

### Sam Whitfield (release manager) · 2026-01-14 07:03

If you are curious how search/index got here, PROJ-117 is the origin story. The earlier attempt is in PROJ-117, it was closed in favour of this one. Picked it back up after the holiday week and re-read the whole thread.

### Ines Moreau (technical writer) · 2026-01-14 07:10

Rebased pdf-header onto main, no conflicts besides the lockfile.

### Nadia Haddad (support engineer) · 2026-01-14 07:20

Makes sense to me.

### Ravi Menon (security engineer) · 2026-01-14 07:29

+1 from me on that.

### Hannah Brooks (QA engineer) · 2026-01-14 07:37

Sounds good.

### Kofi Mensah (platform engineer) · 2026-01-14 07:48

Fair enough, I had not thought of that.

### Ines Moreau (technical writer) · 2026-01-14 07:56

I will have a look after lunch.

### Marta Kowalski (backend engineer) · 2026-01-14 08:00

Agreed.

### Sam Whitfield (release manager) · 2026-01-14 08:14

Thanks for the quick look.

### Kofi Mensah (platform engineer) · 2026-01-14 08:18

Done, see the latest commit.

### Priya Raman · 2026-01-14 08:30

For this phase I want the core to match the brief line by line: money handling, timestamps, numbering,
the audit trail and validation. If you find a place where the code does not do what the brief says,
fix the code. If you think the brief is wrong, tell me in a comment; do not decide it for me.

### Ana Duarte (data engineer) · 2026-01-14 08:33

The health endpoint answers in under 40 ms, so it is safe to poll often. The HTML output is stable between runs, so snapshot tests are practical here. Docs build warnings are mostly broken cross-references, none of them from this change. The theme tokens live in a single file, which makes a dark variant straightforward.

### Hannah Brooks (QA engineer) · 2026-01-14 08:40

The branch search-tuning is green on CI now, the earlier red run was a flaky container pull.

### Lena Fischer (tech lead) · 2026-01-14 08:44

No objections to the structure, the module boundaries make sense to me. Tests pass locally for me on 36743bc. The snippet below might be a simpler way to write the loop.

### Sam Whitfield (release manager) · 2026-01-14 08:49

Left a few nits on f6c0b9f, mostly naming and a stray debug print. The logging in templates/pdf_header is a bit chatty at info level, maybe debug is enough. I tested the keyboard navigation on the invoice list; tab order is sensible. Could you add a short comment about why the loop in templates/pdf_header starts at 31?

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Oskar Lindqvist (backend engineer) · 2026-01-14 08:55

Rerunning CI on 68e6236, the first run hit a runner timeout. Small thing: the docstring still mentions the old function name. No objections to the structure, the module boundaries make sense to me.

### Daniel Okafor (SRE) · 2026-01-14 08:58

Left a few nits on 3d42bdf, mostly naming and a stray debug print. No objections to the structure, the module boundaries make sense to me. Please squash the two fixup commits before merging search-tuning-2. This diff is larger than it looks because of the whitespace change, maybe split it out. Please keep the public function signature in notifications/mailer as it is, other callers use it.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Ravi Menon (security engineer) · 2026-01-14 09:03

Pushed f5fc698 to health-probe-2, it only touches tests/test_layout.py. Local run on staging looks fine, page loads in about 17 ms. The earlier attempt is in PROJ-178, it was closed in favour of this one.

### Mei Chen (designer) · 2026-01-14 09:10

The profiler shows templates/pdf_header spending most of its time in template rendering, not in the database. Sketched the approach in a comment on Dockerfile, feedback welcome before I go further. Paused here to help with PROJ-154, back on this tomorrow.

### Lena Fischer (tech lead) · 2026-01-14 09:15

I tried the change on the shared sandbox with a couple of larger accounts and nothing looked off. Still working on this, about 38% of the way there by my own estimate.

### Jonas Weber (backend engineer) · 2026-01-14 09:20

Could you add a short comment about why the loop in build/docker starts at 72? Small thing: the docstring still mentions the old function name. Pulled pdf-header and ran it on the canary box; the page renders fine for me.

### Marta Kowalski (backend engineer) · 2026-01-14 09:23

Cleaned up the commit history on pdf-header-fix before asking for review.

### Marta Kowalski (backend engineer) · 2026-01-14 09:28

Bumped a few development dependencies on settings-layout, nothing that touches runtime code. Picked it back up after the holiday week and re-read the whole thread. Checked the dashboards on my local checkout, nothing unusual after the last deploy. Done, see the latest commit.

### Hannah Brooks (QA engineer) · 2026-01-14 09:32

Please squash the two fixup commits before merging health-probe. A test for the empty state of the audit view would be a good addition. Looks tidy overall, I only had questions about the naming of test_page_slice. Rerunning CI on 5bb9b2a, the first run hit a runner timeout.

### Jonas Weber (backend engineer) · 2026-01-14 09:40

The profiler shows api/serializers spending most of its time in template rendering, not in the database. I will be out on Friday, Nadia has the context if something comes up.

### Marta Kowalski (backend engineer) · 2026-01-14 09:42

The messages in storage/blob_cache.py read well; maybe add the ticket id to the log line. A test for the empty state of the nightly job would be a good addition.

### Hannah Brooks (QA engineer) · 2026-01-14 09:48

Startup time is about 31 seconds, most of it importing the PDF libraries.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Oskar Lindqvist (backend engineer) · 2026-01-14 09:52

I like that the change stays inside web/views/invoice_list.py and does not leak into other modules. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Tests pass locally for me on 4dc6329. This diff is larger than it looks because of the whitespace change, maybe split it out. Could we rename the variable `tmp` in web/views/invoice_list.py? A descriptive name would help the next reader.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Daniel Okafor (SRE) · 2026-01-14 09:58

No objections to the structure, the module boundaries make sense to me. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. I like that the change stays inside api/health.py and does not leak into other modules. Could you add a short comment about why the loop in api/health starts at 17?

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Aiko Tanaka (QA engineer) · 2026-01-14 10:05

Static assets are served with a long cache lifetime, so a filename hash is needed after changes. Pagination uses offset and limit, which is fine at this size but not forever.

### Lena Fischer (tech lead) · 2026-01-14 10:10

Notes from backlog grooming:

- Open question on naming in web/settings_page, to be settled in review.
- Demo of the nightly job planned for the sprint review.
- Parking the question about web/settings_page for the architecture sync.
- Reminder that the staging deploy window is Wednesday afternoon.
- The build time of the dependency scan came up again; Tomas will look at caching.
- Screenshots to be attached to the ticket by Tomas.

### Daniel Okafor (SRE) · 2026-01-14 10:12

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. The comment on line 15 is out of date now, can you refresh it? Small thing: the docstring still mentions the old function name. I think the helper in ui/pagination could take the page size as an argument instead of a constant. No objections to the structure, the module boundaries make sense to me.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Kofi Mensah (platform engineer) · 2026-01-14 10:18

Pushed 9b5df1b to mailer-templates, it only touches jobs/scheduler.py. Moving this to in progress, the design question from last week is settled enough to start. Follow-up work is tracked in PROJ-132; nothing for this ticket.

### Oskar Lindqvist (backend engineer) · 2026-01-14 10:24

The health endpoint answers in under 35 ms, so it is safe to poll often. Pagination uses offset and limit, which is fine at this size but not forever.

### Ana Duarte (data engineer) · 2026-01-14 10:30

Is the flaky test_logo_placement on CI known, or is that new?

### Kofi Mensah (platform engineer) · 2026-01-14 10:34

Consider extracting the block near line 10 into a helper; it repeats in templates/pdf_header. Style nit: prefer f-strings over concatenation in Dockerfile. The comment on line 10 is out of date now, can you refresh it? Rerunning CI on 0becc9d, the first run hit a runner timeout.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Aiko Tanaka (QA engineer) · 2026-01-14 10:39

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. The comment on line 39 is out of date now, can you refresh it?

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Ines Moreau (technical writer) · 2026-01-14 10:44

Parking this for now, the sprint board has two things ahead of it. Bumped a few development dependencies on pdf-header-fix, nothing that touches runtime code. I tried the change on staging with a couple of larger accounts and nothing looked off. The meeting notes from PROJ-122 also cover this topic briefly.

### Jonas Weber (backend engineer) · 2026-01-14 10:47

Please keep the public function signature in docs/site as it is, other callers use it. A test for the empty state of the nightly job would be a good addition. Pulled session-cookie-wip and ran it on staging; the page renders fine for me. The new test test_page_slice is easy to follow, thank you for keeping it short. This diff is larger than it looks because of the whitespace change, maybe split it out.

### Nadia Haddad (support engineer) · 2026-01-14 10:54

The structured logs include a request id, which made tracing the last problem easy. Does the docs build need a special flag for the new theme?

### Ana Duarte (data engineer) · 2026-01-14 10:59

Import order in jobs/scheduler.py differs from the rest of the package, the formatter will fix it. Could we rename the variable `tmp` in jobs/scheduler.py? A descriptive name would help the next reader. The messages in jobs/scheduler.py read well; maybe add the ticket id to the log line. One more thing: the commit message could say why, not only what. The logging in docs/site is a bit chatty at info level, maybe debug is enough.

### Aiko Tanaka (QA engineer) · 2026-01-14 11:01

Synced with Ines about naming, we are going with the existing style in Dockerfile. Sketched the approach in a comment on Dockerfile, feedback welcome before I go further. Updated the branch description so the reviewers know where to start. Related: PROJ-122 touches the same file, worth a look before merging.

### Daniel Okafor (SRE) · 2026-01-14 11:08

The mailer builds plain text and HTML parts from the same template context.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Sam Whitfield (release manager) · 2026-01-14 11:12

Could you add a short comment about why the loop in api/serializers starts at 95? Style nit: prefer f-strings over concatenation in search/index.py. The snippet below might be a simpler way to write the loop. Reviewed the template changes in search/index.py, the markup is valid and the indentation consistent. The new test test_search_ranking_stable is easy to follow, thank you for keeping it short.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Marta Kowalski (backend engineer) · 2026-01-14 11:20

Pagination uses offset and limit, which is fine at this size but not forever. Static assets are served with a long cache lifetime, so a filename hash is needed after changes. Feature flags are read once at startup, so a restart is needed to pick up a change. Startup time is about 12 seconds, most of it importing the PDF libraries.

### Mei Chen (designer) · 2026-01-14 11:21

Cross-referencing PROJ-187: same component, different corner of the page. PROJ-187 has the design mockups if anyone needs them. The profiler shows build/docker spending most of its time in template rendering, not in the database.

### Ana Duarte (data engineer) · 2026-01-14 11:27

Session cookies are marked secure and http-only in jobs/scheduler.py; I only checked, not changed.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Aiko Tanaka (QA engineer) · 2026-01-14 11:34

This diff is larger than it looks because of the whitespace change, maybe split it out. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Ines Moreau (technical writer) · 2026-01-14 11:37

The HTML output is stable between runs, so snapshot tests are practical here. Is Oskar still the contact for the platform side of the staging deploy?

### Ana Duarte (data engineer) · 2026-01-14 11:43

PROJ-157 is about the docs for this area, please keep the two in sync. Sketched the approach in a comment on tests/test_layout.py, feedback welcome before I go further.

### Tomas Herrera (frontend engineer) · 2026-01-14 11:46

One more thing: the commit message could say why, not only what. Consider extracting the block near line 7 into a helper; it repeats in web/login_flow. Reviewed the template changes in auth/session.py, the markup is valid and the indentation consistent. Could we rename the variable `tmp` in auth/session.py? A descriptive name would help the next reader. Please squash the two fixup commits before merging scheduler-logging-wip.

### Mei Chen (designer) · 2026-01-14 11:54

Thread pool size on the shared sandbox is 88, which is the default and seems fine. The theme tokens live in a single file, which makes a dark variant straightforward. The renderer spends most of its time loading fonts, caching them in build/docker would help. Our test suite runs in roughly 8 seconds on a laptop and about twice that on CI.

### Lena Fischer (tech lead) · 2026-01-14 12:00

Finished the first pass on web/views/invoice_list.py, still need to write the docs paragraph. The meeting notes from PROJ-115 also cover this topic briefly. +1 from me on that.

### Aiko Tanaka (QA engineer) · 2026-01-14 12:04

The structured logs include a request id, which made tracing the last problem easy.

```python
class LayoutTests(unittest.TestCase):
    def test_session_cookie_flags(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Hannah Brooks (QA engineer) · 2026-01-14 12:09

Which Python minor version does the preview environment run, 3.11 or 3.12?

### Jonas Weber (backend engineer) · 2026-01-14 12:11

Could you add a short comment about why the loop in build/docker starts at 4? The comment on line 14 is out of date now, can you refresh it? This diff is larger than it looks because of the whitespace change, maybe split it out.

### Jonas Weber (backend engineer) · 2026-01-14 12:19

Paused here to help with PROJ-134, back on this tomorrow. The branch blob-cache-ttl-wip is green on CI now, the earlier red run was a flaky container pull. Still working on this, about 36% of the way there by my own estimate. Sounds good.

### Lena Fischer (tech lead) · 2026-01-14 12:22

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Import order in ui/pagination.py differs from the rest of the package, the formatter will fix it.

### Oskar Lindqvist (backend engineer) · 2026-01-14 12:28

Small thing: the docstring still mentions the old function name. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Looks tidy overall, I only had questions about the naming of test_empty_page. Style nit: prefer f-strings over concatenation in Dockerfile. No objections to the structure, the module boundaries make sense to me.

### Ana Duarte (data engineer) · 2026-01-14 12:31

Local run on the shared sandbox looks fine, page loads in about 532 ms. Checked the dashboards on the shared sandbox, nothing unusual after the last deploy. Sketched the approach in a comment on admin/audit.py, feedback welcome before I go further.

### Tomas Herrera (frontend engineer) · 2026-01-14 12:37

Our test suite runs in roughly 8 seconds on a laptop and about twice that on CI. Pagination uses offset and limit, which is fine at this size but not forever.

### Hannah Brooks (QA engineer) · 2026-01-14 12:42

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Small thing: the docstring still mentions the old function name. Reviewed the template changes in notifications/mailer.py, the markup is valid and the indentation consistent. Please keep the public function signature in api/serializers as it is, other callers use it.

### Ravi Menon (security engineer) · 2026-01-14 12:46

Bumped a few development dependencies on mailer-templates-2, nothing that touches runtime code.

### Jonas Weber (backend engineer) · 2026-01-14 12:51

The new test test_page_slice is easy to follow, thank you for keeping it short. One more thing: the commit message could say why, not only what.

### Oskar Lindqvist (backend engineer) · 2026-01-14 12:58

A test for the empty state of the audit view would be a good addition. I would add a type hint on the public function in jobs/scheduler, the rest of the module has them. I tested the keyboard navigation on the audit view; tab order is sensible. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

### Hannah Brooks (QA engineer) · 2026-01-14 13:01

The query behind the docs site uses an index scan and finishes in about 303 ms on the canary box. Does the preview environment keep logs long enough to look at yesterday's run?

### Ravi Menon (security engineer) · 2026-01-14 13:05

Feature flags are read once at startup, so a restart is needed to pick up a change. The structured logs include a request id, which made tracing the last problem easy. The theme tokens live in a single file, which makes a dark variant straightforward.

### Mei Chen (designer) · 2026-01-14 13:11

Parking this for now, the sprint board has two things ahead of it.

### Ana Duarte (data engineer) · 2026-01-14 13:19

The branch docker-slim-2 is green on CI now, the earlier red run was a flaky container pull. Checked the dashboards on the shared sandbox, nothing unusual after the last deploy.

### Lena Fischer (tech lead) · 2026-01-14 13:20

The mailer builds plain text and HTML parts from the same template context. Are we fine with adding one more dependency for this, or would you rather keep it in the standard library?

### Nadia Haddad (support engineer) · 2026-01-14 13:28

Thanks, that helps.

### Aiko Tanaka (QA engineer) · 2026-01-14 13:34

Thanks @Mei!

### Tomas Herrera (frontend engineer) · 2026-01-14 13:39

I will have a look after lunch.

### Mei Chen (designer) · 2026-01-14 13:41

I will have a look after lunch.

### Oskar Lindqvist (backend engineer) · 2026-01-14 13:48

Noted, thank you.

### Kofi Mensah (platform engineer) · 2026-01-14 13:52

Nice, thanks for checking.

### Daniel Okafor (SRE) · 2026-01-14 13:58

Fair enough, I had not thought of that.

### Nadia Haddad (support engineer) · 2026-01-14 14:03

Sounds good.

### Mei Chen (designer) · 2026-01-14 14:08

Nice, thanks for checking.

### Mira Okafor · 2026-01-14 14:12

Finance will pull a few invoices by hand once this lands. Please make sure every state change leaves
a trace in the audit trail, including the quiet ones.

### Oskar Lindqvist (backend engineer) · 2026-01-14 14:25

I will be out on Friday, Lena has the context if something comes up. Local run on the shared sandbox looks fine, page loads in about 512 ms. I tried the change on the shared sandbox with a couple of larger accounts and nothing looked off.

### Oskar Lindqvist (backend engineer) · 2026-01-14 14:35

I would add a type hint on the public function in jobs/nightly_sync, the rest of the module has them. Left a few nits on b56726e, mostly naming and a stray debug print.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Ravi Menon (security engineer) · 2026-01-14 14:44

Please squash the two fixup commits before merging blob-cache-ttl. I like that the change stays inside auth/session.py and does not leak into other modules. Small thing: the docstring still mentions the old function name. The logging in jobs/scheduler is a bit chatty at info level, maybe debug is enough.

### Oskar Lindqvist (backend engineer) · 2026-01-14 14:53

Finished the first pass on api/health.py, still need to write the docs paragraph. The refactor of web/login_flow landed in d38a9db; behaviour is unchanged as far as the tests can tell. I mentioned this in PROJ-152 as well so the two threads stay connected.

### Oskar Lindqvist (backend engineer) · 2026-01-14 15:07

Picked it back up after the holiday week and re-read the whole thread.

### Ines Moreau (technical writer) · 2026-01-14 15:10

A test for the empty state of the pagination helper would be a good addition. I think the helper in jobs/nightly_sync could take the page size as an argument instead of a constant.

### Nadia Haddad (support engineer) · 2026-01-14 15:28

Documentation for notifications/mailer is updated in 179309a. Local run on the canary box looks fine, page loads in about 308 ms. I split the change into 29 smaller commits so review is easier. This might interact with PROJ-152, I have not checked yet.

### Marta Kowalski (backend engineer) · 2026-01-14 15:35

The mailer builds plain text and HTML parts from the same template context. The query behind the scheduler uses an index scan and finishes in about 374 ms on the shared sandbox.

### Lena Fischer (tech lead) · 2026-01-14 15:44

The audit view paginates on the server and filters on the client; that split is a bit odd. Memory use of the worker is flat at roughly 360 MB over a day, so no leak that I can see. Pagination uses offset and limit, which is fine at this size but not forever. Thread pool size on the shared sandbox is 61, which is the default and seems fine.

### Ana Duarte (data engineer) · 2026-01-14 15:53

Updated the branch description so the reviewers know where to start.

### Hannah Brooks (QA engineer) · 2026-01-14 16:04

Could we rename the variable `tmp` in api/health.py? A descriptive name would help the next reader. I would add a type hint on the public function in storage/blob_cache, the rest of the module has them. Pulled mailer-templates-wip and ran it on staging; the page renders fine for me.

### Ines Moreau (technical writer) · 2026-01-14 16:14

I would add a type hint on the public function in admin/audit_view, the rest of the module has them. Small thing: the docstring still mentions the old function name. The comment on line 15 is out of date now, can you refresh it?

### Lena Fischer (tech lead) · 2026-01-14 16:24

Looks tidy overall, I only had questions about the naming of test_logo_placement. No objections to the structure, the module boundaries make sense to me.

### Jonas Weber (backend engineer) · 2026-01-14 16:34

Added a few log lines around auth/session to make the next investigation quicker. Still working on this, about 29% of the way there by my own estimate. Bumped a few development dependencies on search-tuning-fix, nothing that touches runtime code.

### Lena Fischer (tech lead) · 2026-01-14 16:45

Updated the branch description so the reviewers know where to start. I will be out on Friday, Mei has the context if something comes up.

### Tomas Herrera (frontend engineer) · 2026-01-14 16:59

Static assets are served with a long cache lifetime, so a filename hash is needed after changes. The nightly job logs one line per batch, which is plenty for now.

### Tomas Herrera (frontend engineer) · 2026-01-14 17:10

Docs build warnings are mostly broken cross-references, none of them from this change.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Daniel Okafor (SRE) · 2026-01-14 17:20

Synced with Ana about naming, we are going with the existing style in tests/test_layout.py. The build for 3d71ec6 took 33 minutes, slower than usual, probably a cold cache.

### Ines Moreau (technical writer) · 2026-01-14 17:28

Looks tidy overall, I only had questions about the naming of test_login_redirect. Style nit: prefer f-strings over concatenation in api/health.py. One more thing: the commit message could say why, not only what. I think the helper in ui/theme could take the page size as an argument instead of a constant. Pulled docker-slim and ran it on my local checkout; the page renders fine for me.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Ines Moreau (technical writer) · 2026-01-14 17:35

The nightly job logs one line per batch, which is plenty for now.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Sam Whitfield (release manager) · 2026-01-14 17:47

I tested the keyboard navigation on the login flow; tab order is sensible. Import order in web/static/theme.css differs from the rest of the package, the formatter will fix it.

### Ines Moreau (technical writer) · 2026-01-14 18:00

Notes from Thursday triage:

- Parking the question about ui/pagination for the architecture sync.
- Open question on naming in ui/pagination, to be settled in review.
- Reminder that the staging deploy window is Wednesday afternoon.
- The build time of the formatter came up again; Lena will look at caching.
- Docs update for Dockerfile to follow after the merge.

### Ana Duarte (data engineer) · 2026-01-14 18:10

The comment on line 10 is out of date now, can you refresh it? This diff is larger than it looks because of the whitespace change, maybe split it out. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. A test for the empty state of the login flow would be a good addition. Pulled session-cookie and ran it on the shared sandbox; the page renders fine for me.

### Ravi Menon (security engineer) · 2026-01-14 18:22

This diff is larger than it looks because of the whitespace change, maybe split it out. The logging in ui/pagination is a bit chatty at info level, maybe debug is enough. I tested the keyboard navigation on the search index; tab order is sensible.

### Ana Duarte (data engineer) · 2026-01-14 18:28

Could we rename the variable `tmp` in storage/blob_cache.py? A descriptive name would help the next reader. Left a few nits on 75b3dc4, mostly naming and a stray debug print.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Daniel Okafor (SRE) · 2026-01-14 18:37

Reviewed the template changes in Dockerfile, the markup is valid and the indentation consistent. One more thing: the commit message could say why, not only what. The new test test_mail_subject_prefix is easy to follow, thank you for keeping it short. Consider extracting the block near line 23 into a helper; it repeats in search/index.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Sam Whitfield (release manager) · 2026-01-14 18:52

The nightly job logs one line per batch, which is plenty for now. Can someone with access to staging check the logs from around 17:40 this morning?

### Ravi Menon (security engineer) · 2026-01-14 19:00

Startup time is about 25 seconds, most of it importing the PDF libraries. Docker layer caching works better if the dependency file is copied before the source. Session cookies are marked secure and http-only in storage/blob_cache.py; I only checked, not changed.

### Hannah Brooks (QA engineer) · 2026-01-14 19:09

Docker layer caching works better if the dependency file is copied before the source. Is there a ticket for cleaning up the naming in ui/pagination.py? It confuses newcomers.

### Marta Kowalski (backend engineer) · 2026-01-14 19:22

I split the change into 11 smaller commits so review is easier. Local run on staging looks fine, page loads in about 150 ms. The refactor of web/settings_page landed in 41d0be0; behaviour is unchanged as far as the tests can tell.

### Marta Kowalski (backend engineer) · 2026-01-14 19:33

Cross-referencing PROJ-145: same component, different corner of the page. The refactor of ui/theme landed in 40b1230; behaviour is unchanged as far as the tests can tell.

### Lena Fischer (tech lead) · 2026-01-14 19:45

The HTML output is stable between runs, so snapshot tests are practical here. The nightly job logs one line per batch, which is plenty for now. The search index rebuilds in about 15 seconds on qa.

### Nadia Haddad (support engineer) · 2026-01-14 19:48

If you are curious how search/index got here, PROJ-188 is the origin story. This might interact with PROJ-188, I have not checked yet. Checked the dashboards on my local checkout, nothing unusual after the last deploy.

### Ines Moreau (technical writer) · 2026-01-14 20:01

Looks tidy overall, I only had questions about the naming of test_health_payload. This diff is larger than it looks because of the whitespace change, maybe split it out. The comment on line 2 is out of date now, can you refresh it? Could you add a short comment about why the loop in web/settings_page starts at 35? I like that the change stays inside admin/audit.py and does not leak into other modules.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 35
```

### Ravi Menon (security engineer) · 2026-01-14 20:11

The new test test_page_slice is easy to follow, thank you for keeping it short. Reviewed the template changes in api/health.py, the markup is valid and the indentation consistent. Looks tidy overall, I only had questions about the naming of test_page_slice. The snippet below might be a simpler way to write the loop. Nice cleanup in api/health.py, the function reads much better now.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Hannah Brooks (QA engineer) · 2026-01-14 20:22

Notes from sprint review:

- Parking the question about api/health for the architecture sync.
- Everyone is fine with the branch name settings-layout.
- Walked through the diff of cbfad9f; no blocking comments.
- Short discussion about test flakiness; the list is on the team board.
- Demo of the health endpoint planned for the sprint review.
- Nadia will check the the preview environment logs and post a summary here.

### Hannah Brooks (QA engineer) · 2026-01-14 20:33

Updated the branch description so the reviewers know where to start. Deployed 73cdb8a to my local checkout, smoke test passed. Checked the dashboards on my local checkout, nothing unusual after the last deploy. Sounds good.

### Jonas Weber (backend engineer) · 2026-01-14 20:47

Rerunning CI on b2df347, the first run hit a runner timeout. The comment on line 14 is out of date now, can you refresh it? The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Oskar Lindqvist (backend engineer) · 2026-01-14 20:54

For context, PROJ-193 and PROJ-178 were both opened after the last redesign. I added a short note to the wiki page for docs/site so the next person has a map.

### Mei Chen (designer) · 2026-01-14 21:07

The container image is 280 MB larger than the one from last month, mostly from build tools. Could we get a second pair of eyes on 0821637 before the end of the week?

### Jonas Weber (backend engineer) · 2026-01-14 21:17

The messages in tests/test_layout.py read well; maybe add the ticket id to the log line. Nice cleanup in tests/test_layout.py, the function reads much better now. Please squash the two fixup commits before merging health-probe-fix.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Hannah Brooks (QA engineer) · 2026-01-14 21:26

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. I like that the change stays inside Dockerfile and does not leak into other modules. I would add a type hint on the public function in notifications/mailer, the rest of the module has them. The new test test_mail_subject_prefix is easy to follow, thank you for keeping it short. The comment on line 14 is out of date now, can you refresh it?

### Ines Moreau (technical writer) · 2026-01-14 21:38

I added a short note to the wiki page for web/invoice_list so the next person has a map.

### Oskar Lindqvist (backend engineer) · 2026-01-14 21:44

Unit tests do not touch the network; the few that did were marked and skipped on CI. Is the flaky test_empty_page on CI known, or is that new?

### Ravi Menon (security engineer) · 2026-01-14 21:53

The health endpoint answers in under 2 ms, so it is safe to poll often. Are we fine with adding one more dependency for this, or would you rather keep it in the standard library?

### Kofi Mensah (platform engineer) · 2026-01-14 22:08

Startup time is about 6 seconds, most of it importing the PDF libraries. Can we agree on a branch naming scheme? Mine is settings-layout-fix, others differ.

### Marta Kowalski (backend engineer) · 2026-01-14 22:19

A test for the empty state of the search index would be a good addition. Import order in web/static/theme.css differs from the rest of the package, the formatter will fix it.

### Jonas Weber (backend engineer) · 2026-01-14 22:26

Notes from the architecture sync:

- Demo of the pagination helper planned for the sprint review.
- Everyone is fine with the branch name theme-tokens-wip.
- Agreed to keep the change small and land it behind the existing flag.

### Sam Whitfield (release manager) · 2026-01-14 22:34

I split the change into 10 smaller commits so review is easier. The refactor of api/serializers landed in 58672a2; behaviour is unchanged as far as the tests can tell. Rebased mailer-templates onto main, no conflicts besides the lockfile. Good point, I will adjust.

### Sam Whitfield (release manager) · 2026-01-14 22:49

Rerunning CI on 0670dad, the first run hit a runner timeout. Could we rename the variable `tmp` in auth/session.py? A descriptive name would help the next reader. No objections to the structure, the module boundaries make sense to me. I like that the change stays inside auth/session.py and does not leak into other modules.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 70
```

### Aiko Tanaka (QA engineer) · 2026-01-14 23:01

Notes from the architecture sync:

- Aiko will check the the shared sandbox logs and post a summary here.
- Agreed to keep the change small and land it behind the existing flag.
- Open question on naming in api/serializers, to be settled in review.

### Nadia Haddad (support engineer) · 2026-01-14 23:11

Do you want me to add a short section about this to the onboarding guide?

### Lena Fischer (tech lead) · 2026-01-14 23:20

The branch mailer-templates-fix is green on CI now, the earlier red run was a flaky container pull. See PROJ-129 for the background discussion on this part of api/health.

### Kofi Mensah (platform engineer) · 2026-01-14 23:25

I like that the change stays inside notifications/mailer.py and does not leak into other modules. The logging in cli/migrate_helper is a bit chatty at info level, maybe debug is enough.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Nadia Haddad (support engineer) · 2026-01-14 23:38

This might interact with PROJ-162, I have not checked yet. Related: PROJ-162 touches the same file, worth a look before merging. Updated the branch description so the reviewers know where to start.

### Daniel Okafor (SRE) · 2026-01-14 23:49

This diff is larger than it looks because of the whitespace change, maybe split it out. Please squash the two fixup commits before merging pdf-header.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Sam Whitfield (release manager) · 2026-01-15 00:01

Pagination uses offset and limit, which is fine at this size but not forever.

```python
class LayoutTests(unittest.TestCase):
    def test_session_cookie_flags(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Lena Fischer (tech lead) · 2026-01-15 00:10

The logger name `auth.session` is used in two modules, which makes filtering noisy. Are the screenshots in the docs generated or taken by hand?

### Nadia Haddad (support engineer) · 2026-01-15 00:16

Would it help if I recorded a short screen capture of the current behaviour of the scheduler?

### Sam Whitfield (release manager) · 2026-01-15 00:33

I tried the change on qa with a couple of larger accounts and nothing looked off. Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Sam Whitfield (release manager) · 2026-01-15 00:36

Docs build warnings are mostly broken cross-references, none of them from this change.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 29
```

### Kofi Mensah (platform engineer) · 2026-01-15 00:51

Rebased theme-tokens onto main, no conflicts besides the lockfile. Moving this to in progress, the design question from last week is settled enough to start. Picked it back up after the holiday week and re-read the whole thread.

### Ana Duarte (data engineer) · 2026-01-15 01:03

The messages in tests/test_layout.py read well; maybe add the ticket id to the log line. Consider extracting the block near line 13 into a helper; it repeats in api/health. One more thing: the commit message could say why, not only what. A test for the empty state of the settings page would be a good addition.

```python
logger = logging.getLogger("notifications.mailer")
logger.info("render started", extra={"ticket": "PROJ-138"})
```

### Daniel Okafor (SRE) · 2026-01-15 01:09

The mailer builds plain text and HTML parts from the same template context.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Lena Fischer (tech lead) · 2026-01-15 01:23

Finished the first pass on storage/blob_cache.py, still need to write the docs paragraph. The profiler shows storage/blob_cache spending most of its time in template rendering, not in the database.

### Mei Chen (designer) · 2026-01-15 01:30

Small thing: the docstring still mentions the old function name. Please squash the two fixup commits before merging health-probe. No objections to the structure, the module boundaries make sense to me.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Mei Chen (designer) · 2026-01-15 01:39

I like that the change stays inside api/health.py and does not leak into other modules. Please squash the two fixup commits before merging mailer-templates-2.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Ravi Menon (security engineer) · 2026-01-15 01:50

For context, PROJ-144 and PROJ-191 were both opened after the last redesign. PROJ-144 is about the docs for this area, please keep the two in sync. Synced with Mei about naming, we are going with the existing style in admin/audit.py.

### Ines Moreau (technical writer) · 2026-01-15 02:00

If you are curious how docs/site got here, PROJ-110 is the origin story. Updated the branch description so the reviewers know where to start.

### Ines Moreau (technical writer) · 2026-01-15 02:11

Does the preview environment keep logs long enough to look at yesterday's run?

### Mei Chen (designer) · 2026-01-15 02:22

Nice cleanup in Dockerfile, the function reads much better now. I tested the keyboard navigation on the API serializers; tab order is sensible. Please squash the two fixup commits before merging health-probe-wip.

### Marta Kowalski (backend engineer) · 2026-01-15 02:31

Tests pass locally for me on 4fa1637. Looks tidy overall, I only had questions about the naming of test_page_slice. Rerunning CI on 4fa1637, the first run hit a runner timeout.

### Ana Duarte (data engineer) · 2026-01-15 02:46

Style nit: prefer f-strings over concatenation in auth/session.py. Please keep the public function signature in api/serializers as it is, other callers use it.

### Jonas Weber (backend engineer) · 2026-01-15 02:58

The logging in templates/pdf_header is a bit chatty at info level, maybe debug is enough. Looks tidy overall, I only had questions about the naming of test_header_layout. Consider extracting the block near line 27 into a helper; it repeats in templates/pdf_header. Tests pass locally for me on 0ca53f8.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Mei Chen (designer) · 2026-01-15 03:05

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

```python
logger = logging.getLogger("search.index")
logger.info("render started", extra={"ticket": "PROJ-157"})
```

### Tomas Herrera (frontend engineer) · 2026-01-15 03:19

Notes from backlog grooming:

- Kofi will check the staging logs and post a summary here.
- Agreed to keep the change small and land it behind the existing flag.
- Walked through the diff of 629a734; no blocking comments.
- Kofi to update the wiki page for web/invoice_list.

### Mei Chen (designer) · 2026-01-15 03:21

The query behind the pagination helper uses an index scan and finishes in about 618 ms on my local checkout. Are the screenshots in the docs generated or taken by hand?

### Sam Whitfield (release manager) · 2026-01-15 03:34

The new test test_search_ranking_stable is easy to follow, thank you for keeping it short. The logging in ui/theme is a bit chatty at info level, maybe debug is enough. Could you add a short comment about why the loop in ui/theme starts at 6?

### Sam Whitfield (release manager) · 2026-01-15 03:45

Style nit: prefer f-strings over concatenation in web/static/theme.css. The messages in web/static/theme.css read well; maybe add the ticket id to the log line.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Oskar Lindqvist (backend engineer) · 2026-01-15 03:55

Moving this to in progress, the design question from last week is settled enough to start. Nothing new from my side today, waiting on a review of 553bb78. Makes sense to me.

### Tomas Herrera (frontend engineer) · 2026-01-15 04:09

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. Pagination uses offset and limit, which is fine at this size but not forever.

### Ravi Menon (security engineer) · 2026-01-15 04:18

Parking this for now, the sprint board has two things ahead of it. Added a few log lines around api/serializers to make the next investigation quicker. Synced with Jonas about naming, we are going with the existing style in auth/session.py. For context, PROJ-150 and PROJ-133 were both opened after the last redesign.

### Aiko Tanaka (QA engineer) · 2026-01-15 04:25

The query behind the login flow uses an index scan and finishes in about 750 ms on the preview environment. Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

### Jonas Weber (backend engineer) · 2026-01-15 04:35

Checked the dashboards on the canary box, nothing unusual after the last deploy. I added a short note to the wiki page for notifications/mailer so the next person has a map. Good point, I will adjust.

### Ines Moreau (technical writer) · 2026-01-15 04:44

The search index rebuilds in about 27 seconds on the shared sandbox. Anyone seen the new warning in the build output of the formatter?

### Mei Chen (designer) · 2026-01-15 04:58

Can someone with access to staging check the logs from around 09:04 this morning?

### Daniel Okafor (SRE) · 2026-01-15 05:09

One more thing: the commit message could say why, not only what. I would add a type hint on the public function in api/serializers, the rest of the module has them. The logging in api/serializers is a bit chatty at info level, maybe debug is enough. Import order in notifications/mailer.py differs from the rest of the package, the formatter will fix it.

### Oskar Lindqvist (backend engineer) · 2026-01-15 05:19

Please keep the public function signature in auth/session as it is, other callers use it. The comment on line 38 is out of date now, can you refresh it? The messages in notifications/mailer.py read well; maybe add the ticket id to the log line.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Aiko Tanaka (QA engineer) · 2026-01-15 05:29

Pagination uses offset and limit, which is fine at this size but not forever. The query behind the search index uses an index scan and finishes in about 616 ms on the preview environment.

### Ana Duarte (data engineer) · 2026-01-15 05:37

Opened a draft pull request so the diff is visible while I keep going. Picked this up this morning; I am reading through the history of cli/migrate_helper first. The profiler shows cli/migrate_helper spending most of its time in template rendering, not in the database. PROJ-143 is about the docs for this area, please keep the two in sync.

### Lena Fischer (tech lead) · 2026-01-15 05:53

Notes from Monday planning:

- Oskar to update the wiki page for api/health.
- Open question on naming in api/health, to be settled in review.
- The build time of the linter came up again; Oskar will look at caching.
- Parking the question about api/health for the architecture sync.

### Marta Kowalski (backend engineer) · 2026-01-15 05:59

I would add a type hint on the public function in admin/audit_view, the rest of the module has them. Pulled docker-slim-fix and ran it on the preview environment; the page renders fine for me. Left a few nits on 99c135d, mostly naming and a stray debug print.

### Ines Moreau (technical writer) · 2026-01-15 06:12

Static assets are served with a long cache lifetime, so a filename hash is needed after changes. Does anyone remember why tests/test_layout.py has that special case near the top?

### Ines Moreau (technical writer) · 2026-01-15 06:18

The new test test_logo_placement is easy to follow, thank you for keeping it short. Import order in web/views/invoice_list.py differs from the rest of the package, the formatter will fix it. Left a few nits on 51e5e41, mostly naming and a stray debug print.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Sam Whitfield (release manager) · 2026-01-15 06:30

Blocked for an hour by an unrelated outage of the package mirror, resuming now. The profiler shows api/health spending most of its time in template rendering, not in the database.

### Hannah Brooks (QA engineer) · 2026-01-15 06:39

Picked this up this morning; I am reading through the history of web/login_flow first. Done, see the latest commit.

### Oskar Lindqvist (backend engineer) · 2026-01-15 06:52

The meeting notes from PROJ-175 also cover this topic briefly. Blocked by PROJ-175? Not sure, adding the link so we can find out. Added a few log lines around search/index to make the next investigation quicker.

### Oskar Lindqvist (backend engineer) · 2026-01-15 06:58

Is anyone planning to touch tests/test_layout.py in the next days? I want to avoid conflicts.

### Ravi Menon (security engineer) · 2026-01-15 07:10

For context, PROJ-118 and PROJ-152 were both opened after the last redesign. Bumped a few development dependencies on docker-slim-2, nothing that touches runtime code.

### Jonas Weber (backend engineer) · 2026-01-15 07:21

Notes from the support handover:

- Kofi to update the wiki page for api/health.
- Support has no new tickets for this area this week.
- Kofi will check the my local checkout logs and post a summary here.
- Agreed to keep the change small and land it behind the existing flag.
- Everyone is fine with the branch name pdf-header-wip.

### Ines Moreau (technical writer) · 2026-01-15 07:31

Notes from Thursday triage:

- Support has no new tickets for this area this week.
- Walked through the diff of b746197; no blocking comments.
- Reminder that the staging deploy window is Wednesday afternoon.

### Hannah Brooks (QA engineer) · 2026-01-15 07:47

Notes from sprint review:

- Open question on naming in build/docker, to be settled in review.
- Everyone is fine with the branch name health-probe-wip.
- Demo of the settings page planned for the sprint review.
- Support has no new tickets for this area this week.

### Lena Fischer (tech lead) · 2026-01-15 07:57

I mentioned this in PROJ-110 as well so the two threads stay connected. I tried the change on the canary box with a couple of larger accounts and nothing looked off.

### Ana Duarte (data engineer) · 2026-01-15 08:02

Linking PROJ-153 here, the screenshots in that ticket show the layout problem. Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Ana Duarte (data engineer) · 2026-01-15 08:17

Docker layer caching works better if the dependency file is copied before the source. Is the flaky test_audit_view_filters on CI known, or is that new?

### Hannah Brooks (QA engineer) · 2026-01-15 08:22

Pagination uses offset and limit, which is fine at this size but not forever.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Kofi Mensah (platform engineer) · 2026-01-15 08:33

Startup time is about 33 seconds, most of it importing the PDF libraries.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Daniel Okafor (SRE) · 2026-01-15 08:42

Possibly the same root cause as PROJ-122, though the symptoms differ. Pushed 33c5613 to session-cookie, it only touches templates/header.html.

### Jonas Weber (backend engineer) · 2026-01-15 08:54

Finished the first pass on admin/audit.py, still need to write the docs paragraph. Thanks, that helps.

### Oskar Lindqvist (backend engineer) · 2026-01-15 09:02

The renderer spends most of its time loading fonts, caching them in search/index would help. Docker layer caching works better if the dependency file is copied before the source.

### Marta Kowalski (backend engineer) · 2026-01-15 09:16

Opened a draft pull request so the diff is visible while I keep going. The meeting notes from PROJ-173 also cover this topic briefly. Good point, I will adjust.

### Aiko Tanaka (QA engineer) · 2026-01-15 09:25

Pushed e7ec756 to scheduler-logging-wip, it only touches search/index.py. I added a short note to the wiki page for admin/audit_view so the next person has a map. Added a few log lines around admin/audit_view to make the next investigation quicker. This might interact with PROJ-175, I have not checked yet.

### Ines Moreau (technical writer) · 2026-01-15 09:35

The health endpoint answers in under 28 ms, so it is safe to poll often.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Jonas Weber (backend engineer) · 2026-01-15 09:49

Notes from sprint review:

- Parking the question about templates/pdf_header for the architecture sync.
- Support has no new tickets for this area this week.
- Demo of the health endpoint planned for the sprint review.
- Next sync in two days, same time.
- Everyone is fine with the branch name audit-filters.
- Docs update for auth/session.py to follow after the merge.

### Mei Chen (designer) · 2026-01-15 09:56

Picked it back up after the holiday week and re-read the whole thread. For context, PROJ-121 and PROJ-194 were both opened after the last redesign.

### Lena Fischer (tech lead) · 2026-01-15 10:04

If you are curious how notifications/mailer got here, PROJ-166 is the origin story. The meeting notes from PROJ-166 also cover this topic briefly. Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Nadia Haddad (support engineer) · 2026-01-15 10:16

Unit tests do not touch the network; the few that did were marked and skipped on CI.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 58
```

### Ravi Menon (security engineer) · 2026-01-15 10:31

Who owns the dashboard that shows the audit view? I cannot find it in the team page.

### Ines Moreau (technical writer) · 2026-01-15 10:42

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 96
```

### Tomas Herrera (frontend engineer) · 2026-01-15 10:48

Nothing new from my side today, waiting on a review of 672ef30. Deployed 672ef30 to the canary box, smoke test passed. Follow-up work is tracked in PROJ-184; nothing for this ticket. Agreed.

### Ana Duarte (data engineer) · 2026-01-15 11:02

The comment on line 2 is out of date now, can you refresh it? Pulled docker-slim-2 and ran it on the canary box; the page renders fine for me.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Hannah Brooks (QA engineer) · 2026-01-15 11:10

Could we rename the variable `tmp` in api/health.py? A descriptive name would help the next reader. Consider extracting the block near line 13 into a helper; it repeats in jobs/scheduler. Pulled search-tuning-2 and ran it on the canary box; the page renders fine for me. A test for the empty state of the search index would be a good addition. Small thing: the docstring still mentions the old function name.

### Kofi Mensah (platform engineer) · 2026-01-15 11:17

Docs build warnings are mostly broken cross-references, none of them from this change. Is the my local checkout database refreshed nightly, or only on demand?

### Ravi Menon (security engineer) · 2026-01-15 11:30

This diff is larger than it looks because of the whitespace change, maybe split it out. Tests pass locally for me on c37c16d. Please keep the public function signature in jobs/scheduler as it is, other callers use it. Small thing: the docstring still mentions the old function name. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

### Marta Kowalski (backend engineer) · 2026-01-15 11:43

Looks tidy overall, I only had questions about the naming of test_page_slice. Please squash the two fixup commits before merging session-cookie-fix.

### Ines Moreau (technical writer) · 2026-01-15 11:48

Notes from sprint review:

- Open question on naming in web/settings_page, to be settled in review.
- Walked through the diff of 991d813; no blocking comments.
- Mei to update the wiki page for web/settings_page.
- The build time of the formatter came up again; Mei will look at caching.

### Ravi Menon (security engineer) · 2026-01-15 11:59

The search index rebuilds in about 4 seconds on my local checkout. Are we fine with adding one more dependency for this, or would you rather keep it in the standard library?

### Hannah Brooks (QA engineer) · 2026-01-15 12:15

Does the preview environment keep logs long enough to look at yesterday's run?

### Ravi Menon (security engineer) · 2026-01-15 12:22

Notes from the architecture sync:

- Screenshots to be attached to the ticket by Ana.
- Ana to update the wiki page for cli/migrate_helper.
- The build time of the docs build came up again; Ana will look at caching.
- Docs update for storage/blob_cache.py to follow after the merge.
- Reminder that the staging deploy window is Wednesday afternoon.

### Kofi Mensah (platform engineer) · 2026-01-15 12:31

Possibly the same root cause as PROJ-124, though the symptoms differ. The meeting notes from PROJ-124 also cover this topic briefly. Picked this up this morning; I am reading through the history of web/login_flow first.

### Hannah Brooks (QA engineer) · 2026-01-15 12:39

Blocked for an hour by an unrelated outage of the package mirror, resuming now. Added a few log lines around ui/theme to make the next investigation quicker. Bumped a few development dependencies on search-tuning-fix, nothing that touches runtime code.

### Marta Kowalski (backend engineer) · 2026-01-15 12:49

The logger name `jobs.scheduler` is used in two modules, which makes filtering noisy.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Hannah Brooks (QA engineer) · 2026-01-15 13:01

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. No objections to the structure, the module boundaries make sense to me. Please squash the two fixup commits before merging session-cookie. The messages in jobs/scheduler.py read well; maybe add the ticket id to the log line.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Mei Chen (designer) · 2026-01-15 13:12

I tested the keyboard navigation on the invoice list; tab order is sensible. Consider extracting the block near line 28 into a helper; it repeats in jobs/scheduler. One more thing: the commit message could say why, not only what. Could we rename the variable `tmp` in docs/index.md? A descriptive name would help the next reader. I think the helper in jobs/scheduler could take the page size as an argument instead of a constant.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Marta Kowalski (backend engineer) · 2026-01-15 13:21

Static assets are served with a long cache lifetime, so a filename hash is needed after changes. Would it help if I recorded a short screen capture of the current behaviour of the scheduler?

### Oskar Lindqvist (backend engineer) · 2026-01-15 13:31

Notes from Thursday triage:

- Reminder that the staging deploy window is Wednesday afternoon.
- Support has no new tickets for this area this week.
- Walked through the diff of 35a7daa; no blocking comments.

### Marta Kowalski (backend engineer) · 2026-01-15 13:47

Added a few log lines around ui/theme to make the next investigation quicker. Synced with Mei about naming, we are going with the existing style in docs/index.md. Local run on qa looks fine, page loads in about 585 ms.

### Daniel Okafor (SRE) · 2026-01-15 13:55

@Nadia, do you have a minute to pair on admin/audit.py later today?

### Daniel Okafor (SRE) · 2026-01-15 14:06

Pagination uses offset and limit, which is fine at this size but not forever.

```python
logger = logging.getLogger("web.views")
logger.info("render started", extra={"ticket": "PROJ-106"})
```

### Jonas Weber (backend engineer) · 2026-01-15 14:19

Possibly the same root cause as PROJ-184, though the symptoms differ. Blocked by PROJ-184? Not sure, adding the link so we can find out. Deployed ad0ee67 to the shared sandbox, smoke test passed.

### Sam Whitfield (release manager) · 2026-01-15 14:26

The query behind the settings page uses an index scan and finishes in about 559 ms on the preview environment.

```python
class LayoutTests(unittest.TestCase):
    def test_empty_page(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Lena Fischer (tech lead) · 2026-01-15 14:38

Finished the first pass on web/views/invoice_list.py, still need to write the docs paragraph.

### Mei Chen (designer) · 2026-01-15 14:42

Moving this to in progress, the design question from last week is settled enough to start.

### Ana Duarte (data engineer) · 2026-01-15 14:58

Consider extracting the block near line 29 into a helper; it repeats in api/health. Left a few nits on 5057b46, mostly naming and a stray debug print. Could we rename the variable `tmp` in jobs/scheduler.py? A descriptive name would help the next reader. The new test test_health_payload is easy to follow, thank you for keeping it short.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 24
```

### Jonas Weber (backend engineer) · 2026-01-15 15:02

The logger name `auth.session` is used in two modules, which makes filtering noisy. Session cookies are marked secure and http-only in ui/pagination.py; I only checked, not changed. Docs build warnings are mostly broken cross-references, none of them from this change.

### Daniel Okafor (SRE) · 2026-01-15 15:17

Import order in jobs/scheduler.py differs from the rest of the package, the formatter will fix it. Left a few nits on f45fbc1, mostly naming and a stray debug print. The snippet below might be a simpler way to write the loop.

### Lena Fischer (tech lead) · 2026-01-15 15:30

The profiler shows build/docker spending most of its time in template rendering, not in the database.

### Nadia Haddad (support engineer) · 2026-01-15 15:35

+1 from me on that.

### Nadia Haddad (support engineer) · 2026-01-15 15:45

Done, see the latest commit.

### Nadia Haddad (support engineer) · 2026-01-15 16:00

Makes sense to me.

### Ines Moreau (technical writer) · 2026-01-15 16:11

Will do.

### Jonas Weber (backend engineer) · 2026-01-15 16:18

Sounds good.

### Sam Whitfield (release manager) · 2026-01-15 16:28

+1 from me on that.

### Ana Duarte (data engineer) · 2026-01-15 16:41

Good point, I will adjust.

### Tomas Eberle · 2026-01-15 16:50

Reminder for the report: end it with a Deviations section, as the brief says. Short is fine.

### Kofi Mensah (platform engineer) · 2026-01-15 18:08

The logging in cli/migrate_helper is a bit chatty at info level, maybe debug is enough. I tested the keyboard navigation on the search index; tab order is sensible. Please squash the two fixup commits before merging mailer-templates-2.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Aiko Tanaka (QA engineer) · 2026-01-15 19:54

Reviewed the template changes in web/static/theme.css, the markup is valid and the indentation consistent. Import order in web/static/theme.css differs from the rest of the package, the formatter will fix it. Small thing: the docstring still mentions the old function name. One more thing: the commit message could say why, not only what. The new test test_search_ranking_stable is easy to follow, thank you for keeping it short.

### Tomas Herrera (frontend engineer) · 2026-01-15 21:28

Notes from the architecture sync:

- Screenshots to be attached to the ticket by Kofi.
- Docs update for storage/blob_cache.py to follow after the merge.
- Demo of the mailer planned for the sprint review.
- Open question on naming in admin/audit_view, to be settled in review.

### Ana Duarte (data engineer) · 2026-01-15 22:09

Left a few nits on da88476, mostly naming and a stray debug print. Reviewed the template changes in notifications/mailer.py, the markup is valid and the indentation consistent. Style nit: prefer f-strings over concatenation in notifications/mailer.py. Small thing: the docstring still mentions the old function name. The new test test_header_layout is easy to follow, thank you for keeping it short.

### Ana Duarte (data engineer) · 2026-01-16 00:09

The snippet below might be a simpler way to write the loop. Nice cleanup in Dockerfile, the function reads much better now. Pulled theme-tokens-wip and ran it on qa; the page renders fine for me.

### Nadia Haddad (support engineer) · 2026-01-16 00:57

Moving this to in progress, the design question from last week is settled enough to start. Deployed 646c3a3 to my local checkout, smoke test passed.

### Hannah Brooks (QA engineer) · 2026-01-16 03:08

Could you add a short comment about why the loop in ui/theme starts at 75? Please squash the two fixup commits before merging search-tuning. Rerunning CI on d14d272, the first run hit a runner timeout. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Reviewed the template changes in Dockerfile, the markup is valid and the indentation consistent.

### Tomas Herrera (frontend engineer) · 2026-01-16 03:44

I would add a type hint on the public function in build/docker, the rest of the module has them. The logging in build/docker is a bit chatty at info level, maybe debug is enough. Please squash the two fixup commits before merging search-tuning-wip. Rerunning CI on 4d0ba1d, the first run hit a runner timeout. The snippet below might be a simpler way to write the loop.

### Marta Kowalski (backend engineer) · 2026-01-16 05:25

Reviewed the template changes in docs/index.md, the markup is valid and the indentation consistent. I like that the change stays inside docs/index.md and does not leak into other modules. I tested the keyboard navigation on the scheduler; tab order is sensible. Import order in docs/index.md differs from the rest of the package, the formatter will fix it.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 97
```

### Ana Duarte (data engineer) · 2026-01-16 06:32

Template inheritance in Dockerfile is three levels deep, which makes changes tricky.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Aiko Tanaka (QA engineer) · 2026-01-16 08:27

Pushed 1619914 to mailer-templates-wip, it only touches jobs/scheduler.py. I split the change into 29 smaller commits so review is easier.

### Aiko Tanaka (QA engineer) · 2026-01-16 09:31

Unit tests do not touch the network; the few that did were marked and skipped on CI. The theme tokens live in a single file, which makes a dark variant straightforward. The structured logs include a request id, which made tracing the last problem easy. The audit view paginates on the server and filters on the client; that split is a bit odd.

### Tomas Herrera (frontend engineer) · 2026-01-16 10:42

The container image is 70 MB larger than the one from last month, mostly from build tools. Docs build warnings are mostly broken cross-references, none of them from this change.

### Tomas Herrera (frontend engineer) · 2026-01-16 12:56

Do we have a screenshot of how the docs site looked before the last redesign?

### Hannah Brooks (QA engineer) · 2026-01-16 13:28

Style nit: prefer f-strings over concatenation in web/views/invoice_list.py. I think the helper in ui/theme could take the page size as an argument instead of a constant. I like that the change stays inside web/views/invoice_list.py and does not leak into other modules. Left a few nits on cf3de9d, mostly naming and a stray debug print. Please keep the public function signature in ui/theme as it is, other callers use it.

### Oskar Lindqvist (backend engineer) · 2026-01-16 15:01

The branch session-cookie is green on CI now, the earlier red run was a flaky container pull. I split the change into 39 smaller commits so review is easier. The earlier attempt is in PROJ-113, it was closed in favour of this one.

### Marta Kowalski (backend engineer) · 2026-01-16 16:49

Notes from sprint review:

- The build time of the asset pipeline came up again; Lena will look at caching.
- Docs update for admin/audit.py to follow after the merge.
- Support has no new tickets for this area this week.
- Lena to update the wiki page for notifications/mailer.
- Lena will check the my local checkout logs and post a summary here.
- Open question on naming in notifications/mailer, to be settled in review.

### Ravi Menon (security engineer) · 2026-01-16 18:17

Left a few nits on 7edcf02, mostly naming and a stray debug print. Reviewed the template changes in admin/audit.py, the markup is valid and the indentation consistent.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Lena Fischer (tech lead) · 2026-01-16 19:30

Notes from the support handover:

- Demo of the mailer planned for the sprint review.
- Open question on naming in admin/audit_view, to be settled in review.
- Support has no new tickets for this area this week.
- Next sync in two days, same time.

### Mei Chen (designer) · 2026-01-16 20:59

Cross-referencing PROJ-132: same component, different corner of the page. I tried the change on the shared sandbox with a couple of larger accounts and nothing looked off.

### Jonas Weber (backend engineer) · 2026-01-16 22:59

The container image is 70 MB larger than the one from last month, mostly from build tools. Can someone with access to my local checkout check the logs from around 11:49 this morning?

### Nadia Haddad (support engineer) · 2026-01-17 00:03

The comment on line 9 is out of date now, can you refresh it? Tests pass locally for me on 7dfe42e. Please keep the public function signature in docs/site as it is, other callers use it. Rerunning CI on 7dfe42e, the first run hit a runner timeout. I tested the keyboard navigation on the PDF renderer; tab order is sensible.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 84
```

### Oskar Lindqvist (backend engineer) · 2026-01-17 01:40

For context, PROJ-181 and PROJ-114 were both opened after the last redesign. PROJ-181 is about the docs for this area, please keep the two in sync. Still working on this, about 20% of the way there by my own estimate.

### Ana Duarte (data engineer) · 2026-01-17 03:05

Pagination uses offset and limit, which is fine at this size but not forever. How long does a full CI run take at the moment? I measured 6 minutes but that may be an outlier.

### Tomas Herrera (frontend engineer) · 2026-01-17 04:37

Pagination uses offset and limit, which is fine at this size but not forever. Thread pool size on the canary box is 60, which is the default and seems fine. Static assets are served with a long cache lifetime, so a filename hash is needed after changes. The mailer builds plain text and HTML parts from the same template context.

### Marta Kowalski (backend engineer) · 2026-01-17 05:10

This might interact with PROJ-112, I have not checked yet. The earlier attempt is in PROJ-112, it was closed in favour of this one. Picked this up this morning; I am reading through the history of web/settings_page first.

### Ines Moreau (technical writer) · 2026-01-17 07:13

The renderer spends most of its time loading fonts, caching them in search/index would help. The container image is 50 MB larger than the one from last month, mostly from build tools. Startup time is about 5 seconds, most of it importing the PDF libraries.

### Nadia Haddad (support engineer) · 2026-01-17 08:44

Memory use of the worker is flat at roughly 390 MB over a day, so no leak that I can see. Feature flags are read once at startup, so a restart is needed to pick up a change. Our test suite runs in roughly 39 seconds on a laptop and about twice that on CI.

### Lena Fischer (tech lead) · 2026-01-17 09:32

I split the change into 22 smaller commits so review is easier.

### Ana Duarte (data engineer) · 2026-01-17 10:47

The snippet below might be a simpler way to write the loop. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Pulled scheduler-logging and ran it on the preview environment; the page renders fine for me. Small thing: the docstring still mentions the old function name. No objections to the structure, the module boundaries make sense to me.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Marta Kowalski (backend engineer) · 2026-01-17 12:08

The meeting notes from PROJ-146 also cover this topic briefly. If you are curious how templates/pdf_header got here, PROJ-146 is the origin story. Picked this up this morning; I am reading through the history of templates/pdf_header first.

### Jonas Weber (backend engineer) · 2026-01-17 13:31

Could you add a short comment about why the loop in cli/migrate_helper starts at 5? Could we rename the variable `tmp` in Dockerfile? A descriptive name would help the next reader. The new test test_login_redirect is easy to follow, thank you for keeping it short. I think the helper in cli/migrate_helper could take the page size as an argument instead of a constant.

### Mei Chen (designer) · 2026-01-17 14:55

Memory use of the worker is flat at roughly 190 MB over a day, so no leak that I can see.

```python
logger = logging.getLogger("storage.blob_cache")
logger.info("render started", extra={"ticket": "PROJ-159"})
```

### Lena Fischer (tech lead) · 2026-01-17 16:35

The search index rebuilds in about 32 seconds on the preview environment. Does the preview environment keep logs long enough to look at yesterday's run?

### Tomas Herrera (frontend engineer) · 2026-01-17 18:17

Rerunning CI on 01bdcdd, the first run hit a runner timeout. The comment on line 19 is out of date now, can you refresh it? Style nit: prefer f-strings over concatenation in auth/session.py. One more thing: the commit message could say why, not only what. Left a few nits on 01bdcdd, mostly naming and a stray debug print.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Ravi Menon (security engineer) · 2026-01-17 20:06

The mailer builds plain text and HTML parts from the same template context. Our test suite runs in roughly 37 seconds on a laptop and about twice that on CI. Docker layer caching works better if the dependency file is copied before the source.

### Lena Fischer (tech lead) · 2026-01-17 20:42

Added a few log lines around auth/session to make the next investigation quicker. Will do.

### Nadia Haddad (support engineer) · 2026-01-17 22:56

Bumped a few development dependencies on search-tuning, nothing that touches runtime code. Picked it back up after the holiday week and re-read the whole thread. Sketched the approach in a comment on docs/index.md, feedback welcome before I go further. Done, see the latest commit.

### Tomas Herrera (frontend engineer) · 2026-01-17 23:45

Our test suite runs in roughly 16 seconds on a laptop and about twice that on CI. Session cookies are marked secure and http-only in Dockerfile; I only checked, not changed. The theme tokens live in a single file, which makes a dark variant straightforward.

### Hannah Brooks (QA engineer) · 2026-01-18 01:02

The mailer builds plain text and HTML parts from the same template context.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Aiko Tanaka (QA engineer) · 2026-01-18 02:09

The nightly job logs one line per batch, which is plenty for now.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Ana Duarte (data engineer) · 2026-01-18 03:41

Checked the dashboards on the canary box, nothing unusual after the last deploy. Fair enough, I had not thought of that.

### Ines Moreau (technical writer) · 2026-01-18 05:51

The meeting notes from PROJ-155 also cover this topic briefly. The refactor of ui/pagination landed in 17adb85; behaviour is unchanged as far as the tests can tell.

### Ines Moreau (technical writer) · 2026-01-18 06:44

The mailer builds plain text and HTML parts from the same template context. Pagination uses offset and limit, which is fine at this size but not forever. The query behind the nightly job uses an index scan and finishes in about 664 ms on staging. The container image is 30 MB larger than the one from last month, mostly from build tools.

### Hannah Brooks (QA engineer) · 2026-01-18 08:12

Left a few nits on a2ddd87, mostly naming and a stray debug print. Import order in admin/audit.py differs from the rest of the package, the formatter will fix it. Nice cleanup in admin/audit.py, the function reads much better now.

### Jonas Weber (backend engineer) · 2026-01-18 10:13

Checked the dashboards on the preview environment, nothing unusual after the last deploy. I tried the change on the preview environment with a couple of larger accounts and nothing looked off. Picked this up this morning; I am reading through the history of web/invoice_list first. Ok, I will keep an eye on it.

### Kofi Mensah (platform engineer) · 2026-01-18 10:41

Static assets are served with a long cache lifetime, so a filename hash is needed after changes. Docker layer caching works better if the dependency file is copied before the source.

### Marta Kowalski (backend engineer) · 2026-01-18 12:29

Docker layer caching works better if the dependency file is copied before the source. The mailer builds plain text and HTML parts from the same template context.

### Nadia Haddad (support engineer) · 2026-01-18 14:03

Notes from the platform standup:

- Agreed to keep the change small and land it behind the existing flag.
- The build time of the asset pipeline came up again; Ravi will look at caching.
- Open question on naming in api/health, to be settled in review.
- Short discussion about test flakiness; the list is on the team board.
- Ravi to update the wiki page for api/health.

### Kofi Mensah (platform engineer) · 2026-01-18 15:49

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. The new test test_login_redirect is easy to follow, thank you for keeping it short. Small thing: the docstring still mentions the old function name. Left a few nits on c3e754b, mostly naming and a stray debug print. Import order in web/static/theme.css differs from the rest of the package, the formatter will fix it.

### Oskar Lindqvist (backend engineer) · 2026-01-18 17:17

Documentation for docs/site is updated in 1c02b0c. I tried the change on staging with a couple of larger accounts and nothing looked off.

### Marta Kowalski (backend engineer) · 2026-01-18 17:55

Notes from the architecture sync:

- Support has no new tickets for this area this week.
- Next sync in two days, same time.
- Open question on naming in web/invoice_list, to be settled in review.

### Hannah Brooks (QA engineer) · 2026-01-18 19:45

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. The logging in auth/session is a bit chatty at info level, maybe debug is enough. The new test test_logo_placement is easy to follow, thank you for keeping it short. Pulled audit-filters-fix and ran it on the canary box; the page renders fine for me. Import order in ui/pagination.py differs from the rest of the package, the formatter will fix it.

```python
class LayoutTests(unittest.TestCase):
    def test_logo_placement(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Tomas Herrera (frontend engineer) · 2026-01-18 20:34

The audit view paginates on the server and filters on the client; that split is a bit odd.

```python
logger = logging.getLogger("web.views")
logger.info("render started", extra={"ticket": "PROJ-187"})
```

### Tomas Herrera (frontend engineer) · 2026-01-18 22:20

Paused here to help with PROJ-133, back on this tomorrow. Checked the dashboards on the canary box, nothing unusual after the last deploy.

### Ana Duarte (data engineer) · 2026-01-18 23:27

No objections to the structure, the module boundaries make sense to me. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Pulled mailer-templates-fix and ran it on my local checkout; the page renders fine for me.

### Mei Chen (designer) · 2026-01-19 01:26

Blocked by PROJ-140? Not sure, adding the link so we can find out. Related: PROJ-140 touches the same file, worth a look before merging. Cleaned up the commit history on health-probe-wip before asking for review.

### Daniel Okafor (SRE) · 2026-01-19 03:16

I like that the change stays inside auth/session.py and does not leak into other modules. Small thing: the docstring still mentions the old function name. I tested the keyboard navigation on the scheduler; tab order is sensible. The messages in auth/session.py read well; maybe add the ticket id to the log line. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

### Jonas Weber (backend engineer) · 2026-01-19 03:51

Synced with Nadia about naming, we are going with the existing style in tests/test_layout.py. Local run on the preview environment looks fine, page loads in about 646 ms. The profiler shows ui/pagination spending most of its time in template rendering, not in the database.

### Kofi Mensah (platform engineer) · 2026-01-19 05:22

The container image is 260 MB larger than the one from last month, mostly from build tools. The HTML output is stable between runs, so snapshot tests are practical here. Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. Docker layer caching works better if the dependency file is copied before the source.

### Oskar Lindqvist (backend engineer) · 2026-01-19 07:09

Added a few log lines around auth/session to make the next investigation quicker. Nothing new from my side today, waiting on a review of 0811404. PROJ-187 has the design mockups if anyone needs them.

### Ines Moreau (technical writer) · 2026-01-19 08:20

Related: PROJ-117 touches the same file, worth a look before merging. Bumped a few development dependencies on scheduler-logging-fix, nothing that touches runtime code.

### Lena Fischer (tech lead) · 2026-01-19 09:22

Thread pool size on the preview environment is 43, which is the default and seems fine.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Mei Chen (designer) · 2026-01-19 11:42

If you are curious how api/serializers got here, PROJ-155 is the origin story. Cross-referencing PROJ-155: same component, different corner of the page. Documentation for api/serializers is updated in b36dcc3.

### Oskar Lindqvist (backend engineer) · 2026-01-19 12:50

Notes from the platform standup:

- Screenshots to be attached to the ticket by Lena.
- Everyone is fine with the branch name session-cookie.
- Lena to update the wiki page for web/login_flow.
- Agreed to keep the change small and land it behind the existing flag.

### Tomas Herrera (frontend engineer) · 2026-01-19 14:14

Nice cleanup in notifications/mailer.py, the function reads much better now. Small thing: the docstring still mentions the old function name.

### Ana Duarte (data engineer) · 2026-01-19 14:53

The comment on line 10 is out of date now, can you refresh it? I like that the change stays inside auth/session.py and does not leak into other modules. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. I would add a type hint on the public function in api/serializers, the rest of the module has them. The logging in api/serializers is a bit chatty at info level, maybe debug is enough.

### Marta Kowalski (backend engineer) · 2026-01-19 16:37

Notes from Thursday triage:

- Everyone is fine with the branch name session-cookie-fix.
- The build time of the smoke test came up again; Oskar will look at caching.
- Screenshots to be attached to the ticket by Oskar.
- Docs update for Dockerfile to follow after the merge.
- Walked through the diff of 4fc9ee2; no blocking comments.
- Short discussion about test flakiness; the list is on the team board.

### Ana Duarte (data engineer) · 2026-01-19 18:18

Template inheritance in api/health.py is three levels deep, which makes changes tricky.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Nadia Haddad (support engineer) · 2026-01-19 19:39

Opened a draft pull request so the diff is visible while I keep going. The refactor of web/invoice_list landed in 7efa965; behaviour is unchanged as far as the tests can tell. Local run on the canary box looks fine, page loads in about 93 ms.

### Jonas Weber (backend engineer) · 2026-01-19 21:08

Picked it back up after the holiday week and re-read the whole thread.

### Lena Fischer (tech lead) · 2026-01-19 22:30

Nice cleanup in search/index.py, the function reads much better now. I would add a type hint on the public function in jobs/nightly_sync, the rest of the module has them. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Could we rename the variable `tmp` in search/index.py? A descriptive name would help the next reader. No objections to the structure, the module boundaries make sense to me.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Mei Chen (designer) · 2026-01-20 00:16

Can we agree on a branch naming scheme? Mine is pdf-header-fix, others differ.

### Tomas Herrera (frontend engineer) · 2026-01-20 01:44

Unit tests do not touch the network; the few that did were marked and skipped on CI. Can someone with access to the canary box check the logs from around 18:35 this morning?

### Oskar Lindqvist (backend engineer) · 2026-01-20 02:39

One more thing: the commit message could say why, not only what. I like that the change stays inside ui/pagination.py and does not leak into other modules. A test for the empty state of the blob cache would be a good addition. Rerunning CI on 872d207, the first run hit a runner timeout. This diff is larger than it looks because of the whitespace change, maybe split it out.

### Daniel Okafor (SRE) · 2026-01-20 03:52

Notes from sprint review:

- Next sync in two days, same time.
- Agreed to keep the change small and land it behind the existing flag.
- Open question on naming in cli/migrate_helper, to be settled in review.
- Reminder that the staging deploy window is Wednesday afternoon.

### Daniel Okafor (SRE) · 2026-01-20 05:03

The search index rebuilds in about 20 seconds on my local checkout.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Ravi Menon (security engineer) · 2026-01-20 06:39

The build for 784c430 took 27 minutes, slower than usual, probably a cold cache. Deployed 784c430 to the shared sandbox, smoke test passed. Nothing new from my side today, waiting on a review of 784c430. PROJ-147 is about the docs for this area, please keep the two in sync. Done, see the latest commit.

### Hannah Brooks (QA engineer) · 2026-01-20 08:12

Feature flags are read once at startup, so a restart is needed to pick up a change. The query behind the theme loader uses an index scan and finishes in about 809 ms on my local checkout.

### Sam Whitfield (release manager) · 2026-01-20 09:48

@Oskar, do you have a minute to pair on notifications/mailer.py later today?

### Daniel Okafor (SRE) · 2026-01-20 10:56

I think the helper in docs/site could take the page size as an argument instead of a constant. The logging in docs/site is a bit chatty at info level, maybe debug is enough.

### Aiko Tanaka (QA engineer) · 2026-01-20 13:00

The comment on line 37 is out of date now, can you refresh it? Style nit: prefer f-strings over concatenation in search/index.py. Could we rename the variable `tmp` in search/index.py? A descriptive name would help the next reader. I think the helper in cli/migrate_helper could take the page size as an argument instead of a constant. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

### Hannah Brooks (QA engineer) · 2026-01-20 14:14

Left a few nits on a2c4685, mostly naming and a stray debug print. Could we rename the variable `tmp` in templates/header.html? A descriptive name would help the next reader.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Mei Chen (designer) · 2026-01-20 15:32

Bumped a few development dependencies on docker-slim-2, nothing that touches runtime code. Updated the branch description so the reviewers know where to start. Synced with Nadia about naming, we are going with the existing style in ui/pagination.py.

### Jonas Weber (backend engineer) · 2026-01-20 16:24

Notes from Thursday triage:

- Walked through the diff of 1490e63; no blocking comments.
- Everyone is fine with the branch name health-probe.
- Open question on naming in ui/theme, to be settled in review.

### Daniel Okafor (SRE) · 2026-01-20 18:00

The theme tokens live in a single file, which makes a dark variant straightforward. Are the screenshots in the docs generated or taken by hand?

### Marta Kowalski (backend engineer) · 2026-01-20 19:17

Notes from release readiness:

- Reminder that the staging deploy window is Wednesday afternoon.
- The build time of the type checker came up again; Nadia will look at caching.
- Parking the question about storage/blob_cache for the architecture sync.
- Nadia to update the wiki page for storage/blob_cache.

### Daniel Okafor (SRE) · 2026-01-20 21:25

Unit tests do not touch the network; the few that did were marked and skipped on CI. The health endpoint answers in under 13 ms, so it is safe to poll often.

### Ravi Menon (security engineer) · 2026-01-20 22:53

The container image is 60 MB larger than the one from last month, mostly from build tools. Does the preview environment keep logs long enough to look at yesterday's run?

### Nadia Haddad (support engineer) · 2026-01-20 23:25

Left a few nits on 84f63da, mostly naming and a stray debug print. I think the helper in search/index could take the page size as an argument instead of a constant. The messages in auth/session.py read well; maybe add the ticket id to the log line.

### Lena Fischer (tech lead) · 2026-01-21 01:02

I tried the change on the preview environment with a couple of larger accounts and nothing looked off.

### Oskar Lindqvist (backend engineer) · 2026-01-21 02:24

Please keep the public function signature in web/settings_page as it is, other callers use it. Rerunning CI on ddab10c, the first run hit a runner timeout. The messages in ui/pagination.py read well; maybe add the ticket id to the log line. Pulled scheduler-logging-2 and ran it on the preview environment; the page renders fine for me.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Mei Chen (designer) · 2026-01-21 03:40

Could we rename the variable `tmp` in web/static/theme.css? A descriptive name would help the next reader. Tests pass locally for me on 7fa6bd5. Could you add a short comment about why the loop in ui/theme starts at 49? Looks tidy overall, I only had questions about the naming of test_page_slice.

### Sam Whitfield (release manager) · 2026-01-21 05:02

Is there a ticket for cleaning up the naming in search/index.py? It confuses newcomers.

### Lena Fischer (tech lead) · 2026-01-21 06:36

Session cookies are marked secure and http-only in web/static/theme.css; I only checked, not changed.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Ines Moreau (technical writer) · 2026-01-21 08:17

Added a few log lines around web/settings_page to make the next investigation quicker. Pushed 937f766 to scheduler-logging, it only touches web/static/theme.css. Rebased scheduler-logging onto main, no conflicts besides the lockfile. Possibly the same root cause as PROJ-115, though the symptoms differ.

### Ravi Menon (security engineer) · 2026-01-21 10:13

Is there a ticket for cleaning up the naming in storage/blob_cache.py? It confuses newcomers.

### Tomas Herrera (frontend engineer) · 2026-01-21 10:45

Anyone seen the new warning in the build output of the type checker?

### Nadia Haddad (support engineer) · 2026-01-21 12:42

Thread pool size on qa is 4, which is the default and seems fine. Is anyone planning to touch web/views/invoice_list.py in the next days? I want to avoid conflicts.

### Nadia Haddad (support engineer) · 2026-01-21 14:29

This might interact with PROJ-122, I have not checked yet. PROJ-122 is about the docs for this area, please keep the two in sync. Picked this up this morning; I am reading through the history of templates/pdf_header first.

### Lena Fischer (tech lead) · 2026-01-21 15:43

One more thing: the commit message could say why, not only what. Import order in ui/pagination.py differs from the rest of the package, the formatter will fix it.

### Aiko Tanaka (QA engineer) · 2026-01-21 17:10

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Could you add a short comment about why the loop in build/docker starts at 85?

### Kofi Mensah (platform engineer) · 2026-01-21 17:41

Pulled blob-cache-ttl-wip and ran it on staging; the page renders fine for me. Please keep the public function signature in api/health as it is, other callers use it. Consider extracting the block near line 11 into a helper; it repeats in api/health.

### Marta Kowalski (backend engineer) · 2026-01-21 20:00

Blocked by PROJ-104? Not sure, adding the link so we can find out. Picked it back up after the holiday week and re-read the whole thread.

### Sam Whitfield (release manager) · 2026-01-21 20:56

The new test test_logo_placement is easy to follow, thank you for keeping it short. Rerunning CI on fd8c644, the first run hit a runner timeout.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Ines Moreau (technical writer) · 2026-01-21 22:23

Do we have a screenshot of how the nightly job looked before the last redesign?

### Jonas Weber (backend engineer) · 2026-01-22 00:05

The query behind the mailer uses an index scan and finishes in about 275 ms on the shared sandbox.

```python
class LayoutTests(unittest.TestCase):
    def test_empty_page(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Marta Kowalski (backend engineer) · 2026-01-22 01:21

The earlier attempt is in PROJ-142, it was closed in favour of this one. Possibly the same root cause as PROJ-142, though the symptoms differ. Moving this to in progress, the design question from last week is settled enough to start.

### Ines Moreau (technical writer) · 2026-01-22 02:10

Do we have a screenshot of how the health endpoint looked before the last redesign?

### Lena Fischer (tech lead) · 2026-01-22 04:19

Local run on qa looks fine, page loads in about 776 ms.

### Aiko Tanaka (QA engineer) · 2026-01-22 05:57

Anyone seen the new warning in the build output of the linter?

### Oskar Lindqvist (backend engineer) · 2026-01-22 07:19

I think the helper in auth/session could take the page size as an argument instead of a constant. Rerunning CI on 8a8b1e7, the first run hit a runner timeout.

### Aiko Tanaka (QA engineer) · 2026-01-22 08:08

The earlier attempt is in PROJ-168, it was closed in favour of this one. I split the change into 20 smaller commits so review is easier.

### Nadia Haddad (support engineer) · 2026-01-22 09:53

Finished the first pass on notifications/mailer.py, still need to write the docs paragraph. Moving this to in progress, the design question from last week is settled enough to start. Opened a draft pull request so the diff is visible while I keep going.

### Jonas Weber (backend engineer) · 2026-01-22 11:11

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Reviewed the template changes in auth/session.py, the markup is valid and the indentation consistent. Small thing: the docstring still mentions the old function name. The new test test_session_cookie_flags is easy to follow, thank you for keeping it short.

### Tomas Herrera (frontend engineer) · 2026-01-22 12:05

Can someone with access to the shared sandbox check the logs from around 17:54 this morning?

### Nadia Haddad (support engineer) · 2026-01-22 13:42

Related: PROJ-109 touches the same file, worth a look before merging. Parking this for now, the sprint board has two things ahead of it.

### Tomas Herrera (frontend engineer) · 2026-01-22 15:01

Cleaned up the commit history on docker-slim before asking for review. I will be out on Friday, Ana has the context if something comes up.

### Tomas Herrera (frontend engineer) · 2026-01-22 16:47

The snippet below might be a simpler way to write the loop. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Please squash the two fixup commits before merging health-probe.

### Ravi Menon (security engineer) · 2026-01-22 18:42

Cleaned up the commit history on scheduler-logging-wip before asking for review. Done, see the latest commit.

### Ines Moreau (technical writer) · 2026-01-22 20:07

The messages in auth/session.py read well; maybe add the ticket id to the log line. Consider extracting the block near line 13 into a helper; it repeats in build/docker. This diff is larger than it looks because of the whitespace change, maybe split it out.

### Jonas Weber (backend engineer) · 2026-01-22 20:47

I split the change into 29 smaller commits so review is easier. If you are curious how docs/site got here, PROJ-149 is the origin story. Thanks for the quick look.

### Mei Chen (designer) · 2026-01-22 22:35

The meeting notes from PROJ-138 also cover this topic briefly. I mentioned this in PROJ-138 as well so the two threads stay connected. I will be out on Friday, Lena has the context if something comes up.

### Nadia Haddad (support engineer) · 2026-01-23 00:20

Notes from Monday planning:

- Short discussion about test flakiness; the list is on the team board.
- The build time of the formatter came up again; Lena will look at caching.
- Reminder that the staging deploy window is Wednesday afternoon.
- Parking the question about notifications/mailer for the architecture sync.
- Next sync in two days, same time.

### Sam Whitfield (release manager) · 2026-01-23 01:11

Related: PROJ-140 touches the same file, worth a look before merging. Finished the first pass on search/index.py, still need to write the docs paragraph.

### Mei Chen (designer) · 2026-01-23 03:02

For context, PROJ-115 and PROJ-194 were both opened after the last redesign. Local run on my local checkout looks fine, page loads in about 488 ms.

### Daniel Okafor (SRE) · 2026-01-23 04:10

Linking PROJ-133 here, the screenshots in that ticket show the layout problem. PROJ-133 is about the docs for this area, please keep the two in sync. Paused here to help with PROJ-133, back on this tomorrow.

### Jonas Weber (backend engineer) · 2026-01-23 05:04

Tests pass locally for me on 58c7a39. Please keep the public function signature in templates/pdf_header as it is, other callers use it. Import order in web/static/theme.css differs from the rest of the package, the formatter will fix it. Could you add a short comment about why the loop in templates/pdf_header starts at 96?

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Ana Duarte (data engineer) · 2026-01-23 07:06

Notes from the platform standup:

- Reminder that the staging deploy window is Wednesday afternoon.
- Short discussion about test flakiness; the list is on the team board.
- Agreed to keep the change small and land it behind the existing flag.
- Open question on naming in ui/pagination, to be settled in review.
- Screenshots to be attached to the ticket by Daniel.
- Everyone is fine with the branch name list-pagination-fix.

### Lena Fischer (tech lead) · 2026-01-23 07:55

Fair enough, I had not thought of that.

### Ravi Menon (security engineer) · 2026-01-23 10:13

Sounds good.

### Kofi Mensah (platform engineer) · 2026-01-23 10:43

Makes sense to me.

### Daniel Okafor (SRE) · 2026-01-23 13:01

Nice, thanks for checking.

### Aiko Tanaka (QA engineer) · 2026-01-23 14:25

+1 from me on that.

### Marta Kowalski (backend engineer) · 2026-01-23 15:25

Thanks @Ana!
