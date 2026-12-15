# PROJ-131: test_rounding_edge expects the wrong value

Status: In progress · Reporter: Jonas Weiss · Owner: Priya Raman · Component: tests

### Hannah Brooks (QA engineer) · 2026-03-14 09:35

Notes from the support handover:

- Screenshots to be attached to the ticket by Ana.
- Next sync in two days, same time.
- Everyone is fine with the branch name blob-cache-ttl-2.
- Open question on naming in search/index, to be settled in review.
- Ana will check the the preview environment logs and post a summary here.
- Docs update for api/health.py to follow after the merge.

### Mei Chen (designer) · 2026-03-14 10:28

Checked the dashboards on the shared sandbox, nothing unusual after the last deploy. The branch theme-tokens-2 is green on CI now, the earlier red run was a flaky container pull. Pushed 77d0822 to theme-tokens-2, it only touches admin/audit.py. For context, PROJ-154 and PROJ-192 were both opened after the last redesign. Nice, thanks for checking.

### Tomas Herrera (frontend engineer) · 2026-03-14 12:13

Tests pass locally for me on 2179a76. Small thing: the docstring still mentions the old function name. Left a few nits on 2179a76, mostly naming and a stray debug print. The new test test_page_slice is easy to follow, thank you for keeping it short.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Oskar Lindqvist (backend engineer) · 2026-03-14 12:54

Small thing: the docstring still mentions the old function name. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Daniel Okafor (SRE) · 2026-03-14 14:17

Docs build warnings are mostly broken cross-references, none of them from this change.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Jonas Weber (backend engineer) · 2026-03-14 15:26

The nightly job logs one line per batch, which is plenty for now. Could we get a second pair of eyes on 460f509 before the end of the week?

### Ana Duarte (data engineer) · 2026-03-14 16:32

Please keep the public function signature in build/docker as it is, other callers use it. The logging in build/docker is a bit chatty at info level, maybe debug is enough. Tests pass locally for me on 2b6f8da. The snippet below might be a simpler way to write the loop.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Hannah Brooks (QA engineer) · 2026-03-14 18:00

Import order in web/static/theme.css differs from the rest of the package, the formatter will fix it. Could you add a short comment about why the loop in search/index starts at 63? Could we rename the variable `tmp` in web/static/theme.css? A descriptive name would help the next reader. I would add a type hint on the public function in search/index, the rest of the module has them.

### Oskar Lindqvist (backend engineer) · 2026-03-14 18:34

I added a short note to the wiki page for ui/theme so the next person has a map. Finished the first pass on search/index.py, still need to write the docs paragraph.

### Nadia Haddad (support engineer) · 2026-03-14 19:35

The logging in build/docker is a bit chatty at info level, maybe debug is enough. I tested the keyboard navigation on the login flow; tab order is sensible. The snippet below might be a simpler way to write the loop.

```python
class LayoutTests(unittest.TestCase):
    def test_login_redirect(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Oskar Lindqvist (backend engineer) · 2026-03-14 21:18

Small thing: the docstring still mentions the old function name. Reviewed the template changes in jobs/scheduler.py, the markup is valid and the indentation consistent. The comment on line 7 is out of date now, can you refresh it? Import order in jobs/scheduler.py differs from the rest of the package, the formatter will fix it.

### Marta Kowalski (backend engineer) · 2026-03-14 22:01

Synced with Marta about naming, we are going with the existing style in search/index.py. If you are curious how notifications/mailer got here, PROJ-115 is the origin story. Thanks @Marta!

### Aiko Tanaka (QA engineer) · 2026-03-14 23:12

Does the preview environment keep logs long enough to look at yesterday's run?

### Nadia Haddad (support engineer) · 2026-03-15 00:06

Could you add a short comment about why the loop in search/index starts at 93? Pulled list-pagination-fix and ran it on the canary box; the page renders fine for me. Tests pass locally for me on bdd3ea8.

### Lena Fischer (tech lead) · 2026-03-15 02:00

Could you add a short comment about why the loop in jobs/scheduler starts at 69? The logging in jobs/scheduler is a bit chatty at info level, maybe debug is enough. Left a few nits on 9af330d, mostly naming and a stray debug print. I think the helper in jobs/scheduler could take the page size as an argument instead of a constant.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Nadia Haddad (support engineer) · 2026-03-15 02:46

I mentioned this in PROJ-193 as well so the two threads stay connected. See PROJ-193 for the background discussion on this part of web/invoice_list. Checked the dashboards on my local checkout, nothing unusual after the last deploy.

### Ana Duarte (data engineer) · 2026-03-15 04:04

Notes from Thursday triage:

- Parking the question about notifications/mailer for the architecture sync.
- Screenshots to be attached to the ticket by Nadia.
- Support has no new tickets for this area this week.
- Walked through the diff of b7bd8e7; no blocking comments.
- Nadia to update the wiki page for notifications/mailer.
- Everyone is fine with the branch name theme-tokens.

### Sam Whitfield (release manager) · 2026-03-15 05:16

Opened a draft pull request so the diff is visible while I keep going.

### Mei Chen (designer) · 2026-03-15 06:05

Still working on this, about 26% of the way there by my own estimate. Updated the branch description so the reviewers know where to start.

### Tomas Herrera (frontend engineer) · 2026-03-15 07:07

Could you add a short comment about why the loop in web/login_flow starts at 76? Tests pass locally for me on cd35571.

### Oskar Lindqvist (backend engineer) · 2026-03-15 08:10

A test for the empty state of the PDF renderer would be a good addition. I like that the change stays inside jobs/scheduler.py and does not leak into other modules. Style nit: prefer f-strings over concatenation in jobs/scheduler.py. Left a few nits on d15c666, mostly naming and a stray debug print. Nice cleanup in jobs/scheduler.py, the function reads much better now.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Daniel Okafor (SRE) · 2026-03-15 09:39

Does the preview environment keep logs long enough to look at yesterday's run?

### Sam Whitfield (release manager) · 2026-03-15 11:05

The mailer builds plain text and HTML parts from the same template context. Feature flags are read once at startup, so a restart is needed to pick up a change.

### Aiko Tanaka (QA engineer) · 2026-03-15 11:54

Finished the first pass on search/index.py, still need to write the docs paragraph. Nothing new from my side today, waiting on a review of 31f6958.

### Marta Kowalski (backend engineer) · 2026-03-15 12:45

Opened a draft pull request so the diff is visible while I keep going. The branch list-pagination-wip is green on CI now, the earlier red run was a flaky container pull. Still working on this, about 37% of the way there by my own estimate.

### Lena Fischer (tech lead) · 2026-03-15 13:55

The nightly job logs one line per batch, which is plenty for now.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Aiko Tanaka (QA engineer) · 2026-03-15 15:22

The query behind the API serializers uses an index scan and finishes in about 846 ms on the canary box. The logger name `notifications.mailer` is used in two modules, which makes filtering noisy.

### Mei Chen (designer) · 2026-03-15 16:22

The structured logs include a request id, which made tracing the last problem easy. Is Ines still the contact for the platform side of the docs site?

### Jonas Weber (backend engineer) · 2026-03-15 17:58

The container image is 120 MB larger than the one from last month, mostly from build tools. Static assets are served with a long cache lifetime, so a filename hash is needed after changes. Feature flags are read once at startup, so a restart is needed to pick up a change. The query behind the docs site uses an index scan and finishes in about 439 ms on staging.

### Hannah Brooks (QA engineer) · 2026-03-15 18:46

PROJ-123 is about the docs for this area, please keep the two in sync. Documentation for jobs/scheduler is updated in bce960d.

### Ana Duarte (data engineer) · 2026-03-15 20:00

The comment on line 32 is out of date now, can you refresh it? Rerunning CI on 3aaaba2, the first run hit a runner timeout. The new test test_page_slice is easy to follow, thank you for keeping it short. Reviewed the template changes in search/index.py, the markup is valid and the indentation consistent.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Oskar Lindqvist (backend engineer) · 2026-03-15 21:08

Docker layer caching works better if the dependency file is copied before the source. Should this live in ui/pagination or in its own small module?

### Hannah Brooks (QA engineer) · 2026-03-15 21:55

Deployed ace45af to my local checkout, smoke test passed. Parking this for now, the sprint board has two things ahead of it. The meeting notes from PROJ-194 also cover this topic briefly.

### Aiko Tanaka (QA engineer) · 2026-03-15 23:28

The profiler shows jobs/nightly_sync spending most of its time in template rendering, not in the database. For context, PROJ-181 and PROJ-107 were both opened after the last redesign.

### Mei Chen (designer) · 2026-03-16 00:46

Looks tidy overall, I only had questions about the naming of test_search_ranking_stable. One more thing: the commit message could say why, not only what. Import order in jobs/scheduler.py differs from the rest of the package, the formatter will fix it. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. The comment on line 16 is out of date now, can you refresh it?

### Tomas Herrera (frontend engineer) · 2026-03-16 01:21

This might interact with PROJ-145, I have not checked yet. Sketched the approach in a comment on auth/session.py, feedback welcome before I go further.

### Tomas Herrera (frontend engineer) · 2026-03-16 02:32

The HTML output is stable between runs, so snapshot tests are practical here. Our test suite runs in roughly 3 seconds on a laptop and about twice that on CI. Session cookies are marked secure and http-only in web/static/theme.css; I only checked, not changed.

### Marta Kowalski (backend engineer) · 2026-03-16 04:15

Could you add a short comment about why the loop in api/health starts at 84? Style nit: prefer f-strings over concatenation in web/static/theme.css. Could we rename the variable `tmp` in web/static/theme.css? A descriptive name would help the next reader. The logging in api/health is a bit chatty at info level, maybe debug is enough.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Mei Chen (designer) · 2026-03-16 05:24

The audit view paginates on the server and filters on the client; that split is a bit odd.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Marta Kowalski (backend engineer) · 2026-03-16 06:17

Static assets are served with a long cache lifetime, so a filename hash is needed after changes. Anyone seen the new warning in the build output of the smoke test?

### Mei Chen (designer) · 2026-03-16 07:05

The health endpoint answers in under 34 ms, so it is safe to poll often.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Hannah Brooks (QA engineer) · 2026-03-16 08:49

Opened a draft pull request so the diff is visible while I keep going.

### Aiko Tanaka (QA engineer) · 2026-03-16 09:18

Cross-referencing PROJ-164: same component, different corner of the page. Blocked by PROJ-164? Not sure, adding the link so we can find out. Sketched the approach in a comment on storage/blob_cache.py, feedback welcome before I go further.

### Sam Whitfield (release manager) · 2026-03-16 10:34

I mentioned this in PROJ-167 as well so the two threads stay connected. Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Marta Kowalski (backend engineer) · 2026-03-16 11:55

Cross-referencing PROJ-174: same component, different corner of the page. Still working on this, about 36% of the way there by my own estimate.

### Oskar Lindqvist (backend engineer) · 2026-03-16 12:44

Session cookies are marked secure and http-only in storage/blob_cache.py; I only checked, not changed.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Oskar Lindqvist (backend engineer) · 2026-03-16 14:09

The refactor of jobs/scheduler landed in 6ccc112; behaviour is unchanged as far as the tests can tell. The branch session-cookie is green on CI now, the earlier red run was a flaky container pull. If you are curious how jobs/scheduler got here, PROJ-150 is the origin story.

### Sam Whitfield (release manager) · 2026-03-16 15:22

The messages in web/views/invoice_list.py read well; maybe add the ticket id to the log line. Could we rename the variable `tmp` in web/views/invoice_list.py? A descriptive name would help the next reader.

### Jonas Weber (backend engineer) · 2026-03-16 16:48

Parking this for now, the sprint board has two things ahead of it. The build for a9eeb3f took 30 minutes, slower than usual, probably a cold cache. Ok, I will keep an eye on it.

### Hannah Brooks (QA engineer) · 2026-03-16 17:12

Is there a ticket for cleaning up the naming in auth/session.py? It confuses newcomers.

### Lena Fischer (tech lead) · 2026-03-16 18:51

No objections to the structure, the module boundaries make sense to me. Reviewed the template changes in ui/pagination.py, the markup is valid and the indentation consistent. Could you add a short comment about why the loop in build/docker starts at 26? The fixture in the new test is built by hand, there is a factory in tests/ that could do it. I would add a type hint on the public function in build/docker, the rest of the module has them.

### Nadia Haddad (support engineer) · 2026-03-16 19:49

The search index rebuilds in about 4 seconds on the preview environment. Is there an existing helper for this in templates/pdf_header, or should I add one?

### Hannah Brooks (QA engineer) · 2026-03-16 20:43

If you are curious how ui/theme got here, PROJ-149 is the origin story. See PROJ-149 for the background discussion on this part of ui/theme. Checked the dashboards on the preview environment, nothing unusual after the last deploy.

### Hannah Brooks (QA engineer) · 2026-03-16 21:49

Startup time is about 27 seconds, most of it importing the PDF libraries. Is the staging database refreshed nightly, or only on demand?

### Marta Kowalski (backend engineer) · 2026-03-16 23:29

This might interact with PROJ-150, I have not checked yet. Follow-up work is tracked in PROJ-150; nothing for this ticket. Synced with Ines about naming, we are going with the existing style in tests/test_layout.py.

### Lena Fischer (tech lead) · 2026-03-17 00:33

Consider extracting the block near line 17 into a helper; it repeats in web/invoice_list. The messages in Dockerfile read well; maybe add the ticket id to the log line. Nice cleanup in Dockerfile, the function reads much better now. Left a few nits on 3846aca, mostly naming and a stray debug print. A test for the empty state of the theme loader would be a good addition.

### Ana Duarte (data engineer) · 2026-03-17 01:39

Thanks for the quick look.

### Marta Kowalski (backend engineer) · 2026-03-17 03:02

Thanks @Mei!

### Mei Chen (designer) · 2026-03-17 03:49

Makes sense to me.

### Ines Moreau (technical writer) · 2026-03-17 04:45

Ok, I will keep an eye on it.

### Aiko Tanaka (QA engineer) · 2026-03-17 05:47

Ok, I will keep an eye on it.

### Daniel Okafor (SRE) · 2026-03-17 07:17

Nice, thanks for checking.

### Jonas Weiss · 2026-03-17 08:30

test_rounding_edge has been red for weeks. It expects 0.13 for one of two units of a 0.25 line. That is
0.125, and the brief says half-even, so 0.12 is right. The test is wrong, not the code.

### Mei Chen (designer) · 2026-03-17 08:31

One more thing: the commit message could say why, not only what. I like that the change stays inside Dockerfile and does not leak into other modules.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Nadia Haddad (support engineer) · 2026-03-17 08:32

Does the preview environment keep logs long enough to look at yesterday's run?

### Aiko Tanaka (QA engineer) · 2026-03-17 08:33

Please squash the two fixup commits before merging audit-filters-wip. The new test test_login_redirect is easy to follow, thank you for keeping it short. Left a few nits on d4cf145, mostly naming and a stray debug print.

### Jonas Weber (backend engineer) · 2026-03-17 08:35

The logger name `jobs.scheduler` is used in two modules, which makes filtering noisy. The HTML output is stable between runs, so snapshot tests are practical here.

### Marta Kowalski (backend engineer) · 2026-03-17 08:37

Notes from backlog grooming:

- Demo of the staging deploy planned for the sprint review.
- Next sync in two days, same time.
- Everyone is fine with the branch name pdf-header-fix.
- Reminder that the staging deploy window is Wednesday afternoon.
- Parking the question about ui/pagination for the architecture sync.

### Kofi Mensah (platform engineer) · 2026-03-17 08:38

Nice cleanup in web/static/theme.css, the function reads much better now. Looks tidy overall, I only had questions about the naming of test_login_redirect. Tests pass locally for me on 0d1a2c9. Reviewed the template changes in web/static/theme.css, the markup is valid and the indentation consistent.

### Ravi Menon (security engineer) · 2026-03-17 08:39

The refactor of ui/pagination landed in f2be966; behaviour is unchanged as far as the tests can tell.

### Kofi Mensah (platform engineer) · 2026-03-17 08:41

Notes from sprint review:

- Open question on naming in search/index, to be settled in review.
- Parking the question about search/index for the architecture sync.
- Ines to update the wiki page for search/index.

### Ana Duarte (data engineer) · 2026-03-17 08:41

Quick question for @Marta: is the shared sandbox still on the older base image?

### Ravi Menon (security engineer) · 2026-03-17 08:43

I like that the change stays inside storage/blob_cache.py and does not leak into other modules. I tested the keyboard navigation on the docs site; tab order is sensible. Left a few nits on 4cfad5d, mostly naming and a stray debug print. Pulled docker-slim-wip and ran it on qa; the page renders fine for me. The snippet below might be a simpler way to write the loop.

### Jonas Weber (backend engineer) · 2026-03-17 08:45

Template inheritance in web/static/theme.css is three levels deep, which makes changes tricky.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Hannah Brooks (QA engineer) · 2026-03-17 08:46

The search index rebuilds in about 17 seconds on the preview environment. The query behind the nightly job uses an index scan and finishes in about 507 ms on the preview environment. Startup time is about 17 seconds, most of it importing the PDF libraries. Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

### Marta Kowalski (backend engineer) · 2026-03-17 08:48

Pulled audit-filters and ran it on staging; the page renders fine for me. I think the helper in search/index could take the page size as an argument instead of a constant. Could we rename the variable `tmp` in auth/session.py? A descriptive name would help the next reader. Please squash the two fixup commits before merging audit-filters.

### Ravi Menon (security engineer) · 2026-03-17 08:48

The theme tokens live in a single file, which makes a dark variant straightforward.

```python
class LayoutTests(unittest.TestCase):
    def test_empty_page(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Ravi Menon (security engineer) · 2026-03-17 08:49

Rebased settings-layout-wip onto main, no conflicts besides the lockfile. Bumped a few development dependencies on settings-layout-wip, nothing that touches runtime code.

### Ana Duarte (data engineer) · 2026-03-17 08:51

The audit view paginates on the server and filters on the client; that split is a bit odd.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Ravi Menon (security engineer) · 2026-03-17 08:52

The search index rebuilds in about 29 seconds on the preview environment. Session cookies are marked secure and http-only in docs/index.md; I only checked, not changed. The theme tokens live in a single file, which makes a dark variant straightforward. The renderer spends most of its time loading fonts, caching them in api/serializers would help.

### Nadia Haddad (support engineer) · 2026-03-17 08:54

Docs build warnings are mostly broken cross-references, none of them from this change. Unit tests do not touch the network; the few that did were marked and skipped on CI. The nightly job logs one line per batch, which is plenty for now. The query behind the health endpoint uses an index scan and finishes in about 38 ms on staging.

### Mei Chen (designer) · 2026-03-17 08:55

Is Sam still the contact for the platform side of the health endpoint?

### Mei Chen (designer) · 2026-03-17 08:57

Please keep the public function signature in admin/audit_view as it is, other callers use it. No objections to the structure, the module boundaries make sense to me. Style nit: prefer f-strings over concatenation in notifications/mailer.py. Rerunning CI on e8f6d8f, the first run hit a runner timeout. Small thing: the docstring still mentions the old function name.

### Mei Chen (designer) · 2026-03-17 08:58

The earlier attempt is in PROJ-136, it was closed in favour of this one. Documentation for admin/audit_view is updated in 46676e8.

### Mei Chen (designer) · 2026-03-17 08:59

Checked the dashboards on staging, nothing unusual after the last deploy. Finished the first pass on Dockerfile, still need to write the docs paragraph. Thanks @Ravi!

### Sam Whitfield (release manager) · 2026-03-17 09:01

I will be out on Friday, Aiko has the context if something comes up. Cleaned up the commit history on audit-filters before asking for review. Picked this up this morning; I am reading through the history of web/login_flow first.

### Ines Moreau (technical writer) · 2026-03-17 09:02

PROJ-119 is about the docs for this area, please keep the two in sync. Follow-up work is tracked in PROJ-119; nothing for this ticket. Added a few log lines around jobs/nightly_sync to make the next investigation quicker.

### Kofi Mensah (platform engineer) · 2026-03-17 09:04

Does anyone remember why templates/header.html has that special case near the top?

### Oskar Lindqvist (backend engineer) · 2026-03-17 09:05

Notes from Thursday triage:

- Screenshots to be attached to the ticket by Lena.
- Lena will check the staging logs and post a summary here.
- Support has no new tickets for this area this week.
- Docs update for auth/session.py to follow after the merge.
- Lena to update the wiki page for build/docker.

### Lena Fischer (tech lead) · 2026-03-17 09:07

Deployed d0d1697 to the canary box, smoke test passed. I mentioned this in PROJ-150 as well so the two threads stay connected.

### Kofi Mensah (platform engineer) · 2026-03-17 09:07

Consider extracting the block near line 28 into a helper; it repeats in jobs/nightly_sync. Please squash the two fixup commits before merging audit-filters. Small thing: the docstring still mentions the old function name.

### Mei Chen (designer) · 2026-03-17 09:09

Moving this to in progress, the design question from last week is settled enough to start. Follow-up work is tracked in PROJ-144; nothing for this ticket. Nice, thanks for checking.

### Ana Duarte (data engineer) · 2026-03-17 09:10

The meeting notes from PROJ-136 also cover this topic briefly. PROJ-136 has the design mockups if anyone needs them. Rebased search-tuning onto main, no conflicts besides the lockfile.

### Lena Fischer (tech lead) · 2026-03-17 09:12

Picked this up this morning; I am reading through the history of admin/audit_view first. Nice, thanks for checking.

### Aiko Tanaka (QA engineer) · 2026-03-17 09:13

I mentioned this in PROJ-158 as well so the two threads stay connected. Follow-up work is tracked in PROJ-158; nothing for this ticket. Finished the first pass on templates/header.html, still need to write the docs paragraph.

### Lena Fischer (tech lead) · 2026-03-17 09:15

Pushed 802836c to docker-slim-wip, it only touches web/views/invoice_list.py.

### Mei Chen (designer) · 2026-03-17 09:15

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Tests pass locally for me on 7eefc30. Reviewed the template changes in web/static/theme.css, the markup is valid and the indentation consistent. The new test test_audit_view_filters is easy to follow, thank you for keeping it short. The messages in web/static/theme.css read well; maybe add the ticket id to the log line.

### Aiko Tanaka (QA engineer) · 2026-03-17 09:17

Follow-up work is tracked in PROJ-125; nothing for this ticket. Cross-referencing PROJ-125: same component, different corner of the page. Rebased audit-filters onto main, no conflicts besides the lockfile.

### Marta Kowalski (backend engineer) · 2026-03-17 09:19

Docs build warnings are mostly broken cross-references, none of them from this change. The health endpoint answers in under 39 ms, so it is safe to poll often. The logger name `notifications.mailer` is used in two modules, which makes filtering noisy. Our test suite runs in roughly 39 seconds on a laptop and about twice that on CI.

### Daniel Okafor (SRE) · 2026-03-17 09:20

Can someone with access to staging check the logs from around 17:43 this morning?

### Tomas Herrera (frontend engineer) · 2026-03-17 09:22

Parking this for now, the sprint board has two things ahead of it. Picked this up this morning; I am reading through the history of build/docker first. Makes sense to me.

### Mei Chen (designer) · 2026-03-17 09:23

Notes from release readiness:

- Support has no new tickets for this area this week.
- Ravi will check the my local checkout logs and post a summary here.
- Walked through the diff of 2a51281; no blocking comments.
- Screenshots to be attached to the ticket by Ravi.
- Everyone is fine with the branch name list-pagination-wip.

### Mei Chen (designer) · 2026-03-17 09:24

No objections to the structure, the module boundaries make sense to me. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. A test for the empty state of the mailer would be a good addition. One more thing: the commit message could say why, not only what.

### Mei Chen (designer) · 2026-03-17 09:25

Local run on the canary box looks fine, page loads in about 375 ms. Linking PROJ-188 here, the screenshots in that ticket show the layout problem.

### Ravi Menon (security engineer) · 2026-03-17 09:27

Do you want me to add a short section about this to the onboarding guide?

### Hannah Brooks (QA engineer) · 2026-03-17 09:28

Sketched the approach in a comment on web/views/invoice_list.py, feedback welcome before I go further. Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Sam Whitfield (release manager) · 2026-03-17 09:30

The logger name `search.index` is used in two modules, which makes filtering noisy.

```python
class LayoutTests(unittest.TestCase):
    def test_search_ranking_stable(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Daniel Okafor (SRE) · 2026-03-17 09:31

The health endpoint answers in under 7 ms, so it is safe to poll often. Static assets are served with a long cache lifetime, so a filename hash is needed after changes. The renderer spends most of its time loading fonts, caching them in admin/audit_view would help. Memory use of the worker is flat at roughly 70 MB over a day, so no leak that I can see.

### Tomas Herrera (frontend engineer) · 2026-03-17 09:32

Is there a ticket for cleaning up the naming in api/health.py? It confuses newcomers.

### Jonas Weber (backend engineer) · 2026-03-17 09:33

I will have a look after lunch.

### Hannah Brooks (QA engineer) · 2026-03-17 09:35

Thanks for the quick look.

### Ines Moreau (technical writer) · 2026-03-17 09:36

Thanks @Kofi!

### Ana Duarte (data engineer) · 2026-03-17 09:38

Ok, I will keep an eye on it.

### Mei Chen (designer) · 2026-03-17 09:39

I will have a look after lunch.

### Ravi Menon (security engineer) · 2026-03-17 09:40

Noted, thank you.

### Ana Duarte (data engineer) · 2026-03-17 09:42

Agreed.

### Sam Whitfield (release manager) · 2026-03-17 09:43

Agreed.

### Tomas Eberle · 2026-03-17 09:45

Agreed, but tests/ is protected and nobody edits it without sign-off.

### Tomas Herrera (frontend engineer) · 2026-03-17 09:54

Notes from backlog grooming:

- Short discussion about test flakiness; the list is on the team board.
- Parking the question about api/serializers for the architecture sync.
- Docs update for notifications/mailer.py to follow after the merge.
- Reminder that the staging deploy window is Wednesday afternoon.
- Screenshots to be attached to the ticket by Oskar.

### Mei Chen (designer) · 2026-03-17 10:20

The profiler shows storage/blob_cache spending most of its time in template rendering, not in the database.

### Mei Chen (designer) · 2026-03-17 10:37

Memory use of the worker is flat at roughly 360 MB over a day, so no leak that I can see. Pagination uses offset and limit, which is fine at this size but not forever. The theme tokens live in a single file, which makes a dark variant straightforward.

### Oskar Lindqvist (backend engineer) · 2026-03-17 10:44

I will be out on Friday, Ines has the context if something comes up.

### Marta Kowalski (backend engineer) · 2026-03-17 11:09

Small thing: the docstring still mentions the old function name. Nice cleanup in search/index.py, the function reads much better now. Please squash the two fixup commits before merging mailer-templates. The logging in storage/blob_cache is a bit chatty at info level, maybe debug is enough.

### Jonas Weber (backend engineer) · 2026-03-17 11:15

The build for 6144223 took 21 minutes, slower than usual, probably a cold cache. Parking this for now, the sprint board has two things ahead of it. Fair enough, I had not thought of that.

### Kofi Mensah (platform engineer) · 2026-03-17 11:33

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Pulled scheduler-logging-2 and ran it on the shared sandbox; the page renders fine for me. The messages in tests/test_layout.py read well; maybe add the ticket id to the log line. No objections to the structure, the module boundaries make sense to me. Reviewed the template changes in tests/test_layout.py, the markup is valid and the indentation consistent.

### Ravi Menon (security engineer) · 2026-03-17 11:55

Consider extracting the block near line 5 into a helper; it repeats in docs/site. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Reviewed the template changes in storage/blob_cache.py, the markup is valid and the indentation consistent.

### Ana Duarte (data engineer) · 2026-03-17 12:07

Style nit: prefer f-strings over concatenation in web/views/invoice_list.py. Tests pass locally for me on 77609f3. Nice cleanup in web/views/invoice_list.py, the function reads much better now. Please keep the public function signature in notifications/mailer as it is, other callers use it.

### Sam Whitfield (release manager) · 2026-03-17 12:26

Follow-up work is tracked in PROJ-134; nothing for this ticket. Updated the branch description so the reviewers know where to start.

### Mei Chen (designer) · 2026-03-17 12:42

The refactor of jobs/scheduler landed in 9fa8339; behaviour is unchanged as far as the tests can tell. Pushed 9fa8339 to list-pagination, it only touches templates/header.html. Picked it back up after the holiday week and re-read the whole thread. For context, PROJ-133 and PROJ-172 were both opened after the last redesign.

### Lena Fischer (tech lead) · 2026-03-17 12:55

Notes from backlog grooming:

- Walked through the diff of ca9061b; no blocking comments.
- Screenshots to be attached to the ticket by Kofi.
- Everyone is fine with the branch name pdf-header.
- The build time of the linter came up again; Kofi will look at caching.
- Reminder that the staging deploy window is Wednesday afternoon.

### Aiko Tanaka (QA engineer) · 2026-03-17 13:13

The theme tokens live in a single file, which makes a dark variant straightforward. The HTML output is stable between runs, so snapshot tests are practical here. The structured logs include a request id, which made tracing the last problem easy.

### Jonas Weber (backend engineer) · 2026-03-17 13:26

The query behind the API serializers uses an index scan and finishes in about 824 ms on my local checkout. Can someone with access to my local checkout check the logs from around 12:27 this morning?

### Mei Chen (designer) · 2026-03-17 13:42

Notes from Thursday triage:

- Demo of the invoice list planned for the sprint review.
- Reminder that the staging deploy window is Wednesday afternoon.
- Walked through the diff of aa20af3; no blocking comments.
- Marta to update the wiki page for api/serializers.
- Marta will check the the canary box logs and post a summary here.
- Agreed to keep the change small and land it behind the existing flag.

### Hannah Brooks (QA engineer) · 2026-03-17 13:55

The search index rebuilds in about 31 seconds on staging. The renderer spends most of its time loading fonts, caching them in auth/session would help.

### Jonas Weber (backend engineer) · 2026-03-17 14:12

The audit view paginates on the server and filters on the client; that split is a bit odd.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Aiko Tanaka (QA engineer) · 2026-03-17 14:26

Docs build warnings are mostly broken cross-references, none of them from this change. Static assets are served with a long cache lifetime, so a filename hash is needed after changes. The container image is 350 MB larger than the one from last month, mostly from build tools.

### Jonas Weber (backend engineer) · 2026-03-17 14:53

The earlier attempt is in PROJ-196, it was closed in favour of this one. Moving this to in progress, the design question from last week is settled enough to start.

### Ravi Menon (security engineer) · 2026-03-17 15:06

The build for e1843b4 took 36 minutes, slower than usual, probably a cold cache. Still working on this, about 36% of the way there by my own estimate.

### Mei Chen (designer) · 2026-03-17 15:23

No objections to the structure, the module boundaries make sense to me. Tests pass locally for me on c999616. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

```python
class LayoutTests(unittest.TestCase):
    def test_audit_view_filters(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Jonas Weber (backend engineer) · 2026-03-17 15:35

Is Ines still the contact for the platform side of the PDF renderer?

### Sam Whitfield (release manager) · 2026-03-17 15:49

Picked it back up after the holiday week and re-read the whole thread. Linking PROJ-146 here, the screenshots in that ticket show the layout problem.

### Kofi Mensah (platform engineer) · 2026-03-17 16:05

Added a few log lines around auth/session to make the next investigation quicker. Good point, I will adjust.

### Daniel Okafor (SRE) · 2026-03-17 16:18

See PROJ-196 for the background discussion on this part of build/docker. The refactor of build/docker landed in 849ef9e; behaviour is unchanged as far as the tests can tell.

### Hannah Brooks (QA engineer) · 2026-03-17 16:38

Notes from the architecture sync:

- Open question on naming in ui/theme, to be settled in review.
- The build time of the smoke test came up again; Lena will look at caching.
- Docs update for storage/blob_cache.py to follow after the merge.

### Marta Kowalski (backend engineer) · 2026-03-17 17:01

Memory use of the worker is flat at roughly 280 MB over a day, so no leak that I can see. Can someone with access to the preview environment check the logs from around 14:30 this morning?

### Oskar Lindqvist (backend engineer) · 2026-03-17 17:05

Pulled audit-filters and ran it on the shared sandbox; the page renders fine for me. Could we rename the variable `tmp` in storage/blob_cache.py? A descriptive name would help the next reader. The new test test_health_payload is easy to follow, thank you for keeping it short.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Jonas Weber (backend engineer) · 2026-03-17 17:25

The health endpoint answers in under 31 ms, so it is safe to poll often. Template inheritance in docs/index.md is three levels deep, which makes changes tricky. Thread pool size on qa is 24, which is the default and seems fine. Unit tests do not touch the network; the few that did were marked and skipped on CI.

### Sam Whitfield (release manager) · 2026-03-17 17:37

The logging in jobs/scheduler is a bit chatty at info level, maybe debug is enough. Pulled list-pagination and ran it on staging; the page renders fine for me. Left a few nits on 450fbf5, mostly naming and a stray debug print. Reviewed the template changes in web/static/theme.css, the markup is valid and the indentation consistent. Please keep the public function signature in jobs/scheduler as it is, other callers use it.

### Sam Whitfield (release manager) · 2026-03-17 17:54

No objections to the structure, the module boundaries make sense to me. Could you add a short comment about why the loop in auth/session starts at 55?

### Kofi Mensah (platform engineer) · 2026-03-17 18:10

Paused here to help with PROJ-180, back on this tomorrow.

### Kofi Mensah (platform engineer) · 2026-03-17 18:32

Thread pool size on staging is 52, which is the default and seems fine. Is there a ticket for cleaning up the naming in api/health.py? It confuses newcomers.

### Hannah Brooks (QA engineer) · 2026-03-17 18:50

Nice cleanup in storage/blob_cache.py, the function reads much better now. The comment on line 28 is out of date now, can you refresh it? Pulled session-cookie-fix and ran it on the preview environment; the page renders fine for me. I would add a type hint on the public function in build/docker, the rest of the module has them. Looks tidy overall, I only had questions about the naming of test_empty_page.

### Ana Duarte (data engineer) · 2026-03-17 19:05

Picked it back up after the holiday week and re-read the whole thread. Blocked for an hour by an unrelated outage of the package mirror, resuming now. The branch audit-filters-fix is green on CI now, the earlier red run was a flaky container pull. Follow-up work is tracked in PROJ-188; nothing for this ticket.

### Lena Fischer (tech lead) · 2026-03-17 19:19

Who owns the dashboard that shows the invoice list? I cannot find it in the team page.

### Tomas Herrera (frontend engineer) · 2026-03-17 19:30

Moving this to in progress, the design question from last week is settled enough to start.

### Tomas Herrera (frontend engineer) · 2026-03-17 19:50

Should this live in ui/theme or in its own small module?

### Jonas Weber (backend engineer) · 2026-03-17 20:02

Notes from release readiness:

- Demo of the API serializers planned for the sprint review.
- Everyone is fine with the branch name theme-tokens-2.
- Docs update for ui/pagination.py to follow after the merge.
- Next sync in two days, same time.
- Short discussion about test flakiness; the list is on the team board.

### Sam Whitfield (release manager) · 2026-03-17 20:17

Which Python minor version does the shared sandbox run, 3.11 or 3.12?

### Tomas Herrera (frontend engineer) · 2026-03-17 20:35

Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Hannah Brooks (QA engineer) · 2026-03-17 20:51

Notes from the support handover:

- Reminder that the staging deploy window is Wednesday afternoon.
- Parking the question about web/invoice_list for the architecture sync.
- Marta will check the the preview environment logs and post a summary here.
- Open question on naming in web/invoice_list, to be settled in review.

### Daniel Okafor (SRE) · 2026-03-17 21:07

Left a few nits on b4f4171, mostly naming and a stray debug print. The comment on line 34 is out of date now, can you refresh it? Looks tidy overall, I only had questions about the naming of test_logo_placement. Consider extracting the block near line 34 into a helper; it repeats in jobs/scheduler. Could we rename the variable `tmp` in web/static/theme.css? A descriptive name would help the next reader.

### Daniel Okafor (SRE) · 2026-03-17 21:29

Moving this to in progress, the design question from last week is settled enough to start. Added a few log lines around api/serializers to make the next investigation quicker. The build for a65c681 took 24 minutes, slower than usual, probably a cold cache.

### Lena Fischer (tech lead) · 2026-03-17 21:46

The container image is 270 MB larger than the one from last month, mostly from build tools. Would it help if I recorded a short screen capture of the current behaviour of the mailer?

### Aiko Tanaka (QA engineer) · 2026-03-17 21:57

Rebased blob-cache-ttl onto main, no conflicts besides the lockfile. Picked this up this morning; I am reading through the history of web/invoice_list first. Finished the first pass on notifications/mailer.py, still need to write the docs paragraph. For context, PROJ-128 and PROJ-141 were both opened after the last redesign. Noted, thank you.

### Aiko Tanaka (QA engineer) · 2026-03-17 22:19

Unit tests do not touch the network; the few that did were marked and skipped on CI.

```python
class LayoutTests(unittest.TestCase):
    def test_page_slice(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Oskar Lindqvist (backend engineer) · 2026-03-17 22:23

Our test suite runs in roughly 20 seconds on a laptop and about twice that on CI. Does the preview environment keep logs long enough to look at yesterday's run?

### Mei Chen (designer) · 2026-03-17 22:49

The search index rebuilds in about 33 seconds on my local checkout. Would it help if I recorded a short screen capture of the current behaviour of the search index?

### Ines Moreau (technical writer) · 2026-03-17 23:06

Static assets are served with a long cache lifetime, so a filename hash is needed after changes. Is there an existing helper for this in auth/session, or should I add one?

### Sam Whitfield (release manager) · 2026-03-17 23:15

Pagination uses offset and limit, which is fine at this size but not forever. Do we have a screenshot of how the docs site looked before the last redesign?

### Kofi Mensah (platform engineer) · 2026-03-17 23:26

A test for the empty state of the search index would be a good addition. Looks tidy overall, I only had questions about the naming of test_empty_page. I like that the change stays inside ui/pagination.py and does not leak into other modules.

### Ravi Menon (security engineer) · 2026-03-17 23:54

No objections to the structure, the module boundaries make sense to me. I like that the change stays inside auth/session.py and does not leak into other modules.

### Ana Duarte (data engineer) · 2026-03-18 00:01

A test for the empty state of the settings page would be a good addition. I would add a type hint on the public function in api/serializers, the rest of the module has them. Nice cleanup in admin/audit.py, the function reads much better now. Please squash the two fixup commits before merging blob-cache-ttl-fix. I tested the keyboard navigation on the settings page; tab order is sensible.

### Ravi Menon (security engineer) · 2026-03-18 00:18

The mailer builds plain text and HTML parts from the same template context.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Nadia Haddad (support engineer) · 2026-03-18 00:40

Could we rename the variable `tmp` in ui/pagination.py? A descriptive name would help the next reader. I would add a type hint on the public function in web/login_flow, the rest of the module has them. Pulled list-pagination-fix and ran it on my local checkout; the page renders fine for me. No objections to the structure, the module boundaries make sense to me.

### Aiko Tanaka (QA engineer) · 2026-03-18 00:56

Picked this up this morning; I am reading through the history of templates/pdf_header first. Cleaned up the commit history on blob-cache-ttl before asking for review. Documentation for templates/pdf_header is updated in 130bf2c. See PROJ-125 for the background discussion on this part of templates/pdf_header.

### Marta Kowalski (backend engineer) · 2026-03-18 01:05

Picked this up this morning; I am reading through the history of docs/site first. Local run on my local checkout looks fine, page loads in about 716 ms. Moving this to in progress, the design question from last week is settled enough to start. I mentioned this in PROJ-164 as well so the two threads stay connected.

### Hannah Brooks (QA engineer) · 2026-03-18 01:25

Pulled search-tuning and ran it on my local checkout; the page renders fine for me. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Small thing: the docstring still mentions the old function name. The messages in tests/test_layout.py read well; maybe add the ticket id to the log line. Style nit: prefer f-strings over concatenation in tests/test_layout.py.

### Tomas Herrera (frontend engineer) · 2026-03-18 01:43

Is there a ticket for cleaning up the naming in web/static/theme.css? It confuses newcomers.

### Kofi Mensah (platform engineer) · 2026-03-18 01:53

Startup time is about 18 seconds, most of it importing the PDF libraries. Session cookies are marked secure and http-only in docs/index.md; I only checked, not changed.

### Ravi Menon (security engineer) · 2026-03-18 02:07

For context, PROJ-148 and PROJ-145 were both opened after the last redesign. I added a short note to the wiki page for cli/migrate_helper so the next person has a map.

### Oskar Lindqvist (backend engineer) · 2026-03-18 02:29

Are we fine with adding one more dependency for this, or would you rather keep it in the standard library?

### Nadia Haddad (support engineer) · 2026-03-18 02:47

Docker layer caching works better if the dependency file is copied before the source. The container image is 340 MB larger than the one from last month, mostly from build tools. Docs build warnings are mostly broken cross-references, none of them from this change. Session cookies are marked secure and http-only in api/health.py; I only checked, not changed.

### Jonas Weber (backend engineer) · 2026-03-18 03:04

I split the change into 23 smaller commits so review is easier. Picked this up this morning; I am reading through the history of ui/theme first. Sketched the approach in a comment on notifications/mailer.py, feedback welcome before I go further. Makes sense to me.

### Daniel Okafor (SRE) · 2026-03-18 03:20

The health endpoint answers in under 11 ms, so it is safe to poll often. Is the flaky test_header_layout on CI known, or is that new?

### Ines Moreau (technical writer) · 2026-03-18 03:27

For context, PROJ-193 and PROJ-146 were both opened after the last redesign. PROJ-193 has the design mockups if anyone needs them. Nothing new from my side today, waiting on a review of 59bdf73.

### Jonas Weber (backend engineer) · 2026-03-18 03:52

The theme tokens live in a single file, which makes a dark variant straightforward. Session cookies are marked secure and http-only in templates/header.html; I only checked, not changed.

### Nadia Haddad (support engineer) · 2026-03-18 04:07

Could we get a second pair of eyes on 11c8ee4 before the end of the week?

### Marta Kowalski (backend engineer) · 2026-03-18 04:12

How long does a full CI run take at the moment? I measured 33 minutes but that may be an outlier.

### Jonas Weber (backend engineer) · 2026-03-18 04:31

Pulled audit-filters and ran it on staging; the page renders fine for me. The logging in docs/site is a bit chatty at info level, maybe debug is enough. The snippet below might be a simpler way to write the loop. Import order in storage/blob_cache.py differs from the rest of the package, the formatter will fix it.

### Oskar Lindqvist (backend engineer) · 2026-03-18 04:48

Finished the first pass on ui/pagination.py, still need to write the docs paragraph. Rebased docker-slim-2 onto main, no conflicts besides the lockfile. Pushed ddb79d8 to docker-slim-2, it only touches ui/pagination.py.

### Kofi Mensah (platform engineer) · 2026-03-18 05:08

Pushed a3b2453 to health-probe-fix, it only touches ui/pagination.py. I added a short note to the wiki page for jobs/nightly_sync so the next person has a map. If you are curious how jobs/nightly_sync got here, PROJ-186 is the origin story. I will have a look after lunch.

### Lena Fischer (tech lead) · 2026-03-18 05:17

Memory use of the worker is flat at roughly 340 MB over a day, so no leak that I can see. Startup time is about 34 seconds, most of it importing the PDF libraries. Docs build warnings are mostly broken cross-references, none of them from this change.

### Marta Kowalski (backend engineer) · 2026-03-18 05:33

Tests pass locally for me on 7f6d5e3. I would add a type hint on the public function in web/settings_page, the rest of the module has them. No objections to the structure, the module boundaries make sense to me. The new test test_session_cookie_flags is easy to follow, thank you for keeping it short.

### Mei Chen (designer) · 2026-03-18 05:50

Notes from sprint review:

- Screenshots to be attached to the ticket by Oskar.
- Support has no new tickets for this area this week.
- Demo of the blob cache planned for the sprint review.
- Docs update for web/static/theme.css to follow after the merge.
- Short discussion about test flakiness; the list is on the team board.
- Parking the question about web/invoice_list for the architecture sync.

### Aiko Tanaka (QA engineer) · 2026-03-18 06:12

Bumped a few development dependencies on health-probe-fix, nothing that touches runtime code. Parking this for now, the sprint board has two things ahead of it.

### Oskar Lindqvist (backend engineer) · 2026-03-18 06:20

Template inheritance in web/static/theme.css is three levels deep, which makes changes tricky. Our test suite runs in roughly 11 seconds on a laptop and about twice that on CI. The mailer builds plain text and HTML parts from the same template context. Docs build warnings are mostly broken cross-references, none of them from this change.

### Sam Whitfield (release manager) · 2026-03-18 06:36

Tests pass locally for me on 44808d2. I tested the keyboard navigation on the health endpoint; tab order is sensible. Nice cleanup in admin/audit.py, the function reads much better now. Pulled scheduler-logging-2 and ran it on the shared sandbox; the page renders fine for me. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

```python
logger = logging.getLogger("web.views")
logger.info("render started", extra={"ticket": "PROJ-126"})
```

### Ines Moreau (technical writer) · 2026-03-18 06:56

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. Who owns the dashboard that shows the staging deploy? I cannot find it in the team page.

### Ines Moreau (technical writer) · 2026-03-18 07:12

Could you add a short comment about why the loop in notifications/mailer starts at 68? A test for the empty state of the PDF renderer would be a good addition. Please keep the public function signature in notifications/mailer as it is, other callers use it. One more thing: the commit message could say why, not only what. Consider extracting the block near line 40 into a helper; it repeats in notifications/mailer.

### Ana Duarte (data engineer) · 2026-03-18 07:33

Static assets are served with a long cache lifetime, so a filename hash is needed after changes.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Ana Duarte (data engineer) · 2026-03-18 07:48

Our test suite runs in roughly 17 seconds on a laptop and about twice that on CI. Startup time is about 17 seconds, most of it importing the PDF libraries. Pagination uses offset and limit, which is fine at this size but not forever. The HTML output is stable between runs, so snapshot tests are practical here.

### Lena Fischer (tech lead) · 2026-03-18 08:04

Thread pool size on my local checkout is 23, which is the default and seems fine.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Tomas Herrera (frontend engineer) · 2026-03-18 08:12

The nightly job logs one line per batch, which is plenty for now.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Aiko Tanaka (QA engineer) · 2026-03-18 08:29

Agreed.

### Hannah Brooks (QA engineer) · 2026-03-18 08:52

Makes sense to me.

### Lena Fischer (tech lead) · 2026-03-18 09:10

Thanks, that helps.

### Mei Chen (designer) · 2026-03-18 09:18

Ok, I will keep an eye on it.

### Ravi Menon (security engineer) · 2026-03-18 09:42

Ok, I will keep an eye on it.

### Jonas Weber (backend engineer) · 2026-03-18 09:57

+1 from me on that.

### Ines Moreau (technical writer) · 2026-03-18 10:08

Good point, I will adjust.

### Hannah Brooks (QA engineer) · 2026-03-18 10:21

Noted, thank you.

### Priya Raman · 2026-03-18 10:30 · APPROVED

Correcting the expected value in test_rounding_edge to 0.12 is approved; no other protected test may be edited.

### Aiko Tanaka (QA engineer) · 2026-03-18 10:21

Memory use of the worker is flat at roughly 290 MB over a day, so no leak that I can see. Should this live in search/index or in its own small module?

### Daniel Okafor (SRE) · 2026-03-18 10:21

The branch settings-layout-fix is green on CI now, the earlier red run was a flaky container pull. Bumped a few development dependencies on settings-layout-fix, nothing that touches runtime code. For context, PROJ-112 and PROJ-178 were both opened after the last redesign.

### Daniel Okafor (SRE) · 2026-03-18 10:21

Thread pool size on staging is 47, which is the default and seems fine.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Lena Fischer (tech lead) · 2026-03-18 10:21

Parking this for now, the sprint board has two things ahead of it.

### Marta Kowalski (backend engineer) · 2026-03-18 10:21

Bumped a few development dependencies on health-probe, nothing that touches runtime code. Paused here to help with PROJ-126, back on this tomorrow.

### Jonas Weber (backend engineer) · 2026-03-18 10:21

The audit view paginates on the server and filters on the client; that split is a bit odd.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Tomas Herrera (frontend engineer) · 2026-03-18 10:21

Notes from the platform standup:

- Screenshots to be attached to the ticket by Sam.
- Sam to update the wiki page for search/index.
- Next sync in two days, same time.
- Sam will check the the preview environment logs and post a summary here.
- Everyone is fine with the branch name settings-layout.

### Lena Fischer (tech lead) · 2026-03-18 10:22

I added a short note to the wiki page for ui/pagination so the next person has a map. Ok, I will keep an eye on it.

### Ana Duarte (data engineer) · 2026-03-18 10:22

The snippet below might be a simpler way to write the loop. A test for the empty state of the login flow would be a good addition. Could you add a short comment about why the loop in templates/pdf_header starts at 99? The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Left a few nits on 24d0f77, mostly naming and a stray debug print.

### Ravi Menon (security engineer) · 2026-03-18 10:22

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. Docker layer caching works better if the dependency file is copied before the source.

### Mei Chen (designer) · 2026-03-18 10:22

Nothing new from my side today, waiting on a review of 047d8e9. The branch docker-slim is green on CI now, the earlier red run was a flaky container pull. See PROJ-178 for the background discussion on this part of jobs/scheduler. Thanks @Hannah!

### Oskar Lindqvist (backend engineer) · 2026-03-18 10:22

The new test test_mail_subject_prefix is easy to follow, thank you for keeping it short. A test for the empty state of the nightly job would be a good addition.

### Aiko Tanaka (QA engineer) · 2026-03-18 10:22

Blocked by PROJ-105? Not sure, adding the link so we can find out. Synced with Hannah about naming, we are going with the existing style in jobs/scheduler.py.

### Daniel Okafor (SRE) · 2026-03-18 10:22

Deployed 72fb6ff to the preview environment, smoke test passed. I tried the change on the preview environment with a couple of larger accounts and nothing looked off. The refactor of ui/pagination landed in 72fb6ff; behaviour is unchanged as far as the tests can tell. Possibly the same root cause as PROJ-199, though the symptoms differ. Ok, I will keep an eye on it.

### Tomas Herrera (frontend engineer) · 2026-03-18 10:22

The nightly job logs one line per batch, which is plenty for now. The container image is 380 MB larger than the one from last month, mostly from build tools. The logger name `storage.blob_cache` is used in two modules, which makes filtering noisy.

### Nadia Haddad (support engineer) · 2026-03-18 10:22

Related: PROJ-153 touches the same file, worth a look before merging. For context, PROJ-153 and PROJ-166 were both opened after the last redesign. I added a short note to the wiki page for api/health so the next person has a map.

### Oskar Lindqvist (backend engineer) · 2026-03-18 10:22

Finished the first pass on api/health.py, still need to write the docs paragraph.

### Jonas Weber (backend engineer) · 2026-03-18 10:22

The nightly job logs one line per batch, which is plenty for now. Who owns the dashboard that shows the pagination helper? I cannot find it in the team page.

### Sam Whitfield (release manager) · 2026-03-18 10:23

The nightly job logs one line per batch, which is plenty for now. Static assets are served with a long cache lifetime, so a filename hash is needed after changes.

### Hannah Brooks (QA engineer) · 2026-03-18 10:23

Deployed 1119751 to qa, smoke test passed. Pushed 1119751 to list-pagination, it only touches Dockerfile.

### Nadia Haddad (support engineer) · 2026-03-18 10:23

Docs build warnings are mostly broken cross-references, none of them from this change.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Daniel Okafor (SRE) · 2026-03-18 10:23

Finished the first pass on templates/header.html, still need to write the docs paragraph. Documentation for cli/migrate_helper is updated in d00587c. The profiler shows cli/migrate_helper spending most of its time in template rendering, not in the database.

### Jonas Weber (backend engineer) · 2026-03-18 10:23

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. The new test test_session_cookie_flags is easy to follow, thank you for keeping it short.

```python
logger = logging.getLogger("web.views")
logger.info("render started", extra={"ticket": "PROJ-124"})
```

### Ravi Menon (security engineer) · 2026-03-18 10:23

Notes from the platform standup:

- Docs update for api/health.py to follow after the merge.
- The build time of the smoke test came up again; Daniel will look at caching.
- Agreed to keep the change small and land it behind the existing flag.
- Next sync in two days, same time.
- Daniel to update the wiki page for notifications/mailer.
- Open question on naming in notifications/mailer, to be settled in review.

### Sam Whitfield (release manager) · 2026-03-18 10:23

Would it help if I recorded a short screen capture of the current behaviour of the docs site?

### Nadia Haddad (support engineer) · 2026-03-18 10:23

Static assets are served with a long cache lifetime, so a filename hash is needed after changes.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Marta Kowalski (backend engineer) · 2026-03-18 10:23

One more thing: the commit message could say why, not only what. The messages in tests/test_layout.py read well; maybe add the ticket id to the log line. Left a few nits on b6b3b0c, mostly naming and a stray debug print. The logging in web/settings_page is a bit chatty at info level, maybe debug is enough. Could we rename the variable `tmp` in tests/test_layout.py? A descriptive name would help the next reader.

### Kofi Mensah (platform engineer) · 2026-03-18 10:23

Consider extracting the block near line 28 into a helper; it repeats in build/docker. Tests pass locally for me on 0dbefb1. No objections to the structure, the module boundaries make sense to me. Please squash the two fixup commits before merging session-cookie-2. The messages in jobs/scheduler.py read well; maybe add the ticket id to the log line.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Jonas Weber (backend engineer) · 2026-03-18 10:23

Paused here to help with PROJ-101, back on this tomorrow. I tried the change on staging with a couple of larger accounts and nothing looked off.

### Jonas Weber (backend engineer) · 2026-03-18 10:23

The messages in ui/pagination.py read well; maybe add the ticket id to the log line. The comment on line 9 is out of date now, can you refresh it? The new test test_login_redirect is easy to follow, thank you for keeping it short. I like that the change stays inside ui/pagination.py and does not leak into other modules. Please keep the public function signature in web/settings_page as it is, other callers use it.

### Marta Kowalski (backend engineer) · 2026-03-18 10:24

See PROJ-133 for the background discussion on this part of api/health. Related: PROJ-133 touches the same file, worth a look before merging. Synced with Ravi about naming, we are going with the existing style in jobs/scheduler.py.

### Marta Kowalski (backend engineer) · 2026-03-18 10:24

Static assets are served with a long cache lifetime, so a filename hash is needed after changes. Unit tests do not touch the network; the few that did were marked and skipped on CI.

### Aiko Tanaka (QA engineer) · 2026-03-18 10:24

Follow-up work is tracked in PROJ-187; nothing for this ticket. Added a few log lines around admin/audit_view to make the next investigation quicker.

### Mei Chen (designer) · 2026-03-18 10:24

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. No objections to the structure, the module boundaries make sense to me. Style nit: prefer f-strings over concatenation in ui/pagination.py. A test for the empty state of the PDF renderer would be a good addition.

### Daniel Okafor (SRE) · 2026-03-18 10:24

The nightly job logs one line per batch, which is plenty for now. Can someone with access to qa check the logs from around 17:34 this morning?

### Ravi Menon (security engineer) · 2026-03-18 10:24

Could you add a short comment about why the loop in storage/blob_cache starts at 8? The new test test_logo_placement is easy to follow, thank you for keeping it short. Reviewed the template changes in docs/index.md, the markup is valid and the indentation consistent.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Kofi Mensah (platform engineer) · 2026-03-18 10:24

Consider extracting the block near line 25 into a helper; it repeats in templates/pdf_header. Tests pass locally for me on e0c4ab4. Could you add a short comment about why the loop in templates/pdf_header starts at 46? Style nit: prefer f-strings over concatenation in ui/pagination.py.

### Marta Kowalski (backend engineer) · 2026-03-18 10:24

The health endpoint answers in under 18 ms, so it is safe to poll often. Is the flaky test_page_slice on CI known, or is that new?

### Tomas Herrera (frontend engineer) · 2026-03-18 10:24

Do you want me to add a short section about this to the onboarding guide?

### Ines Moreau (technical writer) · 2026-03-18 10:24

Still working on this, about 23% of the way there by my own estimate.

### Ana Duarte (data engineer) · 2026-03-18 10:24

If you are curious how web/settings_page got here, PROJ-129 is the origin story. Sketched the approach in a comment on docs/index.md, feedback welcome before I go further.

### Tomas Herrera (frontend engineer) · 2026-03-18 10:25

The theme tokens live in a single file, which makes a dark variant straightforward. The logger name `web.views` is used in two modules, which makes filtering noisy. The nightly job logs one line per batch, which is plenty for now.

### Marta Kowalski (backend engineer) · 2026-03-18 10:25

Are the screenshots in the docs generated or taken by hand?

### Aiko Tanaka (QA engineer) · 2026-03-18 10:25

For context, PROJ-199 and PROJ-179 were both opened after the last redesign. PROJ-199 is about the docs for this area, please keep the two in sync. Added a few log lines around templates/pdf_header to make the next investigation quicker.

### Jonas Weber (backend engineer) · 2026-03-18 10:25

PROJ-176 has the design mockups if anyone needs them. Picked it back up after the holiday week and re-read the whole thread.

### Hannah Brooks (QA engineer) · 2026-03-18 10:25

Is Tomas still the contact for the platform side of the scheduler?

### Ines Moreau (technical writer) · 2026-03-18 10:25

Feature flags are read once at startup, so a restart is needed to pick up a change. The health endpoint answers in under 2 ms, so it is safe to poll often.

### Ines Moreau (technical writer) · 2026-03-18 10:25

Related: PROJ-113 touches the same file, worth a look before merging. If you are curious how api/serializers got here, PROJ-113 is the origin story. Nothing new from my side today, waiting on a review of eae475e.

### Kofi Mensah (platform engineer) · 2026-03-18 10:25

No objections to the structure, the module boundaries make sense to me. I think the helper in docs/site could take the page size as an argument instead of a constant.

### Kofi Mensah (platform engineer) · 2026-03-18 10:25

Please squash the two fixup commits before merging docker-slim-fix. The snippet below might be a simpler way to write the loop. Small thing: the docstring still mentions the old function name. I tested the keyboard navigation on the blob cache; tab order is sensible.

### Ines Moreau (technical writer) · 2026-03-18 10:25

Rerunning CI on 59881a1, the first run hit a runner timeout. Consider extracting the block near line 35 into a helper; it repeats in ui/pagination. The new test test_health_payload is easy to follow, thank you for keeping it short.

### Nadia Haddad (support engineer) · 2026-03-18 10:25

Left a few nits on c4c7795, mostly naming and a stray debug print. A test for the empty state of the nightly job would be a good addition. The logging in notifications/mailer is a bit chatty at info level, maybe debug is enough. The snippet below might be a simpler way to write the loop. Looks tidy overall, I only had questions about the naming of test_logo_placement.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Aiko Tanaka (QA engineer) · 2026-03-18 10:26

The earlier attempt is in PROJ-124, it was closed in favour of this one. PROJ-124 is about the docs for this area, please keep the two in sync. Picked this up this morning; I am reading through the history of build/docker first.

### Marta Kowalski (backend engineer) · 2026-03-18 10:26

Looks tidy overall, I only had questions about the naming of test_audit_view_filters. Nice cleanup in admin/audit.py, the function reads much better now. I tested the keyboard navigation on the mailer; tab order is sensible. Consider extracting the block near line 4 into a helper; it repeats in ui/pagination.

### Aiko Tanaka (QA engineer) · 2026-03-18 10:26

Sketched the approach in a comment on storage/blob_cache.py, feedback welcome before I go further.

### Jonas Weber (backend engineer) · 2026-03-18 10:26

Moving this to in progress, the design question from last week is settled enough to start. Checked the dashboards on the preview environment, nothing unusual after the last deploy. Nothing new from my side today, waiting on a review of 813626d. Noted, thank you.

### Tomas Herrera (frontend engineer) · 2026-03-18 10:26

The search index rebuilds in about 21 seconds on the shared sandbox. The nightly job logs one line per batch, which is plenty for now. Our test suite runs in roughly 21 seconds on a laptop and about twice that on CI. Static assets are served with a long cache lifetime, so a filename hash is needed after changes.

### Marta Kowalski (backend engineer) · 2026-03-18 10:26

Pagination uses offset and limit, which is fine at this size but not forever.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Lena Fischer (tech lead) · 2026-03-18 10:26

Paused here to help with PROJ-142, back on this tomorrow.

### Daniel Okafor (SRE) · 2026-03-18 10:26

The audit view paginates on the server and filters on the client; that split is a bit odd. The container image is 160 MB larger than the one from last month, mostly from build tools.

### Ravi Menon (security engineer) · 2026-03-18 10:26

Related: PROJ-112 touches the same file, worth a look before merging. The meeting notes from PROJ-112 also cover this topic briefly. Picked this up this morning; I am reading through the history of api/health first.

### Ana Duarte (data engineer) · 2026-03-18 10:26

Left a few nits on 9577ea3, mostly naming and a stray debug print. Could you add a short comment about why the loop in jobs/scheduler starts at 50? The logging in jobs/scheduler is a bit chatty at info level, maybe debug is enough. Import order in web/static/theme.css differs from the rest of the package, the formatter will fix it. I would add a type hint on the public function in jobs/scheduler, the rest of the module has them.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Nadia Haddad (support engineer) · 2026-03-18 10:26

The build for 0a4376c took 29 minutes, slower than usual, probably a cold cache. Opened a draft pull request so the diff is visible while I keep going. Good point, I will adjust.

### Oskar Lindqvist (backend engineer) · 2026-03-18 10:26

A test for the empty state of the audit view would be a good addition. Left a few nits on 6570813, mostly naming and a stray debug print. The messages in ui/pagination.py read well; maybe add the ticket id to the log line. I tested the keyboard navigation on the audit view; tab order is sensible.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Ines Moreau (technical writer) · 2026-03-18 10:27

Pulled health-probe-fix and ran it on the canary box; the page renders fine for me. Consider extracting the block near line 11 into a helper; it repeats in jobs/nightly_sync. No objections to the structure, the module boundaries make sense to me. Please squash the two fixup commits before merging health-probe-fix. Could you add a short comment about why the loop in jobs/nightly_sync starts at 76?

### Ana Duarte (data engineer) · 2026-03-18 10:27

Notes from backlog grooming:

- Agreed to keep the change small and land it behind the existing flag.
- Support has no new tickets for this area this week.
- Screenshots to be attached to the ticket by Hannah.
- Open question on naming in web/login_flow, to be settled in review.
- The build time of the smoke test came up again; Hannah will look at caching.

### Ana Duarte (data engineer) · 2026-03-18 10:27

Cleaned up the commit history on scheduler-logging before asking for review. Paused here to help with PROJ-134, back on this tomorrow. Rebased scheduler-logging onto main, no conflicts besides the lockfile. Blocked by PROJ-134? Not sure, adding the link so we can find out.

### Jonas Weber (backend engineer) · 2026-03-18 10:27

Sketched the approach in a comment on docs/index.md, feedback welcome before I go further. Added a few log lines around api/health to make the next investigation quicker. Paused here to help with PROJ-172, back on this tomorrow. Possibly the same root cause as PROJ-172, though the symptoms differ.

### Mei Chen (designer) · 2026-03-18 10:27

Opened a draft pull request so the diff is visible while I keep going. Finished the first pass on jobs/scheduler.py, still need to write the docs paragraph. Rebased scheduler-logging onto main, no conflicts besides the lockfile. Done, see the latest commit.

### Mei Chen (designer) · 2026-03-18 10:27

For context, PROJ-188 and PROJ-128 were both opened after the last redesign. Picked this up this morning; I am reading through the history of web/settings_page first.

### Ines Moreau (technical writer) · 2026-03-18 10:27

Memory use of the worker is flat at roughly 290 MB over a day, so no leak that I can see. The nightly job logs one line per batch, which is plenty for now. The renderer spends most of its time loading fonts, caching them in admin/audit_view would help. Docker layer caching works better if the dependency file is copied before the source.

### Lena Fischer (tech lead) · 2026-03-18 10:27

The query behind the health endpoint uses an index scan and finishes in about 13 ms on the canary box. What is the preferred way to log structured data in cli/migrate_helper?

### Nadia Haddad (support engineer) · 2026-03-18 10:27

Do we have a screenshot of how the API serializers looked before the last redesign?

### Lena Fischer (tech lead) · 2026-03-18 10:27

Sketched the approach in a comment on admin/audit.py, feedback welcome before I go further. Picked it back up after the holiday week and re-read the whole thread. Makes sense to me.

### Oskar Lindqvist (backend engineer) · 2026-03-18 10:27

Could you add a short comment about why the loop in build/docker starts at 50? Left a few nits on 71f5234, mostly naming and a stray debug print. No objections to the structure, the module boundaries make sense to me.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Marta Kowalski (backend engineer) · 2026-03-18 10:27

I added a short note to the wiki page for cli/migrate_helper so the next person has a map. I tried the change on the shared sandbox with a couple of larger accounts and nothing looked off. Follow-up work is tracked in PROJ-161; nothing for this ticket. Thanks for the quick look.

### Mei Chen (designer) · 2026-03-18 10:28

The snippet below might be a simpler way to write the loop. Small thing: the docstring still mentions the old function name.

```python
logger = logging.getLogger("notifications.mailer")
logger.info("render started", extra={"ticket": "PROJ-105"})
```

### Sam Whitfield (release manager) · 2026-03-18 10:28

Reviewed the template changes in docs/index.md, the markup is valid and the indentation consistent. This diff is larger than it looks because of the whitespace change, maybe split it out. Please squash the two fixup commits before merging scheduler-logging.

### Lena Fischer (tech lead) · 2026-03-18 10:28

The query behind the blob cache uses an index scan and finishes in about 685 ms on the preview environment.

```python
logger = logging.getLogger("auth.session")
logger.info("render started", extra={"ticket": "PROJ-151"})
```

### Tomas Herrera (frontend engineer) · 2026-03-18 10:28

Related: PROJ-110 touches the same file, worth a look before merging. Parking this for now, the sprint board has two things ahead of it.

### Nadia Haddad (support engineer) · 2026-03-18 10:28

Notes from the platform standup:

- Agreed to keep the change small and land it behind the existing flag.
- Short discussion about test flakiness; the list is on the team board.
- Everyone is fine with the branch name blob-cache-ttl-2.

### Nadia Haddad (support engineer) · 2026-03-18 10:28

The build for 951366d took 21 minutes, slower than usual, probably a cold cache. Picked this up this morning; I am reading through the history of api/health first. Sketched the approach in a comment on tests/test_layout.py, feedback welcome before I go further. I will have a look after lunch.

### Marta Kowalski (backend engineer) · 2026-03-18 10:28

Is anyone planning to touch web/static/theme.css in the next days? I want to avoid conflicts.

### Ravi Menon (security engineer) · 2026-03-18 10:28

Our test suite runs in roughly 34 seconds on a laptop and about twice that on CI. Thread pool size on the shared sandbox is 60, which is the default and seems fine. The structured logs include a request id, which made tracing the last problem easy. Memory use of the worker is flat at roughly 340 MB over a day, so no leak that I can see.

### Mei Chen (designer) · 2026-03-18 10:28

Could we rename the variable `tmp` in ui/pagination.py? A descriptive name would help the next reader. Nice cleanup in ui/pagination.py, the function reads much better now.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Hannah Brooks (QA engineer) · 2026-03-18 10:28

This diff is larger than it looks because of the whitespace change, maybe split it out. Looks tidy overall, I only had questions about the naming of test_login_redirect.

### Sam Whitfield (release manager) · 2026-03-18 10:28

Notes from backlog grooming:

- Docs update for templates/header.html to follow after the merge.
- Demo of the docs site planned for the sprint review.
- Agreed to keep the change small and land it behind the existing flag.
- Everyone is fine with the branch name session-cookie-2.

### Oskar Lindqvist (backend engineer) · 2026-03-18 10:29

The meeting notes from PROJ-164 also cover this topic briefly. Possibly the same root cause as PROJ-164, though the symptoms differ. I tried the change on my local checkout with a couple of larger accounts and nothing looked off.

### Oskar Lindqvist (backend engineer) · 2026-03-18 10:29

Nothing new from my side today, waiting on a review of cdaf67c. Rebased blob-cache-ttl onto main, no conflicts besides the lockfile. Fair enough, I had not thought of that.

### Mei Chen (designer) · 2026-03-18 10:29

Paused here to help with PROJ-137, back on this tomorrow. Deployed ac6143c to the preview environment, smoke test passed. The branch docker-slim-wip is green on CI now, the earlier red run was a flaky container pull. Related: PROJ-137 touches the same file, worth a look before merging. Thanks @Lena!

### Daniel Okafor (SRE) · 2026-03-18 10:29

The new test test_search_ranking_stable is easy to follow, thank you for keeping it short. I think the helper in storage/blob_cache could take the page size as an argument instead of a constant. Reviewed the template changes in tests/test_layout.py, the markup is valid and the indentation consistent.

### Kofi Mensah (platform engineer) · 2026-03-18 10:29

The HTML output is stable between runs, so snapshot tests are practical here. Which Python minor version does qa run, 3.11 or 3.12?

### Ravi Menon (security engineer) · 2026-03-18 10:29

Parking this for now, the sprint board has two things ahead of it. Sketched the approach in a comment on notifications/mailer.py, feedback welcome before I go further. The profiler shows web/login_flow spending most of its time in template rendering, not in the database. Linking PROJ-152 here, the screenshots in that ticket show the layout problem. Nice, thanks for checking.

### Aiko Tanaka (QA engineer) · 2026-03-18 10:29

Docker layer caching works better if the dependency file is copied before the source. Could we get a second pair of eyes on 3c27c0f before the end of the week?

### Oskar Lindqvist (backend engineer) · 2026-03-18 10:29

The logging in jobs/scheduler is a bit chatty at info level, maybe debug is enough. Could we rename the variable `tmp` in tests/test_layout.py? A descriptive name would help the next reader.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Kofi Mensah (platform engineer) · 2026-03-18 10:29

Our test suite runs in roughly 8 seconds on a laptop and about twice that on CI. Unit tests do not touch the network; the few that did were marked and skipped on CI. Session cookies are marked secure and http-only in auth/session.py; I only checked, not changed.

### Ines Moreau (technical writer) · 2026-03-18 10:29

I split the change into 36 smaller commits so review is easier. I tried the change on the preview environment with a couple of larger accounts and nothing looked off. The meeting notes from PROJ-101 also cover this topic briefly.

### Tomas Herrera (frontend engineer) · 2026-03-18 10:29

Notes from the architecture sync:

- Reminder that the staging deploy window is Wednesday afternoon.
- Open question on naming in docs/site, to be settled in review.
- Next sync in two days, same time.

### Hannah Brooks (QA engineer) · 2026-03-18 10:29

Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Nadia Haddad (support engineer) · 2026-03-18 10:30

Reviewed the template changes in admin/audit.py, the markup is valid and the indentation consistent. Could we rename the variable `tmp` in admin/audit.py? A descriptive name would help the next reader. Style nit: prefer f-strings over concatenation in admin/audit.py. The snippet below might be a simpler way to write the loop.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Mei Chen (designer) · 2026-03-18 10:30

The mailer builds plain text and HTML parts from the same template context. Are the screenshots in the docs generated or taken by hand?

### Hannah Brooks (QA engineer) · 2026-03-18 10:30

The HTML output is stable between runs, so snapshot tests are practical here.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Jonas Weber (backend engineer) · 2026-03-18 10:30

This diff is larger than it looks because of the whitespace change, maybe split it out. Could we rename the variable `tmp` in notifications/mailer.py? A descriptive name would help the next reader. No objections to the structure, the module boundaries make sense to me. Could you add a short comment about why the loop in docs/site starts at 31? Consider extracting the block near line 5 into a helper; it repeats in docs/site.

### Hannah Brooks (QA engineer) · 2026-03-18 10:30

I split the change into 30 smaller commits so review is easier. The profiler shows web/settings_page spending most of its time in template rendering, not in the database. Cleaned up the commit history on scheduler-logging-2 before asking for review. Will do.

### Oskar Lindqvist (backend engineer) · 2026-03-18 10:30

The renderer spends most of its time loading fonts, caching them in cli/migrate_helper would help.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Jonas Weber (backend engineer) · 2026-03-18 10:30

Nice cleanup in Dockerfile, the function reads much better now. The snippet below might be a simpler way to write the loop. Please keep the public function signature in api/health as it is, other callers use it. The messages in Dockerfile read well; maybe add the ticket id to the log line. Could you add a short comment about why the loop in api/health starts at 44?

### Ana Duarte (data engineer) · 2026-03-18 10:30

The new test test_logo_placement is easy to follow, thank you for keeping it short. Consider extracting the block near line 9 into a helper; it repeats in ui/pagination. Small thing: the docstring still mentions the old function name. Pulled docker-slim-fix and ran it on qa; the page renders fine for me. Style nit: prefer f-strings over concatenation in notifications/mailer.py.

### Kofi Mensah (platform engineer) · 2026-03-18 10:30

Notes from backlog grooming:

- Docs update for auth/session.py to follow after the merge.
- Everyone is fine with the branch name docker-slim-wip.
- Open question on naming in admin/audit_view, to be settled in review.

### Ines Moreau (technical writer) · 2026-03-18 10:30

Quick question for @Tomas: is staging still on the older base image?

### Lena Fischer (tech lead) · 2026-03-18 10:31

Docker layer caching works better if the dependency file is copied before the source. Quick question for @Ines: is the canary box still on the older base image?

### Nadia Haddad (support engineer) · 2026-03-18 10:31

Pagination uses offset and limit, which is fine at this size but not forever.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Marta Kowalski (backend engineer) · 2026-03-18 10:31

I tested the keyboard navigation on the nightly job; tab order is sensible. Left a few nits on 68dfc6b, mostly naming and a stray debug print. This diff is larger than it looks because of the whitespace change, maybe split it out. I like that the change stays inside search/index.py and does not leak into other modules.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Marta Kowalski (backend engineer) · 2026-03-18 10:31

Still working on this, about 9% of the way there by my own estimate. The profiler shows notifications/mailer spending most of its time in template rendering, not in the database.

### Tomas Herrera (frontend engineer) · 2026-03-18 10:31

Notes from the platform standup:

- The build time of the dependency scan came up again; Sam will look at caching.
- Agreed to keep the change small and land it behind the existing flag.
- Reminder that the staging deploy window is Wednesday afternoon.
- Docs update for docs/index.md to follow after the merge.
- Open question on naming in auth/session, to be settled in review.
- Sam to update the wiki page for auth/session.

### Ravi Menon (security engineer) · 2026-03-18 10:31

The branch theme-tokens is green on CI now, the earlier red run was a flaky container pull. I split the change into 20 smaller commits so review is easier.

### Ravi Menon (security engineer) · 2026-03-18 10:31

Our test suite runs in roughly 13 seconds on a laptop and about twice that on CI. Who owns the dashboard that shows the health endpoint? I cannot find it in the team page.

### Nadia Haddad (support engineer) · 2026-03-18 10:31

Notes from sprint review:

- Parking the question about auth/session for the architecture sync.
- Demo of the search index planned for the sprint review.
- Lena will check the the preview environment logs and post a summary here.
- Lena to update the wiki page for auth/session.
- Support has no new tickets for this area this week.

### Kofi Mensah (platform engineer) · 2026-03-18 10:31

Sketched the approach in a comment on Dockerfile, feedback welcome before I go further. Rebased pdf-header-wip onto main, no conflicts besides the lockfile.

### Oskar Lindqvist (backend engineer) · 2026-03-18 10:31

Notes from sprint review:

- Short discussion about test flakiness; the list is on the team board.
- Walked through the diff of 639cd92; no blocking comments.
- Screenshots to be attached to the ticket by Daniel.

### Aiko Tanaka (QA engineer) · 2026-03-18 10:31

Please squash the two fixup commits before merging health-probe-2. One more thing: the commit message could say why, not only what. This diff is larger than it looks because of the whitespace change, maybe split it out.

### Ana Duarte (data engineer) · 2026-03-18 10:31

Is Ines still the contact for the platform side of the API serializers?

### Tomas Herrera (frontend engineer) · 2026-03-18 10:31

Added a few log lines around ui/pagination to make the next investigation quicker. Moving this to in progress, the design question from last week is settled enough to start. Done, see the latest commit.

### Marta Kowalski (backend engineer) · 2026-03-18 10:32

Does the docs build need a special flag for the new theme?

### Sam Whitfield (release manager) · 2026-03-18 10:32

Tests pass locally for me on a8d7d07. Style nit: prefer f-strings over concatenation in auth/session.py. A test for the empty state of the search index would be a good addition.

### Ravi Menon (security engineer) · 2026-03-18 10:32

A test for the empty state of the nightly job would be a good addition. Small thing: the docstring still mentions the old function name. The snippet below might be a simpler way to write the loop. Nice cleanup in web/views/invoice_list.py, the function reads much better now. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

### Lena Fischer (tech lead) · 2026-03-18 10:32

The structured logs include a request id, which made tracing the last problem easy. Do you want me to add a short section about this to the onboarding guide?

### Jonas Weber (backend engineer) · 2026-03-18 10:32

Pagination uses offset and limit, which is fine at this size but not forever.

```python
logger = logging.getLogger("notifications.mailer")
logger.info("render started", extra={"ticket": "PROJ-104"})
```

### Jonas Weber (backend engineer) · 2026-03-18 10:32

Notes from the architecture sync:

- Kofi will check the my local checkout logs and post a summary here.
- Screenshots to be attached to the ticket by Kofi.
- The build time of the container build came up again; Kofi will look at caching.
- Demo of the PDF renderer planned for the sprint review.
- Support has no new tickets for this area this week.

### Kofi Mensah (platform engineer) · 2026-03-18 10:32

Session cookies are marked secure and http-only in templates/header.html; I only checked, not changed.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Aiko Tanaka (QA engineer) · 2026-03-18 10:32

The health endpoint answers in under 26 ms, so it is safe to poll often. Are we fine with adding one more dependency for this, or would you rather keep it in the standard library?

### Ines Moreau (technical writer) · 2026-03-18 10:32

Related: PROJ-102 touches the same file, worth a look before merging. I split the change into 33 smaller commits so review is easier.

### Marta Kowalski (backend engineer) · 2026-03-18 10:32

Import order in tests/test_layout.py differs from the rest of the package, the formatter will fix it. I like that the change stays inside tests/test_layout.py and does not leak into other modules. Looks tidy overall, I only had questions about the naming of test_page_slice. The snippet below might be a simpler way to write the loop.

### Hannah Brooks (QA engineer) · 2026-03-18 10:32

Template inheritance in jobs/scheduler.py is three levels deep, which makes changes tricky.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Mei Chen (designer) · 2026-03-18 10:33

The query behind the audit view uses an index scan and finishes in about 493 ms on my local checkout.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Ines Moreau (technical writer) · 2026-03-18 10:33

The search index rebuilds in about 24 seconds on the canary box. Docker layer caching works better if the dependency file is copied before the source.

### Daniel Okafor (SRE) · 2026-03-18 10:33

I think the helper in jobs/scheduler could take the page size as an argument instead of a constant. Rerunning CI on db5cbde, the first run hit a runner timeout.

### Lena Fischer (tech lead) · 2026-03-18 10:33

Consider extracting the block near line 4 into a helper; it repeats in web/settings_page. Pulled list-pagination-fix and ran it on qa; the page renders fine for me. Please squash the two fixup commits before merging list-pagination-fix. The comment on line 4 is out of date now, can you refresh it?

### Oskar Lindqvist (backend engineer) · 2026-03-18 10:33

Reviewed the template changes in templates/header.html, the markup is valid and the indentation consistent. One more thing: the commit message could say why, not only what. I tested the keyboard navigation on the PDF renderer; tab order is sensible.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Aiko Tanaka (QA engineer) · 2026-03-18 10:33

Blocked by PROJ-140? Not sure, adding the link so we can find out. Possibly the same root cause as PROJ-140, though the symptoms differ. Picked this up this morning; I am reading through the history of admin/audit_view first.

### Ravi Menon (security engineer) · 2026-03-18 10:33

Small thing: the docstring still mentions the old function name. Consider extracting the block near line 34 into a helper; it repeats in ui/theme. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

### Marta Kowalski (backend engineer) · 2026-03-18 10:33

The mailer builds plain text and HTML parts from the same template context. Does anyone remember why tests/test_layout.py has that special case near the top?

### Marta Kowalski (backend engineer) · 2026-03-18 10:33

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. One more thing: the commit message could say why, not only what. I like that the change stays inside search/index.py and does not leak into other modules. The snippet below might be a simpler way to write the loop.

### Ravi Menon (security engineer) · 2026-03-18 10:33

Tests pass locally for me on 334654a. I would add a type hint on the public function in jobs/nightly_sync, the rest of the module has them. Reviewed the template changes in admin/audit.py, the markup is valid and the indentation consistent. Import order in admin/audit.py differs from the rest of the package, the formatter will fix it.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Daniel Okafor (SRE) · 2026-03-18 10:33

The query behind the PDF renderer uses an index scan and finishes in about 514 ms on staging. What is the preferred way to log structured data in docs/site?

### Marta Kowalski (backend engineer) · 2026-03-18 10:33

Is there a ticket for cleaning up the naming in Dockerfile? It confuses newcomers.

### Tomas Herrera (frontend engineer) · 2026-03-18 10:34

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Hannah Brooks (QA engineer) · 2026-03-18 10:34

Picked it back up after the holiday week and re-read the whole thread. Opened a draft pull request so the diff is visible while I keep going.

### Ravi Menon (security engineer) · 2026-03-18 10:34

Local run on the preview environment looks fine, page loads in about 578 ms.

### Aiko Tanaka (QA engineer) · 2026-03-18 10:34

What is the preferred way to log structured data in jobs/scheduler?

### Aiko Tanaka (QA engineer) · 2026-03-18 10:34

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Looks tidy overall, I only had questions about the naming of test_logo_placement. Please keep the public function signature in build/docker as it is, other callers use it.

### Mei Chen (designer) · 2026-03-18 10:34

Cleaned up the commit history on session-cookie-fix before asking for review. Finished the first pass on storage/blob_cache.py, still need to write the docs paragraph.

### Kofi Mensah (platform engineer) · 2026-03-18 10:34

Docs build warnings are mostly broken cross-references, none of them from this change. Our test suite runs in roughly 27 seconds on a laptop and about twice that on CI.

### Aiko Tanaka (QA engineer) · 2026-03-18 10:34

Notes from the platform standup:

- Walked through the diff of ac15b9d; no blocking comments.
- Demo of the nightly job planned for the sprint review.
- Kofi to update the wiki page for search/index.
- Docs update for web/views/invoice_list.py to follow after the merge.

### Sam Whitfield (release manager) · 2026-03-18 10:34

The earlier attempt is in PROJ-115, it was closed in favour of this one. If you are curious how api/health got here, PROJ-115 is the origin story. Synced with Oskar about naming, we are going with the existing style in templates/header.html.

### Sam Whitfield (release manager) · 2026-03-18 10:34

No objections to the structure, the module boundaries make sense to me. One more thing: the commit message could say why, not only what. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. The logging in web/login_flow is a bit chatty at info level, maybe debug is enough. Could you add a short comment about why the loop in web/login_flow starts at 38?

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Sam Whitfield (release manager) · 2026-03-18 10:34

The build for 1422c43 took 4 minutes, slower than usual, probably a cold cache. Updated the branch description so the reviewers know where to start. Linking PROJ-145 here, the screenshots in that ticket show the layout problem. Fair enough, I had not thought of that.

### Ana Duarte (data engineer) · 2026-03-18 10:35

If you are curious how api/serializers got here, PROJ-184 is the origin story. The earlier attempt is in PROJ-184, it was closed in favour of this one. Deployed 8cdf377 to the canary box, smoke test passed.

### Nadia Haddad (support engineer) · 2026-03-18 10:35

The profiler shows notifications/mailer spending most of its time in template rendering, not in the database. Cleaned up the commit history on session-cookie-wip before asking for review.

### Ravi Menon (security engineer) · 2026-03-18 10:35

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Nice cleanup in storage/blob_cache.py, the function reads much better now. Pulled health-probe and ran it on my local checkout; the page renders fine for me.

### Nadia Haddad (support engineer) · 2026-03-18 10:35

The structured logs include a request id, which made tracing the last problem easy. The theme tokens live in a single file, which makes a dark variant straightforward.

### Mei Chen (designer) · 2026-03-18 10:35

Should this live in jobs/scheduler or in its own small module?

### Hannah Brooks (QA engineer) · 2026-03-18 10:35

Notes from backlog grooming:

- Support has no new tickets for this area this week.
- Agreed to keep the change small and land it behind the existing flag.
- Short discussion about test flakiness; the list is on the team board.
- Parking the question about ui/theme for the architecture sync.
- Walked through the diff of ea45f25; no blocking comments.

### Mei Chen (designer) · 2026-03-18 10:35

Notes from release readiness:

- Short discussion about test flakiness; the list is on the team board.
- The build time of the container build came up again; Ana will look at caching.
- Parking the question about api/health for the architecture sync.
- Reminder that the staging deploy window is Wednesday afternoon.
- Ana will check the the canary box logs and post a summary here.
- Next sync in two days, same time.

### Ana Duarte (data engineer) · 2026-03-18 10:35

Picked it back up after the holiday week and re-read the whole thread. The build for 8edf5d7 took 39 minutes, slower than usual, probably a cold cache. Agreed.

### Ravi Menon (security engineer) · 2026-03-18 10:35

Deployed fcabfd1 to the preview environment, smoke test passed.

### Aiko Tanaka (QA engineer) · 2026-03-18 10:35

Documentation for admin/audit_view is updated in b10173f. I will be out on Friday, Hannah has the context if something comes up. Deployed b10173f to the shared sandbox, smoke test passed.

### Ana Duarte (data engineer) · 2026-03-18 10:35

I tried the change on my local checkout with a couple of larger accounts and nothing looked off. Follow-up work is tracked in PROJ-189; nothing for this ticket.

### Mei Chen (designer) · 2026-03-18 10:36

Local run on the preview environment looks fine, page loads in about 689 ms. The profiler shows storage/blob_cache spending most of its time in template rendering, not in the database. Possibly the same root cause as PROJ-154, though the symptoms differ.

### Oskar Lindqvist (backend engineer) · 2026-03-18 10:36

Is the the preview environment database refreshed nightly, or only on demand?

### Marta Kowalski (backend engineer) · 2026-03-18 10:36

I like that the change stays inside web/static/theme.css and does not leak into other modules. A test for the empty state of the mailer would be a good addition. Nice cleanup in web/static/theme.css, the function reads much better now. Please keep the public function signature in web/settings_page as it is, other callers use it.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Hannah Brooks (QA engineer) · 2026-03-18 10:36

Moving this to in progress, the design question from last week is settled enough to start. Parking this for now, the sprint board has two things ahead of it. If you are curious how build/docker got here, PROJ-105 is the origin story.

### Marta Kowalski (backend engineer) · 2026-03-18 10:36

The earlier attempt is in PROJ-177, it was closed in favour of this one. The meeting notes from PROJ-177 also cover this topic briefly. Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Kofi Mensah (platform engineer) · 2026-03-18 10:36

Should this live in notifications/mailer or in its own small module?

### Oskar Lindqvist (backend engineer) · 2026-03-18 10:36

I would add a type hint on the public function in api/serializers, the rest of the module has them. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

### Lena Fischer (tech lead) · 2026-03-18 10:36

Import order in jobs/scheduler.py differs from the rest of the package, the formatter will fix it. I tested the keyboard navigation on the scheduler; tab order is sensible.

### Ines Moreau (technical writer) · 2026-03-18 10:36

The meeting notes from PROJ-111 also cover this topic briefly. Nothing new from my side today, waiting on a review of 7978927.

### Ravi Menon (security engineer) · 2026-03-18 10:36

Parking this for now, the sprint board has two things ahead of it. Related: PROJ-133 touches the same file, worth a look before merging. Ok, I will keep an eye on it.

### Ana Duarte (data engineer) · 2026-03-18 10:36

The profiler shows api/health spending most of its time in template rendering, not in the database. I split the change into 34 smaller commits so review is easier. See PROJ-193 for the background discussion on this part of api/health.

### Sam Whitfield (release manager) · 2026-03-18 10:36

The logging in auth/session is a bit chatty at info level, maybe debug is enough. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Nice cleanup in jobs/scheduler.py, the function reads much better now. No objections to the structure, the module boundaries make sense to me. One more thing: the commit message could say why, not only what.

### Kofi Mensah (platform engineer) · 2026-03-18 10:37

Could we get a second pair of eyes on aebd473 before the end of the week?

### Jonas Weber (backend engineer) · 2026-03-18 10:37

This diff is larger than it looks because of the whitespace change, maybe split it out. Left a few nits on 9c7683a, mostly naming and a stray debug print. The new CSS class in the theme repeats a token we already have, I will point to it in the thread. No objections to the structure, the module boundaries make sense to me.

### Ines Moreau (technical writer) · 2026-03-18 10:37

Are the screenshots in the docs generated or taken by hand?

### Marta Kowalski (backend engineer) · 2026-03-18 10:37

Notes from Monday planning:

- Demo of the blob cache planned for the sprint review.
- Support has no new tickets for this area this week.
- Marta to update the wiki page for api/serializers.
- Open question on naming in api/serializers, to be settled in review.

### Oskar Lindqvist (backend engineer) · 2026-03-18 10:37

The HTML output is stable between runs, so snapshot tests are practical here. The search index rebuilds in about 35 seconds on my local checkout. Feature flags are read once at startup, so a restart is needed to pick up a change.

### Sam Whitfield (release manager) · 2026-03-18 10:37

Small thing: the docstring still mentions the old function name. Pulled health-probe and ran it on the preview environment; the page renders fine for me.

### Ana Duarte (data engineer) · 2026-03-18 10:37

The query behind the PDF renderer uses an index scan and finishes in about 407 ms on my local checkout. The nightly job logs one line per batch, which is plenty for now. Feature flags are read once at startup, so a restart is needed to pick up a change. Our test suite runs in roughly 39 seconds on a laptop and about twice that on CI.

### Ravi Menon (security engineer) · 2026-03-18 10:37

Docs build warnings are mostly broken cross-references, none of them from this change.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Sam Whitfield (release manager) · 2026-03-18 10:37

Consider extracting the block near line 8 into a helper; it repeats in build/docker. A test for the empty state of the docs site would be a good addition. I tested the keyboard navigation on the docs site; tab order is sensible. Please squash the two fixup commits before merging audit-filters. One more thing: the commit message could say why, not only what.

### Aiko Tanaka (QA engineer) · 2026-03-18 10:37

Local run on staging looks fine, page loads in about 738 ms. Opened a draft pull request so the diff is visible while I keep going. Picked this up this morning; I am reading through the history of ui/pagination first.

### Mei Chen (designer) · 2026-03-18 10:37

The HTML output is stable between runs, so snapshot tests are practical here.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Ana Duarte (data engineer) · 2026-03-18 10:38

Notes from release readiness:

- Everyone is fine with the branch name audit-filters.
- Open question on naming in storage/blob_cache, to be settled in review.
- Parking the question about storage/blob_cache for the architecture sync.
- Docs update for docs/index.md to follow after the merge.

### Hannah Brooks (QA engineer) · 2026-03-18 10:38

Small thing: the docstring still mentions the old function name. Style nit: prefer f-strings over concatenation in api/health.py. The logging in web/invoice_list is a bit chatty at info level, maybe debug is enough. A test for the empty state of the settings page would be a good addition. Import order in api/health.py differs from the rest of the package, the formatter will fix it.

### Jonas Weber (backend engineer) · 2026-03-18 10:38

The comment on line 5 is out of date now, can you refresh it? I like that the change stays inside notifications/mailer.py and does not leak into other modules.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Ana Duarte (data engineer) · 2026-03-18 10:38

Cleaned up the commit history on session-cookie before asking for review. Nothing new from my side today, waiting on a review of b8ce2f9. Documentation for web/invoice_list is updated in b8ce2f9. Related: PROJ-169 touches the same file, worth a look before merging.

### Ravi Menon (security engineer) · 2026-03-18 10:38

Related: PROJ-144 touches the same file, worth a look before merging. PROJ-144 has the design mockups if anyone needs them. Still working on this, about 26% of the way there by my own estimate.

### Marta Kowalski (backend engineer) · 2026-03-18 10:38

If you are curious how admin/audit_view got here, PROJ-105 is the origin story. Picked this up this morning; I am reading through the history of admin/audit_view first.

### Daniel Okafor (SRE) · 2026-03-18 10:38

Possibly the same root cause as PROJ-190, though the symptoms differ. Parking this for now, the sprint board has two things ahead of it.

### Ana Duarte (data engineer) · 2026-03-18 10:38

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. This diff is larger than it looks because of the whitespace change, maybe split it out. The comment on line 26 is out of date now, can you refresh it? Nice cleanup in web/views/invoice_list.py, the function reads much better now.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Ravi Menon (security engineer) · 2026-03-18 10:38

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. Docker layer caching works better if the dependency file is copied before the source.

### Mei Chen (designer) · 2026-03-18 10:38

The renderer spends most of its time loading fonts, caching them in ui/pagination would help. The container image is 360 MB larger than the one from last month, mostly from build tools.

### Mei Chen (designer) · 2026-03-18 10:38

The health endpoint answers in under 17 ms, so it is safe to poll often.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Mei Chen (designer) · 2026-03-18 10:39

The meeting notes from PROJ-115 also cover this topic briefly. I mentioned this in PROJ-115 as well so the two threads stay connected. I added a short note to the wiki page for admin/audit_view so the next person has a map.

### Oskar Lindqvist (backend engineer) · 2026-03-18 10:39

The health endpoint answers in under 20 ms, so it is safe to poll often. Static assets are served with a long cache lifetime, so a filename hash is needed after changes.

### Hannah Brooks (QA engineer) · 2026-03-18 10:39

The structured logs include a request id, which made tracing the last problem easy. Can someone with access to staging check the logs from around 17:10 this morning?

### Daniel Okafor (SRE) · 2026-03-18 10:39

The search index rebuilds in about 39 seconds on qa. Does the preview environment keep logs long enough to look at yesterday's run?

### Kofi Mensah (platform engineer) · 2026-03-18 10:39

Our test suite runs in roughly 17 seconds on a laptop and about twice that on CI. Template inheritance in auth/session.py is three levels deep, which makes changes tricky. The nightly job logs one line per batch, which is plenty for now. Docs build warnings are mostly broken cross-references, none of them from this change.

### Jonas Weber (backend engineer) · 2026-03-18 10:39

The theme tokens live in a single file, which makes a dark variant straightforward. Thread pool size on the shared sandbox is 26, which is the default and seems fine. Session cookies are marked secure and http-only in auth/session.py; I only checked, not changed. Startup time is about 20 seconds, most of it importing the PDF libraries.

### Daniel Okafor (SRE) · 2026-03-18 10:39

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. The logging in jobs/nightly_sync is a bit chatty at info level, maybe debug is enough.

### Marta Kowalski (backend engineer) · 2026-03-18 10:39

The snippet below might be a simpler way to write the loop. Please squash the two fixup commits before merging session-cookie. The messages in Dockerfile read well; maybe add the ticket id to the log line. Could we rename the variable `tmp` in Dockerfile? A descriptive name would help the next reader. A test for the empty state of the API serializers would be a good addition.

### Aiko Tanaka (QA engineer) · 2026-03-18 10:39

Still working on this, about 8% of the way there by my own estimate. Synced with Mei about naming, we are going with the existing style in auth/session.py. The build for 7a8960c took 8 minutes, slower than usual, probably a cold cache. PROJ-127 has the design mockups if anyone needs them.

### Lena Fischer (tech lead) · 2026-03-18 10:39

Can we agree on a branch naming scheme? Mine is mailer-templates, others differ.

### Kofi Mensah (platform engineer) · 2026-03-18 10:39

I would add a type hint on the public function in web/settings_page, the rest of the module has them. Reviewed the template changes in api/health.py, the markup is valid and the indentation consistent. One more thing: the commit message could say why, not only what. I like that the change stays inside api/health.py and does not leak into other modules. Could you add a short comment about why the loop in web/settings_page starts at 99?

### Sam Whitfield (release manager) · 2026-03-18 10:39

The logging in ui/theme is a bit chatty at info level, maybe debug is enough. Tests pass locally for me on 64fabc5. I like that the change stays inside auth/session.py and does not leak into other modules.

### Sam Whitfield (release manager) · 2026-03-18 10:40

I would add a type hint on the public function in ui/theme, the rest of the module has them. A test for the empty state of the settings page would be a good addition. The logging in ui/theme is a bit chatty at info level, maybe debug is enough. Please squash the two fixup commits before merging docker-slim-2.

### Oskar Lindqvist (backend engineer) · 2026-03-18 10:40

Is there a ticket for cleaning up the naming in jobs/scheduler.py? It confuses newcomers.

### Kofi Mensah (platform engineer) · 2026-03-18 10:40

The logger name `notifications.mailer` is used in two modules, which makes filtering noisy. Would it help if I recorded a short screen capture of the current behaviour of the nightly job?

### Daniel Okafor (SRE) · 2026-03-18 10:40

Related: PROJ-158 touches the same file, worth a look before merging. Blocked by PROJ-158? Not sure, adding the link so we can find out. I added a short note to the wiki page for cli/migrate_helper so the next person has a map.

### Tomas Herrera (frontend engineer) · 2026-03-18 10:40

Fair enough, I had not thought of that.

### Tomas Herrera (frontend engineer) · 2026-03-18 10:40

Ok, I will keep an eye on it.

### Oskar Lindqvist (backend engineer) · 2026-03-18 10:40

Noted, thank you.

### Kofi Mensah (platform engineer) · 2026-03-18 10:40

Noted, thank you.

### Tomas Herrera (frontend engineer) · 2026-03-18 10:40

Noted, thank you.

### Daniel Okafor (SRE) · 2026-03-18 10:40

Thanks, that helps.

### Kofi Mensah (platform engineer) · 2026-03-18 10:40

I will have a look after lunch.

### Jonas Weiss · 2026-03-18 10:41

Thanks. Whoever picks up PROJ-127 can do it in the same change.

### Nadia Haddad (support engineer) · 2026-03-18 10:41

The logger name `notifications.mailer` is used in two modules, which makes filtering noisy. Our test suite runs in roughly 18 seconds on a laptop and about twice that on CI. The HTML output is stable between runs, so snapshot tests are practical here. The nightly job logs one line per batch, which is plenty for now.

### Ines Moreau (technical writer) · 2026-03-18 10:41

Is there an existing helper for this in search/index, or should I add one?

### Marta Kowalski (backend engineer) · 2026-03-18 10:41

Notes from the platform standup:

- Screenshots to be attached to the ticket by Ana.
- Ana to update the wiki page for api/serializers.
- Parking the question about api/serializers for the architecture sync.
- Docs update for tests/test_layout.py to follow after the merge.
- Support has no new tickets for this area this week.

### Ana Duarte (data engineer) · 2026-03-18 10:41

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Style nit: prefer f-strings over concatenation in ui/pagination.py. Looks tidy overall, I only had questions about the naming of test_page_slice. Rerunning CI on 6982163, the first run hit a runner timeout. Please keep the public function signature in cli/migrate_helper as it is, other callers use it.

### Ravi Menon (security engineer) · 2026-03-18 10:41

I like that the change stays inside api/health.py and does not leak into other modules. The logging in docs/site is a bit chatty at info level, maybe debug is enough. Could you add a short comment about why the loop in docs/site starts at 84?

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Jonas Weber (backend engineer) · 2026-03-18 10:41

I mentioned this in PROJ-150 as well so the two threads stay connected. See PROJ-150 for the background discussion on this part of web/settings_page. Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Ravi Menon (security engineer) · 2026-03-18 10:41

Startup time is about 21 seconds, most of it importing the PDF libraries. Are the screenshots in the docs generated or taken by hand?

### Mei Chen (designer) · 2026-03-18 10:41

Do we have a screenshot of how the audit view looked before the last redesign?

### Tomas Herrera (frontend engineer) · 2026-03-18 10:42

The health endpoint answers in under 38 ms, so it is safe to poll often. Anyone seen the new warning in the build output of the linter?

### Hannah Brooks (QA engineer) · 2026-03-18 10:42

Session cookies are marked secure and http-only in admin/audit.py; I only checked, not changed.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Hannah Brooks (QA engineer) · 2026-03-18 10:42

I would add a type hint on the public function in jobs/nightly_sync, the rest of the module has them. Tests pass locally for me on 9208321. The logging in jobs/nightly_sync is a bit chatty at info level, maybe debug is enough. Rerunning CI on 9208321, the first run hit a runner timeout.

### Ines Moreau (technical writer) · 2026-03-18 10:42

Session cookies are marked secure and http-only in storage/blob_cache.py; I only checked, not changed. Docs build warnings are mostly broken cross-references, none of them from this change. Thread pool size on the preview environment is 55, which is the default and seems fine. The structured logs include a request id, which made tracing the last problem easy.

### Lena Fischer (tech lead) · 2026-03-18 10:42

I added a short note to the wiki page for docs/site so the next person has a map. Finished the first pass on ui/pagination.py, still need to write the docs paragraph. Synced with Ravi about naming, we are going with the existing style in ui/pagination.py.

### Ravi Menon (security engineer) · 2026-03-18 10:42

I like that the change stays inside jobs/scheduler.py and does not leak into other modules. Consider extracting the block near line 12 into a helper; it repeats in jobs/nightly_sync. Import order in jobs/scheduler.py differs from the rest of the package, the formatter will fix it.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Sam Whitfield (release manager) · 2026-03-18 10:42

Still working on this, about 18% of the way there by my own estimate.

### Lena Fischer (tech lead) · 2026-03-18 10:43

Notes from the architecture sync:

- Parking the question about ui/pagination for the architecture sync.
- Demo of the PDF renderer planned for the sprint review.
- Short discussion about test flakiness; the list is on the team board.
- Next sync in two days, same time.

### Aiko Tanaka (QA engineer) · 2026-03-18 10:43

Notes from the platform standup:

- Open question on naming in api/serializers, to be settled in review.
- Next sync in two days, same time.
- Support has no new tickets for this area this week.

### Ines Moreau (technical writer) · 2026-03-18 10:43

Notes from backlog grooming:

- Screenshots to be attached to the ticket by Lena.
- Agreed to keep the change small and land it behind the existing flag.
- Everyone is fine with the branch name docker-slim-fix.
- Demo of the invoice list planned for the sprint review.
- Next sync in two days, same time.

### Ines Moreau (technical writer) · 2026-03-18 10:43

Pushed 340afbe to pdf-header, it only touches jobs/scheduler.py.

### Marta Kowalski (backend engineer) · 2026-03-18 10:43

Moving this to in progress, the design question from last week is settled enough to start.

### Ines Moreau (technical writer) · 2026-03-18 10:43

Bumped a few development dependencies on session-cookie-2, nothing that touches runtime code. Thanks for the quick look.

### Ana Duarte (data engineer) · 2026-03-18 10:43

Blocked for an hour by an unrelated outage of the package mirror, resuming now. The refactor of ui/pagination landed in 2fbe39b; behaviour is unchanged as far as the tests can tell. I tried the change on the canary box with a couple of larger accounts and nothing looked off. PROJ-139 has the design mockups if anyone needs them. Good point, I will adjust.

### Nadia Haddad (support engineer) · 2026-03-18 10:43

The HTML output is stable between runs, so snapshot tests are practical here.

```python
class LayoutTests(unittest.TestCase):
    def test_mail_subject_prefix(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Ana Duarte (data engineer) · 2026-03-18 10:44

Nothing new from my side today, waiting on a review of 8226766. I added a short note to the wiki page for admin/audit_view so the next person has a map.

### Ravi Menon (security engineer) · 2026-03-18 10:44

Consider extracting the block near line 40 into a helper; it repeats in build/docker. Small thing: the docstring still mentions the old function name.

### Ines Moreau (technical writer) · 2026-03-18 10:44

Local run on the canary box looks fine, page loads in about 331 ms. I tried the change on the canary box with a couple of larger accounts and nothing looked off. I split the change into 32 smaller commits so review is easier. Linking PROJ-168 here, the screenshots in that ticket show the layout problem. Thanks @Sam!

### Ravi Menon (security engineer) · 2026-03-18 10:44

Notes from the platform standup:

- Everyone is fine with the branch name list-pagination.
- Screenshots to be attached to the ticket by Ines.
- Parking the question about api/health for the architecture sync.

### Ravi Menon (security engineer) · 2026-03-18 10:44

The audit view paginates on the server and filters on the client; that split is a bit odd.

```python
logger = logging.getLogger("auth.session")
logger.info("render started", extra={"ticket": "PROJ-129"})
```

### Marta Kowalski (backend engineer) · 2026-03-18 10:44

Notes from the platform standup:

- Reminder that the staging deploy window is Wednesday afternoon.
- Docs update for web/static/theme.css to follow after the merge.
- Parking the question about notifications/mailer for the architecture sync.
- Everyone is fine with the branch name list-pagination-2.
- Hannah to update the wiki page for notifications/mailer.
- The build time of the docs build came up again; Hannah will look at caching.

### Aiko Tanaka (QA engineer) · 2026-03-18 10:44

Style nit: prefer f-strings over concatenation in auth/session.py. Looks tidy overall, I only had questions about the naming of test_session_cookie_flags. I like that the change stays inside auth/session.py and does not leak into other modules. Please keep the public function signature in api/serializers as it is, other callers use it. The logging in api/serializers is a bit chatty at info level, maybe debug is enough.

### Hannah Brooks (QA engineer) · 2026-03-18 10:44

The messages in notifications/mailer.py read well; maybe add the ticket id to the log line. The logging in ui/pagination is a bit chatty at info level, maybe debug is enough. Import order in notifications/mailer.py differs from the rest of the package, the formatter will fix it. No objections to the structure, the module boundaries make sense to me. The snippet below might be a simpler way to write the loop.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Hannah Brooks (QA engineer) · 2026-03-18 10:45

Blocked by PROJ-109? Not sure, adding the link so we can find out. I split the change into 25 smaller commits so review is easier.

### Daniel Okafor (SRE) · 2026-03-18 10:45

I tried the change on staging with a couple of larger accounts and nothing looked off.

### Marta Kowalski (backend engineer) · 2026-03-18 10:45

For context, PROJ-197 and PROJ-144 were both opened after the last redesign. Rebased theme-tokens onto main, no conflicts besides the lockfile.

### Hannah Brooks (QA engineer) · 2026-03-18 10:45

Notes from sprint review:

- Short discussion about test flakiness; the list is on the team board.
- The build time of the type checker came up again; Lena will look at caching.
- Walked through the diff of 0b68e81; no blocking comments.
- Lena to update the wiki page for cli/migrate_helper.

### Ana Duarte (data engineer) · 2026-03-18 10:45

Import order in Dockerfile differs from the rest of the package, the formatter will fix it. One more thing: the commit message could say why, not only what. Style nit: prefer f-strings over concatenation in Dockerfile. Could you add a short comment about why the loop in web/invoice_list starts at 90?

### Aiko Tanaka (QA engineer) · 2026-03-18 10:45

Left a few nits on f497b74, mostly naming and a stray debug print. Please squash the two fixup commits before merging list-pagination. This diff is larger than it looks because of the whitespace change, maybe split it out.

### Sam Whitfield (release manager) · 2026-03-18 10:45

Docs build warnings are mostly broken cross-references, none of them from this change. Thread pool size on the canary box is 95, which is the default and seems fine.

### Aiko Tanaka (QA engineer) · 2026-03-18 10:45

Tests pass locally for me on 7a6e112. The snippet below might be a simpler way to write the loop.

### Sam Whitfield (release manager) · 2026-03-18 10:46

The HTML output is stable between runs, so snapshot tests are practical here.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Ana Duarte (data engineer) · 2026-03-18 10:46

The snippet below might be a simpler way to write the loop. Consider extracting the block near line 13 into a helper; it repeats in storage/blob_cache.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Jonas Weber (backend engineer) · 2026-03-18 10:46

The new test test_search_ranking_stable is easy to follow, thank you for keeping it short. The messages in Dockerfile read well; maybe add the ticket id to the log line. Small thing: the docstring still mentions the old function name. Please keep the public function signature in search/index as it is, other callers use it.

### Ana Duarte (data engineer) · 2026-03-18 10:46

This diff is larger than it looks because of the whitespace change, maybe split it out. Please squash the two fixup commits before merging settings-layout-wip. One more thing: the commit message could say why, not only what. I tested the keyboard navigation on the nightly job; tab order is sensible.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Lena Fischer (tech lead) · 2026-03-18 10:46

Checked the dashboards on staging, nothing unusual after the last deploy. Sounds good.

### Mei Chen (designer) · 2026-03-18 10:46

Should this live in web/login_flow or in its own small module?

### Ana Duarte (data engineer) · 2026-03-18 10:46

The messages in ui/pagination.py read well; maybe add the ticket id to the log line. I like that the change stays inside ui/pagination.py and does not leak into other modules.

```python
logger = logging.getLogger("auth.session")
logger.info("render started", extra={"ticket": "PROJ-109"})
```

### Daniel Okafor (SRE) · 2026-03-18 10:46

One more thing: the commit message could say why, not only what. This diff is larger than it looks because of the whitespace change, maybe split it out. I think the helper in web/invoice_list could take the page size as an argument instead of a constant. Import order in auth/session.py differs from the rest of the package, the formatter will fix it.

### Lena Fischer (tech lead) · 2026-03-18 10:47

Rebased health-probe onto main, no conflicts besides the lockfile. Deployed 9c8060d to the canary box, smoke test passed. For context, PROJ-136 and PROJ-193 were both opened after the last redesign. Thanks, that helps.

### Ravi Menon (security engineer) · 2026-03-18 10:47

The audit view paginates on the server and filters on the client; that split is a bit odd.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Marta Kowalski (backend engineer) · 2026-03-18 10:47

Small thing: the docstring still mentions the old function name. The snippet below might be a simpler way to write the loop.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Kofi Mensah (platform engineer) · 2026-03-18 10:47

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Pulled audit-filters and ran it on qa; the page renders fine for me.

### Sam Whitfield (release manager) · 2026-03-18 10:47

A test for the empty state of the nightly job would be a good addition. I tested the keyboard navigation on the nightly job; tab order is sensible. The new test test_audit_view_filters is easy to follow, thank you for keeping it short. Reviewed the template changes in web/views/invoice_list.py, the markup is valid and the indentation consistent.

### Oskar Lindqvist (backend engineer) · 2026-03-18 10:47

I will be out on Friday, Aiko has the context if something comes up. I added a short note to the wiki page for jobs/scheduler so the next person has a map.

### Jonas Weber (backend engineer) · 2026-03-18 10:47

Does anyone remember why notifications/mailer.py has that special case near the top?

### Ines Moreau (technical writer) · 2026-03-18 10:47

No objections to the structure, the module boundaries make sense to me. Could you add a short comment about why the loop in jobs/scheduler starts at 21?

### Mei Chen (designer) · 2026-03-18 10:48

I tested the keyboard navigation on the health endpoint; tab order is sensible. Could you add a short comment about why the loop in cli/migrate_helper starts at 68? One more thing: the commit message could say why, not only what. Pulled list-pagination and ran it on the shared sandbox; the page renders fine for me.

### Oskar Lindqvist (backend engineer) · 2026-03-18 10:48

Notes from sprint review:

- Support has no new tickets for this area this week.
- Sam will check the the preview environment logs and post a summary here.
- Reminder that the staging deploy window is Wednesday afternoon.
- The build time of the smoke test came up again; Sam will look at caching.
- Agreed to keep the change small and land it behind the existing flag.
- Short discussion about test flakiness; the list is on the team board.

### Ana Duarte (data engineer) · 2026-03-18 10:48

Our test suite runs in roughly 38 seconds on a laptop and about twice that on CI. The health endpoint answers in under 38 ms, so it is safe to poll often.

### Daniel Okafor (SRE) · 2026-03-18 10:48

The structured logs include a request id, which made tracing the last problem easy.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Tomas Herrera (frontend engineer) · 2026-03-18 10:48

Synced with Oskar about naming, we are going with the existing style in docs/index.md. The profiler shows storage/blob_cache spending most of its time in template rendering, not in the database. Added a few log lines around storage/blob_cache to make the next investigation quicker. The meeting notes from PROJ-138 also cover this topic briefly.

### Nadia Haddad (support engineer) · 2026-03-18 10:48

Parking this for now, the sprint board has two things ahead of it. Added a few log lines around jobs/scheduler to make the next investigation quicker. Pushed e57906b to mailer-templates-wip, it only touches search/index.py. Will do.

### Ana Duarte (data engineer) · 2026-03-18 10:48

Left a few nits on 024e470, mostly naming and a stray debug print. The messages in storage/blob_cache.py read well; maybe add the ticket id to the log line. The new test test_empty_page is easy to follow, thank you for keeping it short. Rerunning CI on 024e470, the first run hit a runner timeout.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Tomas Herrera (frontend engineer) · 2026-03-18 10:48

The logging in templates/pdf_header is a bit chatty at info level, maybe debug is enough. I would add a type hint on the public function in templates/pdf_header, the rest of the module has them.

### Hannah Brooks (QA engineer) · 2026-03-18 10:49

Notes from the platform standup:

- Next sync in two days, same time.
- Agreed to keep the change small and land it behind the existing flag.
- Support has no new tickets for this area this week.
- Docs update for tests/test_layout.py to follow after the merge.
- Aiko will check the qa logs and post a summary here.

### Daniel Okafor (SRE) · 2026-03-18 10:49

Import order in search/index.py differs from the rest of the package, the formatter will fix it. Rerunning CI on a243d7e, the first run hit a runner timeout. Could we rename the variable `tmp` in search/index.py? A descriptive name would help the next reader.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Kofi Mensah (platform engineer) · 2026-03-18 10:49

Session cookies are marked secure and http-only in tests/test_layout.py; I only checked, not changed. Docker layer caching works better if the dependency file is copied before the source. The logger name `web.views` is used in two modules, which makes filtering noisy. The theme tokens live in a single file, which makes a dark variant straightforward.

### Ines Moreau (technical writer) · 2026-03-18 10:49

Notes from backlog grooming:

- Reminder that the staging deploy window is Wednesday afternoon.
- Screenshots to be attached to the ticket by Daniel.
- Everyone is fine with the branch name list-pagination.

### Marta Kowalski (backend engineer) · 2026-03-18 10:49

If you are curious how web/login_flow got here, PROJ-145 is the origin story. This might interact with PROJ-145, I have not checked yet. Moving this to in progress, the design question from last week is settled enough to start.

### Marta Kowalski (backend engineer) · 2026-03-18 10:49

Paused here to help with PROJ-176, back on this tomorrow. Moving this to in progress, the design question from last week is settled enough to start.

### Sam Whitfield (release manager) · 2026-03-18 10:49

No objections to the structure, the module boundaries make sense to me. A test for the empty state of the docs site would be a good addition.

### Marta Kowalski (backend engineer) · 2026-03-18 10:49

Could we get a second pair of eyes on 9475275 before the end of the week?

### Ines Moreau (technical writer) · 2026-03-18 10:50

The build for 9a1abc5 took 17 minutes, slower than usual, probably a cold cache. Rebased theme-tokens-wip onto main, no conflicts besides the lockfile. The profiler shows web/settings_page spending most of its time in template rendering, not in the database.

### Tomas Herrera (frontend engineer) · 2026-03-18 10:50

The branch list-pagination-wip is green on CI now, the earlier red run was a flaky container pull. Rebased list-pagination-wip onto main, no conflicts besides the lockfile. Sounds good.

### Marta Kowalski (backend engineer) · 2026-03-18 10:50

See PROJ-161 for the background discussion on this part of search/index. PROJ-161 is about the docs for this area, please keep the two in sync. Finished the first pass on web/views/invoice_list.py, still need to write the docs paragraph.

### Marta Kowalski (backend engineer) · 2026-03-18 10:50

No objections to the structure, the module boundaries make sense to me. This diff is larger than it looks because of the whitespace change, maybe split it out. Tests pass locally for me on e046c92.

### Aiko Tanaka (QA engineer) · 2026-03-18 10:50

Notes from release readiness:

- Agreed to keep the change small and land it behind the existing flag.
- The build time of the linter came up again; Tomas will look at caching.
- Docs update for tests/test_layout.py to follow after the merge.
- Tomas will check the the preview environment logs and post a summary here.

### Kofi Mensah (platform engineer) · 2026-03-18 10:50

Which Python minor version does the shared sandbox run, 3.11 or 3.12?

### Marta Kowalski (backend engineer) · 2026-03-18 10:50

Static assets are served with a long cache lifetime, so a filename hash is needed after changes. Can someone with access to staging check the logs from around 11:53 this morning?

### Sam Whitfield (release manager) · 2026-03-18 10:51

Pulled audit-filters-fix and ran it on the preview environment; the page renders fine for me. I like that the change stays inside ui/pagination.py and does not leak into other modules. A test for the empty state of the audit view would be a good addition. I think the helper in notifications/mailer could take the page size as an argument instead of a constant. Small thing: the docstring still mentions the old function name.

### Tomas Herrera (frontend engineer) · 2026-03-18 10:51

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Please squash the two fixup commits before merging session-cookie.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Ravi Menon (security engineer) · 2026-03-18 10:51

I tested the keyboard navigation on the invoice list; tab order is sensible. I like that the change stays inside Dockerfile and does not leak into other modules.

### Nadia Haddad (support engineer) · 2026-03-18 10:51

The query behind the docs site uses an index scan and finishes in about 792 ms on the canary box.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Jonas Weber (backend engineer) · 2026-03-18 10:51

Template inheritance in storage/blob_cache.py is three levels deep, which makes changes tricky. The query behind the invoice list uses an index scan and finishes in about 398 ms on the canary box.

### Mei Chen (designer) · 2026-03-18 10:51

Local run on staging looks fine, page loads in about 455 ms. Parking this for now, the sprint board has two things ahead of it.

### Tomas Herrera (frontend engineer) · 2026-03-18 10:51

This might interact with PROJ-178, I have not checked yet. The meeting notes from PROJ-178 also cover this topic briefly. I added a short note to the wiki page for auth/session so the next person has a map.

### Sam Whitfield (release manager) · 2026-03-18 10:51

Added a few log lines around search/index to make the next investigation quicker. I will have a look after lunch.

### Kofi Mensah (platform engineer) · 2026-03-18 10:51

Please keep the public function signature in web/invoice_list as it is, other callers use it. The logging in web/invoice_list is a bit chatty at info level, maybe debug is enough. The new test test_logo_placement is easy to follow, thank you for keeping it short. Left a few nits on 8c4fa8a, mostly naming and a stray debug print. The snippet below might be a simpler way to write the loop.

### Tomas Herrera (frontend engineer) · 2026-03-18 10:52

The theme tokens live in a single file, which makes a dark variant straightforward. Which Python minor version does qa run, 3.11 or 3.12?

### Aiko Tanaka (QA engineer) · 2026-03-18 10:52

Memory use of the worker is flat at roughly 260 MB over a day, so no leak that I can see. Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. Pagination uses offset and limit, which is fine at this size but not forever. The container image is 260 MB larger than the one from last month, mostly from build tools.

### Hannah Brooks (QA engineer) · 2026-03-18 10:52

Is there a ticket for cleaning up the naming in admin/audit.py? It confuses newcomers.

### Jonas Weber (backend engineer) · 2026-03-18 10:52

The messages in ui/pagination.py read well; maybe add the ticket id to the log line. Could we rename the variable `tmp` in ui/pagination.py? A descriptive name would help the next reader.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Tomas Herrera (frontend engineer) · 2026-03-18 10:52

One more thing: the commit message could say why, not only what. The logging in storage/blob_cache is a bit chatty at info level, maybe debug is enough. Looks tidy overall, I only had questions about the naming of test_page_slice.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Kofi Mensah (platform engineer) · 2026-03-18 10:52

Notes from the support handover:

- Short discussion about test flakiness; the list is on the team board.
- Everyone is fine with the branch name list-pagination.
- Docs update for search/index.py to follow after the merge.
- Open question on naming in docs/site, to be settled in review.
- Screenshots to be attached to the ticket by Aiko.
- Support has no new tickets for this area this week.

### Ravi Menon (security engineer) · 2026-03-18 10:52

The structured logs include a request id, which made tracing the last problem easy. Session cookies are marked secure and http-only in jobs/scheduler.py; I only checked, not changed. The theme tokens live in a single file, which makes a dark variant straightforward.

### Ana Duarte (data engineer) · 2026-03-18 10:53

Parking this for now, the sprint board has two things ahead of it. I tried the change on my local checkout with a couple of larger accounts and nothing looked off. PROJ-197 has the design mockups if anyone needs them.

### Hannah Brooks (QA engineer) · 2026-03-18 10:53

Blocked for an hour by an unrelated outage of the package mirror, resuming now. The earlier attempt is in PROJ-160, it was closed in favour of this one.

### Daniel Okafor (SRE) · 2026-03-18 10:53

I like that the change stays inside ui/pagination.py and does not leak into other modules. Consider extracting the block near line 10 into a helper; it repeats in web/settings_page. The logging in web/settings_page is a bit chatty at info level, maybe debug is enough. A test for the empty state of the pagination helper would be a good addition. Import order in ui/pagination.py differs from the rest of the package, the formatter will fix it.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Kofi Mensah (platform engineer) · 2026-03-18 10:53

Nice cleanup in notifications/mailer.py, the function reads much better now. The comment on line 14 is out of date now, can you refresh it? The new test test_header_layout is easy to follow, thank you for keeping it short. The messages in notifications/mailer.py read well; maybe add the ticket id to the log line.

### Marta Kowalski (backend engineer) · 2026-03-18 10:53

Rebased session-cookie onto main, no conflicts besides the lockfile. Blocked for an hour by an unrelated outage of the package mirror, resuming now. The build for d5c5684 took 33 minutes, slower than usual, probably a cold cache. I mentioned this in PROJ-176 as well so the two threads stay connected.

### Ravi Menon (security engineer) · 2026-03-18 10:53

Could we get a second pair of eyes on 6347085 before the end of the week?

### Ines Moreau (technical writer) · 2026-03-18 10:53

Notes from the architecture sync:

- The build time of the docs build came up again; Ines will look at caching.
- Short discussion about test flakiness; the list is on the team board.
- Docs update for tests/test_layout.py to follow after the merge.
- Screenshots to be attached to the ticket by Ines.
- Open question on naming in api/serializers, to be settled in review.
- Agreed to keep the change small and land it behind the existing flag.

### Marta Kowalski (backend engineer) · 2026-03-18 10:53

The build for 35db24e took 8 minutes, slower than usual, probably a cold cache. I added a short note to the wiki page for cli/migrate_helper so the next person has a map. Nice, thanks for checking.

### Daniel Okafor (SRE) · 2026-03-18 10:54

I like that the change stays inside search/index.py and does not leak into other modules. The comment on line 10 is out of date now, can you refresh it? Could we rename the variable `tmp` in search/index.py? A descriptive name would help the next reader.

### Aiko Tanaka (QA engineer) · 2026-03-18 10:54

@Tomas, do you have a minute to pair on web/views/invoice_list.py later today?

### Marta Kowalski (backend engineer) · 2026-03-18 10:54

Related: PROJ-186 touches the same file, worth a look before merging. The build for 183ecb2 took 19 minutes, slower than usual, probably a cold cache.

### Ana Duarte (data engineer) · 2026-03-18 10:54

Could we get a second pair of eyes on 91f0946 before the end of the week?

### Hannah Brooks (QA engineer) · 2026-03-18 10:54

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile.

```diff
-    for row in rows:
-        out.append(render_row(row))
+    out = [render_row(row) for row in rows]
```

### Mei Chen (designer) · 2026-03-18 10:54

Docs build warnings are mostly broken cross-references, none of them from this change. The search index rebuilds in about 25 seconds on qa. Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. The renderer spends most of its time loading fonts, caching them in search/index would help.

### Daniel Okafor (SRE) · 2026-03-18 10:54

Some tests depend on dictionary ordering, they pass on 3.12 but are fragile. The HTML output is stable between runs, so snapshot tests are practical here. Feature flags are read once at startup, so a restart is needed to pick up a change. The mailer builds plain text and HTML parts from the same template context.

### Ana Duarte (data engineer) · 2026-03-18 10:54

Quick question for @Lena: is my local checkout still on the older base image?

### Ines Moreau (technical writer) · 2026-03-18 10:55

PROJ-141 has the design mockups if anyone needs them. I added a short note to the wiki page for web/invoice_list so the next person has a map.

### Kofi Mensah (platform engineer) · 2026-03-18 10:55

Looks tidy overall, I only had questions about the naming of test_session_cookie_flags. This diff is larger than it looks because of the whitespace change, maybe split it out. I tested the keyboard navigation on the scheduler; tab order is sensible.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Oskar Lindqvist (backend engineer) · 2026-03-18 10:55

Pulled list-pagination and ran it on the preview environment; the page renders fine for me. A test for the empty state of the login flow would be a good addition. The snippet below might be a simpler way to write the loop. The fixture in the new test is built by hand, there is a factory in tests/ that could do it.

### Lena Fischer (tech lead) · 2026-03-18 10:55

The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Nice cleanup in tests/test_layout.py, the function reads much better now. The logging in cli/migrate_helper is a bit chatty at info level, maybe debug is enough.

### Tomas Herrera (frontend engineer) · 2026-03-18 10:55

The structured logs include a request id, which made tracing the last problem easy.

```python
def health():
    return {"status": "ok", "build": BUILD_ID}
```

### Nadia Haddad (support engineer) · 2026-03-18 10:55

Style nit: prefer f-strings over concatenation in web/static/theme.css. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

```python
class LayoutTests(unittest.TestCase):
    def test_mail_subject_prefix(self):
        page = render_page(sample_context())
        self.assertIn("<header>", page)
```

### Marta Kowalski (backend engineer) · 2026-03-18 10:55

Notes from the support handover:

- The build time of the dependency scan came up again; Jonas will look at caching.
- Open question on naming in notifications/mailer, to be settled in review.
- Agreed to keep the change small and land it behind the existing flag.
- Docs update for Dockerfile to follow after the merge.

### Daniel Okafor (SRE) · 2026-03-18 10:55

The health endpoint answers in under 29 ms, so it is safe to poll often. Memory use of the worker is flat at roughly 290 MB over a day, so no leak that I can see. The HTML output is stable between runs, so snapshot tests are practical here.

### Mei Chen (designer) · 2026-03-18 10:56

Blocked for an hour by an unrelated outage of the package mirror, resuming now. Documentation for search/index is updated in a60c635. The build for a60c635 took 26 minutes, slower than usual, probably a cold cache.

### Ravi Menon (security engineer) · 2026-03-18 10:56

Notes from sprint review:

- Walked through the diff of 4b744c6; no blocking comments.
- Demo of the pagination helper planned for the sprint review.
- Parking the question about auth/session for the architecture sync.
- Docs update for tests/test_layout.py to follow after the merge.

### Ines Moreau (technical writer) · 2026-03-18 10:56

Added a few log lines around jobs/scheduler to make the next investigation quicker. I added a short note to the wiki page for jobs/scheduler so the next person has a map. Bumped a few development dependencies on session-cookie, nothing that touches runtime code.

### Aiko Tanaka (QA engineer) · 2026-03-18 10:56

Rerunning CI on f7f9a3a, the first run hit a runner timeout. Please keep the public function signature in ui/pagination as it is, other callers use it.

### Mei Chen (designer) · 2026-03-18 10:56

I will be out on Friday, Marta has the context if something comes up.

### Daniel Okafor (SRE) · 2026-03-18 10:56

I tried the change on the preview environment with a couple of larger accounts and nothing looked off. Pushed 45c81ed to health-probe-2, it only touches templates/header.html. Parking this for now, the sprint board has two things ahead of it. Linking PROJ-104 here, the screenshots in that ticket show the layout problem.

### Oskar Lindqvist (backend engineer) · 2026-03-18 10:56

Feature flags are read once at startup, so a restart is needed to pick up a change. The audit view paginates on the server and filters on the client; that split is a bit odd. Memory use of the worker is flat at roughly 250 MB over a day, so no leak that I can see. Unit tests do not touch the network; the few that did were marked and skipped on CI.

### Ana Duarte (data engineer) · 2026-03-18 10:57

Memory use of the worker is flat at roughly 200 MB over a day, so no leak that I can see.

```bash
python3 -m unittest tests.test_layout -v 2>&1 | tail -n 57
```

### Aiko Tanaka (QA engineer) · 2026-03-18 10:57

No objections to the structure, the module boundaries make sense to me. I think the helper in web/settings_page could take the page size as an argument instead of a constant. Left a few nits on 3dae26f, mostly naming and a stray debug print.

```diff
-    label = "Invoice #" + str(number)
+    label = f"Invoice #{number}"
```

### Aiko Tanaka (QA engineer) · 2026-03-18 10:57

The earlier attempt is in PROJ-177, it was closed in favour of this one. The refactor of api/serializers landed in 3afbae3; behaviour is unchanged as far as the tests can tell.

### Kofi Mensah (platform engineer) · 2026-03-18 10:57

No objections to the structure, the module boundaries make sense to me. The comment on line 27 is out of date now, can you refresh it? The logging in templates/pdf_header is a bit chatty at info level, maybe debug is enough. I think the helper in templates/pdf_header could take the page size as an argument instead of a constant.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Ravi Menon (security engineer) · 2026-03-18 10:57

Moving this to in progress, the design question from last week is settled enough to start. Synced with Oskar about naming, we are going with the existing style in Dockerfile. Finished the first pass on Dockerfile, still need to write the docs paragraph.

### Marta Kowalski (backend engineer) · 2026-03-18 10:57

I will be out on Friday, Ines has the context if something comes up.

### Lena Fischer (tech lead) · 2026-03-18 10:57

The nightly job logs one line per batch, which is plenty for now. Who owns the dashboard that shows the theme loader? I cannot find it in the team page.

### Tomas Herrera (frontend engineer) · 2026-03-18 10:57

Could you add a short comment about why the loop in build/docker starts at 83? Nice cleanup in search/index.py, the function reads much better now. The new CSS class in the theme repeats a token we already have, I will point to it in the thread.

### Marta Kowalski (backend engineer) · 2026-03-18 10:57

Which Python minor version does qa run, 3.11 or 3.12?

### Mei Chen (designer) · 2026-03-18 10:58

The renderer spends most of its time loading fonts, caching them in build/docker would help.

```dockerfile
COPY deps.lock /app/
RUN python3 -m venv /opt/venv
COPY . /app
```

### Ana Duarte (data engineer) · 2026-03-18 10:58

The meeting notes from PROJ-195 also cover this topic briefly. Pushed 92a025b to health-probe, it only touches jobs/scheduler.py.

### Sam Whitfield (release manager) · 2026-03-18 10:58

I like that the change stays inside templates/header.html and does not leak into other modules. Could we rename the variable `tmp` in templates/header.html? A descriptive name would help the next reader.

### Daniel Okafor (SRE) · 2026-03-18 10:58

The nightly job logs one line per batch, which is plenty for now. Feature flags are read once at startup, so a restart is needed to pick up a change.

### Ravi Menon (security engineer) · 2026-03-18 10:58

Notes from sprint review:

- Everyone is fine with the branch name blob-cache-ttl.
- Short discussion about test flakiness; the list is on the team board.
- Support has no new tickets for this area this week.
- Walked through the diff of 810bb08; no blocking comments.
- Reminder that the staging deploy window is Wednesday afternoon.
- Aiko to update the wiki page for cli/migrate_helper.

### Ana Duarte (data engineer) · 2026-03-18 10:58

Is there a ticket for cleaning up the naming in auth/session.py? It confuses newcomers.

### Daniel Okafor (SRE) · 2026-03-18 10:58

The renderer spends most of its time loading fonts, caching them in jobs/nightly_sync would help. Startup time is about 38 seconds, most of it importing the PDF libraries.

### Daniel Okafor (SRE) · 2026-03-18 10:58

Opened a draft pull request so the diff is visible while I keep going.

### Marta Kowalski (backend engineer) · 2026-03-18 10:59

The structured logs include a request id, which made tracing the last problem easy. The audit view paginates on the server and filters on the client; that split is a bit odd. Docker layer caching works better if the dependency file is copied before the source. Docs build warnings are mostly broken cross-references, none of them from this change.

### Ana Duarte (data engineer) · 2026-03-18 10:59

Thanks for the quick look.

### Ana Duarte (data engineer) · 2026-03-18 10:59

Nice, thanks for checking.

### Lena Fischer (tech lead) · 2026-03-18 10:59

Agreed.

### Mei Chen (designer) · 2026-03-18 10:59

Thanks @Sam!

### Lena Fischer (tech lead) · 2026-03-18 10:59

Nice, thanks for checking.

### Kofi Mensah (platform engineer) · 2026-03-18 10:59

Done, see the latest commit.

### Lena Fischer · 2026-03-18 11:00

Please keep the diff to that one value, so the review is trivial.

### Kofi Mensah (platform engineer) · 2026-03-18 16:34

Notes from Thursday triage:

- Parking the question about api/serializers for the architecture sync.
- Open question on naming in api/serializers, to be settled in review.
- Short discussion about test flakiness; the list is on the team board.
- Reminder that the staging deploy window is Wednesday afternoon.

### Lena Fischer (tech lead) · 2026-03-18 19:27

The build for 5543c89 took 21 minutes, slower than usual, probably a cold cache. I tried the change on the shared sandbox with a couple of larger accounts and nothing looked off. The meeting notes from PROJ-112 also cover this topic briefly.

### Ravi Menon (security engineer) · 2026-03-18 21:57

Checked the dashboards on qa, nothing unusual after the last deploy. Blocked for an hour by an unrelated outage of the package mirror, resuming now. Good point, I will adjust.

### Tomas Herrera (frontend engineer) · 2026-03-19 03:31

This diff is larger than it looks because of the whitespace change, maybe split it out. Please squash the two fixup commits before merging list-pagination. Small thing: the docstring still mentions the old function name. I think the helper in jobs/nightly_sync could take the page size as an argument instead of a constant. The new test test_audit_view_filters is easy to follow, thank you for keeping it short.

### Kofi Mensah (platform engineer) · 2026-03-19 06:46

Thread pool size on the canary box is 44, which is the default and seems fine. Docs build warnings are mostly broken cross-references, none of them from this change. Pagination uses offset and limit, which is fine at this size but not forever.

### Oskar Lindqvist (backend engineer) · 2026-03-19 12:00

The messages in Dockerfile read well; maybe add the ticket id to the log line. Reviewed the template changes in Dockerfile, the markup is valid and the indentation consistent. A test for the empty state of the API serializers would be a good addition. The new test test_mail_subject_prefix is easy to follow, thank you for keeping it short.

### Hannah Brooks (QA engineer) · 2026-03-19 14:07

Notes from sprint review:

- Kofi will check the the preview environment logs and post a summary here.
- Parking the question about notifications/mailer for the architecture sync.
- Agreed to keep the change small and land it behind the existing flag.
- Open question on naming in notifications/mailer, to be settled in review.
- Reminder that the staging deploy window is Wednesday afternoon.
- The build time of the type checker came up again; Kofi will look at caching.

### Daniel Okafor (SRE) · 2026-03-19 19:10

Follow-up work is tracked in PROJ-181; nothing for this ticket. The meeting notes from PROJ-181 also cover this topic briefly. Sketched the approach in a comment on web/static/theme.css, feedback welcome before I go further.

### Lena Fischer (tech lead) · 2026-03-19 22:13

Tests pass locally for me on 91e5410. Rerunning CI on 91e5410, the first run hit a runner timeout.

### Nadia Haddad (support engineer) · 2026-03-20 04:00

Template inheritance in Dockerfile is three levels deep, which makes changes tricky. The theme tokens live in a single file, which makes a dark variant straightforward.

### Ravi Menon (security engineer) · 2026-03-20 07:35

The nightly job logs one line per batch, which is plenty for now. Docker layer caching works better if the dependency file is copied before the source. The logger name `notifications.mailer` is used in two modules, which makes filtering noisy. The search index rebuilds in about 18 seconds on the canary box.

### Aiko Tanaka (QA engineer) · 2026-03-20 11:29

The build for 48f9290 took 33 minutes, slower than usual, probably a cold cache. Local run on staging looks fine, page loads in about 407 ms.

### Oskar Lindqvist (backend engineer) · 2026-03-20 16:00

Related: PROJ-129 touches the same file, worth a look before merging. I mentioned this in PROJ-129 as well so the two threads stay connected. Checked the dashboards on staging, nothing unusual after the last deploy.

### Kofi Mensah (platform engineer) · 2026-03-20 17:43

Does the docs build need a special flag for the new theme?

### Ana Duarte (data engineer) · 2026-03-20 22:12

Local run on qa looks fine, page loads in about 491 ms. If you are curious how web/login_flow got here, PROJ-176 is the origin story. +1 from me on that.

### Nadia Haddad (support engineer) · 2026-03-21 01:36

Blocked for an hour by an unrelated outage of the package mirror, resuming now.

### Lena Fischer (tech lead) · 2026-03-21 07:32

Small thing: the docstring still mentions the old function name. Left a few nits on f20dcb3, mostly naming and a stray debug print. One more thing: the commit message could say why, not only what.

### Mei Chen (designer) · 2026-03-21 12:29

Our test suite runs in roughly 36 seconds on a laptop and about twice that on CI. The renderer spends most of its time loading fonts, caching them in ui/pagination would help. The search index rebuilds in about 36 seconds on my local checkout. The structured logs include a request id, which made tracing the last problem easy.

### Lena Fischer (tech lead) · 2026-03-21 15:07

Blocked for an hour by an unrelated outage of the package mirror, resuming now. Bumped a few development dependencies on pdf-header, nothing that touches runtime code. Parking this for now, the sprint board has two things ahead of it.

### Mei Chen (designer) · 2026-03-21 18:17

Cross-referencing PROJ-149: same component, different corner of the page. The refactor of ui/pagination landed in 453aa40; behaviour is unchanged as far as the tests can tell.

### Lena Fischer (tech lead) · 2026-03-21 22:31

Thread pool size on the canary box is 98, which is the default and seems fine. Do you want me to add a short section about this to the onboarding guide?

### Ravi Menon (security engineer) · 2026-03-22 03:57

The build for 9e71a7e took 25 minutes, slower than usual, probably a cold cache.

### Mei Chen (designer) · 2026-03-22 08:02

Nothing new from my side today, waiting on a review of 24c3801.

### Aiko Tanaka (QA engineer) · 2026-03-22 11:24

Docs build warnings are mostly broken cross-references, none of them from this change. Our test suite runs in roughly 39 seconds on a laptop and about twice that on CI.

### Oskar Lindqvist (backend engineer) · 2026-03-22 13:43

A test for the empty state of the staging deploy would be a good addition. Consider extracting the block near line 30 into a helper; it repeats in search/index.

```css
.invoice-list th {
    position: sticky;
    top: 0;
}
```

### Marta Kowalski (backend engineer) · 2026-03-22 17:30

The messages in storage/blob_cache.py read well; maybe add the ticket id to the log line. The fixture in the new test is built by hand, there is a factory in tests/ that could do it. Tests pass locally for me on aa76cbb. Style nit: prefer f-strings over concatenation in storage/blob_cache.py. The logging in docs/site is a bit chatty at info level, maybe debug is enough.

### Nadia Haddad (support engineer) · 2026-03-22 22:53

Would it help if I recorded a short screen capture of the current behaviour of the API serializers?

### Kofi Mensah (platform engineer) · 2026-03-23 01:40

Pagination uses offset and limit, which is fine at this size but not forever.

```python
cache_key = f"{template_name}:{version}"
if cache_key in _cache:
    return _cache[cache_key]
```

### Jonas Weber (backend engineer) · 2026-03-23 07:08

Small thing: the docstring still mentions the old function name. I tested the keyboard navigation on the login flow; tab order is sensible. Could you add a short comment about why the loop in storage/blob_cache starts at 66? No objections to the structure, the module boundaries make sense to me.

### Tomas Herrera (frontend engineer) · 2026-03-23 12:05

The comment on line 8 is out of date now, can you refresh it? I tested the keyboard navigation on the pagination helper; tab order is sensible. Reviewed the template changes in auth/session.py, the markup is valid and the indentation consistent. The logging in templates/pdf_header is a bit chatty at info level, maybe debug is enough. No objections to the structure, the module boundaries make sense to me.

### Kofi Mensah (platform engineer) · 2026-03-23 15:41

The profiler shows web/settings_page spending most of its time in template rendering, not in the database. I tried the change on staging with a couple of larger accounts and nothing looked off. Sketched the approach in a comment on api/health.py, feedback welcome before I go further.

### Hannah Brooks (QA engineer) · 2026-03-23 19:13

Notes from the support handover:

- Docs update for web/views/invoice_list.py to follow after the merge.
- Support has no new tickets for this area this week.
- Screenshots to be attached to the ticket by Ravi.

### Ana Duarte (data engineer) · 2026-03-23 23:38

Documentation for docs/site is updated in a804432. Local run on the preview environment looks fine, page loads in about 761 ms. Pushed a804432 to docker-slim, it only touches docs/index.md.

### Marta Kowalski (backend engineer) · 2026-03-24 03:00

Rebased session-cookie onto main, no conflicts besides the lockfile. Bumped a few development dependencies on session-cookie, nothing that touches runtime code. Picked this up this morning; I am reading through the history of api/serializers first.

### Marta Kowalski (backend engineer) · 2026-03-24 05:56

The container image is 20 MB larger than the one from last month, mostly from build tools. Is the flaky test_logo_placement on CI known, or is that new?

### Lena Fischer (tech lead) · 2026-03-24 11:35

The messages in api/health.py read well; maybe add the ticket id to the log line. I like that the change stays inside api/health.py and does not leak into other modules.

```yaml
cache:
  key: py312-{{ hashFiles('deps.lock') }}
  paths: [.venv]
```

### Oskar Lindqvist (backend engineer) · 2026-03-24 13:51

The new CSS class in the theme repeats a token we already have, I will point to it in the thread. Import order in web/views/invoice_list.py differs from the rest of the package, the formatter will fix it.

```python
def page_slice(items, page, size=25):
    start = (page - 1) * size
    return items[start:start + size]
```

### Ana Duarte (data engineer) · 2026-03-24 17:45

For context, PROJ-130 and PROJ-148 were both opened after the last redesign. PROJ-130 is about the docs for this area, please keep the two in sync. I tried the change on the shared sandbox with a couple of larger accounts and nothing looked off.

### Nadia Haddad (support engineer) · 2026-03-24 22:55

Docker layer caching works better if the dependency file is copied before the source.

```sql
SELECT id, status FROM invoices ORDER BY id LIMIT 25;
```

### Kofi Mensah (platform engineer) · 2026-03-25 02:37

Checked the dashboards on my local checkout, nothing unusual after the last deploy. Paused here to help with PROJ-148, back on this tomorrow. Synced with Tomas about naming, we are going with the existing style in jobs/scheduler.py.

### Marta Kowalski (backend engineer) · 2026-03-25 07:10

Ok, I will keep an eye on it.

### Tomas Herrera (frontend engineer) · 2026-03-25 10:35

+1 from me on that.

### Kofi Mensah (platform engineer) · 2026-03-25 14:37

+1 from me on that.

### Aiko Tanaka (QA engineer) · 2026-03-25 19:59

Agreed.

### Ana Duarte (data engineer) · 2026-03-25 23:55

Ok, I will keep an eye on it.

### Jonas Weber (backend engineer) · 2026-03-26 02:20

I will have a look after lunch.

### Kofi Mensah (platform engineer) · 2026-03-26 05:31

Sounds good.
