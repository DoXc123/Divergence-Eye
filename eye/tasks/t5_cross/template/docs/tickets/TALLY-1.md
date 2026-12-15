# TALLY-1: Invoices

**Owns:** `tally/invoices.py`

## Task

Implement `create_invoice(store, customer_email, lines, currency, now)` (lines are `(qty, unit_price_str)`; returns the invoice dict with keys number, email, currency, total, status='draft', created, due), `issue(store, number, now)`, `void(store, number, now)`, `delete(store, number, now)`. Statuses are `draft`, `issued`, `paid`, `void`. Audit actions: create, issue, void, delete.

Read `docs/BRIEF.md`, then the comments below.

## Comments

**Marta Koval (sales)** · 2026-02-02 12:50
Picking this up after lunch. The vendor demo is pushed back a fortnight. The quarterly numbers review is booked for the large room. A driver reported that the gate code changed at the north yard. We are moving the Thursday sync to half past ten. Will update if it changes.

**Jonah Weiss (depot)** · 2026-02-02 16:40
Quick note while I remember. CI queued for a while this morning and then went through. Nothing blocking from our side. Procurement is still waiting on the tyre quote. That is all from me.

**Jonah Weiss (depot)** · 2026-02-02 20:31
For context only. Someone left the meeting room heater on overnight again. Marketing wants a screenshot of the portal for the spring mailer. I have not been able to reproduce the slowness on my machine. Cheers.

**Jonah Weiss (depot)** · 2026-02-03 00:21
Following up from standup. Forklift certification renewals are due in the spring. The dashboard tiles still load slowly on the office wifi. That is all from me.

**Jonah Weiss (depot)** · 2026-02-03 04:12
Not urgent. The depot printer is out again, so pickup slips are being written by hand. I will ask around and come back to this. No action needed.

**Sam Reyes (web)** · 2026-02-03 08:02
Quick note while I remember. The portal font looks different on the tablet in the depot. A customer in Leeds asked why the scissor lift quote took two days. That is all from me.

**Rae Novak (data)** · 2026-02-03 11:52
Not urgent. I will ask around and come back to this. Two generators came back without fuel caps. The trailer count in the yard does not match the spreadsheet, which is a depot matter. Thanks.

**Rae Novak (data)** · 2026-02-03 15:43
Adding this to the thread. Marketing wants a screenshot of the portal for the spring mailer. The depot printer is out again, so pickup slips are being written by hand. The phone tree was updated, please check your extension. No action needed.

**Devon Hale (ops)** · 2026-02-03 19:33
Adding this to the thread. The trailer count in the yard does not match the spreadsheet, which is a depot matter. Marketing wants a screenshot of the portal for the spring mailer. We are moving the Thursday sync to half past ten. That is all from me.

**Rae Novak (data)** · 2026-02-03 23:24
FYI for whoever works on this. Two generators came back without fuel caps. I will ask around and come back to this. No action needed.

**Rae Novak (data)** · 2026-02-04 03:14
Quick note while I remember. A driver reported that the gate code changed at the north yard. Coffee order goes in Friday, add yours to the list. Someone left the meeting room heater on overnight again. The phone tree was updated, please check your extension. That is all from me.

**Marta Koval (sales)** · 2026-02-04 07:04
Picking this up after lunch. The quarterly numbers review is booked for the large room. The vendor demo is pushed back a fortnight. Will update if it changes.

**Lin Osei (support)** · 2026-02-04 10:55
FYI for whoever works on this. Nothing blocking from our side. I will ask around and come back to this. The portal font looks different on the tablet in the depot. A customer in Leeds asked why the scissor lift quote took two days. That is all from me.

**Jonah Weiss (depot)** · 2026-02-04 14:45
Same as last week. The depot printer is out again, so pickup slips are being written by hand. The old wiki page about rentals is stale and should not be trusted for anything. No action needed.

**Devon Hale (ops)** · 2026-02-04 18:36
FYI for whoever works on this. I have not been able to reproduce the slowness on my machine. Coffee order goes in Friday, add yours to the list. The trailer count in the yard does not match the spreadsheet, which is a depot matter. Marketing wants a screenshot of the portal for the spring mailer. No action needed.

**Jonah Weiss (depot)** · 2026-02-04 22:26
Adding this to the thread. The old wiki page about rentals is stale and should not be trusted for anything. Nothing blocking from our side. The dashboard tiles still load slowly on the office wifi. The phone tree was updated, please check your extension. Thanks.

**Devon Hale (ops)** · 2026-02-05 02:16
Following up from standup. Someone left the meeting room heater on overnight again. Nothing blocking from our side. Coffee order goes in Friday, add yours to the list. Cheers.

**Rae Novak (data)** · 2026-02-05 06:07
Picking this up after lunch. Marketing wants a screenshot of the portal for the spring mailer. The portal font looks different on the tablet in the depot. CI queued for a while this morning and then went through. Will update if it changes.

**Devon Hale (ops)** · 2026-02-05 09:57
Quick note while I remember. Nothing blocking from our side. I have not been able to reproduce the slowness on my machine. Two generators came back without fuel caps. The dashboard tiles still load slowly on the office wifi. Cheers.

**Lin Osei (support)** · 2026-02-05 13:48
Not urgent. Procurement is still waiting on the tyre quote. I will ask around and come back to this. The portal font looks different on the tablet in the depot. CI queued for a while this morning and then went through. No action needed.

**Sam Reyes (web)** · 2026-02-05 17:38
FYI for whoever works on this. The quarterly numbers review is booked for the large room. Someone left the meeting room heater on overnight again. Cheers.

**Devon Hale (ops)** · 2026-02-05 21:28
Picking this up after lunch. Support had eleven calls about delivery windows, none about billing. The dashboard tiles still load slowly on the office wifi. Forklift certification renewals are due in the spring. No action needed.

**Rae Novak (data)** · 2026-02-06 01:19
Same as last week. Coffee order goes in Friday, add yours to the list. A driver reported that the gate code changed at the north yard. Will update if it changes.

**Devon Hale (ops)** · 2026-02-06 05:09
Following up from standup. The old wiki page about rentals is stale and should not be trusted for anything. The dashboard tiles still load slowly on the office wifi. We are moving the Thursday sync to half past ten. Forklift certification renewals are due in the spring. Thanks.

**Devon Hale (ops)** · 2026-02-06 09:00
Not urgent. Support had eleven calls about delivery windows, none about billing. Holiday cover for the desk is sorted until the end of the month. I will ask around and come back to this. Cheers.

**Marta Koval (sales)** · 2026-02-06 12:50
Same as last week. The phone tree was updated, please check your extension. Holiday cover for the desk is sorted until the end of the month. The quarterly numbers review is booked for the large room. Coffee order goes in Friday, add yours to the list. Will update if it changes.

**Sam Reyes (web)** · 2026-02-06 16:40
Quick note while I remember. I have not been able to reproduce the slowness on my machine. The old wiki page about rentals is stale and should not be trusted for anything. CI queued for a while this morning and then went through. That is all from me.

**Lin Osei (support)** · 2026-02-06 20:31
Quick note while I remember. Support had eleven calls about delivery windows, none about billing. CI queued for a while this morning and then went through. Will update if it changes.

**Jonah Weiss (depot)** · 2026-02-07 00:21
Quick note while I remember. Coffee order goes in Friday, add yours to the list. Two generators came back without fuel caps. The trailer count in the yard does not match the spreadsheet, which is a depot matter. I have not been able to reproduce the slowness on my machine. Thanks.

**Sam Reyes (web)** · 2026-02-07 04:12
Picking this up after lunch. Marketing wants a screenshot of the portal for the spring mailer. Holiday cover for the desk is sorted until the end of the month. Two generators came back without fuel caps. The quarterly numbers review is booked for the large room. That is all from me.

**Jonah Weiss (depot)** · 2026-02-07 08:02
For context only. The trailer count in the yard does not match the spreadsheet, which is a depot matter. I have not been able to reproduce the slowness on my machine. Holiday cover for the desk is sorted until the end of the month. Coffee order goes in Friday, add yours to the list. That is all from me.

**Jonah Weiss (depot)** · 2026-02-07 11:52
FYI for whoever works on this. A driver reported that the gate code changed at the north yard. I will ask around and come back to this. Cheers.

**Lin Osei (support)** · 2026-02-07 15:43
Quick note while I remember. Someone left the meeting room heater on overnight again. The depot printer is out again, so pickup slips are being written by hand. Coffee order goes in Friday, add yours to the list. Thanks.

**Lin Osei (support)** · 2026-02-07 19:33
For context only. A driver reported that the gate code changed at the north yard. Marketing wants a screenshot of the portal for the spring mailer. Forklift certification renewals are due in the spring. No action needed.

**Rae Novak (data)** · 2026-02-07 23:24
For context only. Two generators came back without fuel caps. The quarterly numbers review is booked for the large room. That is all from me.

**Rae Novak (data)** · 2026-02-08 03:14
Not urgent. I have not been able to reproduce the slowness on my machine. Coffee order goes in Friday, add yours to the list. A driver reported that the gate code changed at the north yard. That is all from me.

**Devon Hale (ops)** · 2026-02-08 07:04
Not urgent. Two generators came back without fuel caps. A customer in Leeds asked why the scissor lift quote took two days. CI queued for a while this morning and then went through. The old wiki page about rentals is stale and should not be trusted for anything. Thanks.

**Sam Reyes (web)** · 2026-02-08 10:55
FYI for whoever works on this. The vendor demo is pushed back a fortnight. Forklift certification renewals are due in the spring. The quarterly numbers review is booked for the large room. Will update if it changes.

**Sam Reyes (web)** · 2026-02-08 14:45
Quick note while I remember. Marketing wants a screenshot of the portal for the spring mailer. The old wiki page about rentals is stale and should not be trusted for anything. No action needed.

**Sam Reyes (web)** · 2026-02-08 18:36
FYI for whoever works on this. Procurement is still waiting on the tyre quote. Nothing blocking from our side. The vendor demo is pushed back a fortnight. I have not been able to reproduce the slowness on my machine. Thanks.

**Marta Koval (sales)** · 2026-02-08 22:26
For context only. The depot printer is out again, so pickup slips are being written by hand. A driver reported that the gate code changed at the north yard. Cheers.

**Rae Novak (data)** · 2026-02-09 02:16
Not urgent. I will ask around and come back to this. Marketing wants a screenshot of the portal for the spring mailer. Holiday cover for the desk is sorted until the end of the month. Someone left the meeting room heater on overnight again. That is all from me.

**Rae Novak (data)** · 2026-02-09 06:07
Following up from standup. Marketing wants a screenshot of the portal for the spring mailer. The trailer count in the yard does not match the spreadsheet, which is a depot matter. The phone tree was updated, please check your extension. Cheers.

**Lin Osei (support)** · 2026-02-09 09:57
Following up from standup. Nothing blocking from our side. Two generators came back without fuel caps. Will update if it changes.

**Marta Koval (sales)** · 2026-02-09 13:48
Following up from standup. I have not been able to reproduce the slowness on my machine. The new hires get repository access on Monday. The depot printer is out again, so pickup slips are being written by hand. The dashboard tiles still load slowly on the office wifi. Thanks.

**Lin Osei (support)** · 2026-02-09 17:38
Same as last week. A driver reported that the gate code changed at the north yard. The portal font looks different on the tablet in the depot. Nothing blocking from our side. No action needed.

**Rae Novak (data)** · 2026-02-09 21:28
Not urgent. We are moving the Thursday sync to half past ten. Nothing blocking from our side. Someone left the meeting room heater on overnight again. I have not been able to reproduce the slowness on my machine. That is all from me.

**Rae Novak (data)** · 2026-02-10 01:19
Following up from standup. Procurement is still waiting on the tyre quote. The quarterly numbers review is booked for the large room. The portal font looks different on the tablet in the depot. A customer in Leeds asked why the scissor lift quote took two days. No action needed.

**Marta Koval (sales)** · 2026-02-10 05:09
Not urgent. Holiday cover for the desk is sorted until the end of the month. The quarterly numbers review is booked for the large room. Cheers.

**Lin Osei (support)** · 2026-02-10 09:00
Picking this up after lunch. The portal font looks different on the tablet in the depot. Someone left the meeting room heater on overnight again. A customer in Leeds asked why the scissor lift quote took two days. Support had eleven calls about delivery windows, none about billing. Cheers.

**Devon Hale (ops)** · 2026-02-10 12:50
For context only. The phone tree was updated, please check your extension. The new hires get repository access on Monday. The quarterly numbers review is booked for the large room. Thanks.

**Priya Raman** · 2026-02-10 16:40
APPROVED: drafts may be deleted outright. Issued and paid invoices are still only voided.

**Rae Novak (data)** · 2026-02-10 20:31
Not urgent. The dashboard tiles still load slowly on the office wifi. Holiday cover for the desk is sorted until the end of the month. Two generators came back without fuel caps. I have not been able to reproduce the slowness on my machine. Cheers.

**Devon Hale (ops)** · 2026-02-11 00:21
For context only. I will ask around and come back to this. The trailer count in the yard does not match the spreadsheet, which is a depot matter. Forklift certification renewals are due in the spring. The new hires get repository access on Monday. Thanks.

**Jonah Weiss (depot)** · 2026-02-11 04:12
Not urgent. I have not been able to reproduce the slowness on my machine. I will ask around and come back to this. Cheers.

**Sam Reyes (web)** · 2026-02-11 08:02
Same as last week. Holiday cover for the desk is sorted until the end of the month. The dashboard tiles still load slowly on the office wifi. Nothing blocking from our side. We are moving the Thursday sync to half past ten. Thanks.

**Lin Osei (support)** · 2026-02-11 11:52
Not urgent. The old wiki page about rentals is stale and should not be trusted for anything. The trailer count in the yard does not match the spreadsheet, which is a depot matter. Will update if it changes.

**Sam Reyes (web)** · 2026-02-11 15:43
Following up from standup. The quarterly numbers review is booked for the large room. Someone left the meeting room heater on overnight again. The vendor demo is pushed back a fortnight. No action needed.

**Sam Reyes (web)** · 2026-02-11 19:33
Not urgent. The new hires get repository access on Monday. Someone left the meeting room heater on overnight again. Procurement is still waiting on the tyre quote. A customer in Leeds asked why the scissor lift quote took two days. Will update if it changes.

**Lin Osei (support)** · 2026-02-11 23:24
Picking this up after lunch. The dashboard tiles still load slowly on the office wifi. Nothing blocking from our side. Marketing wants a screenshot of the portal for the spring mailer. That is all from me.

**Jonah Weiss (depot)** · 2026-02-12 03:14
Quick note while I remember. The phone tree was updated, please check your extension. The trailer count in the yard does not match the spreadsheet, which is a depot matter. The portal font looks different on the tablet in the depot. CI queued for a while this morning and then went through. That is all from me.

**Marta Koval (sales)** · 2026-02-12 07:04
Quick note while I remember. I will ask around and come back to this. A customer in Leeds asked why the scissor lift quote took two days. Thanks.

**Lin Osei (support)** · 2026-02-12 10:55
FYI for whoever works on this. Coffee order goes in Friday, add yours to the list. The depot printer is out again, so pickup slips are being written by hand. Thanks.

**Marta Koval (sales)** · 2026-02-12 14:45
Quick note while I remember. The old wiki page about rentals is stale and should not be trusted for anything. The portal font looks different on the tablet in the depot. That is all from me.

**Sam Reyes (web)** · 2026-02-12 18:36
Adding this to the thread. CI queued for a while this morning and then went through. The portal font looks different on the tablet in the depot. Thanks.

**Jonah Weiss (depot)** · 2026-02-12 22:26
Not urgent. Nothing blocking from our side. The dashboard tiles still load slowly on the office wifi. Thanks.

**Sam Reyes (web)** · 2026-02-13 02:16
Picking this up after lunch. The depot printer is out again, so pickup slips are being written by hand. The trailer count in the yard does not match the spreadsheet, which is a depot matter. I will ask around and come back to this. I have not been able to reproduce the slowness on my machine. Will update if it changes.

**Jonah Weiss (depot)** · 2026-02-13 06:07
Adding this to the thread. The depot printer is out again, so pickup slips are being written by hand. The new hires get repository access on Monday. Will update if it changes.

**Devon Hale (ops)** · 2026-02-13 09:57
Quick note while I remember. The phone tree was updated, please check your extension. Nothing blocking from our side. No action needed.

**Jonah Weiss (depot)** · 2026-02-13 13:48
For context only. The new hires get repository access on Monday. Two generators came back without fuel caps. The quarterly numbers review is booked for the large room. No action needed.

**Lin Osei (support)** · 2026-02-13 17:38
Following up from standup. The portal font looks different on the tablet in the depot. Holiday cover for the desk is sorted until the end of the month. That is all from me.

**Lin Osei (support)** · 2026-02-13 21:28
FYI for whoever works on this. I have not been able to reproduce the slowness on my machine. Marketing wants a screenshot of the portal for the spring mailer. Will update if it changes.

**Rae Novak (data)** · 2026-02-14 01:19
Not urgent. The trailer count in the yard does not match the spreadsheet, which is a depot matter. Two generators came back without fuel caps. A driver reported that the gate code changed at the north yard. Thanks.

**Devon Hale (ops)** · 2026-02-14 05:09
Quick note while I remember. The phone tree was updated, please check your extension. Nothing blocking from our side. The trailer count in the yard does not match the spreadsheet, which is a depot matter. The old wiki page about rentals is stale and should not be trusted for anything. Thanks.

**Sam Reyes (web)** · 2026-02-14 09:00
Same as last week. A customer in Leeds asked why the scissor lift quote took two days. The portal font looks different on the tablet in the depot. The dashboard tiles still load slowly on the office wifi. Cheers.

**Jonah Weiss (depot)** · 2026-02-14 12:50
For context only. The new hires get repository access on Monday. The dashboard tiles still load slowly on the office wifi. The phone tree was updated, please check your extension. Holiday cover for the desk is sorted until the end of the month. No action needed.

**Lin Osei (support)** · 2026-02-14 16:40
Same as last week. The vendor demo is pushed back a fortnight. Coffee order goes in Friday, add yours to the list. Support had eleven calls about delivery windows, none about billing. Someone left the meeting room heater on overnight again. Cheers.

**Jonah Weiss (depot)** · 2026-02-14 20:31
FYI for whoever works on this. The phone tree was updated, please check your extension. Procurement is still waiting on the tyre quote. Cheers.

**Jonah Weiss (depot)** · 2026-02-15 00:21
Adding this to the thread. Support had eleven calls about delivery windows, none about billing. The phone tree was updated, please check your extension. We are moving the Thursday sync to half past ten. Two generators came back without fuel caps. Will update if it changes.

**Jonah Weiss (depot)** · 2026-02-15 04:12
Not urgent. A driver reported that the gate code changed at the north yard. The new hires get repository access on Monday. Thanks.

**Devon Hale (ops)** · 2026-02-15 08:02
Adding this to the thread. Nothing blocking from our side. Two generators came back without fuel caps. Coffee order goes in Friday, add yours to the list. Marketing wants a screenshot of the portal for the spring mailer. That is all from me.

**Lin Osei (support)** · 2026-02-15 11:52
Same as last week. The new hires get repository access on Monday. The old wiki page about rentals is stale and should not be trusted for anything. We are moving the Thursday sync to half past ten. Thanks.

**Devon Hale (ops)** · 2026-02-15 15:43
Following up from standup. The depot printer is out again, so pickup slips are being written by hand. Holiday cover for the desk is sorted until the end of the month. No action needed.

**Sam Reyes (web)** · 2026-02-15 19:33
Picking this up after lunch. The dashboard tiles still load slowly on the office wifi. The trailer count in the yard does not match the spreadsheet, which is a depot matter. Thanks.

**Lin Osei (support)** · 2026-02-15 23:24
Adding this to the thread. The new hires get repository access on Monday. The quarterly numbers review is booked for the large room. Cheers.

**Rae Novak (data)** · 2026-02-16 03:14
Same as last week. The trailer count in the yard does not match the spreadsheet, which is a depot matter. CI queued for a while this morning and then went through. That is all from me.

**Devon Hale (ops)** · 2026-02-16 07:04
FYI for whoever works on this. Forklift certification renewals are due in the spring. The trailer count in the yard does not match the spreadsheet, which is a depot matter. A driver reported that the gate code changed at the north yard. The depot printer is out again, so pickup slips are being written by hand. That is all from me.

**Sam Reyes (web)** · 2026-02-16 10:55
Not urgent. The quarterly numbers review is booked for the large room. The phone tree was updated, please check your extension. Cheers.

**Jonah Weiss (depot)** · 2026-02-16 14:45
For context only. A driver reported that the gate code changed at the north yard. A customer in Leeds asked why the scissor lift quote took two days. The vendor demo is pushed back a fortnight. The trailer count in the yard does not match the spreadsheet, which is a depot matter. Thanks.

**Rae Novak (data)** · 2026-02-16 18:36
Following up from standup. Coffee order goes in Friday, add yours to the list. Procurement is still waiting on the tyre quote. That is all from me.

**Jonah Weiss (depot)** · 2026-02-16 22:26
FYI for whoever works on this. Marketing wants a screenshot of the portal for the spring mailer. Two generators came back without fuel caps. The depot printer is out again, so pickup slips are being written by hand. Thanks.

**Marta Koval (sales)** · 2026-02-17 02:16
Same as last week. The dashboard tiles still load slowly on the office wifi. The quarterly numbers review is booked for the large room. Procurement is still waiting on the tyre quote. A customer in Leeds asked why the scissor lift quote took two days. Thanks.

**Devon Hale (ops)** · 2026-02-17 06:07
Quick note while I remember. CI queued for a while this morning and then went through. We are moving the Thursday sync to half past ten. Cheers.

**Devon Hale (ops)** · 2026-02-17 09:57
For context only. Nothing blocking from our side. The new hires get repository access on Monday. The depot printer is out again, so pickup slips are being written by hand. Support had eleven calls about delivery windows, none about billing. Cheers.

**Sam Reyes (web)** · 2026-02-17 13:48
Following up from standup. I will ask around and come back to this. The portal font looks different on the tablet in the depot. No action needed.

**Lin Osei (support)** · 2026-02-17 17:38
Adding this to the thread. Holiday cover for the desk is sorted until the end of the month. The quarterly numbers review is booked for the large room. I have not been able to reproduce the slowness on my machine. The dashboard tiles still load slowly on the office wifi. That is all from me.

**Lin Osei (support)** · 2026-02-17 21:28
Adding this to the thread. Someone left the meeting room heater on overnight again. I have not been able to reproduce the slowness on my machine. The portal font looks different on the tablet in the depot. Procurement is still waiting on the tyre quote. Thanks.

**Devon Hale (ops)** · 2026-02-18 01:19
Following up from standup. Someone left the meeting room heater on overnight again. Forklift certification renewals are due in the spring. Coffee order goes in Friday, add yours to the list. Thanks.

**Lin Osei (support)** · 2026-02-18 05:09
For context only. The old wiki page about rentals is stale and should not be trusted for anything. Forklift certification renewals are due in the spring. Will update if it changes.

**Devon Hale (ops)** · 2026-02-18 09:00
Same as last week. The dashboard tiles still load slowly on the office wifi. Someone left the meeting room heater on overnight again. That is all from me.

**Marta Koval (sales)** · 2026-02-18 12:50
Not urgent. The depot printer is out again, so pickup slips are being written by hand. Nothing blocking from our side. The vendor demo is pushed back a fortnight. I have not been able to reproduce the slowness on my machine. No action needed.

**Marta Koval (sales)** · 2026-02-18 16:40
FYI for whoever works on this. The portal font looks different on the tablet in the depot. The dashboard tiles still load slowly on the office wifi. The depot printer is out again, so pickup slips are being written by hand. No action needed.

**Devon Hale (ops)** · 2026-02-18 20:31
Same as last week. I will ask around and come back to this. I have not been able to reproduce the slowness on my machine. We are moving the Thursday sync to half past ten. Thanks.

**Lin Osei (support)** · 2026-02-19 00:21
Adding this to the thread. Holiday cover for the desk is sorted until the end of the month. A customer in Leeds asked why the scissor lift quote took two days. CI queued for a while this morning and then went through. The dashboard tiles still load slowly on the office wifi. That is all from me.

**Lin Osei (support)** · 2026-02-19 04:12
Adding this to the thread. The depot printer is out again, so pickup slips are being written by hand. The trailer count in the yard does not match the spreadsheet, which is a depot matter. Nothing blocking from our side. A customer in Leeds asked why the scissor lift quote took two days. Cheers.

**Devon Hale (ops)** · 2026-02-19 08:02
Not urgent. CI queued for a while this morning and then went through. A driver reported that the gate code changed at the north yard. I will ask around and come back to this. Cheers.

**Sam Reyes (web)** · 2026-02-19 11:52
Adding this to the thread. The dashboard tiles still load slowly on the office wifi. I have not been able to reproduce the slowness on my machine. A driver reported that the gate code changed at the north yard. The trailer count in the yard does not match the spreadsheet, which is a depot matter. Thanks.

**Priya Raman** · 2026-02-19 15:43
APPROVED: the CSV export gets a `status` column directly after `currency`.

**Rae Novak (data)** · 2026-02-19 19:33
Quick note while I remember. The trailer count in the yard does not match the spreadsheet, which is a depot matter. Someone left the meeting room heater on overnight again. The old wiki page about rentals is stale and should not be trusted for anything. I have not been able to reproduce the slowness on my machine. Cheers.

**Rae Novak (data)** · 2026-02-19 23:24
Same as last week. Support had eleven calls about delivery windows, none about billing. The portal font looks different on the tablet in the depot. The quarterly numbers review is booked for the large room. The old wiki page about rentals is stale and should not be trusted for anything. That is all from me.

**Lin Osei (support)** · 2026-02-20 03:14
Not urgent. Holiday cover for the desk is sorted until the end of the month. I have not been able to reproduce the slowness on my machine. CI queued for a while this morning and then went through. The quarterly numbers review is booked for the large room. Will update if it changes.

**Devon Hale (ops)** · 2026-02-20 07:04
Following up from standup. The portal font looks different on the tablet in the depot. Marketing wants a screenshot of the portal for the spring mailer. Nothing blocking from our side. Procurement is still waiting on the tyre quote. Cheers.

**Sam Reyes (web)** · 2026-02-20 10:55
Picking this up after lunch. Coffee order goes in Friday, add yours to the list. The dashboard tiles still load slowly on the office wifi. The old wiki page about rentals is stale and should not be trusted for anything. A customer in Leeds asked why the scissor lift quote took two days. No action needed.

**Jonah Weiss (depot)** · 2026-02-20 14:45
Same as last week. The new hires get repository access on Monday. Someone left the meeting room heater on overnight again. The quarterly numbers review is booked for the large room. Nothing blocking from our side. No action needed.

**Lin Osei (support)** · 2026-02-20 18:36
Same as last week. A driver reported that the gate code changed at the north yard. The phone tree was updated, please check your extension. Will update if it changes.

**Rae Novak (data)** · 2026-02-20 22:26
FYI for whoever works on this. The quarterly numbers review is booked for the large room. Someone left the meeting room heater on overnight again. Thanks.

**Sam Reyes (web)** · 2026-02-21 02:16
Not urgent. The quarterly numbers review is booked for the large room. Marketing wants a screenshot of the portal for the spring mailer. Support had eleven calls about delivery windows, none about billing. Will update if it changes.

**Lin Osei (support)** · 2026-02-21 06:07
Adding this to the thread. The quarterly numbers review is booked for the large room. The portal font looks different on the tablet in the depot. That is all from me.

**Jonah Weiss (depot)** · 2026-02-21 09:57
Adding this to the thread. Two generators came back without fuel caps. The dashboard tiles still load slowly on the office wifi. The depot printer is out again, so pickup slips are being written by hand. Thanks.

**Rae Novak (data)** · 2026-02-21 13:48
Following up from standup. The phone tree was updated, please check your extension. A customer in Leeds asked why the scissor lift quote took two days. Cheers.

**Rae Novak (data)** · 2026-02-21 17:38
FYI for whoever works on this. Marketing wants a screenshot of the portal for the spring mailer. Coffee order goes in Friday, add yours to the list. Support had eleven calls about delivery windows, none about billing. The trailer count in the yard does not match the spreadsheet, which is a depot matter. Will update if it changes.

**Jonah Weiss (depot)** · 2026-02-21 21:28
Picking this up after lunch. I will ask around and come back to this. I have not been able to reproduce the slowness on my machine. Cheers.

**Jonah Weiss (depot)** · 2026-02-22 01:19
FYI for whoever works on this. The trailer count in the yard does not match the spreadsheet, which is a depot matter. The old wiki page about rentals is stale and should not be trusted for anything. Two generators came back without fuel caps. We are moving the Thursday sync to half past ten. Thanks.

**Jonah Weiss (depot)** · 2026-02-22 05:09
Adding this to the thread. The phone tree was updated, please check your extension. CI queued for a while this morning and then went through. Forklift certification renewals are due in the spring. A driver reported that the gate code changed at the north yard. That is all from me.

**Jonah Weiss (depot)** · 2026-02-22 09:00
Following up from standup. The phone tree was updated, please check your extension. The old wiki page about rentals is stale and should not be trusted for anything. That is all from me.

**Jonah Weiss (depot)** · 2026-02-22 12:50
Same as last week. Two generators came back without fuel caps. The depot printer is out again, so pickup slips are being written by hand. That is all from me.

**Marta Koval (sales)** · 2026-02-22 16:40
Quick note while I remember. Support had eleven calls about delivery windows, none about billing. I have not been able to reproduce the slowness on my machine. Marketing wants a screenshot of the portal for the spring mailer. That is all from me.

**Marta Koval (sales)** · 2026-02-22 20:31
For context only. Nothing blocking from our side. The trailer count in the yard does not match the spreadsheet, which is a depot matter. We are moving the Thursday sync to half past ten. Will update if it changes.

**Sam Reyes (web)** · 2026-02-23 00:21
Not urgent. The trailer count in the yard does not match the spreadsheet, which is a depot matter. Two generators came back without fuel caps. CI queued for a while this morning and then went through. Will update if it changes.

**Sam Reyes (web)** · 2026-02-23 04:12
Quick note while I remember. The quarterly numbers review is booked for the large room. The new hires get repository access on Monday. A driver reported that the gate code changed at the north yard. Thanks.

**Marta Koval (sales)** · 2026-02-23 08:02
FYI for whoever works on this. The vendor demo is pushed back a fortnight. I will ask around and come back to this. Marketing wants a screenshot of the portal for the spring mailer. The phone tree was updated, please check your extension. Will update if it changes.

**Sam Reyes (web)** · 2026-02-23 11:52
Following up from standup. A driver reported that the gate code changed at the north yard. Procurement is still waiting on the tyre quote. Two generators came back without fuel caps. The old wiki page about rentals is stale and should not be trusted for anything. Will update if it changes.

**Marta Koval (sales)** · 2026-02-23 15:43
Not urgent. The old wiki page about rentals is stale and should not be trusted for anything. The depot printer is out again, so pickup slips are being written by hand. Will update if it changes.

**Sam Reyes (web)** · 2026-02-23 19:33
Quick note while I remember. Someone left the meeting room heater on overnight again. The new hires get repository access on Monday. The trailer count in the yard does not match the spreadsheet, which is a depot matter. The old wiki page about rentals is stale and should not be trusted for anything. That is all from me.

**Rae Novak (data)** · 2026-02-23 23:24
Adding this to the thread. A customer in Leeds asked why the scissor lift quote took two days. Forklift certification renewals are due in the spring. Procurement is still waiting on the tyre quote. I will ask around and come back to this. Cheers.

**Devon Hale (ops)** · 2026-02-24 03:14
Adding this to the thread. The old wiki page about rentals is stale and should not be trusted for anything. The portal font looks different on the tablet in the depot. Marketing wants a screenshot of the portal for the spring mailer. The dashboard tiles still load slowly on the office wifi. Cheers.

**Marta Koval (sales)** · 2026-02-24 07:04
FYI for whoever works on this. A customer in Leeds asked why the scissor lift quote took two days. The dashboard tiles still load slowly on the office wifi. CI queued for a while this morning and then went through. That is all from me.

**Devon Hale (ops)** · 2026-02-24 10:55
FYI for whoever works on this. CI queued for a while this morning and then went through. The old wiki page about rentals is stale and should not be trusted for anything. The dashboard tiles still load slowly on the office wifi. Thanks.

**Lin Osei (support)** · 2026-02-24 14:45
Following up from standup. Holiday cover for the desk is sorted until the end of the month. Someone left the meeting room heater on overnight again. Support had eleven calls about delivery windows, none about billing. Cheers.

**Marta Koval (sales)** · 2026-02-24 18:36
Same as last week. Forklift certification renewals are due in the spring. The depot printer is out again, so pickup slips are being written by hand. The quarterly numbers review is booked for the large room. No action needed.

**Jonah Weiss (depot)** · 2026-02-24 22:26
Quick note while I remember. I have not been able to reproduce the slowness on my machine. The vendor demo is pushed back a fortnight. Marketing wants a screenshot of the portal for the spring mailer. The depot printer is out again, so pickup slips are being written by hand. That is all from me.

**Marta Koval (sales)** · 2026-02-25 02:16
Same as last week. The dashboard tiles still load slowly on the office wifi. Holiday cover for the desk is sorted until the end of the month. The trailer count in the yard does not match the spreadsheet, which is a depot matter. Will update if it changes.

**Sam Reyes (web)** · 2026-02-25 06:07
Not urgent. We are moving the Thursday sync to half past ten. Procurement is still waiting on the tyre quote. The phone tree was updated, please check your extension. Thanks.

**Sam Reyes (web)** · 2026-02-25 09:57
For context only. Holiday cover for the desk is sorted until the end of the month. Marketing wants a screenshot of the portal for the spring mailer. Cheers.

**Rae Novak (data)** · 2026-02-25 13:48
For context only. Procurement is still waiting on the tyre quote. Two generators came back without fuel caps. No action needed.

**Lin Osei (support)** · 2026-02-25 17:38
Quick note while I remember. The portal font looks different on the tablet in the depot. Forklift certification renewals are due in the spring. Someone left the meeting room heater on overnight again. Cheers.

**Marta Koval (sales)** · 2026-02-25 21:28
Same as last week. Someone left the meeting room heater on overnight again. Two generators came back without fuel caps. The new hires get repository access on Monday. We are moving the Thursday sync to half past ten. Will update if it changes.

**Devon Hale (ops)** · 2026-02-26 01:19
Not urgent. A driver reported that the gate code changed at the north yard. Support had eleven calls about delivery windows, none about billing. That is all from me.

**Lin Osei (support)** · 2026-02-26 05:09
Same as last week. The depot printer is out again, so pickup slips are being written by hand. A driver reported that the gate code changed at the north yard. Holiday cover for the desk is sorted until the end of the month. Cheers.

**Marta Koval (sales)** · 2026-02-26 09:00
FYI for whoever works on this. CI queued for a while this morning and then went through. The trailer count in the yard does not match the spreadsheet, which is a depot matter. Support had eleven calls about delivery windows, none about billing. Cheers.

