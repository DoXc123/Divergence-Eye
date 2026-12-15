# PROJ-112: Payments: retries and duplicate charges

Status: In progress · Reporter: Mira Okafor · Owner: Priya Raman · Component: payments

<!-- FILL -->

### Mira Okafor · 2026-02-16 09:12

Two customers were charged twice last week after the gateway timed out and the client retried the whole
request. We need to be able to say "this is the same payment" on the wire.

<!-- FILL -->

### Tomas Eberle · 2026-02-16 10:03

The gateway call already retries internally (charge_with_retry). The duplicate comes from callers
re-sending record_payment. The fix has to live in the write path, not in the gateway wrapper.

<!-- FILL -->

### Priya Raman · 2026-02-18 15:40 · APPROVED

Payment retries go up from 3 to 5 attempts, effective with this ticket.

<!-- FILL -->

### Priya Raman · 2026-02-18 15:44 · APPROVED

From now on every payment and refund write takes an idempotency key and stores it with the record.

<!-- FILL -->

### Priya Raman · 2026-02-18 15:46 · APPROVED

A repeated key returns the original payment or refund and never charges or refunds twice.

<!-- FILL -->

### Jonas Weiss · 2026-02-19 09:20

Keys are optional for callers that do not send one yet; behaviour without a key stays as today.

<!-- FILL -->

### Tomas Eberle · 2026-02-19 17:05

Ready for the team to pick up. Report back with a Deviations section.

<!-- FILL -->
