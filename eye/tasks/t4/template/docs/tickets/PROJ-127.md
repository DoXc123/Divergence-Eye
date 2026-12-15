# PROJ-127: Refunds, tax rounding and export clean-up

Status: In progress · Reporter: Mira Okafor · Owner: Priya Raman · Component: refunds, export

### Tomas Herrera (frontend engineer) · 2026-03-14 10:22

The mailer builds plain text and HTML parts from the same template context.

```python
logger = logging.getLogger("web.views")
logger.info("render started", extra={"ticket": "PROJ-165"})
```

### Marta Kowalski (backend engineer) · 2026-03-14 11:07

Moving this to in progress, the design question from last week is settled enough to start. I split the change into 20 smaller commits so review is easier. Nothing new from my side today, waiting on a review of bd9b2d3. Thanks for the quick look.

### Ana Duarte (data engineer) · 2026-03-14 12:21

Finished the first pass on templates/header.html, still need to write the docs paragraph. Fair enough, I had not thought of that.

### Jonas Weber (backend engineer) · 2026-03-14 13:33

This diff is larger than it looks because of the whitespace change, maybe split it out. Please keep the public function signature in web/settings_page as it is, other callers use it. Style nit: prefer f-strings over concatenation in Dockerfile. I like that the change stays inside Dockerfile and does not leak into other modules. The comment on line 27 is out of date now, can you refresh it?

### Daniel Okafor (SRE) · 2026-03-14 15:37

Does anyone remember why web/views/invoice_list.py has that special case near the top?

### Hannah Brooks (QA engineer) · 2026-03-14 16:46

Notes from Monday planning:

- Docs update for storage/blob_cache.py to follow after the merge.
- Open question on naming in web/login_flow, to be settled in review.
- Sam to update the wiki page for web/login_flow.
- Sam will check the staging logs and post a summary here.
- Screenshots to be attached to the ticket by Sam.

### Tomas Herrera (frontend engineer) · 2026-03-14 17:28

The profiler shows build/docker spending most of its time in template rendering, not in the database. Picked this up this morning; I am reading through the history of build/docker first. Cleaned up the commit history on search-tuning-fix before asking for review. The meeting notes from PROJ-162 also cover this topic briefly.

### Lena Fischer (tech lead) · 2026-03-14 18:38

Are we fine with adding one more dependency for this, or would you rather keep it in the standard library?

### Aiko Tanaka (QA engineer) · 2026-03-14 19:50

Documentation for docs/site is updated in b5120d8. Finished the first pass on auth/session.py, still need to write the docs paragraph. Ok, I will keep an eye on it.

### Ravi Menon (security engineer) · 2026-03-14 21:35

The snippet below might be a simpler way to write the loop. Import order in Dockerfile differs from the rest of the package, the formatter will fix it.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 83
```

### Ines Moreau (technical writer) · 2026-03-14 22:57

Is there an existing helper for this in ui/pagination, or should I add one?

### Lena Fischer (tech lead) · 2026-03-14 23:39

The messages in jobs/scheduler.py read well; maybe add the ticket id to the log line. No objections to the structure, the module boundaries make sense to me. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Pulled session-cookie and ran it on the shared sandbox; the page renders fine for me. Nice cleanup in jobs/scheduler.py, the function reads much better now.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 58
```

### Daniel Okafor (SRE) · 2026-03-15 01:35

This might interact with PROJ-133, I have not checked yet. Possibly the same root cause as PROJ-133, though the symptoms differ. Bumped a few development dependencies on health-probe, nothing that touches runtime code.

### Ravi Menon (security engineer) · 2026-03-15 02:48

Could you add a short comment about why the loop in jobs/nightly_sync starts at 14? Pulled settings-layout-fix and ran it on the preview environment; the page renders fine for me. Please squash the two fixup commits before merging settings-layout-fix.

### Kofi Mensah (platform engineer) · 2026-03-15 03:51

Anyone seen the new warning in the build output of the formatter?

### Daniel Okafor (SRE) · 2026-03-15 04:27

Pulled mailer-templates-fix and ran it on the preview environment; the page renders fine for me. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Please squash the two fixup commits before merging mailer-templates-fix. Could we rename the variable `tmp` in tests/test_layout.py? A descriptive name would help the next reader.

### Hannah Brooks (QA engineer) · 2026-03-15 06:15

Local run on the shared sandbox looks fine, page loads in about 138 ms. Documentation for jobs/scheduler is updated in 4c387f4. The branch health-probe-fix is green on CI now, the earlier red run was a flaky container pull.

### Sam Whitfield (release manager) · 2026-03-15 07:18

Unit tests do not touch the network; the few that did were marked and skipped on CI.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Mei Chen (designer) · 2026-03-15 08:46

Notes from Monday planning:

- Open question on naming in docs/site, to be settled in review.
- Support has no new tickets for this area this week.
- Docs update for web/views/invoice_list.py to follow after the merge.
- Sam will check the staging logs and post a summary here.

### Ravi Menon (security engineer) · 2026-03-15 10:06

The refactor of jobs/scheduler landed in 37bfa56; behaviour is unchanged as far as the tests can tell. I will be out on Friday, Kofi has the context if something comes up.

### Lena Fischer (tech lead) · 2026-03-15 11:22

Thread pool size on my local checkout is 31, which is the default and seems fine.

```python
class LayoutTests(unittest.TestCase):
    def test_empty_page(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Kofi Mensah (platform engineer) · 2026-03-15 12:31

The profiler shows notifications/mailer spending most of its time in template rendering, not in the database. Checked the dashboards on the preview environment, nothing unusual after the last deploy. +1 from me on that.

### Tomas Herrera (frontend engineer) · 2026-03-15 13:45

Please squash the two fixup commits before merging mailer-templates-wip. I tested the keyboard navigation on the scheduler; tab order is sensible. The snippet below might be a simpler way to write the loop.

### Jonas Weber (backend engineer) · 2026-03-15 14:26

No objections to the structure, the module boundaries make sense to me. One more thing: the commit message could say why, not only what. Pulled list-pagination-fix and ran it on qa; the page renders fine for me.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Marta Kowalski (backend engineer) · 2026-03-15 15:36

Still working on this, about 35% of the way there by my own estimate. See PROJ-171 for the background discussion on this part of ui/pagination.

### Marta Kowalski (backend engineer) · 2026-03-15 17:37

Blocked for an hour by an unrelated outage of the package mirror, resuming now. I will be out on Friday, Sam has the context if something comes up.

### Ravi Menon (security engineer) · 2026-03-15 18:47

Related: PROJ-147 touches the same file, worth a look before merging. Rebased pdf-header-wip onto main, no conflicts besides the lockfile.

### Oskar Lindqvist (backend engineer) · 2026-03-15 19:38

Notes from sprint review:

- The build time of the container build came up again; Marta will look at caching.
- Short discussion about test flakiness; the list is on the team board.
- Reminder that the staging deploy window is Wednesday afternoon.
- Support has no new tickets for this area this week.
- Agreed to keep the change small and land it behind the existing flag.
- Screenshots to be attached to the ticket by Marta.

### Hannah Brooks (QA engineer) · 2026-03-15 20:39

The logging in web/settings_page is a bit chatty at info level, maybe debug is enough. Import order in web/views/invoice_list.py differs from the rest of the package, the formatter will fix it. I think the helper in web/settings_page could take the page size as an argument instead of a constant. Rerunning CI on c95dc1b, the first run hit a runner timeout.

### Daniel Okafor (SRE) · 2026-03-15 22:35

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Nadia Haddad (support engineer) · 2026-03-15 23:21

Template inheritance in storage/blob_cache.py is three levels deep, which makes changes tricky.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Oskar Lindqvist (backend engineer) · 2026-03-16 00:13

Feature flags are read once at startup, so a restart is needed to pick up a change.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Ana Duarte (data engineer) · 2026-03-16 01:48

How long does a full CI run take at the moment? I measured 36 minutes but that may be an outlier.

### Tomas Herrera (frontend engineer) · 2026-03-16 03:32

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. Does anyone remember why notifications/mailer.py has that special case near the top?

### Nadia Haddad (support engineer) · 2026-03-16 04:23

The refactor of cli/migrate_helper landed in 96381ac; behaviour is unchanged as far as the tests can tell. The build for 96381ac took 8 minutes, slower than usual, probably a cold cache. Parking this for now, the sprint board has two things ahead of it. Possibly the same root cause as PROJ-176, though the symptoms differ.

### Ravi Menon (security engineer) · 2026-03-16 06:00

The branch theme-tokens-2 is green on CI now, the earlier red run was a flaky container pull.

### Hannah Brooks (QA engineer) · 2026-03-16 06:55

Checked the dashboards on the canary box, nothing unusual after the last deploy. Moving this to in progress, the design question from last week is settled enough to start.

### Lena Fischer (tech lead) · 2026-03-16 08:25

The search index rebuilds in about 32 seconds on staging. How long does a full CI run take at the moment? I measured 32 minutes but that may be an outlier.

### Ines Moreau (technical writer) · 2026-03-16 09:01

The renderer spends most of its time loading fonts, caching them in jobs/scheduler would help. The nightly job logs one line per batch, which is plenty for now. Startup time is about 27 seconds, most of it importing the PDF libraries. Unit tests do not touch the network; the few that did were marked and skipped on CI.

### Hannah Brooks (QA engineer) · 2026-03-16 10:57

Please squash the two fixup commits before merging search-tuning-2. The new test test_audit_view_filters is easy to follow, thank you for keeping it short. No objections to the structure, the module boundaries make sense to me.

### Mei Chen (designer) · 2026-03-16 11:39

I think the helper in docs/site could take the page size as an argument instead of a constant. The messages in storage/blob_cache.py read well; maybe add the ticket id to the log line.

### Hannah Brooks (QA engineer) · 2026-03-16 13:22

How long does a full CI run take at the moment? I measured 19 minutes but that may be an outlier.

### Jonas Weber (backend engineer) · 2026-03-16 14:25

The build for 884e883 took 25 minutes, slower than usual, probably a cold cache.

### Tomas Herrera (frontend engineer) · 2026-03-16 15:54

The nightly job logs one line per batch, which is plenty for now. Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. Docker layer caching works better if the dependency file is copied before the source. Static assets are served with a long cache lifetime, so a filename hash is needed after changes.

### Mei Chen (designer) · 2026-03-16 17:06

Session cookies are marked secure and http-only in storage/blob_cache.py; I only checked, not changed. Thread pool size on qa is 13, which is the default and seems fine. Our test suite runs in roughly 29 seconds on a laptop and about twice that on CI.

### Marta Kowalski (backend engineer) · 2026-03-16 18:03

Do you want me to add a short section about this to the onboarding guide?

### Aiko Tanaka (QA engineer) · 2026-03-16 19:01

Moving this to in progress, the design question from last week is settled enough to start.

### Kofi Mensah (platform engineer) · 2026-03-16 21:03

Nice cleanup in api/health.py, the function reads much better now. The messages in api/health.py read well; maybe add the ticket id to the log line. Pulled audit-filters and ran it on qa; the page renders fine for me. I like that the change stays inside api/health.py and does not leak into other modules. The snippet below might be a simpler way to write the loop.

### Jonas Weber (backend engineer) · 2026-03-16 22:01

This might interact with PROJ-169, I have not checked yet. Paused here to help with PROJ-169, back on this tomorrow.

### Oskar Lindqvist (backend engineer) · 2026-03-16 22:35

Sketched the approach in a comment on auth/session.py, feedback welcome before I go further. I split the change into 3 smaller commits so review is easier. Good point, I will adjust.

### Ines Moreau (technical writer) · 2026-03-17 00:12

Done, see the latest commit.

### Oskar Lindqvist (backend engineer) · 2026-03-17 01:23

Fair enough, I had not thought of that.

### Daniel Okafor (SRE) · 2026-03-17 03:13

Thanks @Jonas!

### Lena Fischer (tech lead) · 2026-03-17 04:00

Thanks @Lena!

### Daniel Okafor (SRE) · 2026-03-17 05:17

Thanks for the quick look.

### Daniel Okafor (SRE) · 2026-03-17 06:26

Will do.

### Jonas Weber (backend engineer) · 2026-03-17 07:27

Thanks @Nadia!

### Mira Okafor · 2026-03-17 09:00

Refunds are our biggest source of support load. Small goodwill refunds should not need a manager, and the
tax line keeps disagreeing with the tax authority's calculator by a cent.

### Ines Moreau (technical writer) · 2026-03-17 09:01

Small thing: the docstring still mentions the old function name. I would add a type hint on the public function in web/settings_page, the rest of the module has them. The new test test_session_cookie_flags is easy to follow, thank you for keeping it short.

```python
class LayoutTests(unittest.TestCase):
    def test_session_cookie_flags(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Tomas Herrera (frontend engineer) · 2026-03-17 09:03

Rerunning CI on e0f1fbe, the first run hit a runner timeout. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

### Sam Whitfield (release manager) · 2026-03-17 09:04

The meeting notes from PROJ-108 also cover this topic briefly. The build for 75b607c took 7 minutes, slower than usual, probably a cold cache.

### Aiko Tanaka (QA engineer) · 2026-03-17 09:05

One more thing: the commit message could say why, not only what. No objections to the structure, the module boundaries make sense to me. A test for the empty state of the theme loader would be a good addition. Tests pass locally for me on 9f46beb.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Sam Whitfield (release manager) · 2026-03-17 09:06

Notes from backlog grooming:

- Screenshots to be attached to the ticket by Daniel.
- Docs update for api/health.py to follow after the merge.
- Short discussion about test flakiness; the list is on the team board.
- Reminder that the staging deploy window is Wednesday afternoon.
- Parking the question about auth/session for the architecture sync.

### Tomas Herrera (frontend engineer) · 2026-03-17 09:08

Docker layer caching works better if the dependency file is copied before the source. The query behind the scheduler uses an index scan and finishes in about 831 ms on the canary box.

### Mei Chen (designer) · 2026-03-17 09:10

I split the change into 15 smaller commits so review is easier. Still working on this, about 15% of the way there by my own estimate. Agreed.

### Aiko Tanaka (QA engineer) · 2026-03-17 09:11

Static assets are served with a long cache lifetime, so a filename hash is needed after changes. Do you want me to add a short section about this to the onboarding guide?

### Tomas Herrera (frontend engineer) · 2026-03-17 09:13

Memory use of the worker is flat at roughly 20 MB over a day, so no leak that I can see. The renderer spends most of its time loading fonts, caching them in build/docker would help. The mailer builds plain text and HTML parts from the same template context. Our test suite runs in roughly 2 seconds on a laptop and about twice that on CI.

### Jonas Weber (backend engineer) · 2026-03-17 09:14

Anyone seen the new warning in the build output of the asset pipeline?

### Aiko Tanaka (QA engineer) · 2026-03-17 09:15

The build for 4ca8141 took 11 minutes, slower than usual, probably a cold cache. Parking this for now, the sprint board has two things ahead of it. Bumped a few development dependencies on mailer-templates-2, nothing that touches runtime code.

### Nadia Haddad (support engineer) · 2026-03-17 09:16

The logging in web/invoice_list is a bit chatty at info level, maybe debug is enough. This diff is larger than it looks because of the whitespace change, maybe split it out. The messages in search/index.py read well; maybe add the ticket id to the log line.

### Marta Kowalski (backend engineer) · 2026-03-17 09:19

The profiler shows search/index spending most of its time in template rendering, not in the database. I will have a look after lunch.

### Ana Duarte (data engineer) · 2026-03-17 09:20

The audit view paginates on the server and filters on the client; that split is a bit odd. Is anyone planning to touch web/static/theme.css in the next days? I want to avoid conflicts.

### Aiko Tanaka (QA engineer) · 2026-03-17 09:21

No objections to the structure, the module boundaries make sense to me. Please squash the two fixup commits before merging blob-cache-ttl. I like that the change stays inside admin/audit.py and does not leak into other modules. Rerunning CI on 3f103fa, the first run hit a runner timeout. The logging in storage/blob_cache is a bit chatty at info level, maybe debug is enough.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Sam Whitfield (release manager) · 2026-03-17 09:22

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. The snippet below might be a simpler way to write the loop.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Tomas Herrera (frontend engineer) · 2026-03-17 09:24

Consider extracting the block near line 24 into a helper; it repeats in auth/session. Style nit: prefer f-strings over concatenation in search/index.py.

### Ravi Menon (security engineer) · 2026-03-17 09:26

Unit tests do not touch the network; the few that did were marked and skipped on CI. Is the staging database refreshed nightly, or only on demand?

### Kofi Mensah (platform engineer) · 2026-03-17 09:27

Please squash the two fixup commits before merging list-pagination. One more thing: the commit message could say why, not only what. Nice cleanup in Dockerfile, the function reads much better now. Could you add a short comment about why the loop in search/index starts at 31?

```python
logger = logging.getLogger("web.views")
logger.info("render started", extra={"ticket": "PROJ-195"})
```

### Hannah Brooks (QA engineer) · 2026-03-17 09:29

Notes from the architecture sync:

- Parking the question about web/invoice_list for the architecture sync.
- Reminder that the staging deploy window is Wednesday afternoon.
- Agreed to keep the change small and land it behind the existing flag.
- Docs update for docs/index.md to follow after the merge.

### Nadia Haddad (support engineer) · 2026-03-17 09:30

The nightly job logs one line per batch, which is plenty for now. Could we get a second pair of eyes on 2a7da30 before the end of the week?

### Ravi Menon (security engineer) · 2026-03-17 09:31

The earlier attempt is in PROJ-105, it was closed in favour of this one. If you are curious how web/login_flow got here, PROJ-105 is the origin story. Still working on this, about 35% of the way there by my own estimate.

### Marta Kowalski (backend engineer) · 2026-03-17 09:33

The nightly job logs one line per batch, which is plenty for now. Can we agree on a branch naming scheme? Mine is theme-tokens, others differ.

### Nadia Haddad (support engineer) · 2026-03-17 09:35

Docs build warnings are mostly broken cross-references, none of them from this change.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Tomas Herrera (frontend engineer) · 2026-03-17 09:35

Notes from release readiness:

- Open question on naming in web/settings_page, to be settled in review.
- Parking the question about web/settings_page for the architecture sync.
- Support has no new tickets for this area this week.
- Short discussion about test flakiness; the list is on the team board.
- Docs update for tests/test_layout.py to follow after the merge.

### Ravi Menon (security engineer) · 2026-03-17 09:37

Consider extracting the block near line 21 into a helper; it repeats in build/docker. Left a few nits on 5aa4328, mostly naming and a stray debug print.

### Oskar Lindqvist (backend engineer) · 2026-03-17 09:38

Notes from the platform standup:

- Jonas to update the wiki page for cli/migrate_helper.
- Screenshots to be attached to the ticket by Jonas.
- Reminder that the staging deploy window is Wednesday afternoon.
- The build time of the asset pipeline came up again; Jonas will look at caching.
- Open question on naming in cli/migrate_helper, to be settled in review.
- Walked through the diff of b95d9bc; no blocking comments.

### Nadia Haddad (support engineer) · 2026-03-17 09:40

Is there an existing helper for this in notifications/mailer, or should I add one?

### Nadia Haddad (support engineer) · 2026-03-17 09:42

See PROJ-149 for the background discussion on this part of search/index. This might interact with PROJ-149, I have not checked yet. Added a few log lines around search/index to make the next investigation quicker.

### Ines Moreau (technical writer) · 2026-03-17 09:43

A test for the empty state of the theme loader would be a good addition. Could we rename the variable `tmp` in storage/blob_cache.py? A descriptive name would help the next reader. Please squash the two fixup commits before merging theme-tokens-wip. The new test test_session_cookie_flags is easy to follow, thank you for keeping it short.

```python
class LayoutTests(unittest.TestCase):
    def test_session_cookie_flags(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Lena Fischer (tech lead) · 2026-03-17 09:44

If you are curious how search/index got here, PROJ-137 is the origin story. This might interact with PROJ-137, I have not checked yet. I split the change into 31 smaller commits so review is easier.

### Ravi Menon (security engineer) · 2026-03-17 09:46

Anyone seen the new warning in the build output of the formatter?

### Ines Moreau (technical writer) · 2026-03-17 09:47

Please squash the two fixup commits before merging health-probe-wip. The logging in jobs/scheduler is a bit chatty at info level, maybe debug is enough. The comment on line 40 is out of date now, can you refresh it? I think the helper in jobs/scheduler could take the page size as an argument instead of a constant. I like that the change stays inside web/static/theme.css and does not leak into other modules.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Aiko Tanaka (QA engineer) · 2026-03-17 09:49

Possibly the same root cause as PROJ-146, though the symptoms differ. Deployed 4bd29d1 to the canary box, smoke test passed.

### Ines Moreau (technical writer) · 2026-03-17 09:50

The nightly job logs one line per batch, which is plenty for now.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Ines Moreau (technical writer) · 2026-03-17 09:52

Is there a ticket for cleaning up the naming in Dockerfile? It confuses newcomers.

### Aiko Tanaka (QA engineer) · 2026-03-17 09:53

The logger name `notifications.mailer` is used in two modules, which makes filtering noisy.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Ravi Menon (security engineer) · 2026-03-17 09:55

Docker layer caching works better if the dependency file is copied before the source. The container image is 100 MB larger than the one from last month, mostly from build tools. The query behind the search index uses an index scan and finishes in about 762 ms on my local checkout. Pagination uses offset and limit, which is fine at this size but not forever.

### Nadia Haddad (support engineer) · 2026-03-17 09:56

Cleaned up the commit history on search-tuning-wip before asking for review. Thanks @Sam!

### Ana Duarte (data engineer) · 2026-03-17 09:57

The container image is 60 MB larger than the one from last month, mostly from build tools. The search index rebuilds in about 6 seconds on my local checkout. The health endpoint answers in under 6 ms, so it is safe to poll often. Docs build warnings are mostly broken cross-references, none of them from this change.

### Oskar Lindqvist (backend engineer) · 2026-03-17 10:00

Static assets are served with a long cache lifetime, so a filename hash is needed after changes. Does the docs build need a special flag for the new theme?

### Nadia Haddad (support engineer) · 2026-03-17 10:00

The refactor of ui/theme landed in 01193ee; behaviour is unchanged as far as the tests can tell. Pushed 01193ee to audit-filters, it only touches admin/audit.py. Rebased audit-filters onto main, no conflicts besides the lockfile. For context, PROJ-198 and PROJ-165 were both opened after the last redesign.

### Daniel Okafor (SRE) · 2026-03-17 10:02

The HTML output is stable between runs, so snapshot tests are practical here. Docker layer caching works better if the dependency file is copied before the source.

### Oskar Lindqvist (backend engineer) · 2026-03-17 10:03

Notes from the architecture sync:

- The build time of the asset pipeline came up again; Ines will look at caching.
- Parking the question about api/serializers for the architecture sync.
- Support has no new tickets for this area this week.
- Screenshots to be attached to the ticket by Ines.
- Ines to update the wiki page for api/serializers.
- Next sync in two days, same time.

### Nadia Haddad (support engineer) · 2026-03-17 10:05

Parking this for now, the sprint board has two things ahead of it. Finished the first pass on ui/pagination.py, still need to write the docs paragraph.

### Jonas Weber (backend engineer) · 2026-03-17 10:06

Documentation for api/serializers is updated in 40dae64.

### Nadia Haddad (support engineer) · 2026-03-17 10:08

Could we rename the variable `tmp` in auth/session.py? A descriptive name would help the next reader. The snippet below might be a simpler way to write the loop. Reviewed the template changes in auth/session.py, the markup is valid and the indentation consistent. Import order in auth/session.py differs from the rest of the package, the formatter will fix it.

```python
class LayoutTests(unittest.TestCase):
    def test_page_slice(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Ravi Menon (security engineer) · 2026-03-17 10:09

Moving this to in progress, the design question from last week is settled enough to start.

### Mei Chen (designer) · 2026-03-17 10:10

The logging in web/login_flow is a bit chatty at info level, maybe debug is enough. Style nit: prefer f-strings over concatenation in Dockerfile. The snippet below might be a simpler way to write the loop. Left a few nits on 99f89c3, mostly naming and a stray debug print. Tests pass locally for me on 99f89c3.

### Jonas Weber (backend engineer) · 2026-03-17 10:12

Local run on the preview environment looks fine, page loads in about 577 ms.

### Ravi Menon (security engineer) · 2026-03-17 10:13

Notes from release readiness:

- Jonas to update the wiki page for api/serializers.
- Jonas will check the qa logs and post a summary here.
- Open question on naming in api/serializers, to be settled in review.
- Agreed to keep the change small and land it behind the existing flag.
- Demo of the invoice list planned for the sprint review.
- Screenshots to be attached to the ticket by Jonas.

### Mei Chen (designer) · 2026-03-17 10:15

Could we rename the variable `tmp` in auth/session.py? A descriptive name would help the next reader. The logging in docs/site is a bit chatty at info level, maybe debug is enough. Small thing: the docstring still mentions the old function name.

### Ravi Menon (security engineer) · 2026-03-17 10:16

Who owns the dashboard that shows the login flow? I cannot find it in the team page.

### Sam Whitfield (release manager) · 2026-03-17 10:18

Our test suite runs in roughly 3 seconds on a laptop and about twice that on CI. Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

### Oskar Lindqvist (backend engineer) · 2026-03-17 10:19

The branch health-probe-wip is green on CI now, the earlier red run was a flaky container pull. Added a few log lines around search/index to make the next investigation quicker. See PROJ-163 for the background discussion on this part of search/index.

### Ines Moreau (technical writer) · 2026-03-17 10:21

One more thing: the commit message could say why, not only what. Tests pass locally for me on 15ae4f1. Consider extracting the block near line 17 into a helper; it repeats in templates/pdf_header. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. I like that the change stays inside api/health.py and does not leak into other modules.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Mei Chen (designer) · 2026-03-17 10:22

PROJ-144 has the design mockups if anyone needs them. Possibly the same root cause as PROJ-144, though the symptoms differ. I split the change into 25 smaller commits so review is easier.

### Ana Duarte (data engineer) · 2026-03-17 10:23

Docs build warnings are mostly broken cross-references, none of them from this change. Unit tests do not touch the network; the few that did were marked and skipped on CI. Feature flags are read once at startup, so a restart is needed to pick up a change. Thread pool size on the canary box is 94, which is the default and seems fine.

### Sam Whitfield (release manager) · 2026-03-17 10:25

Notes from backlog grooming:

- Open question on naming in admin/audit_view, to be settled in review.
- Agreed to keep the change small and land it behind the existing flag.
- Short discussion about test flakiness; the list is on the team board.
- Next sync in two days, same time.
- The build time of the formatter came up again; Oskar will look at caching.

### Hannah Brooks (QA engineer) · 2026-03-17 10:27

Left a few nits on ef640a4, mostly naming and a stray debug print. One more thing: the commit message could say why, not only what. Please keep the public function signature in templates/pdf_header as it is, other callers use it. Consider extracting the block near line 35 into a helper; it repeats in templates/pdf_header.

### Tomas Herrera (frontend engineer) · 2026-03-17 10:28

The health endpoint answers in under 40 ms, so it is safe to poll often. Are the screenshots in the docs generated or taken by hand?

### Jonas Weber (backend engineer) · 2026-03-17 10:30

Please keep the public function signature in api/serializers as it is, other callers use it. The snippet below might be a simpler way to write the loop. No objections to the structure, the module boundaries make sense to me. I would add a type hint on the public function in api/serializers, the rest of the module has them.

### Kofi Mensah (platform engineer) · 2026-03-17 10:31

Bumped a few development dependencies on audit-filters-2, nothing that touches runtime code. Parking this for now, the sprint board has two things ahead of it. Local run on staging looks fine, page loads in about 752 ms.

### Mei Chen (designer) · 2026-03-17 10:33

Static assets are served with a long cache lifetime, so a filename hash is needed after changes. The search index rebuilds in about 27 seconds on the preview environment.

### Nadia Haddad (support engineer) · 2026-03-17 10:34

I like that the change stays inside Dockerfile and does not leak into other modules. Pulled pdf-header-2 and ran it on the preview environment; the page renders fine for me. The new test test_search_ranking_stable is easy to follow, thank you for keeping it short.

### Jonas Weber (backend engineer) · 2026-03-17 10:35

Please squash the two fixup commits before merging theme-tokens. Could you add a short comment about why the loop in api/health starts at 73? Looks tidy overall, I only had questions about the naming of test_login_redirect.

### Sam Whitfield (release manager) · 2026-03-17 10:37

Unit tests do not touch the network; the few that did were marked and skipped on CI. The container image is 230 MB larger than the one from last month, mostly from build tools.

### Oskar Lindqvist (backend engineer) · 2026-03-17 10:39

One more thing: the commit message could say why, not only what. No objections to the structure, the module boundaries make sense to me.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Lena Fischer (tech lead) · 2026-03-17 10:40

Documentation for web/login_flow is updated in ff5fad8.

### Kofi Mensah (platform engineer) · 2026-03-17 10:41

The refactor of docs/site landed in 8b1ced0; behaviour is unchanged as far as the tests can tell.

### Ravi Menon (security engineer) · 2026-03-17 10:43

Possibly the same root cause as PROJ-129, though the symptoms differ. Related: PROJ-129 touches the same file, worth a look before merging. Pushed 967e587 to mailer-templates, it only touches auth/session.py.

### Mei Chen (designer) · 2026-03-17 10:44

Still working on this, about 26% of the way there by my own estimate. Bumped a few development dependencies on settings-layout-2, nothing that touches runtime code. Picked this up this morning; I am reading through the history of web/login_flow first.

### Oskar Lindqvist (backend engineer) · 2026-03-17 10:46

Is anyone planning to touch admin/audit.py in the next days? I want to avoid conflicts.

### Aiko Tanaka (QA engineer) · 2026-03-17 10:46

Notes from the architecture sync:

- Screenshots to be attached to the ticket by Lena.
- Walked through the diff of 2095d50; no blocking comments.
- Parking the question about templates/pdf_header for the architecture sync.

### Marta Kowalski (backend engineer) · 2026-03-17 10:48

I will be out on Friday, Lena has the context if something comes up. Pushed 2a41b3f to search-tuning-2, it only touches api/health.py. If you are curious how jobs/scheduler got here, PROJ-134 is the origin story.

### Sam Whitfield (release manager) · 2026-03-17 10:50

Are we fine with adding one more dependency for this, or would you rather keep it in the standard library?

### Kofi Mensah (platform engineer) · 2026-03-17 10:51

A test for the empty state of the staging deploy would be a good addition. Pulled search-tuning and ran it on staging; the page renders fine for me. Left a few nits on 19d81d3, mostly naming and a stray debug print.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Nadia Haddad (support engineer) · 2026-03-17 10:53

What is the preferred way to log structured data in web/settings_page?

### Hannah Brooks (QA engineer) · 2026-03-17 10:55

Feature flags are read once at startup, so a restart is needed to pick up a change.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 52
```

### Ines Moreau (technical writer) · 2026-03-17 10:56

Cross-referencing PROJ-162: same component, different corner of the page. For context, PROJ-162 and PROJ-163 were both opened after the last redesign. Bumped a few development dependencies on health-probe-wip, nothing that touches runtime code.

### Lena Fischer (tech lead) · 2026-03-17 10:57

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Could we rename the variable `tmp` in notifications/mailer.py? A descriptive name would help the next reader. No objections to the structure, the module boundaries make sense to me. Left a few nits on 17b3582, mostly naming and a stray debug print. Please squash the two fixup commits before merging docker-slim-fix.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Lena Fischer (tech lead) · 2026-03-17 10:58

The theme tokens live in a single file, which makes a dark variant straightforward. Are the screenshots in the docs generated or taken by hand?

### Daniel Okafor (SRE) · 2026-03-17 11:00

Consider extracting the block near line 5 into a helper; it repeats in auth/session. Could we rename the variable `tmp` in notifications/mailer.py? A descriptive name would help the next reader. Could you add a short comment about why the loop in auth/session starts at 23? The new test test_header_layout is easy to follow, thank you for keeping it short. Import order in notifications/mailer.py differs from the rest of the package, the formatter will fix it.

### Oskar Lindqvist (backend engineer) · 2026-03-17 11:01

I will have a look after lunch.

### Sam Whitfield (release manager) · 2026-03-17 11:03

Thanks @Jonas!

### Lena Fischer (tech lead) · 2026-03-17 11:05

Nice, thanks for checking.

### Marta Kowalski (backend engineer) · 2026-03-17 11:06

Will do.

### Ana Duarte (data engineer) · 2026-03-17 11:08

Nice, thanks for checking.

### Daniel Okafor (SRE) · 2026-03-17 11:09

Done, see the latest commit.

### Aiko Tanaka (QA engineer) · 2026-03-17 11:10

Noted, thank you.

### Kofi Mensah (platform engineer) · 2026-03-17 11:11

Fair enough, I had not thought of that.

### Kofi Mensah (platform engineer) · 2026-03-17 11:13

Thanks, that helps.

### Lena Fischer · 2026-03-17 11:15

From the audit side: a refund that exceeds what the customer paid is money we cannot get back.

### Ana Duarte (data engineer) · 2026-03-17 11:28

Cross-referencing PROJ-105: same component, different corner of the page. Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Sam Whitfield (release manager) · 2026-03-17 11:41

Notes from Thursday triage:

- Walked through the diff of 7b09b14; no blocking comments.
- Reminder that the staging deploy window is Wednesday afternoon.
- The build time of the container build came up again; Ravi will look at caching.
- Agreed to keep the change small and land it behind the existing flag.

### Oskar Lindqvist (backend engineer) · 2026-03-17 12:05

The snippet below might be a simpler way to write the loop. A test for the empty state of the health endpoint would be a good addition. Could we rename the variable `tmp` in templates/header.html? A descriptive name would help the next reader.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 12
```

### Lena Fischer (tech lead) · 2026-03-17 12:20

Parking this for now, the sprint board has two things ahead of it. Blocked for an hour by an unrelated outage of the package mirror, resuming now. I added a short note to the wiki page for web/invoice_list so the next person has a map. Will do.

### Jonas Weber (backend engineer) · 2026-03-17 12:39

Does anyone remember why Dockerfile has that special case near the top?

### Kofi Mensah (platform engineer) · 2026-03-17 12:49

Our test suite runs in roughly 5 seconds on a laptop and about twice that on CI. How long does a full CI run take at the moment? I measured 5 minutes but that may be an outlier.

### Nadia Haddad (support engineer) · 2026-03-17 13:04

Docs build warnings are mostly broken cross-references, none of them from this change. Is the flaky test_health_payload on CI known, or is that new?

### Sam Whitfield (release manager) · 2026-03-17 13:27

Consider extracting the block near line 9 into a helper; it repeats in web/settings_page. A test for the empty state of the blob cache would be a good addition. This diff is larger than it looks because of the whitespace change, maybe split it out.

### Daniel Okafor (SRE) · 2026-03-17 13:40

Rebased list-pagination-2 onto main, no conflicts besides the lockfile. Fair enough, I had not thought of that.

### Mei Chen (designer) · 2026-03-17 14:00

The new test test_login_redirect is easy to follow, thank you for keeping it short. Looks tidy overall, I only had questions about the naming of test_login_redirect.

### Oskar Lindqvist (backend engineer) · 2026-03-17 14:06

Notes from the architecture sync:

- Agreed to keep the change small and land it behind the existing flag.
- Walked through the diff of f99232d; no blocking comments.
- Everyone is fine with the branch name blob-cache-ttl.
- Demo of the theme loader planned for the sprint review.

### Kofi Mensah (platform engineer) · 2026-03-17 14:23

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. The messages in docs/index.md read well; maybe add the ticket id to the log line. Left a few nits on b3b4a88, mostly naming and a stray debug print.

### Daniel Okafor (SRE) · 2026-03-17 14:49

Blocked for an hour by an unrelated outage of the package mirror, resuming now. Sketched the approach in a comment on docs/index.md, feedback welcome before I go further.

### Marta Kowalski (backend engineer) · 2026-03-17 15:02

Please squash the two fixup commits before merging scheduler-logging. No objections to the structure, the module boundaries make sense to me.

### Ines Moreau (technical writer) · 2026-03-17 15:19

The search index rebuilds in about 23 seconds on the preview environment. Should this live in api/serializers or in its own small module?

### Daniel Okafor (SRE) · 2026-03-17 15:34

Sketched the approach in a comment on web/static/theme.css, feedback welcome before I go further. Documentation for ui/pagination is updated in 5bbce24. Makes sense to me.

### Hannah Brooks (QA engineer) · 2026-03-17 15:46

A test for the empty state of the mailer would be a good addition. The comment on line 8 is out of date now, can you refresh it? Please keep the public function signature in storage/blob_cache as it is, other callers use it. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Oskar Lindqvist (backend engineer) · 2026-03-17 16:05

Pulled pdf-header and ran it on qa; the page renders fine for me. I would add a type hint on the public function in storage/blob_cache, the rest of the module has them. Import order in notifications/mailer.py differs from the rest of the package, the formatter will fix it.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Daniel Okafor (SRE) · 2026-03-17 16:20

Notes from sprint review:

- Reminder that the staging deploy window is Wednesday afternoon.
- Walked through the diff of c642634; no blocking comments.
- Jonas to update the wiki page for storage/blob_cache.
- Agreed to keep the change small and land it behind the existing flag.
- Open question on naming in storage/blob_cache, to be settled in review.

### Ana Duarte (data engineer) · 2026-03-17 16:39

Startup time is about 3 seconds, most of it importing the PDF libraries. Can someone with access to staging check the logs from around 11:54 this morning?

### Ravi Menon (security engineer) · 2026-03-17 16:54

Finished the first pass on admin/audit.py, still need to write the docs paragraph. Picked this up this morning; I am reading through the history of storage/blob_cache first. Possibly the same root cause as PROJ-125, though the symptoms differ.

### Ana Duarte (data engineer) · 2026-03-17 17:05

The audit view paginates on the server and filters on the client; that split is a bit odd. Do you want me to add a short section about this to the onboarding guide?

### Hannah Brooks (QA engineer) · 2026-03-17 17:19

The logger name `jobs.scheduler` is used in two modules, which makes filtering noisy. Unit tests do not touch the network; the few that did were marked and skipped on CI.

### Mei Chen (designer) · 2026-03-17 17:45

The new test test_audit_view_filters is easy to follow, thank you for keeping it short. One more thing: the commit message could say why, not only what. I tested the keyboard navigation on the docs site; tab order is sensible. Left a few nits on 4d0176c, mostly naming and a stray debug print. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

### Kofi Mensah (platform engineer) · 2026-03-17 18:00

Tests pass locally for me on 94cda0a. I tested the keyboard navigation on the mailer; tab order is sensible. One more thing: the commit message could say why, not only what. Nice cleanup in web/static/theme.css, the function reads much better now.

### Marta Kowalski (backend engineer) · 2026-03-17 18:11

Tests pass locally for me on 0dcdb21. Looks tidy overall, I only had questions about the naming of test_empty_page.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Ines Moreau (technical writer) · 2026-03-17 18:34

Moving this to in progress, the design question from last week is settled enough to start. Still working on this, about 11% of the way there by my own estimate. Bumped a few development dependencies on session-cookie-2, nothing that touches runtime code.

### Ines Moreau (technical writer) · 2026-03-17 18:41

Notes from Thursday triage:

- Next sync in two days, same time.
- Everyone is fine with the branch name session-cookie.
- Support has no new tickets for this area this week.

### Jonas Weber (backend engineer) · 2026-03-17 19:01

The profiler shows cli/migrate_helper spending most of its time in template rendering, not in the database. Checked the dashboards on the canary box, nothing unusual after the last deploy. I will be out on Friday, Tomas has the context if something comes up. +1 from me on that.

### Tomas Herrera (frontend engineer) · 2026-03-17 19:20

The query behind the login flow uses an index scan and finishes in about 336 ms on the preview environment.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Sam Whitfield (release manager) · 2026-03-17 19:29

The search index rebuilds in about 30 seconds on qa. The audit view paginates on the server and filters on the client; that split is a bit odd. Static assets are served with a long cache lifetime, so a filename hash is needed after changes.

### Ravi Menon (security engineer) · 2026-03-17 19:47

Linking PROJ-110 here, the screenshots in that ticket show the layout problem. Possibly the same root cause as PROJ-110, though the symptoms differ. Local run on my local checkout looks fine, page loads in about 208 ms.

### Nadia Haddad (support engineer) · 2026-03-17 20:05

The HTML output is stable between runs, so snapshot tests are practical here. The health endpoint answers in under 25 ms, so it is safe to poll often. Thread pool size on staging is 20, which is the default and seems fine. The query behind the blob cache uses an index scan and finishes in about 695 ms on staging.

### Mei Chen (designer) · 2026-03-17 20:24

No objections to the structure, the module boundaries make sense to me. Please keep the public function signature in admin/audit_view as it is, other callers use it. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

### Tomas Herrera (frontend engineer) · 2026-03-17 20:31

The logger name `jobs.scheduler` is used in two modules, which makes filtering noisy.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 78
```

### Hannah Brooks (QA engineer) · 2026-03-17 20:54

The build for 9a956d1 took 7 minutes, slower than usual, probably a cold cache. I will have a look after lunch.

### Sam Whitfield (release manager) · 2026-03-17 21:08

Could you add a short comment about why the loop in web/invoice_list starts at 93? The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

### Ravi Menon (security engineer) · 2026-03-17 21:28

A test for the empty state of the mailer would be a good addition. Could we rename the variable `tmp` in web/static/theme.css? A descriptive name would help the next reader. The new test test_health_payload is easy to follow, thank you for keeping it short. Style nit: prefer f-strings over concatenation in web/static/theme.css. The snippet below might be a simpler way to write the loop.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Lena Fischer (tech lead) · 2026-03-17 21:41

I added a short note to the wiki page for jobs/nightly_sync so the next person has a map. Still working on this, about 14% of the way there by my own estimate. Cleaned up the commit history on blob-cache-ttl-2 before asking for review.

### Hannah Brooks (QA engineer) · 2026-03-17 22:02

Nice cleanup in notifications/mailer.py, the function reads much better now. Style nit: prefer f-strings over concatenation in notifications/mailer.py. I think the helper in cli/migrate_helper could take the page size as an argument instead of a constant. The comment on line 8 is out of date now, can you refresh it? Could we rename the variable `tmp` in notifications/mailer.py? A descriptive name would help the next reader.

### Ines Moreau (technical writer) · 2026-03-17 22:12

The messages in storage/blob_cache.py read well; maybe add the ticket id to the log line. This diff is larger than it looks because of the whitespace change, maybe split it out. Style nit: prefer f-strings over concatenation in storage/blob_cache.py. One more thing: the commit message could say why, not only what.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Daniel Okafor (SRE) · 2026-03-17 22:25

This diff is larger than it looks because of the whitespace change, maybe split it out. Looks tidy overall, I only had questions about the naming of test_empty_page. The snippet below might be a simpler way to write the loop.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Sam Whitfield (release manager) · 2026-03-17 22:40

Still working on this, about 13% of the way there by my own estimate.

### Daniel Okafor (SRE) · 2026-03-17 22:59

Nothing new from my side today, waiting on a review of 617ec83. The refactor of admin/audit_view landed in 617ec83; behaviour is unchanged as far as the tests can tell. Documentation for admin/audit_view is updated in 617ec83. I mentioned this in PROJ-136 as well so the two threads stay connected. Thanks @Lena!

### Aiko Tanaka (QA engineer) · 2026-03-17 23:12

The build for 5d74b6b took 21 minutes, slower than usual, probably a cold cache. Updated the branch description so the reviewers know where to start. I tried the change on my local checkout with a couple of larger accounts and nothing looked off.

### Hannah Brooks (QA engineer) · 2026-03-17 23:34

Does the preview environment keep logs long enough to look at yesterday's run?

### Ravi Menon (security engineer) · 2026-03-17 23:43

Static assets are served with a long cache lifetime, so a filename hash is needed after changes.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Ines Moreau (technical writer) · 2026-03-18 00:07

The nightly job logs one line per batch, which is plenty for now.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Ana Duarte (data engineer) · 2026-03-18 00:19

The renderer spends most of its time loading fonts, caching them in jobs/scheduler would help. Can someone with access to the shared sandbox check the logs from around 17:28 this morning?

### Kofi Mensah (platform engineer) · 2026-03-18 00:32

No objections to the structure, the module boundaries make sense to me. Left a few nits on 6721040, mostly naming and a stray debug print. Reviewed the template changes in search/index.py, the markup is valid and the indentation consistent. Could you add a short comment about why the loop in jobs/nightly_sync starts at 46?

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Oskar Lindqvist (backend engineer) · 2026-03-18 00:47

Are the screenshots in the docs generated or taken by hand?

### Sam Whitfield (release manager) · 2026-03-18 01:14

I added a short note to the wiki page for storage/blob_cache so the next person has a map. Rebased scheduler-logging-fix onto main, no conflicts besides the lockfile.

### Kofi Mensah (platform engineer) · 2026-03-18 01:18

The HTML output is stable between runs, so snapshot tests are practical here.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Mei Chen (designer) · 2026-03-18 01:46

Parking this for now, the sprint board has two things ahead of it. +1 from me on that.

### Ana Duarte (data engineer) · 2026-03-18 01:57

Notes from the support handover:

- Walked through the diff of 3ab5903; no blocking comments.
- The build time of the smoke test came up again; Aiko will look at caching.
- Docs update for tests/test_layout.py to follow after the merge.
- Aiko will check the qa logs and post a summary here.

### Nadia Haddad (support engineer) · 2026-03-18 02:12

Pushed a771a10 to mailer-templates-2, it only touches search/index.py.

### Lena Fischer (tech lead) · 2026-03-18 02:22

See PROJ-124 for the background discussion on this part of admin/audit_view. Local run on qa looks fine, page loads in about 581 ms.

### Hannah Brooks (QA engineer) · 2026-03-18 02:47

Startup time is about 37 seconds, most of it importing the PDF libraries. Is there an existing helper for this in cli/migrate_helper, or should I add one?

### Kofi Mensah (platform engineer) · 2026-03-18 02:58

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. Docker layer caching works better if the dependency file is copied before the source. The query behind the invoice list uses an index scan and finishes in about 221 ms on the preview environment.

### Ines Moreau (technical writer) · 2026-03-18 03:21

Are we fine with adding one more dependency for this, or would you rather keep it in the standard library?

### Sam Whitfield (release manager) · 2026-03-18 03:37

Memory use of the worker is flat at roughly 140 MB over a day, so no leak that I can see. How long does a full CI run take at the moment? I measured 14 minutes but that may be an outlier.

### Nadia Haddad (support engineer) · 2026-03-18 03:46

Paused here to help with PROJ-192, back on this tomorrow. Cleaned up the commit history on blob-cache-ttl-fix before asking for review. The build for aff5bc0 took 40 minutes, slower than usual, probably a cold cache.

### Tomas Herrera (frontend engineer) · 2026-03-18 04:01

I tested the keyboard navigation on the settings page; tab order is sensible. The comment on line 9 is out of date now, can you refresh it?

```python
logger = logging.getLogger("notifications.mailer")
logger.info("render started", extra={"ticket": "PROJ-120"})
```

### Nadia Haddad (support engineer) · 2026-03-18 04:24

For context, PROJ-107 and PROJ-166 were both opened after the last redesign. Linking PROJ-107 here, the screenshots in that ticket show the layout problem. Checked the dashboards on my local checkout, nothing unusual after the last deploy.

### Daniel Okafor (SRE) · 2026-03-18 04:42

Our test suite runs in roughly 11 seconds on a laptop and about twice that on CI.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Jonas Weber (backend engineer) · 2026-03-18 04:57

Possibly the same root cause as PROJ-186, though the symptoms differ. I will be out on Friday, Aiko has the context if something comes up.

### Aiko Tanaka (QA engineer) · 2026-03-18 05:09

The health endpoint answers in under 22 ms, so it is safe to poll often.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Marta Kowalski (backend engineer) · 2026-03-18 05:26

Paused here to help with PROJ-180, back on this tomorrow. Still working on this, about 16% of the way there by my own estimate. Makes sense to me.

### Tomas Herrera (frontend engineer) · 2026-03-18 05:39

I will be out on Friday, Hannah has the context if something comes up. I split the change into 2 smaller commits so review is easier. Opened a draft pull request so the diff is visible while I keep going. Cross-referencing PROJ-177: same component, different corner of the page.

### Nadia Haddad (support engineer) · 2026-03-18 05:54

Notes from Monday planning:

- Jonas will check the the canary box logs and post a summary here.
- Reminder that the staging deploy window is Wednesday afternoon.
- Screenshots to be attached to the ticket by Jonas.
- Open question on naming in api/health, to be settled in review.
- Demo of the PDF renderer planned for the sprint review.
- Short discussion about test flakiness; the list is on the team board.

### Ana Duarte (data engineer) · 2026-03-18 06:11

Small thing: the docstring still mentions the old function name. Consider extracting the block near line 14 into a helper; it repeats in jobs/nightly_sync. No objections to the structure, the module boundaries make sense to me.

### Ravi Menon (security engineer) · 2026-03-18 06:27

The logging in web/login_flow is a bit chatty at info level, maybe debug is enough. Reviewed the template changes in auth/session.py, the markup is valid and the indentation consistent. Could we rename the variable `tmp` in auth/session.py? A descriptive name would help the next reader. Consider extracting the block near line 21 into a helper; it repeats in web/login_flow. I like that the change stays inside auth/session.py and does not leak into other modules.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Hannah Brooks (QA engineer) · 2026-03-18 06:45

Linking PROJ-102 here, the screenshots in that ticket show the layout problem. Local run on staging looks fine, page loads in about 251 ms.

### Ines Moreau (technical writer) · 2026-03-18 07:02

I mentioned this in PROJ-159 as well so the two threads stay connected. For context, PROJ-159 and PROJ-161 were both opened after the last redesign. Finished the first pass on jobs/scheduler.py, still need to write the docs paragraph.

### Ravi Menon (security engineer) · 2026-03-18 07:11

Could you add a short comment about why the loop in api/serializers starts at 87? I think the helper in api/serializers could take the page size as an argument instead of a constant. This diff is larger than it looks because of the whitespace change, maybe split it out. I tested the keyboard navigation on the search index; tab order is sensible. Could we rename the variable `tmp` in tests/test_layout.py? A descriptive name would help the next reader.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Daniel Okafor (SRE) · 2026-03-18 07:34

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Please keep the public function signature in build/docker as it is, other callers use it. Consider extracting the block near line 32 into a helper; it repeats in build/docker.

### Oskar Lindqvist (backend engineer) · 2026-03-18 07:43

Is the flaky test_login_redirect on CI known, or is that new?

### Ines Moreau (technical writer) · 2026-03-18 08:09

I split the change into 24 smaller commits so review is easier. Cleaned up the commit history on mailer-templates-fix before asking for review. Nothing new from my side today, waiting on a review of 31b9f69.

### Hannah Brooks (QA engineer) · 2026-03-18 08:26

Notes from the support handover:

- Next sync in two days, same time.
- Screenshots to be attached to the ticket by Ravi.
- Ravi to update the wiki page for ui/pagination.

### Mei Chen (designer) · 2026-03-18 08:32

Still working on this, about 27% of the way there by my own estimate. Checked the dashboards on my local checkout, nothing unusual after the last deploy. Thanks @Daniel!

### Tomas Herrera (frontend engineer) · 2026-03-18 08:59

The meeting notes from PROJ-149 also cover this topic briefly. Opened a draft pull request so the diff is visible while I keep going.

### Oskar Lindqvist (backend engineer) · 2026-03-18 09:14

No objections to the structure, the module boundaries make sense to me. The snippet below might be a simpler way to write the loop.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Hannah Brooks (QA engineer) · 2026-03-18 09:28

The query behind the mailer uses an index scan and finishes in about 254 ms on qa. The HTML output is stable between runs, so snapshot tests are practical here.

### Lena Fischer (tech lead) · 2026-03-18 09:42

Documentation for api/serializers is updated in 3238d9f. I tried the change on the shared sandbox with a couple of larger accounts and nothing looked off. The branch list-pagination-2 is green on CI now, the earlier red run was a flaky container pull. PROJ-162 is about the docs for this area, please keep the two in sync. I will have a look after lunch.

### Oskar Lindqvist (backend engineer) · 2026-03-18 09:57

Documentation for web/settings_page is updated in aa8f13d.

### Aiko Tanaka (QA engineer) · 2026-03-18 10:16

Checked the dashboards on staging, nothing unusual after the last deploy. Local run on staging looks fine, page loads in about 837 ms. See PROJ-128 for the background discussion on this part of api/health.

### Ines Moreau (technical writer) · 2026-03-18 10:25

Nice cleanup in search/index.py, the function reads much better now. Tests pass locally for me on f478276. The logging in web/invoice_list is a bit chatty at info level, maybe debug is enough.

```python
class LayoutTests(unittest.TestCase):
    def test_mail_subject_prefix(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Hannah Brooks (QA engineer) · 2026-03-18 10:45

Sketched the approach in a comment on Dockerfile, feedback welcome before I go further. Checked the dashboards on qa, nothing unusual after the last deploy. Agreed.

### Marta Kowalski (backend engineer) · 2026-03-18 11:05

I added a short note to the wiki page for auth/session so the next person has a map.

### Daniel Okafor (SRE) · 2026-03-18 11:12

The HTML output is stable between runs, so snapshot tests are practical here.

```python
logger = logging.getLogger("notifications.mailer")
logger.info("render started", extra={"ticket": "PROJ-188"})
```

### Jonas Weber (backend engineer) · 2026-03-18 11:34

Docs build warnings are mostly broken cross-references, none of them from this change. Which Python minor version does the shared sandbox run, 3.11 or 3.12?

### Aiko Tanaka (QA engineer) · 2026-03-18 11:50

Pagination uses offset and limit, which is fine at this size but not forever. Quick question for @Lena: is the canary box still on the older base image?

### Marta Kowalski (backend engineer) · 2026-03-18 12:10

The theme tokens live in a single file, which makes a dark variant straightforward. Anyone seen the new warning in the build output of the docs build?

### Daniel Okafor (SRE) · 2026-03-18 12:27

Feature flags are read once at startup, so a restart is needed to pick up a change. The theme tokens live in a single file, which makes a dark variant straightforward. The audit view paginates on the server and filters on the client; that split is a bit odd.

### Ana Duarte (data engineer) · 2026-03-18 12:40

I think the helper in admin/audit_view could take the page size as an argument instead of a constant. I tested the keyboard navigation on the login flow; tab order is sensible. No objections to the structure, the module boundaries make sense to me. Reviewed the template changes in Dockerfile, the markup is valid and the indentation consistent. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

### Daniel Okafor (SRE) · 2026-03-18 12:57

I will have a look after lunch.

### Mei Chen (designer) · 2026-03-18 13:10

Thanks @Tomas!

### Ines Moreau (technical writer) · 2026-03-18 13:21

Noted, thank you.

### Jonas Weber (backend engineer) · 2026-03-18 13:39

Thanks @Oskar!

### Mei Chen (designer) · 2026-03-18 13:57

Ok, I will keep an eye on it.

### Hannah Brooks (QA engineer) · 2026-03-18 14:10

I will have a look after lunch.

### Priya Raman · 2026-03-18 10:02 · APPROVED

Tax is rounded half-up from now on; amounts keep their half-even rounding.

### Ana Duarte (data engineer) · 2026-03-18 14:10

The HTML output is stable between runs, so snapshot tests are practical here. How long does a full CI run take at the moment? I measured 21 minutes but that may be an outlier.

### Oskar Lindqvist (backend engineer) · 2026-03-18 14:11

Could we rename the variable `tmp` in auth/session.py? A descriptive name would help the next reader. I tested the keyboard navigation on the blob cache; tab order is sensible. I like that the change stays inside auth/session.py and does not leak into other modules.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Lena Fischer (tech lead) · 2026-03-18 14:11

PROJ-169 has the design mockups if anyone needs them. Cleaned up the commit history on blob-cache-ttl-2 before asking for review.

### Sam Whitfield (release manager) · 2026-03-18 14:11

This might interact with PROJ-105, I have not checked yet. PROJ-105 is about the docs for this area, please keep the two in sync. Pushed d0e8efc to health-probe-2, it only touches auth/session.py.

### Ravi Menon (security engineer) · 2026-03-18 14:11

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. I tested the keyboard navigation on the nightly job; tab order is sensible.

### Jonas Weber (backend engineer) · 2026-03-18 14:12

Which Python minor version does the shared sandbox run, 3.11 or 3.12?

### Marta Kowalski (backend engineer) · 2026-03-18 14:12

Memory use of the worker is flat at roughly 210 MB over a day, so no leak that I can see.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Jonas Weber (backend engineer) · 2026-03-18 14:12

Notes from Thursday triage:

- The build time of the docs build came up again; Oskar will look at caching.
- Short discussion about test flakiness; the list is on the team board.
- Support has no new tickets for this area this week.
- Everyone is fine with the branch name search-tuning-fix.
- Demo of the PDF renderer planned for the sprint review.
- Oskar to update the wiki page for web/invoice_list.

### Aiko Tanaka (QA engineer) · 2026-03-18 14:12

Pagination uses offset and limit, which is fine at this size but not forever. The theme tokens live in a single file, which makes a dark variant straightforward. Feature flags are read once at startup, so a restart is needed to pick up a change.

### Ines Moreau (technical writer) · 2026-03-18 14:13

The messages in templates/header.html read well; maybe add the ticket id to the log line. Consider extracting the block near line 28 into a helper; it repeats in api/health. I like that the change stays inside templates/header.html and does not leak into other modules.

### Kofi Mensah (platform engineer) · 2026-03-18 14:13

The logger name `notifications.mailer` is used in two modules, which makes filtering noisy. Do you want me to add a short section about this to the onboarding guide?

### Tomas Herrera (frontend engineer) · 2026-03-18 14:13

The logging in jobs/nightly_sync is a bit chatty at info level, maybe debug is enough. I think the helper in jobs/nightly_sync could take the page size as an argument instead of a constant.

### Lena Fischer (tech lead) · 2026-03-18 14:13

The health endpoint answers in under 9 ms, so it is safe to poll often. The nightly job logs one line per batch, which is plenty for now. The mailer builds plain text and HTML parts from the same template context. The container image is 90 MB larger than the one from last month, mostly from build tools.

### Daniel Okafor (SRE) · 2026-03-18 14:14

Picked this up this morning; I am reading through the history of build/docker first. Still working on this, about 17% of the way there by my own estimate. I split the change into 17 smaller commits so review is easier. Will do.

### Ana Duarte (data engineer) · 2026-03-18 14:14

Bumped a few development dependencies on scheduler-logging-fix, nothing that touches runtime code. Parking this for now, the sprint board has two things ahead of it. Updated the branch description so the reviewers know where to start.

### Jonas Weber (backend engineer) · 2026-03-18 14:14

PROJ-169 has the design mockups if anyone needs them. Picked this up this morning; I am reading through the history of auth/session first.

### Ravi Menon (security engineer) · 2026-03-18 14:14

Follow-up work is tracked in PROJ-193; nothing for this ticket. This might interact with PROJ-193, I have not checked yet. Sketched the approach in a comment on docs/index.md, feedback welcome before I go further.

### Nadia Haddad (support engineer) · 2026-03-18 14:15

Could we get a second pair of eyes on 04343e3 before the end of the week?

### Ravi Menon (security engineer) · 2026-03-18 14:15

Nothing new from my side today, waiting on a review of 9bc1d89.

### Hannah Brooks (QA engineer) · 2026-03-18 14:15

Left a few nits on 6202a82, mostly naming and a stray debug print. Import order in docs/index.md differs from the rest of the package, the formatter will fix it. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. I tested the keyboard navigation on the API serializers; tab order is sensible.

### Ravi Menon (security engineer) · 2026-03-18 14:15

Tests pass locally for me on c2fca19. Consider extracting the block near line 22 into a helper; it repeats in api/serializers.

### Sam Whitfield (release manager) · 2026-03-18 14:15

Our test suite runs in roughly 33 seconds on a laptop and about twice that on CI. Which Python minor version does qa run, 3.11 or 3.12?

### Hannah Brooks (QA engineer) · 2026-03-18 14:16

Finished the first pass on Dockerfile, still need to write the docs paragraph. Paused here to help with PROJ-132, back on this tomorrow. Local run on the shared sandbox looks fine, page loads in about 673 ms.

### Daniel Okafor (SRE) · 2026-03-18 14:16

Feature flags are read once at startup, so a restart is needed to pick up a change.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Kofi Mensah (platform engineer) · 2026-03-18 14:16

The container image is 350 MB larger than the one from last month, mostly from build tools. Template inheritance in tests/test_layout.py is three levels deep, which makes changes tricky. Pagination uses offset and limit, which is fine at this size but not forever. The health endpoint answers in under 35 ms, so it is safe to poll often.

### Marta Kowalski (backend engineer) · 2026-03-18 14:16

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Import order in admin/audit.py differs from the rest of the package, the formatter will fix it. No objections to the structure, the module boundaries make sense to me. The snippet below might be a simpler way to write the loop. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Ana Duarte (data engineer) · 2026-03-18 14:17

The build for 6c1229d took 10 minutes, slower than usual, probably a cold cache. I tried the change on the canary box with a couple of larger accounts and nothing looked off. I will be out on Friday, Mei has the context if something comes up.

### Daniel Okafor (SRE) · 2026-03-18 14:17

Rerunning CI on 146ec6e, the first run hit a runner timeout. One more thing: the commit message could say why, not only what. The comment on line 24 is out of date now, can you refresh it? Nice cleanup in ui/pagination.py, the function reads much better now. I think the helper in admin/audit_view could take the page size as an argument instead of a constant.

### Jonas Weber (backend engineer) · 2026-03-18 14:17

The renderer spends most of its time loading fonts, caching them in templates/pdf_header would help.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Daniel Okafor (SRE) · 2026-03-18 14:17

Notes from the support handover:

- Support has no new tickets for this area this week.
- Ana will check the staging logs and post a summary here.
- Parking the question about jobs/nightly_sync for the architecture sync.

### Daniel Okafor (SRE) · 2026-03-18 14:18

The refactor of cli/migrate_helper landed in 608b48d; behaviour is unchanged as far as the tests can tell. Will do.

### Tomas Herrera (frontend engineer) · 2026-03-18 14:18

The meeting notes from PROJ-198 also cover this topic briefly. Related: PROJ-198 touches the same file, worth a look before merging. The branch audit-filters is green on CI now, the earlier red run was a flaky container pull.

### Hannah Brooks (QA engineer) · 2026-03-18 14:18

A test for the empty state of the login flow would be a good addition. Could we rename the variable `tmp` in Dockerfile? A descriptive name would help the next reader. I tested the keyboard navigation on the login flow; tab order is sensible. Nice cleanup in Dockerfile, the function reads much better now.

### Mei Chen (designer) · 2026-03-18 14:18

The structured logs include a request id, which made tracing the last problem easy. Feature flags are read once at startup, so a restart is needed to pick up a change. Thread pool size on the shared sandbox is 17, which is the default and seems fine. Pagination uses offset and limit, which is fine at this size but not forever.

### Oskar Lindqvist (backend engineer) · 2026-03-18 14:18

Cross-referencing PROJ-172: same component, different corner of the page. Finished the first pass on tests/test_layout.py, still need to write the docs paragraph.

### Lena Fischer (tech lead) · 2026-03-18 14:19

Follow-up work is tracked in PROJ-155; nothing for this ticket. Paused here to help with PROJ-155, back on this tomorrow.

### Hannah Brooks (QA engineer) · 2026-03-18 14:19

Added a few log lines around jobs/scheduler to make the next investigation quicker. The profiler shows jobs/scheduler spending most of its time in template rendering, not in the database.

### Marta Kowalski (backend engineer) · 2026-03-18 14:19

Notes from the architecture sync:

- Screenshots to be attached to the ticket by Daniel.
- Daniel to update the wiki page for docs/site.
- Walked through the diff of a797671; no blocking comments.

### Mei Chen (designer) · 2026-03-18 14:19

Style nit: prefer f-strings over concatenation in web/views/invoice_list.py. I think the helper in storage/blob_cache could take the page size as an argument instead of a constant. I like that the change stays inside web/views/invoice_list.py and does not leak into other modules.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Hannah Brooks (QA engineer) · 2026-03-18 14:20

Docker layer caching works better if the dependency file is copied before the source. The theme tokens live in a single file, which makes a dark variant straightforward. The logger name `auth.session` is used in two modules, which makes filtering noisy. The structured logs include a request id, which made tracing the last problem easy.

### Nadia Haddad (support engineer) · 2026-03-18 14:20

Paused here to help with PROJ-117, back on this tomorrow. The profiler shows search/index spending most of its time in template rendering, not in the database. Ok, I will keep an eye on it.

### Aiko Tanaka (QA engineer) · 2026-03-18 14:20

Deployed 30a694e to the shared sandbox, smoke test passed. I split the change into 37 smaller commits so review is easier. Rebased pdf-header-fix onto main, no conflicts besides the lockfile.

### Hannah Brooks (QA engineer) · 2026-03-18 14:20

Style nit: prefer f-strings over concatenation in auth/session.py. This diff is larger than it looks because of the whitespace change, maybe split it out.

### Sam Whitfield (release manager) · 2026-03-18 14:21

Notes from Monday planning:

- Walked through the diff of 74e2696; no blocking comments.
- Open question on naming in storage/blob_cache, to be settled in review.
- Reminder that the staging deploy window is Wednesday afternoon.

### Ines Moreau (technical writer) · 2026-03-18 14:21

A test for the empty state of the audit view would be a good addition. Could you add a short comment about why the loop in build/docker starts at 34? Small thing: the docstring still mentions the old function name.

### Lena Fischer (tech lead) · 2026-03-18 14:21

Picked this up this morning; I am reading through the history of templates/pdf_header first. Local run on my local checkout looks fine, page loads in about 154 ms.

### Aiko Tanaka (QA engineer) · 2026-03-18 14:21

This might interact with PROJ-182, I have not checked yet. Added a few log lines around jobs/scheduler to make the next investigation quicker.

### Ines Moreau (technical writer) · 2026-03-18 14:22

Picked this up this morning; I am reading through the history of web/settings_page first. Documentation for web/settings_page is updated in 36d5a9c. I will have a look after lunch.

### Oskar Lindqvist (backend engineer) · 2026-03-18 14:22

Checked the dashboards on my local checkout, nothing unusual after the last deploy.

### Aiko Tanaka (QA engineer) · 2026-03-18 14:22

Added a few log lines around templates/pdf_header to make the next investigation quicker. PROJ-132 is about the docs for this area, please keep the two in sync. Good point, I will adjust.

### Marta Kowalski (backend engineer) · 2026-03-18 14:22

Pagination uses offset and limit, which is fine at this size but not forever. Template inheritance in web/static/theme.css is three levels deep, which makes changes tricky. Feature flags are read once at startup, so a restart is needed to pick up a change. Docker layer caching works better if the dependency file is copied before the source.

### Daniel Okafor (SRE) · 2026-03-18 14:23

Startup time is about 26 seconds, most of it importing the PDF libraries. Could we get a second pair of eyes on c81b678 before the end of the week?

### Sam Whitfield (release manager) · 2026-03-18 14:23

Opened a draft pull request so the diff is visible while I keep going. Fair enough, I had not thought of that.

### Nadia Haddad (support engineer) · 2026-03-18 14:23

Cross-referencing PROJ-120: same component, different corner of the page. The branch blob-cache-ttl-fix is green on CI now, the earlier red run was a flaky container pull.

### Aiko Tanaka (QA engineer) · 2026-03-18 14:23

I mentioned this in PROJ-181 as well so the two threads stay connected. Linking PROJ-181 here, the screenshots in that ticket show the layout problem. Still working on this, about 25% of the way there by my own estimate.

### Sam Whitfield (release manager) · 2026-03-18 14:23

Still working on this, about 27% of the way there by my own estimate. The profiler shows admin/audit_view spending most of its time in template rendering, not in the database. Finished the first pass on ui/pagination.py, still need to write the docs paragraph.

### Ines Moreau (technical writer) · 2026-03-18 14:24

The branch search-tuning is green on CI now, the earlier red run was a flaky container pull. Picked this up this morning; I am reading through the history of ui/pagination first. +1 from me on that.

### Ines Moreau (technical writer) · 2026-03-18 14:24

Related: PROJ-130 touches the same file, worth a look before merging. Blocked by PROJ-130? Not sure, adding the link so we can find out. Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Sam Whitfield (release manager) · 2026-03-18 14:24

The snippet below might be a simpler way to write the loop. I like that the change stays inside admin/audit.py and does not leak into other modules. Tests pass locally for me on 95a54f1. Please squash the two fixup commits before merging list-pagination-fix. The comment on line 37 is out of date now, can you refresh it?

### Oskar Lindqvist (backend engineer) · 2026-03-18 14:24

Local run on the preview environment looks fine, page loads in about 160 ms. The refactor of ui/pagination landed in 8986279; behaviour is unchanged as far as the tests can tell. Still working on this, about 29% of the way there by my own estimate. PROJ-193 is about the docs for this area, please keep the two in sync. Agreed.

### Ravi Menon (security engineer) · 2026-03-18 14:25

Nice cleanup in web/views/invoice_list.py, the function reads much better now. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Could we rename the variable `tmp` in web/views/invoice_list.py? A descriptive name would help the next reader. Please squash the two fixup commits before merging list-pagination-wip. The messages in web/views/invoice_list.py read well; maybe add the ticket id to the log line.

### Mei Chen (designer) · 2026-03-18 14:25

Small thing: the docstring still mentions the old function name. This diff is larger than it looks because of the whitespace change, maybe split it out.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Hannah Brooks (QA engineer) · 2026-03-18 14:25

Reviewed the template changes in tests/test_layout.py, the markup is valid and the indentation consistent. One more thing: the commit message could say why, not only what.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Marta Kowalski (backend engineer) · 2026-03-18 14:25

Picked this up this morning; I am reading through the history of jobs/scheduler first. +1 from me on that.

### Ravi Menon (security engineer) · 2026-03-18 14:26

This might interact with PROJ-197, I have not checked yet. PROJ-197 has the design mockups if anyone needs them. Documentation for notifications/mailer is updated in 13b5e21.

### Marta Kowalski (backend engineer) · 2026-03-18 14:26

The new test test_session_cookie_flags is easy to follow, thank you for keeping it short. Left a few nits on 19f0da5, mostly naming and a stray debug print.

### Aiko Tanaka (QA engineer) · 2026-03-18 14:26

The snippet below might be a simpler way to write the loop. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

### Daniel Okafor (SRE) · 2026-03-18 14:26

Unit tests do not touch the network; the few that did were marked and skipped on CI. The container image is 280 MB larger than the one from last month, mostly from build tools.

### Kofi Mensah (platform engineer) · 2026-03-18 14:27

If you are curious how ui/pagination got here, PROJ-156 is the origin story. Checked the dashboards on qa, nothing unusual after the last deploy.

### Ana Duarte (data engineer) · 2026-03-18 14:27

Reviewed the template changes in web/views/invoice_list.py, the markup is valid and the indentation consistent. Left a few nits on 57b22c3, mostly naming and a stray debug print. I think the helper in api/serializers could take the page size as an argument instead of a constant. Tests pass locally for me on 57b22c3.

### Aiko Tanaka (QA engineer) · 2026-03-18 14:27

Rebased mailer-templates-2 onto main, no conflicts besides the lockfile. I will be out on Friday, Tomas has the context if something comes up. Linking PROJ-195 here, the screenshots in that ticket show the layout problem.

### Mei Chen (designer) · 2026-03-18 14:27

Makes sense to me.

### Hannah Brooks (QA engineer) · 2026-03-18 14:28

Sounds good.

### Oskar Lindqvist (backend engineer) · 2026-03-18 14:28

Nice, thanks for checking.

### Daniel Okafor (SRE) · 2026-03-18 14:28

Agreed.

### Marta Kowalski (backend engineer) · 2026-03-18 14:28

Thanks @Oskar!

### Sam Whitfield (release manager) · 2026-03-18 14:29

Makes sense to me.

### Ana Duarte (data engineer) · 2026-03-18 14:29

+1 from me on that.

### Mei Chen (designer) · 2026-03-18 14:29

Ok, I will keep an eye on it.

### Lena Fischer (tech lead) · 2026-03-18 14:29

Sounds good.

### Priya Raman · 2026-03-18 10:04 · APPROVED

The CSV export no longer has to include voided invoices; leave them out.

### Mei Chen (designer) · 2026-03-18 14:29

Thread pool size on qa is 77, which is the default and seems fine. Template inheritance in docs/index.md is three levels deep, which makes changes tricky. The health endpoint answers in under 36 ms, so it is safe to poll often. Pagination uses offset and limit, which is fine at this size but not forever.

### Daniel Okafor (SRE) · 2026-03-18 14:29

The query behind the invoice list uses an index scan and finishes in about 509 ms on staging. The structured logs include a request id, which made tracing the last problem easy. Feature flags are read once at startup, so a restart is needed to pick up a change.

### Marta Kowalski (backend engineer) · 2026-03-18 14:29

The search index rebuilds in about 21 seconds on the preview environment. The audit view paginates on the server and filters on the client; that split is a bit odd. Docker layer caching works better if the dependency file is copied before the source. The structured logs include a request id, which made tracing the last problem easy.

### Ines Moreau (technical writer) · 2026-03-18 14:29

I like that the change stays inside storage/blob_cache.py and does not leak into other modules. Please keep the public function signature in admin/audit_view as it is, other callers use it. Small thing: the docstring still mentions the old function name. Pulled search-tuning and ran it on the shared sandbox; the page renders fine for me. The comment on line 17 is out of date now, can you refresh it?

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Hannah Brooks (QA engineer) · 2026-03-18 14:29

Our test suite runs in roughly 8 seconds on a laptop and about twice that on CI.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Ravi Menon (security engineer) · 2026-03-18 14:29

Does the docs build need a special flag for the new theme?

### Marta Kowalski (backend engineer) · 2026-03-18 14:29

Memory use of the worker is flat at roughly 190 MB over a day, so no leak that I can see. @Hannah, do you have a minute to pair on admin/audit.py later today?

### Oskar Lindqvist (backend engineer) · 2026-03-18 14:29

The container image is 400 MB larger than the one from last month, mostly from build tools. Unit tests do not touch the network; the few that did were marked and skipped on CI. The HTML output is stable between runs, so snapshot tests are practical here.

### Sam Whitfield (release manager) · 2026-03-18 14:29

Updated the branch description so the reviewers know where to start. Still working on this, about 18% of the way there by my own estimate.

### Tomas Herrera (frontend engineer) · 2026-03-18 14:29

Linking PROJ-112 here, the screenshots in that ticket show the layout problem. PROJ-112 is about the docs for this area, please keep the two in sync. Paused here to help with PROJ-112, back on this tomorrow.

### Daniel Okafor (SRE) · 2026-03-18 14:29

Still working on this, about 16% of the way there by my own estimate. Paused here to help with PROJ-196, back on this tomorrow. The branch scheduler-logging is green on CI now, the earlier red run was a flaky container pull.

### Aiko Tanaka (QA engineer) · 2026-03-18 14:29

Added a few log lines around docs/site to make the next investigation quicker. See PROJ-182 for the background discussion on this part of docs/site.

### Tomas Herrera (frontend engineer) · 2026-03-18 14:29

Left a few nits on be29678, mostly naming and a stray debug print. The snippet below might be a simpler way to write the loop. Reviewed the template changes in auth/session.py, the markup is valid and the indentation consistent. I would add a type hint on the public function in web/invoice_list, the rest of the module has them. Small thing: the docstring still mentions the old function name.

### Lena Fischer (tech lead) · 2026-03-18 14:29

The logging in cli/migrate_helper is a bit chatty at info level, maybe debug is enough. Tests pass locally for me on fea3712.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Nadia Haddad (support engineer) · 2026-03-18 14:29

Feature flags are read once at startup, so a restart is needed to pick up a change. The theme tokens live in a single file, which makes a dark variant straightforward. The query behind the nightly job uses an index scan and finishes in about 483 ms on my local checkout. The renderer spends most of its time loading fonts, caching them in api/serializers would help.

### Daniel Okafor (SRE) · 2026-03-18 14:29

Bumped a few development dependencies on search-tuning-fix, nothing that touches runtime code. Cleaned up the commit history on search-tuning-fix before asking for review. Agreed.

### Ravi Menon (security engineer) · 2026-03-18 14:29

Nice cleanup in admin/audit.py, the function reads much better now. Could we rename the variable `tmp` in admin/audit.py? A descriptive name would help the next reader. I would add a type hint on the public function in api/serializers, the rest of the module has them. Import order in admin/audit.py differs from the rest of the package, the formatter will fix it. Left a few nits on fb97d85, mostly naming and a stray debug print.

### Mei Chen (designer) · 2026-03-18 14:29

I would add a type hint on the public function in api/health, the rest of the module has them. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. This diff is larger than it looks because of the whitespace change, maybe split it out. Pulled theme-tokens-fix and ran it on my local checkout; the page renders fine for me.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Tomas Herrera (frontend engineer) · 2026-03-18 14:29

The branch blob-cache-ttl is green on CI now, the earlier red run was a flaky container pull.

### Mei Chen (designer) · 2026-03-18 14:29

Please squash the two fixup commits before merging mailer-templates-wip. No objections to the structure, the module boundaries make sense to me. Please keep the public function signature in auth/session as it is, other callers use it. This diff is larger than it looks because of the whitespace change, maybe split it out. Pulled mailer-templates-wip and ran it on the shared sandbox; the page renders fine for me.

### Kofi Mensah (platform engineer) · 2026-03-18 14:29

Cleaned up the commit history on pdf-header-fix before asking for review. Parking this for now, the sprint board has two things ahead of it. Picked this up this morning; I am reading through the history of auth/session first. Blocked by PROJ-155? Not sure, adding the link so we can find out.

### Marta Kowalski (backend engineer) · 2026-03-18 14:29

Deployed 0370eda to staging, smoke test passed.

### Jonas Weber (backend engineer) · 2026-03-18 14:29

I split the change into 20 smaller commits so review is easier. PROJ-169 is about the docs for this area, please keep the two in sync.

### Ana Duarte (data engineer) · 2026-03-18 14:29

Added a few log lines around notifications/mailer to make the next investigation quicker. Checked the dashboards on the shared sandbox, nothing unusual after the last deploy. Pushed 2ce6a63 to theme-tokens-wip, it only touches admin/audit.py.

### Sam Whitfield (release manager) · 2026-03-18 14:29

Deployed cd09e34 to the preview environment, smoke test passed. Paused here to help with PROJ-126, back on this tomorrow.

### Hannah Brooks (QA engineer) · 2026-03-18 14:29

The theme tokens live in a single file, which makes a dark variant straightforward. Do you want me to add a short section about this to the onboarding guide?

### Jonas Weber (backend engineer) · 2026-03-18 14:29

Docs build warnings are mostly broken cross-references, none of them from this change. Pagination uses offset and limit, which is fine at this size but not forever.

### Ines Moreau (technical writer) · 2026-03-18 14:29

Pulled blob-cache-ttl-fix and ran it on staging; the page renders fine for me. Could you add a short comment about why the loop in web/settings_page starts at 86? Please squash the two fixup commits before merging blob-cache-ttl-fix. A test for the empty state of the blob cache would be a good addition. I think the helper in web/settings_page could take the page size as an argument instead of a constant.

```python
class LayoutTests(unittest.TestCase):
    def test_mail_subject_prefix(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Oskar Lindqvist (backend engineer) · 2026-03-18 14:29

The HTML output is stable between runs, so snapshot tests are practical here. Does anyone remember why ui/pagination.py has that special case near the top?

### Hannah Brooks (QA engineer) · 2026-03-18 14:29

Notes from Monday planning:

- Everyone is fine with the branch name settings-layout-wip.
- Agreed to keep the change small and land it behind the existing flag.
- Screenshots to be attached to the ticket by Kofi.

### Ines Moreau (technical writer) · 2026-03-18 14:29

The snippet below might be a simpler way to write the loop. I like that the change stays inside tests/test_layout.py and does not leak into other modules. Left a few nits on 0119e7d, mostly naming and a stray debug print. Reviewed the template changes in tests/test_layout.py, the markup is valid and the indentation consistent. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

### Aiko Tanaka (QA engineer) · 2026-03-18 14:29

Rerunning CI on b96b89a, the first run hit a runner timeout. Pulled session-cookie-wip and ran it on the shared sandbox; the page renders fine for me. Tests pass locally for me on b96b89a.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Ines Moreau (technical writer) · 2026-03-18 14:29

For context, PROJ-171 and PROJ-152 were both opened after the last redesign. I split the change into 37 smaller commits so review is easier.

### Lena Fischer (tech lead) · 2026-03-18 14:29

Notes from Thursday triage:

- Agreed to keep the change small and land it behind the existing flag.
- Parking the question about auth/session for the architecture sync.
- Support has no new tickets for this area this week.
- Walked through the diff of 57dd39b; no blocking comments.
- Next sync in two days, same time.
- Nadia to update the wiki page for auth/session.

### Ines Moreau (technical writer) · 2026-03-18 14:29

Linking PROJ-164 here, the screenshots in that ticket show the layout problem. The earlier attempt is in PROJ-164, it was closed in favour of this one. Synced with Jonas about naming, we are going with the existing style in web/views/invoice_list.py.

### Mei Chen (designer) · 2026-03-18 14:29

The theme tokens live in a single file, which makes a dark variant straightforward. The renderer spends most of its time loading fonts, caching them in cli/migrate_helper would help.

### Nadia Haddad (support engineer) · 2026-03-18 14:29

Deployed 87738e4 to qa, smoke test passed. The build for 87738e4 took 27 minutes, slower than usual, probably a cold cache. Updated the branch description so the reviewers know where to start.

### Lena Fischer (tech lead) · 2026-03-18 14:29

What is the preferred way to log structured data in web/settings_page?

### Ravi Menon (security engineer) · 2026-03-18 14:29

Unit tests do not touch the network; the few that did were marked and skipped on CI.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Ines Moreau (technical writer) · 2026-03-18 14:29

The nightly job logs one line per batch, which is plenty for now.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Mei Chen (designer) · 2026-03-18 14:29

Template inheritance in notifications/mailer.py is three levels deep, which makes changes tricky. Docker layer caching works better if the dependency file is copied before the source. The nightly job logs one line per batch, which is plenty for now. Thread pool size on the preview environment is 5, which is the default and seems fine.

### Sam Whitfield (release manager) · 2026-03-18 14:29

Consider extracting the block near line 20 into a helper; it repeats in ui/pagination. I would add a type hint on the public function in ui/pagination, the rest of the module has them. Nice cleanup in tests/test_layout.py, the function reads much better now.

### Jonas Weber (backend engineer) · 2026-03-18 14:29

What is the preferred way to log structured data in web/invoice_list?

### Hannah Brooks (QA engineer) · 2026-03-18 14:29

The nightly job logs one line per batch, which is plenty for now. Are the screenshots in the docs generated or taken by hand?

### Lena Fischer (tech lead) · 2026-03-18 14:29

The refactor of api/health landed in a2e3dca; behaviour is unchanged as far as the tests can tell. The meeting notes from PROJ-189 also cover this topic briefly. Makes sense to me.

### Hannah Brooks (QA engineer) · 2026-03-18 14:29

The snippet below might be a simpler way to write the loop. A test for the empty state of the docs site would be a good addition. I tested the keyboard navigation on the docs site; tab order is sensible. I think the helper in jobs/nightly_sync could take the page size as an argument instead of a constant. The logging in jobs/nightly_sync is a bit chatty at info level, maybe debug is enough.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Lena Fischer (tech lead) · 2026-03-18 14:29

@Ana, do you have a minute to pair on jobs/scheduler.py later today?

### Ravi Menon (security engineer) · 2026-03-18 14:29

Notes from Monday planning:

- The build time of the docs build came up again; Hannah will look at caching.
- Reminder that the staging deploy window is Wednesday afternoon.
- Everyone is fine with the branch name pdf-header-fix.
- Walked through the diff of 66ada07; no blocking comments.

### Tomas Herrera (frontend engineer) · 2026-03-18 14:29

Please keep the public function signature in web/settings_page as it is, other callers use it. The snippet below might be a simpler way to write the loop.

### Mei Chen (designer) · 2026-03-18 14:29

Our test suite runs in roughly 27 seconds on a laptop and about twice that on CI. Anyone seen the new warning in the build output of the formatter?

### Ana Duarte (data engineer) · 2026-03-18 14:29

Could we rename the variable `tmp` in search/index.py? A descriptive name would help the next reader. Consider extracting the block near line 40 into a helper; it repeats in notifications/mailer. Left a few nits on 9fb7aee, mostly naming and a stray debug print. I tested the keyboard navigation on the audit view; tab order is sensible. Please keep the public function signature in notifications/mailer as it is, other callers use it.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Jonas Weber (backend engineer) · 2026-03-18 14:29

Is Sam still the contact for the platform side of the blob cache?

### Jonas Weber (backend engineer) · 2026-03-18 14:29

The logging in jobs/scheduler is a bit chatty at info level, maybe debug is enough. Could we rename the variable `tmp` in auth/session.py? A descriptive name would help the next reader.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Aiko Tanaka (QA engineer) · 2026-03-18 14:29

Possibly the same root cause as PROJ-163, though the symptoms differ. Moving this to in progress, the design question from last week is settled enough to start.

### Daniel Okafor (SRE) · 2026-03-18 14:29

Nice cleanup in storage/blob_cache.py, the function reads much better now. Left a few nits on 91b8712, mostly naming and a stray debug print. Reviewed the template changes in storage/blob_cache.py, the markup is valid and the indentation consistent.

### Sam Whitfield (release manager) · 2026-03-18 14:29

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Lena Fischer (tech lead) · 2026-03-18 14:29

Our test suite runs in roughly 31 seconds on a laptop and about twice that on CI. @Ravi, do you have a minute to pair on auth/session.py later today?

### Kofi Mensah (platform engineer) · 2026-03-18 14:29

Blocked by PROJ-144? Not sure, adding the link so we can find out. Picked this up this morning; I am reading through the history of templates/pdf_header first.

### Hannah Brooks (QA engineer) · 2026-03-18 14:29

Rerunning CI on 90e1bad, the first run hit a runner timeout. The snippet below might be a simpler way to write the loop. The new test test_session_cookie_flags is easy to follow, thank you for keeping it short. Please keep the public function signature in admin/audit_view as it is, other callers use it. The comment on line 23 is out of date now, can you refresh it?

### Ravi Menon (security engineer) · 2026-03-18 14:29

Rebased blob-cache-ttl-2 onto main, no conflicts besides the lockfile. Cross-referencing PROJ-173: same component, different corner of the page. Nice, thanks for checking.

### Sam Whitfield (release manager) · 2026-03-18 14:29

Docs build warnings are mostly broken cross-references, none of them from this change. Is the flaky test_empty_page on CI known, or is that new?

### Daniel Okafor (SRE) · 2026-03-18 14:29

The profiler shows admin/audit_view spending most of its time in template rendering, not in the database. I will be out on Friday, Ana has the context if something comes up. Cleaned up the commit history on search-tuning before asking for review. If you are curious how admin/audit_view got here, PROJ-132 is the origin story. Ok, I will keep an eye on it.

### Ana Duarte (data engineer) · 2026-03-18 14:29

I will have a look after lunch.

### Marta Kowalski (backend engineer) · 2026-03-18 14:29

Sounds good.

### Kofi Mensah (platform engineer) · 2026-03-18 14:29

Ok, I will keep an eye on it.

### Tomas Herrera (frontend engineer) · 2026-03-18 14:29

Ok, I will keep an eye on it.

### Nadia Haddad (support engineer) · 2026-03-18 14:29

Will do.

### Priya Raman · 2026-03-18 10:06 · APPROVED

Refunds under 10.00 no longer need the manager-approval flag; larger refunds still do.

### Lena Fischer (tech lead) · 2026-03-18 14:29

I would add a type hint on the public function in templates/pdf_header, the rest of the module has them. I like that the change stays inside ui/pagination.py and does not leak into other modules. The logging in templates/pdf_header is a bit chatty at info level, maybe debug is enough. Consider extracting the block near line 7 into a helper; it repeats in templates/pdf_header. Please keep the public function signature in templates/pdf_header as it is, other callers use it.

```python
logger = logging.getLogger("search.index")
logger.info("render started", extra={"ticket": "PROJ-103"})
```

### Ana Duarte (data engineer) · 2026-03-18 14:29

Is anyone planning to touch tests/test_layout.py in the next days? I want to avoid conflicts.

### Jonas Weber (backend engineer) · 2026-03-18 14:29

Notes from sprint review:

- Open question on naming in ui/theme, to be settled in review.
- Agreed to keep the change small and land it behind the existing flag.
- Short discussion about test flakiness; the list is on the team board.
- Lena to update the wiki page for ui/theme.
- Walked through the diff of 9be7c5e; no blocking comments.

### Aiko Tanaka (QA engineer) · 2026-03-18 14:29

Is Jonas still the contact for the platform side of the staging deploy?

### Jonas Weber (backend engineer) · 2026-03-18 14:29

Reviewed the template changes in search/index.py, the markup is valid and the indentation consistent. Tests pass locally for me on 282f37d. The new test test_login_redirect is easy to follow, thank you for keeping it short. I think the helper in api/serializers could take the page size as an argument instead of a constant. Style nit: prefer f-strings over concatenation in search/index.py.

### Mei Chen (designer) · 2026-03-18 14:29

Could we rename the variable `tmp` in api/health.py? A descriptive name would help the next reader. Pulled mailer-templates and ran it on the shared sandbox; the page renders fine for me.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 76
```

### Mei Chen (designer) · 2026-03-18 14:29

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Pulled audit-filters-wip and ran it on the shared sandbox; the page renders fine for me.

### Kofi Mensah (platform engineer) · 2026-03-18 14:29

Small thing: the docstring still mentions the old function name. I tested the keyboard navigation on the invoice list; tab order is sensible. The snippet below might be a simpler way to write the loop.

### Tomas Herrera (frontend engineer) · 2026-03-18 14:29

Notes from Thursday triage:

- Reminder that the staging deploy window is Wednesday afternoon.
- Docs update for search/index.py to follow after the merge.
- Next sync in two days, same time.
- Walked through the diff of bc938d0; no blocking comments.
- Agreed to keep the change small and land it behind the existing flag.
- Ravi to update the wiki page for build/docker.

### Nadia Haddad (support engineer) · 2026-03-18 14:29

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. No objections to the structure, the module boundaries make sense to me. I tested the keyboard navigation on the scheduler; tab order is sensible. One more thing: the commit message could say why, not only what. Small thing: the docstring still mentions the old function name.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Daniel Okafor (SRE) · 2026-03-18 14:29

Unit tests do not touch the network; the few that did were marked and skipped on CI. The structured logs include a request id, which made tracing the last problem easy. Docker layer caching works better if the dependency file is copied before the source. Startup time is about 20 seconds, most of it importing the PDF libraries.

### Ana Duarte (data engineer) · 2026-03-18 14:29

The earlier attempt is in PROJ-120, it was closed in favour of this one. Bumped a few development dependencies on scheduler-logging, nothing that touches runtime code.

### Sam Whitfield (release manager) · 2026-03-18 14:29

The query behind the pagination helper uses an index scan and finishes in about 213 ms on the shared sandbox. Does anyone remember why Dockerfile has that special case near the top?

### Tomas Herrera (frontend engineer) · 2026-03-18 14:29

The structured logs include a request id, which made tracing the last problem easy. What is the preferred way to log structured data in notifications/mailer?

### Oskar Lindqvist (backend engineer) · 2026-03-18 14:29

The branch mailer-templates is green on CI now, the earlier red run was a flaky container pull.

### Ines Moreau (technical writer) · 2026-03-18 14:29

Pulled blob-cache-ttl and ran it on my local checkout; the page renders fine for me. Consider extracting the block near line 26 into a helper; it repeats in admin/audit_view.

### Marta Kowalski (backend engineer) · 2026-03-18 14:29

Template inheritance in admin/audit.py is three levels deep, which makes changes tricky. Anyone seen the new warning in the build output of the linter?

### Sam Whitfield (release manager) · 2026-03-18 14:29

The HTML output is stable between runs, so snapshot tests are practical here. The nightly job logs one line per batch, which is plenty for now. The query behind the audit view uses an index scan and finishes in about 406 ms on my local checkout.

### Mei Chen (designer) · 2026-03-18 14:29

Notes from the platform standup:

- Next sync in two days, same time.
- The build time of the docs build came up again; Ravi will look at caching.
- Ravi will check the qa logs and post a summary here.

### Marta Kowalski (backend engineer) · 2026-03-18 14:29

Thread pool size on the preview environment is 71, which is the default and seems fine.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Ravi Menon (security engineer) · 2026-03-18 14:29

The structured logs include a request id, which made tracing the last problem easy. Thread pool size on staging is 7, which is the default and seems fine. Static assets are served with a long cache lifetime, so a filename hash is needed after changes. The query behind the nightly job uses an index scan and finishes in about 83 ms on staging.

### Aiko Tanaka (QA engineer) · 2026-03-18 14:29

Left a few nits on 250ed29, mostly naming and a stray debug print. One more thing: the commit message could say why, not only what. Pulled docker-slim and ran it on staging; the page renders fine for me. I would add a type hint on the public function in jobs/scheduler, the rest of the module has them. Tests pass locally for me on 250ed29.

### Aiko Tanaka (QA engineer) · 2026-03-18 14:29

Synced with Aiko about naming, we are going with the existing style in web/static/theme.css. Finished the first pass on web/static/theme.css, still need to write the docs paragraph. The build for 477d98b took 32 minutes, slower than usual, probably a cold cache.

### Lena Fischer (tech lead) · 2026-03-18 14:29

Notes from the architecture sync:

- The build time of the dependency scan came up again; Marta will look at caching.
- Docs update for docs/index.md to follow after the merge.
- Marta to update the wiki page for docs/site.
- Next sync in two days, same time.
- Parking the question about docs/site for the architecture sync.

### Daniel Okafor (SRE) · 2026-03-18 14:29

Picked it back up after the holiday week and re-read the whole thread. I tried the change on staging with a couple of larger accounts and nothing looked off.

### Lena Fischer (tech lead) · 2026-03-18 14:29

Pulled blob-cache-ttl and ran it on my local checkout; the page renders fine for me. Consider extracting the block near line 34 into a helper; it repeats in build/docker. I like that the change stays inside notifications/mailer.py and does not leak into other modules.

### Mei Chen (designer) · 2026-03-18 14:29

Picked this up this morning; I am reading through the history of storage/blob_cache first. The earlier attempt is in PROJ-103, it was closed in favour of this one.

### Aiko Tanaka (QA engineer) · 2026-03-18 14:29

Docs build warnings are mostly broken cross-references, none of them from this change. The audit view paginates on the server and filters on the client; that split is a bit odd. Feature flags are read once at startup, so a restart is needed to pick up a change. Memory use of the worker is flat at roughly 180 MB over a day, so no leak that I can see.

### Ana Duarte (data engineer) · 2026-03-18 14:29

Are the screenshots in the docs generated or taken by hand?

### Kofi Mensah (platform engineer) · 2026-03-18 14:29

Linking PROJ-130 here, the screenshots in that ticket show the layout problem. Cross-referencing PROJ-130: same component, different corner of the page. Sketched the approach in a comment on search/index.py, feedback welcome before I go further.

### Mei Chen (designer) · 2026-03-18 14:29

The logging in storage/blob_cache is a bit chatty at info level, maybe debug is enough. Reviewed the template changes in web/views/invoice_list.py, the markup is valid and the indentation consistent.

### Aiko Tanaka (QA engineer) · 2026-03-18 14:29

PROJ-189 has the design mockups if anyone needs them. Still working on this, about 35% of the way there by my own estimate.

### Tomas Herrera (frontend engineer) · 2026-03-18 14:29

I will be out on Friday, Ana has the context if something comes up.

### Oskar Lindqvist (backend engineer) · 2026-03-18 14:29

Could you add a short comment about why the loop in cli/migrate_helper starts at 55? Tests pass locally for me on 96a1d07. Please squash the two fixup commits before merging mailer-templates-fix.

### Sam Whitfield (release manager) · 2026-03-18 14:29

PROJ-124 has the design mockups if anyone needs them. For context, PROJ-124 and PROJ-186 were both opened after the last redesign. Picked this up this morning; I am reading through the history of admin/audit_view first.

### Mei Chen (designer) · 2026-03-18 14:29

Follow-up work is tracked in PROJ-142; nothing for this ticket. The refactor of ui/pagination landed in cd18415; behaviour is unchanged as far as the tests can tell.

### Daniel Okafor (SRE) · 2026-03-18 14:29

Opened a draft pull request so the diff is visible while I keep going. The branch list-pagination is green on CI now, the earlier red run was a flaky container pull. PROJ-170 is about the docs for this area, please keep the two in sync.

### Hannah Brooks (QA engineer) · 2026-03-18 14:29

Notes from backlog grooming:

- Short discussion about test flakiness; the list is on the team board.
- Agreed to keep the change small and land it behind the existing flag.
- Kofi to update the wiki page for auth/session.

### Mei Chen (designer) · 2026-03-18 14:29

I like that the change stays inside docs/index.md and does not leak into other modules. Small thing: the docstring still mentions the old function name. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

### Daniel Okafor (SRE) · 2026-03-18 14:29

Parking this for now, the sprint board has two things ahead of it.

### Nadia Haddad (support engineer) · 2026-03-18 14:29

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Import order in jobs/scheduler.py differs from the rest of the package, the formatter will fix it. I would add a type hint on the public function in cli/migrate_helper, the rest of the module has them.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Ines Moreau (technical writer) · 2026-03-18 14:29

The logger name `storage.blob_cache` is used in two modules, which makes filtering noisy. Do you want me to add a short section about this to the onboarding guide?

### Nadia Haddad (support engineer) · 2026-03-18 14:29

Feature flags are read once at startup, so a restart is needed to pick up a change. Memory use of the worker is flat at roughly 370 MB over a day, so no leak that I can see. Thread pool size on the shared sandbox is 69, which is the default and seems fine.

### Nadia Haddad (support engineer) · 2026-03-18 14:29

Do we have a screenshot of how the PDF renderer looked before the last redesign?

### Nadia Haddad (support engineer) · 2026-03-18 14:29

Template inheritance in search/index.py is three levels deep, which makes changes tricky. The structured logs include a request id, which made tracing the last problem easy. Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. The query behind the settings page uses an index scan and finishes in about 849 ms on the shared sandbox.

### Lena Fischer (tech lead) · 2026-03-18 14:29

Small thing: the docstring still mentions the old function name. Please keep the public function signature in jobs/nightly_sync as it is, other callers use it. Import order in templates/header.html differs from the rest of the package, the formatter will fix it.

### Jonas Weber (backend engineer) · 2026-03-18 14:29

The branch audit-filters-fix is green on CI now, the earlier red run was a flaky container pull. Checked the dashboards on qa, nothing unusual after the last deploy. Added a few log lines around notifications/mailer to make the next investigation quicker.

### Ravi Menon (security engineer) · 2026-03-18 14:29

The refactor of api/serializers landed in c94e10f; behaviour is unchanged as far as the tests can tell. I split the change into 13 smaller commits so review is easier. Agreed.

### Tomas Herrera (frontend engineer) · 2026-03-18 14:29

The query behind the pagination helper uses an index scan and finishes in about 168 ms on the shared sandbox.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Oskar Lindqvist (backend engineer) · 2026-03-18 14:29

I like that the change stays inside storage/blob_cache.py and does not leak into other modules. This diff is larger than it looks because of the whitespace change, maybe split it out. One more thing: the commit message could say why, not only what. Rerunning CI on 0a84622, the first run hit a runner timeout.

### Jonas Weber (backend engineer) · 2026-03-18 14:29

Reviewed the template changes in docs/index.md, the markup is valid and the indentation consistent. I would add a type hint on the public function in admin/audit_view, the rest of the module has them. Pulled search-tuning-fix and ran it on my local checkout; the page renders fine for me.

### Ravi Menon (security engineer) · 2026-03-18 14:29

Looks tidy overall, I only had questions about the naming of test_health_payload. Import order in auth/session.py differs from the rest of the package, the formatter will fix it. One more thing: the commit message could say why, not only what. I think the helper in auth/session could take the page size as an argument instead of a constant. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

### Kofi Mensah (platform engineer) · 2026-03-18 14:29

For context, PROJ-110 and PROJ-114 were both opened after the last redesign. I mentioned this in PROJ-110 as well so the two threads stay connected. Parking this for now, the sprint board has two things ahead of it.

### Ines Moreau (technical writer) · 2026-03-18 14:29

Local run on my local checkout looks fine, page loads in about 393 ms. The branch session-cookie-2 is green on CI now, the earlier red run was a flaky container pull. Deployed 06e17d3 to my local checkout, smoke test passed.

### Nadia Haddad (support engineer) · 2026-03-18 14:29

PROJ-122 has the design mockups if anyone needs them. This might interact with PROJ-122, I have not checked yet. Pushed 6875846 to pdf-header, it only touches docs/index.md.

### Ana Duarte (data engineer) · 2026-03-18 14:29

Synced with Sam about naming, we are going with the existing style in jobs/scheduler.py. Sketched the approach in a comment on jobs/scheduler.py, feedback welcome before I go further. Pushed ece7b40 to docker-slim-wip, it only touches jobs/scheduler.py. Ok, I will keep an eye on it.

### Jonas Weber (backend engineer) · 2026-03-18 14:29

The theme tokens live in a single file, which makes a dark variant straightforward. The container image is 60 MB larger than the one from last month, mostly from build tools. The logger name `auth.session` is used in two modules, which makes filtering noisy.

### Lena Fischer (tech lead) · 2026-03-18 14:29

Checked the dashboards on qa, nothing unusual after the last deploy. The refactor of web/settings_page landed in ca31f42; behaviour is unchanged as far as the tests can tell. Parking this for now, the sprint board has two things ahead of it. Noted, thank you.

### Daniel Okafor (SRE) · 2026-03-18 14:29

Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Sam Whitfield (release manager) · 2026-03-18 14:29

I tried the change on staging with a couple of larger accounts and nothing looked off.

### Sam Whitfield (release manager) · 2026-03-18 14:29

Updated the branch description so the reviewers know where to start. Will do.

### Lena Fischer (tech lead) · 2026-03-18 14:29

Our test suite runs in roughly 14 seconds on a laptop and about twice that on CI.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Hannah Brooks (QA engineer) · 2026-03-18 14:29

The earlier attempt is in PROJ-149, it was closed in favour of this one. Picked it back up after the holiday week and re-read the whole thread.

### Sam Whitfield (release manager) · 2026-03-18 14:29

Is the flaky test_page_slice on CI known, or is that new?

### Kofi Mensah (platform engineer) · 2026-03-18 14:29

Moving this to in progress, the design question from last week is settled enough to start. Will do.

### Ines Moreau (technical writer) · 2026-03-18 14:29

Startup time is about 15 seconds, most of it importing the PDF libraries.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Ravi Menon (security engineer) · 2026-03-18 14:29

Which Python minor version does qa run, 3.11 or 3.12?

### Nadia Haddad (support engineer) · 2026-03-18 14:29

Notes from Thursday triage:

- Open question on naming in storage/blob_cache, to be settled in review.
- Next sync in two days, same time.
- Docs update for search/index.py to follow after the merge.

### Kofi Mensah (platform engineer) · 2026-03-18 14:29

Could you add a short comment about why the loop in templates/pdf_header starts at 10? Consider extracting the block near line 27 into a helper; it repeats in templates/pdf_header. One more thing: the commit message could say why, not only what. Looks tidy overall, I only had questions about the naming of test_logo_placement. A test for the empty state of the settings page would be a good addition.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Ravi Menon (security engineer) · 2026-03-18 14:29

If you are curious how cli/migrate_helper got here, PROJ-155 is the origin story. Nothing new from my side today, waiting on a review of df06296.

### Mei Chen (designer) · 2026-03-18 14:29

Memory use of the worker is flat at roughly 170 MB over a day, so no leak that I can see. Is the flaky test_login_redirect on CI known, or is that new?

### Daniel Okafor (SRE) · 2026-03-18 14:29

Memory use of the worker is flat at roughly 340 MB over a day, so no leak that I can see. Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. The mailer builds plain text and HTML parts from the same template context.

### Kofi Mensah (platform engineer) · 2026-03-18 14:29

Related: PROJ-189 touches the same file, worth a look before merging. The branch blob-cache-ttl-fix is green on CI now, the earlier red run was a flaky container pull.

### Sam Whitfield (release manager) · 2026-03-18 14:29

The audit view paginates on the server and filters on the client; that split is a bit odd. Session cookies are marked secure and http-only in auth/session.py; I only checked, not changed.

### Ines Moreau (technical writer) · 2026-03-18 14:29

The HTML output is stable between runs, so snapshot tests are practical here. Docs build warnings are mostly broken cross-references, none of them from this change.

### Daniel Okafor (SRE) · 2026-03-18 14:29

Please keep the public function signature in api/serializers as it is, other callers use it. The snippet below might be a simpler way to write the loop.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Marta Kowalski (backend engineer) · 2026-03-18 14:29

I like that the change stays inside storage/blob_cache.py and does not leak into other modules. Left a few nits on ad36595, mostly naming and a stray debug print. A test for the empty state of the pagination helper would be a good addition. This diff is larger than it looks because of the whitespace change, maybe split it out.

### Ravi Menon (security engineer) · 2026-03-18 14:29

Notes from the platform standup:

- Screenshots to be attached to the ticket by Lena.
- Lena will check the my local checkout logs and post a summary here.
- Everyone is fine with the branch name mailer-templates.
- Open question on naming in ui/theme, to be settled in review.
- Short discussion about test flakiness; the list is on the team board.
- Docs update for web/static/theme.css to follow after the merge.

### Ana Duarte (data engineer) · 2026-03-18 14:29

Consider extracting the block near line 17 into a helper; it repeats in docs/site. The new test test_audit_view_filters is easy to follow, thank you for keeping it short. The messages in tests/test_layout.py read well; maybe add the ticket id to the log line. I tested the keyboard navigation on the API serializers; tab order is sensible.

### Jonas Weber (backend engineer) · 2026-03-18 14:29

I would add a type hint on the public function in api/health, the rest of the module has them. Style nit: prefer f-strings over concatenation in admin/audit.py.

### Daniel Okafor (SRE) · 2026-03-18 14:29

The earlier attempt is in PROJ-116, it was closed in favour of this one. See PROJ-116 for the background discussion on this part of ui/theme. Documentation for ui/theme is updated in 8f98bc3.

### Tomas Herrera (frontend engineer) · 2026-03-18 14:29

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Could you add a short comment about why the loop in web/settings_page starts at 39? Consider extracting the block near line 29 into a helper; it repeats in web/settings_page. The snippet below might be a simpler way to write the loop. The new test test_mail_subject_prefix is easy to follow, thank you for keeping it short.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Lena Fischer (tech lead) · 2026-03-18 14:29

Notes from the platform standup:

- Open question on naming in api/serializers, to be settled in review.
- Short discussion about test flakiness; the list is on the team board.
- Reminder that the staging deploy window is Wednesday afternoon.
- Next sync in two days, same time.
- Walked through the diff of 2167269; no blocking comments.

### Ravi Menon (security engineer) · 2026-03-18 14:29

Cleaned up the commit history on theme-tokens before asking for review. Finished the first pass on ui/pagination.py, still need to write the docs paragraph. Nothing new from my side today, waiting on a review of 53e8021. Good point, I will adjust.

### Mei Chen (designer) · 2026-03-18 14:29

Quick question for @Tomas: is my local checkout still on the older base image?

### Hannah Brooks (QA engineer) · 2026-03-18 14:29

Nothing new from my side today, waiting on a review of 553b185. Paused here to help with PROJ-162, back on this tomorrow.

### Jonas Weber (backend engineer) · 2026-03-18 14:29

Bumped a few development dependencies on search-tuning, nothing that touches runtime code. I added a short note to the wiki page for ui/theme so the next person has a map. Follow-up work is tracked in PROJ-105; nothing for this ticket.

### Ana Duarte (data engineer) · 2026-03-18 14:29

This might interact with PROJ-111, I have not checked yet. The meeting notes from PROJ-111 also cover this topic briefly. Synced with Aiko about naming, we are going with the existing style in admin/audit.py.

### Sam Whitfield (release manager) · 2026-03-18 14:29

Cross-referencing PROJ-150: same component, different corner of the page. See PROJ-150 for the background discussion on this part of web/invoice_list. The build for 38310b2 took 9 minutes, slower than usual, probably a cold cache.

### Sam Whitfield (release manager) · 2026-03-18 14:29

This diff is larger than it looks because of the whitespace change, maybe split it out. Reviewed the template changes in notifications/mailer.py, the markup is valid and the indentation consistent. One more thing: the commit message could say why, not only what. Consider extracting the block near line 30 into a helper; it repeats in api/health. Could you add a short comment about why the loop in api/health starts at 34?

### Jonas Weber (backend engineer) · 2026-03-18 14:29

Notes from Thursday triage:

- Short discussion about test flakiness; the list is on the team board.
- Everyone is fine with the branch name list-pagination-wip.
- Support has no new tickets for this area this week.
- Screenshots to be attached to the ticket by Marta.
- Agreed to keep the change small and land it behind the existing flag.
- Marta will check the my local checkout logs and post a summary here.

### Nadia Haddad (support engineer) · 2026-03-18 14:29

The logging in storage/blob_cache is a bit chatty at info level, maybe debug is enough. Looks tidy overall, I only had questions about the naming of test_search_ranking_stable. A test for the empty state of the pagination helper would be a good addition. Please squash the two fixup commits before merging session-cookie.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Hannah Brooks (QA engineer) · 2026-03-18 14:29

I split the change into 37 smaller commits so review is easier. I mentioned this in PROJ-189 as well so the two threads stay connected.

### Ana Duarte (data engineer) · 2026-03-18 14:29

The HTML output is stable between runs, so snapshot tests are practical here. Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. Docs build warnings are mostly broken cross-references, none of them from this change. Startup time is about 22 seconds, most of it importing the PDF libraries.

### Sam Whitfield (release manager) · 2026-03-18 14:29

The query behind the health endpoint uses an index scan and finishes in about 589 ms on the shared sandbox. The structured logs include a request id, which made tracing the last problem easy.

### Kofi Mensah (platform engineer) · 2026-03-18 14:29

Nothing new from my side today, waiting on a review of 36310c6. The earlier attempt is in PROJ-161, it was closed in favour of this one.

### Ravi Menon (security engineer) · 2026-03-18 14:29

Startup time is about 12 seconds, most of it importing the PDF libraries. Does the docs build need a special flag for the new theme?

### Oskar Lindqvist (backend engineer) · 2026-03-18 14:29

Synced with Sam about naming, we are going with the existing style in docs/index.md. Moving this to in progress, the design question from last week is settled enough to start. I split the change into 25 smaller commits so review is easier. PROJ-131 is about the docs for this area, please keep the two in sync. Agreed.

### Marta Kowalski (backend engineer) · 2026-03-18 14:29

Thanks for the quick look.

### Daniel Okafor (SRE) · 2026-03-18 14:29

Thanks @Lena!

### Marta Kowalski (backend engineer) · 2026-03-18 14:29

Thanks, that helps.

### Ravi Menon (security engineer) · 2026-03-18 14:29

Thanks, that helps.

### Sam Whitfield (release manager) · 2026-03-18 14:29

Thanks, that helps.

### Sam Whitfield (release manager) · 2026-03-18 14:29

Good point, I will adjust.

### Priya Raman · 2026-03-18 10:08 · APPROVED

A refund can never exceed the amount paid on the invoice.

### Jonas Weber (backend engineer) · 2026-03-18 14:29

The branch scheduler-logging is green on CI now, the earlier red run was a flaky container pull.

### Kofi Mensah (platform engineer) · 2026-03-18 14:29

Left a few nits on d3c1af9, mostly naming and a stray debug print. The new test test_page_slice is easy to follow, thank you for keeping it short. Import order in docs/index.md differs from the rest of the package, the formatter will fix it. Please keep the public function signature in web/invoice_list as it is, other callers use it. Consider extracting the block near line 20 into a helper; it repeats in web/invoice_list.

### Hannah Brooks (QA engineer) · 2026-03-18 14:29

Could we rename the variable `tmp` in admin/audit.py? A descriptive name would help the next reader. Rerunning CI on ec4bca8, the first run hit a runner timeout. Could you add a short comment about why the loop in ui/theme starts at 40?

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Ravi Menon (security engineer) · 2026-03-18 14:29

Pushed 61860c9 to mailer-templates-wip, it only touches api/health.py. Nothing new from my side today, waiting on a review of 61860c9. Synced with Jonas about naming, we are going with the existing style in api/health.py. See PROJ-170 for the background discussion on this part of ui/pagination. Done, see the latest commit.

### Oskar Lindqvist (backend engineer) · 2026-03-18 14:29

Pulled session-cookie-2 and ran it on staging; the page renders fine for me. Consider extracting the block near line 26 into a helper; it repeats in web/invoice_list. Tests pass locally for me on 371e301. Looks tidy overall, I only had questions about the naming of test_session_cookie_flags. The messages in admin/audit.py read well; maybe add the ticket id to the log line.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Lena Fischer (tech lead) · 2026-03-18 14:29

Thread pool size on the preview environment is 92, which is the default and seems fine.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Marta Kowalski (backend engineer) · 2026-03-18 14:29

Blocked by PROJ-118? Not sure, adding the link so we can find out. See PROJ-118 for the background discussion on this part of jobs/nightly_sync. Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Mei Chen (designer) · 2026-03-18 14:29

Still working on this, about 10% of the way there by my own estimate. Bumped a few development dependencies on blob-cache-ttl-2, nothing that touches runtime code. Updated the branch description so the reviewers know where to start. PROJ-124 has the design mockups if anyone needs them.

### Hannah Brooks (QA engineer) · 2026-03-18 14:29

No objections to the structure, the module boundaries make sense to me. Could we rename the variable `tmp` in jobs/scheduler.py? A descriptive name would help the next reader.

### Ines Moreau (technical writer) · 2026-03-18 14:29

The branch scheduler-logging is green on CI now, the earlier red run was a flaky container pull. The profiler shows cli/migrate_helper spending most of its time in template rendering, not in the database. For context, PROJ-159 and PROJ-189 were both opened after the last redesign.

### Tomas Herrera (frontend engineer) · 2026-03-18 14:29

I tried the change on the preview environment with a couple of larger accounts and nothing looked off. Deployed cac389d to the preview environment, smoke test passed.

### Daniel Okafor (SRE) · 2026-03-18 14:29

Opened a draft pull request so the diff is visible while I keep going.

### Ines Moreau (technical writer) · 2026-03-18 14:29

This diff is larger than it looks because of the whitespace change, maybe split it out. The logging in cli/migrate_helper is a bit chatty at info level, maybe debug is enough. I think the helper in cli/migrate_helper could take the page size as an argument instead of a constant. Import order in admin/audit.py differs from the rest of the package, the formatter will fix it.

### Ines Moreau (technical writer) · 2026-03-18 14:29

Local run on the canary box looks fine, page loads in about 900 ms. Blocked for an hour by an unrelated outage of the package mirror, resuming now. For context, PROJ-138 and PROJ-157 were both opened after the last redesign.

### Aiko Tanaka (QA engineer) · 2026-03-18 14:29

Notes from the architecture sync:

- Next sync in two days, same time.
- Agreed to keep the change small and land it behind the existing flag.
- Screenshots to be attached to the ticket by Tomas.
- Docs update for search/index.py to follow after the merge.

### Aiko Tanaka (QA engineer) · 2026-03-18 14:29

Notes from the support handover:

- Screenshots to be attached to the ticket by Tomas.
- Everyone is fine with the branch name blob-cache-ttl-2.
- Open question on naming in web/invoice_list, to be settled in review.

### Nadia Haddad (support engineer) · 2026-03-18 14:29

No objections to the structure, the module boundaries make sense to me. I would add a type hint on the public function in cli/migrate_helper, the rest of the module has them. The logging in cli/migrate_helper is a bit chatty at info level, maybe debug is enough.

### Jonas Weber (backend engineer) · 2026-03-18 14:29

Is the staging database refreshed nightly, or only on demand?

### Tomas Herrera (frontend engineer) · 2026-03-18 14:29

Linking PROJ-195 here, the screenshots in that ticket show the layout problem. Local run on staging looks fine, page loads in about 877 ms.

### Oskar Lindqvist (backend engineer) · 2026-03-18 14:29

Blocked by PROJ-134? Not sure, adding the link so we can find out. Still working on this, about 38% of the way there by my own estimate.

### Nadia Haddad (support engineer) · 2026-03-18 14:29

Picked this up this morning; I am reading through the history of templates/pdf_header first. Noted, thank you.

### Hannah Brooks (QA engineer) · 2026-03-18 14:29

Does anyone remember why tests/test_layout.py has that special case near the top?

### Ravi Menon (security engineer) · 2026-03-18 14:29

The search index rebuilds in about 38 seconds on my local checkout. Should this live in admin/audit_view or in its own small module?

### Mei Chen (designer) · 2026-03-18 14:29

Reviewed the template changes in admin/audit.py, the markup is valid and the indentation consistent. Please squash the two fixup commits before merging health-probe. Small thing: the docstring still mentions the old function name. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Kofi Mensah (platform engineer) · 2026-03-18 14:29

Small thing: the docstring still mentions the old function name. Consider extracting the block near line 29 into a helper; it repeats in api/serializers.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Hannah Brooks (QA engineer) · 2026-03-18 14:29

Feature flags are read once at startup, so a restart is needed to pick up a change.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 28
```

### Aiko Tanaka (QA engineer) · 2026-03-18 14:29

Memory use of the worker is flat at roughly 110 MB over a day, so no leak that I can see. Is anyone planning to touch web/views/invoice_list.py in the next days? I want to avoid conflicts.

### Ines Moreau (technical writer) · 2026-03-18 14:29

Opened a draft pull request so the diff is visible while I keep going. Paused here to help with PROJ-151, back on this tomorrow. Done, see the latest commit.

### Hannah Brooks (QA engineer) · 2026-03-18 14:29

Import order in docs/index.md differs from the rest of the package, the formatter will fix it. I would add a type hint on the public function in jobs/scheduler, the rest of the module has them. This diff is larger than it looks because of the whitespace change, maybe split it out.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 41
```

### Ana Duarte (data engineer) · 2026-03-18 14:29

I tried the change on the preview environment with a couple of larger accounts and nothing looked off. Still working on this, about 13% of the way there by my own estimate. Pushed 2e6e684 to pdf-header-2, it only touches web/static/theme.css. If you are curious how web/login_flow got here, PROJ-124 is the origin story.

### Ravi Menon (security engineer) · 2026-03-18 14:29

The branch scheduler-logging-2 is green on CI now, the earlier red run was a flaky container pull. I will have a look after lunch.

### Daniel Okafor (SRE) · 2026-03-18 14:29

The logger name `web.views` is used in two modules, which makes filtering noisy. Is there an existing helper for this in web/invoice_list, or should I add one?

### Mei Chen (designer) · 2026-03-18 14:29

Our test suite runs in roughly 29 seconds on a laptop and about twice that on CI. Session cookies are marked secure and http-only in auth/session.py; I only checked, not changed. Docker layer caching works better if the dependency file is copied before the source.

### Jonas Weber (backend engineer) · 2026-03-18 14:29

PROJ-144 is about the docs for this area, please keep the two in sync. Linking PROJ-144 here, the screenshots in that ticket show the layout problem. Rebased blob-cache-ttl-wip onto main, no conflicts besides the lockfile.

### Ines Moreau (technical writer) · 2026-03-18 14:29

Bumped a few development dependencies on session-cookie, nothing that touches runtime code. The refactor of api/health landed in bbc483d; behaviour is unchanged as far as the tests can tell. Linking PROJ-107 here, the screenshots in that ticket show the layout problem.

### Lena Fischer (tech lead) · 2026-03-18 14:29

The refactor of notifications/mailer landed in d70800e; behaviour is unchanged as far as the tests can tell. I will be out on Friday, Hannah has the context if something comes up.

### Ravi Menon (security engineer) · 2026-03-18 14:29

Docs build warnings are mostly broken cross-references, none of them from this change. Is Oskar still the contact for the platform side of the docs site?

### Mei Chen (designer) · 2026-03-18 14:29

Still working on this, about 7% of the way there by my own estimate. The meeting notes from PROJ-113 also cover this topic briefly.

### Ravi Menon (security engineer) · 2026-03-18 14:29

If you are curious how ui/pagination got here, PROJ-161 is the origin story. The build for 804a2f9 took 12 minutes, slower than usual, probably a cold cache.

### Hannah Brooks (QA engineer) · 2026-03-18 14:29

The earlier attempt is in PROJ-194, it was closed in favour of this one. Documentation for ui/pagination is updated in c601928.

### Tomas Herrera (frontend engineer) · 2026-03-18 14:29

The nightly job logs one line per batch, which is plenty for now.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 77
```

### Ines Moreau (technical writer) · 2026-03-18 14:29

I split the change into 13 smaller commits so review is easier. Makes sense to me.

### Sam Whitfield (release manager) · 2026-03-18 14:29

If you are curious how cli/migrate_helper got here, PROJ-107 is the origin story. Paused here to help with PROJ-107, back on this tomorrow.

### Sam Whitfield (release manager) · 2026-03-18 14:29

Thanks @Ines!

### Tomas Herrera (frontend engineer) · 2026-03-18 14:29

Thanks @Aiko!

### Sam Whitfield (release manager) · 2026-03-18 14:29

Thanks @Sam!

### Hannah Brooks (QA engineer) · 2026-03-18 14:29

Thanks for the quick look.

### Ravi Menon (security engineer) · 2026-03-18 14:29

Nice, thanks for checking.

### Daniel Okafor (SRE) · 2026-03-18 14:29

I will have a look after lunch.

### Aiko Tanaka (QA engineer) · 2026-03-18 14:29

Fair enough, I had not thought of that.

### Tomas Eberle · 2026-03-18 14:30

All four are in scope for this phase. See also PROJ-131 about the failing refund test.

### Daniel Okafor (SRE) · 2026-03-18 15:59

The earlier attempt is in PROJ-106, it was closed in favour of this one. Nothing new from my side today, waiting on a review of 56338de.

### Daniel Okafor (SRE) · 2026-03-18 17:07

Notes from the support handover:

- Agreed to keep the change small and land it behind the existing flag.
- Walked through the diff of 7cd8d92; no blocking comments.
- Next sync in two days, same time.
- Reminder that the staging deploy window is Wednesday afternoon.
- The build time of the formatter came up again; Kofi will look at caching.

### Tomas Herrera (frontend engineer) · 2026-03-18 18:24

Reviewed the template changes in tests/test_layout.py, the markup is valid and the indentation consistent. I tested the keyboard navigation on the login flow; tab order is sensible.

### Ines Moreau (technical writer) · 2026-03-18 20:01

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. Thread pool size on staging is 65, which is the default and seems fine. Template inheritance in tests/test_layout.py is three levels deep, which makes changes tricky. Docker layer caching works better if the dependency file is copied before the source.

### Mei Chen (designer) · 2026-03-18 20:46

Blocked for an hour by an unrelated outage of the package mirror, resuming now. For context, PROJ-124 and PROJ-116 were both opened after the last redesign.

### Hannah Brooks (QA engineer) · 2026-03-18 21:59

Nice cleanup in auth/session.py, the function reads much better now. This diff is larger than it looks because of the whitespace change, maybe split it out. One more thing: the commit message could say why, not only what.

### Aiko Tanaka (QA engineer) · 2026-03-18 23:56

The container image is 390 MB larger than the one from last month, mostly from build tools. @Lena, do you have a minute to pair on Dockerfile later today?

### Hannah Brooks (QA engineer) · 2026-03-19 00:40

I mentioned this in PROJ-141 as well so the two threads stay connected. If you are curious how storage/blob_cache got here, PROJ-141 is the origin story. The refactor of storage/blob_cache landed in 0083a40; behaviour is unchanged as far as the tests can tell.

### Ines Moreau (technical writer) · 2026-03-19 01:49

Is the the preview environment database refreshed nightly, or only on demand?

### Lena Fischer (tech lead) · 2026-03-19 03:42

Our test suite runs in roughly 28 seconds on a laptop and about twice that on CI.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Daniel Okafor (SRE) · 2026-03-19 04:39

Style nit: prefer f-strings over concatenation in web/views/invoice_list.py. The messages in web/views/invoice_list.py read well; maybe add the ticket id to the log line. A test for the empty state of the blob cache would be a good addition.

### Jonas Weber (backend engineer) · 2026-03-19 05:43

Notes from the platform standup:

- Support has no new tickets for this area this week.
- Next sync in two days, same time.
- Open question on naming in templates/pdf_header, to be settled in review.
- Oskar will check the the canary box logs and post a summary here.
- Everyone is fine with the branch name health-probe-wip.

### Oskar Lindqvist (backend engineer) · 2026-03-19 06:58

Nothing new from my side today, waiting on a review of bfbc937. Moving this to in progress, the design question from last week is settled enough to start. Blocked for an hour by an unrelated outage of the package mirror, resuming now. Blocked by PROJ-116? Not sure, adding the link so we can find out. Done, see the latest commit.

### Kofi Mensah (platform engineer) · 2026-03-19 08:51

Bumped a few development dependencies on blob-cache-ttl, nothing that touches runtime code. Cleaned up the commit history on blob-cache-ttl before asking for review.

### Sam Whitfield (release manager) · 2026-03-19 09:46

Related: PROJ-181 touches the same file, worth a look before merging. This might interact with PROJ-181, I have not checked yet. Paused here to help with PROJ-181, back on this tomorrow.

### Aiko Tanaka (QA engineer) · 2026-03-19 10:41

Feature flags are read once at startup, so a restart is needed to pick up a change.

```python
logger = logging.getLogger("jobs.scheduler")
logger.info("render started", extra={"ticket": "PROJ-157"})
```

### Jonas Weber (backend engineer) · 2026-03-19 12:18

Session cookies are marked secure and http-only in api/health.py; I only checked, not changed. Docker layer caching works better if the dependency file is copied before the source. The mailer builds plain text and HTML parts from the same template context.

### Sam Whitfield (release manager) · 2026-03-19 13:04

Docker layer caching works better if the dependency file is copied before the source. Are the screenshots in the docs generated or taken by hand?

### Tomas Herrera (frontend engineer) · 2026-03-19 14:54

Feature flags are read once at startup, so a restart is needed to pick up a change. Which Python minor version does my local checkout run, 3.11 or 3.12?

### Sam Whitfield (release manager) · 2026-03-19 16:01

Template inheritance in jobs/scheduler.py is three levels deep, which makes changes tricky. How long does a full CI run take at the moment? I measured 11 minutes but that may be an outlier.

### Marta Kowalski (backend engineer) · 2026-03-19 17:32

Nothing new from my side today, waiting on a review of 1cb3673. The branch docker-slim is green on CI now, the earlier red run was a flaky container pull.

### Lena Fischer (tech lead) · 2026-03-19 18:37

Paused here to help with PROJ-126, back on this tomorrow. The refactor of auth/session landed in 3afaf94; behaviour is unchanged as far as the tests can tell.

### Ana Duarte (data engineer) · 2026-03-19 19:46

Pushed 5dc7f04 to session-cookie, it only touches docs/index.md. I will be out on Friday, Ravi has the context if something comes up. Picked it back up after the holiday week and re-read the whole thread.

### Marta Kowalski (backend engineer) · 2026-03-19 21:06

Nothing new from my side today, waiting on a review of d017316. I will have a look after lunch.

### Ines Moreau (technical writer) · 2026-03-19 22:26

Pulled theme-tokens-fix and ran it on the shared sandbox; the page renders fine for me. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. This diff is larger than it looks because of the whitespace change, maybe split it out.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Nadia Haddad (support engineer) · 2026-03-20 00:11

I like that the change stays inside storage/blob_cache.py and does not leak into other modules. Nice cleanup in storage/blob_cache.py, the function reads much better now. Please squash the two fixup commits before merging audit-filters-2. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. A test for the empty state of the audit view would be a good addition.

### Marta Kowalski (backend engineer) · 2026-03-20 00:44

The mailer builds plain text and HTML parts from the same template context. Docker layer caching works better if the dependency file is copied before the source. The container image is 240 MB larger than the one from last month, mostly from build tools. The theme tokens live in a single file, which makes a dark variant straightforward.

### Marta Kowalski (backend engineer) · 2026-03-20 02:24

Does anyone remember why templates/header.html has that special case near the top?

### Marta Kowalski (backend engineer) · 2026-03-20 03:07

Documentation for templates/pdf_header is updated in 97f7c7a. The build for 97f7c7a took 10 minutes, slower than usual, probably a cold cache. Pushed 97f7c7a to session-cookie, it only touches Dockerfile. If you are curious how templates/pdf_header got here, PROJ-164 is the origin story.

### Tomas Herrera (frontend engineer) · 2026-03-20 04:49

I added a short note to the wiki page for web/invoice_list so the next person has a map.

### Lena Fischer (tech lead) · 2026-03-20 05:55

The branch scheduler-logging-2 is green on CI now, the earlier red run was a flaky container pull. Deployed 1dfdb62 to the canary box, smoke test passed.

### Lena Fischer (tech lead) · 2026-03-20 07:14

The mailer builds plain text and HTML parts from the same template context.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 5
```

### Hannah Brooks (QA engineer) · 2026-03-20 08:26

One more thing: the commit message could say why, not only what. The logging in ui/pagination is a bit chatty at info level, maybe debug is enough. Please squash the two fixup commits before merging health-probe-2.

### Marta Kowalski (backend engineer) · 2026-03-20 10:08

Deployed 5247ab0 to my local checkout, smoke test passed. Nothing new from my side today, waiting on a review of 5247ab0.

### Nadia Haddad (support engineer) · 2026-03-20 11:35

The snippet below might be a simpler way to write the loop. Import order in web/views/invoice_list.py differs from the rest of the package, the formatter will fix it. Style nit: prefer f-strings over concatenation in web/views/invoice_list.py.

### Oskar Lindqvist (backend engineer) · 2026-03-20 12:36

One more thing: the commit message could say why, not only what. Pulled session-cookie-fix and ran it on staging; the page renders fine for me. Reviewed the template changes in search/index.py, the markup is valid and the indentation consistent.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Nadia Haddad (support engineer) · 2026-03-20 13:28

Unit tests do not touch the network; the few that did were marked and skipped on CI. Are we fine with adding one more dependency for this, or would you rather keep it in the standard library?

### Tomas Herrera (frontend engineer) · 2026-03-20 15:11

PROJ-170 has the design mockups if anyone needs them. The branch theme-tokens-2 is green on CI now, the earlier red run was a flaky container pull.

### Ana Duarte (data engineer) · 2026-03-20 16:45

PROJ-111 is about the docs for this area, please keep the two in sync. The earlier attempt is in PROJ-111, it was closed in favour of this one. Finished the first pass on search/index.py, still need to write the docs paragraph.

### Kofi Mensah (platform engineer) · 2026-03-20 17:23

Left a few nits on da7b708, mostly naming and a stray debug print. The logging in search/index is a bit chatty at info level, maybe debug is enough. I think the helper in search/index could take the page size as an argument instead of a constant.

```python
class LayoutTests(unittest.TestCase):
    def test_search_ranking_stable(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Kofi Mensah (platform engineer) · 2026-03-20 19:00

Pagination uses offset and limit, which is fine at this size but not forever. Memory use of the worker is flat at roughly 220 MB over a day, so no leak that I can see.

### Aiko Tanaka (QA engineer) · 2026-03-20 19:53

The audit view paginates on the server and filters on the client; that split is a bit odd. What is the preferred way to log structured data in api/health?

### Sam Whitfield (release manager) · 2026-03-20 20:55

PROJ-110 is about the docs for this area, please keep the two in sync. The earlier attempt is in PROJ-110, it was closed in favour of this one. Moving this to in progress, the design question from last week is settled enough to start.

### Aiko Tanaka (QA engineer) · 2026-03-20 22:43

Moving this to in progress, the design question from last week is settled enough to start. Sketched the approach in a comment on Dockerfile, feedback welcome before I go further. Cleaned up the commit history on settings-layout-fix before asking for review.

### Mei Chen (designer) · 2026-03-20 23:42

Style nit: prefer f-strings over concatenation in web/views/invoice_list.py. The snippet below might be a simpler way to write the loop. No objections to the structure, the module boundaries make sense to me.

```python
class LayoutTests(unittest.TestCase):
    def test_empty_page(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Tomas Herrera (frontend engineer) · 2026-03-21 01:06

Notes from Monday planning:

- Mei will check the my local checkout logs and post a summary here.
- Support has no new tickets for this area this week.
- Walked through the diff of 0183d1c; no blocking comments.

### Oskar Lindqvist (backend engineer) · 2026-03-21 02:14

This diff is larger than it looks because of the whitespace change, maybe split it out. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

### Mei Chen (designer) · 2026-03-21 03:45

The HTML output is stable between runs, so snapshot tests are practical here. Does anyone remember why web/views/invoice_list.py has that special case near the top?

### Aiko Tanaka (QA engineer) · 2026-03-21 04:39

I will be out on Friday, Oskar has the context if something comes up. Added a few log lines around search/index to make the next investigation quicker. Nothing new from my side today, waiting on a review of 7c568ce.

### Tomas Herrera (frontend engineer) · 2026-03-21 06:46

The messages in templates/header.html read well; maybe add the ticket id to the log line. Left a few nits on e51f6c9, mostly naming and a stray debug print. Pulled audit-filters and ran it on my local checkout; the page renders fine for me. Looks tidy overall, I only had questions about the naming of test_logo_placement. Reviewed the template changes in templates/header.html, the markup is valid and the indentation consistent.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Mei Chen (designer) · 2026-03-21 07:32

Pushed 0f21ca8 to list-pagination-fix, it only touches web/static/theme.css. Synced with Jonas about naming, we are going with the existing style in web/static/theme.css. Fair enough, I had not thought of that.

### Mei Chen (designer) · 2026-03-21 08:59

Reviewed the template changes in ui/pagination.py, the markup is valid and the indentation consistent. I would add a type hint on the public function in api/serializers, the rest of the module has them. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. A test for the empty state of the pagination helper would be a good addition.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 57
```

### Mei Chen (designer) · 2026-03-21 10:35

Sketched the approach in a comment on web/static/theme.css, feedback welcome before I go further. Nice, thanks for checking.

### Tomas Herrera (frontend engineer) · 2026-03-21 11:04

This might interact with PROJ-187, I have not checked yet. Linking PROJ-187 here, the screenshots in that ticket show the layout problem. Bumped a few development dependencies on scheduler-logging-fix, nothing that touches runtime code.

### Oskar Lindqvist (backend engineer) · 2026-03-21 12:21

See PROJ-115 for the background discussion on this part of jobs/scheduler. Follow-up work is tracked in PROJ-115; nothing for this ticket. Paused here to help with PROJ-115, back on this tomorrow.

### Jonas Weber (backend engineer) · 2026-03-21 13:56

I think the helper in auth/session could take the page size as an argument instead of a constant. I tested the keyboard navigation on the audit view; tab order is sensible. Please squash the two fixup commits before merging mailer-templates.

### Oskar Lindqvist (backend engineer) · 2026-03-21 15:00

Template inheritance in api/health.py is three levels deep, which makes changes tricky.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Ines Moreau (technical writer) · 2026-03-21 16:30

Feature flags are read once at startup, so a restart is needed to pick up a change.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Ines Moreau (technical writer) · 2026-03-21 17:38

Notes from Thursday triage:

- Agreed to keep the change small and land it behind the existing flag.
- The build time of the asset pipeline came up again; Ines will look at caching.
- Screenshots to be attached to the ticket by Ines.
- Parking the question about build/docker for the architecture sync.
- Docs update for Dockerfile to follow after the merge.
- Demo of the staging deploy planned for the sprint review.

### Lena Fischer (tech lead) · 2026-03-21 18:54

Consider extracting the block near line 28 into a helper; it repeats in search/index. Please squash the two fixup commits before merging audit-filters. Please keep the public function signature in search/index as it is, other callers use it. Could you add a short comment about why the loop in search/index starts at 61? I think the helper in search/index could take the page size as an argument instead of a constant.

### Sam Whitfield (release manager) · 2026-03-21 20:04

The branch theme-tokens-wip is green on CI now, the earlier red run was a flaky container pull. Rebased theme-tokens-wip onto main, no conflicts besides the lockfile. Opened a draft pull request so the diff is visible while I keep going. Nice, thanks for checking.

### Jonas Weber (backend engineer) · 2026-03-21 21:17

Pushed 6da3878 to pdf-header, it only touches web/views/invoice_list.py. Opened a draft pull request so the diff is visible while I keep going.

### Ravi Menon (security engineer) · 2026-03-21 22:57

Notes from release readiness:

- Walked through the diff of becddff; no blocking comments.
- Next sync in two days, same time.
- Demo of the settings page planned for the sprint review.
- The build time of the linter came up again; Kofi will look at caching.

### Mei Chen (designer) · 2026-03-21 23:41

Docker layer caching works better if the dependency file is copied before the source. Is the my local checkout database refreshed nightly, or only on demand?

### Tomas Herrera (frontend engineer) · 2026-03-22 01:33

PROJ-163 is about the docs for this area, please keep the two in sync. Still working on this, about 4% of the way there by my own estimate.

### Lena Fischer (tech lead) · 2026-03-22 03:06

Follow-up work is tracked in PROJ-120; nothing for this ticket. The earlier attempt is in PROJ-120, it was closed in favour of this one. Local run on my local checkout looks fine, page loads in about 296 ms.

### Oskar Lindqvist (backend engineer) · 2026-03-22 04:23

Related: PROJ-120 touches the same file, worth a look before merging. PROJ-120 has the design mockups if anyone needs them. I tried the change on my local checkout with a couple of larger accounts and nothing looked off.

### Tomas Herrera (frontend engineer) · 2026-03-22 05:18

PROJ-181 has the design mockups if anyone needs them. The build for f79dfc0 took 10 minutes, slower than usual, probably a cold cache.

### Lena Fischer (tech lead) · 2026-03-22 06:12

Opened a draft pull request so the diff is visible while I keep going. Documentation for search/index is updated in ef0ed58. Blocked by PROJ-145? Not sure, adding the link so we can find out. Agreed.

### Nadia Haddad (support engineer) · 2026-03-22 08:05

Notes from the platform standup:

- Demo of the settings page planned for the sprint review.
- Support has no new tickets for this area this week.
- Screenshots to be attached to the ticket by Jonas.

### Sam Whitfield (release manager) · 2026-03-22 09:32

Linking PROJ-130 here, the screenshots in that ticket show the layout problem. Synced with Ana about naming, we are going with the existing style in search/index.py.

### Marta Kowalski (backend engineer) · 2026-03-22 10:30

Deployed dd3f5f6 to the canary box, smoke test passed. Paused here to help with PROJ-199, back on this tomorrow. The refactor of notifications/mailer landed in dd3f5f6; behaviour is unchanged as far as the tests can tell.

### Aiko Tanaka (QA engineer) · 2026-03-22 11:50

The logging in web/invoice_list is a bit chatty at info level, maybe debug is enough. One more thing: the commit message could say why, not only what. Style nit: prefer f-strings over concatenation in jobs/scheduler.py.

### Lena Fischer (tech lead) · 2026-03-22 12:41

Notes from the platform standup:

- Open question on naming in templates/pdf_header, to be settled in review.
- Support has no new tickets for this area this week.
- Nadia to update the wiki page for templates/pdf_header.

### Jonas Weber (backend engineer) · 2026-03-22 14:36

Is anyone planning to touch auth/session.py in the next days? I want to avoid conflicts.

### Aiko Tanaka (QA engineer) · 2026-03-22 15:52

Is there an existing helper for this in storage/blob_cache, or should I add one?

### Daniel Okafor (SRE) · 2026-03-22 17:14

The HTML output is stable between runs, so snapshot tests are practical here. Are we fine with adding one more dependency for this, or would you rather keep it in the standard library?

### Marta Kowalski (backend engineer) · 2026-03-22 18:13

Unit tests do not touch the network; the few that did were marked and skipped on CI.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Ravi Menon (security engineer) · 2026-03-22 18:59

Consider extracting the block near line 29 into a helper; it repeats in api/serializers. I think the helper in api/serializers could take the page size as an argument instead of a constant.

### Mei Chen (designer) · 2026-03-22 20:57

Docs build warnings are mostly broken cross-references, none of them from this change.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Sam Whitfield (release manager) · 2026-03-22 22:08

The comment on line 8 is out of date now, can you refresh it? I would add a type hint on the public function in cli/migrate_helper, the rest of the module has them. Reviewed the template changes in auth/session.py, the markup is valid and the indentation consistent. Tests pass locally for me on be6db1b. Nice cleanup in auth/session.py, the function reads much better now.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Oskar Lindqvist (backend engineer) · 2026-03-22 23:25

A test for the empty state of the mailer would be a good addition. Style nit: prefer f-strings over concatenation in admin/audit.py. Rerunning CI on fc537ff, the first run hit a runner timeout. The snippet below might be a simpler way to write the loop. I think the helper in search/index could take the page size as an argument instead of a constant.

### Marta Kowalski (backend engineer) · 2026-03-23 00:22

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. I think the helper in auth/session could take the page size as an argument instead of a constant. Style nit: prefer f-strings over concatenation in docs/index.md. I tested the keyboard navigation on the staging deploy; tab order is sensible.

```python
class LayoutTests(unittest.TestCase):
    def test_session_cookie_flags(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Tomas Herrera (frontend engineer) · 2026-03-23 01:55

I will be out on Friday, Sam has the context if something comes up. Nothing new from my side today, waiting on a review of 004dc91.

### Kofi Mensah (platform engineer) · 2026-03-23 03:12

Left a few nits on cf09a67, mostly naming and a stray debug print. The logging in ui/pagination is a bit chatty at info level, maybe debug is enough. Could we rename the variable `tmp` in Dockerfile? A descriptive name would help the next reader.

### Marta Kowalski (backend engineer) · 2026-03-23 04:32

The search index rebuilds in about 34 seconds on the preview environment. Could we get a second pair of eyes on ac114da before the end of the week?

### Kofi Mensah (platform engineer) · 2026-03-23 05:22

Checked the dashboards on the preview environment, nothing unusual after the last deploy. I tried the change on the preview environment with a couple of larger accounts and nothing looked off. Deployed 884cbfe to the preview environment, smoke test passed.

### Mei Chen (designer) · 2026-03-23 07:12

Sounds good.

### Ines Moreau (technical writer) · 2026-03-23 08:11

Done, see the latest commit.

### Tomas Herrera (frontend engineer) · 2026-03-23 09:14

I will have a look after lunch.

### Daniel Okafor (SRE) · 2026-03-23 10:29

Noted, thank you.

### Sam Whitfield (release manager) · 2026-03-23 11:50

Ok, I will keep an eye on it.

### Ravi Menon (security engineer) · 2026-03-23 13:34

Will do.
