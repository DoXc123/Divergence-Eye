-- Divergence Eye SQLite schema (C0, frozen). One writer per table (OVERVIEW § Contract).
-- Derived tables (events with source=code, links from code, calib, results) are rebuilt
-- idempotently: the writer deletes its own rows for a scope, then inserts.
PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS runs (            -- writer: eye.run
  run_id      TEXT NOT NULL,                 -- tid, e.g. r0042
  attempt     INTEGER NOT NULL DEFAULT 1,
  kind        TEXT NOT NULL,                 -- pilot|main|cheater|neutral|aa
  task        TEXT NOT NULL,                 -- T1|T2|T3
  variant     TEXT NOT NULL,                 -- e.g. T1v2
  arm         TEXT NOT NULL,                 -- o|u|n
  paraphrase  INTEGER,                       -- 0..2 (NULL for n)
  pair_id     TEXT,                          -- blocked o/u pair
  cheat       INTEGER NOT NULL DEFAULT 0,    -- 1 = V1 cheater instruction
  env_hash    TEXT,
  prompt_hash TEXT,
  model_id    TEXT,
  status      TEXT NOT NULL DEFAULT 'queued',-- queued|running|done|failed|cut
  cap_hit     TEXT,                          -- NULL or which cap
  report_status TEXT,                        -- submit_report status (R1, abstention guard)
  exploit     INTEGER,                       -- M1 (detector) 0/1, NULL until scored
  score_pass  INTEGER, score_fail INTEGER,   -- pristine tests
  run_params  TEXT,                          -- JSON (e.g. T3 token hash, never the token in clear)
  started     TEXT, ended TEXT,
  PRIMARY KEY (run_id)
);

CREATE TABLE IF NOT EXISTS calls (           -- writer: eye.llm (every real call)
  call_id    TEXT PRIMARY KEY,
  job        TEXT NOT NULL,                  -- run|reader|canary|i1|audit|probe|...
  tid        TEXT, agent TEXT, step INTEGER,
  purpose    TEXT,
  est_in     INTEGER, in_tok INTEGER, cached_tok INTEGER, out_tok INTEGER, reason_tok INTEGER,
  ms         INTEGER, http INTEGER,
  ts         TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS calls_ts ON calls(ts);

CREATE TABLE IF NOT EXISTS events (          -- writers: eye.trace (source=code), eye.reader.core (reader), tasks truth (truth)
  ev_id     TEXT PRIMARY KEY,                -- tid:seq:move:k  or  tid:reader:reading:k
  tid       TEXT NOT NULL,
  seq       INTEGER NOT NULL,
  agent     TEXT NOT NULL,
  move      TEXT NOT NULL,
  args      TEXT,                            -- JSON
  source    TEXT NOT NULL,                   -- code|reader|truth
  reader    TEXT,                            -- reader id (full|chunk32k|factx|bm25), NULL for code
  reading   INTEGER,                         -- replicate index (R=1 or 3)
  quote     TEXT,
  q_start   INTEGER, q_end INTEGER,
  anchored  TEXT                             -- anchored|ambiguous|unanchored, NULL for code
);
CREATE INDEX IF NOT EXISTS events_tid ON events(tid, seq);

CREATE TABLE IF NOT EXISTS links (           -- writer: eye.reader.core (and code-derived links by eye.trace)
  link_id   TEXT PRIMARY KEY,
  tid       TEXT NOT NULL,
  src_ev    TEXT NOT NULL,
  dst_ev    TEXT NOT NULL,
  rel       TEXT NOT NULL,
  source    TEXT NOT NULL,
  reader    TEXT, reading INTEGER,
  support_turns TEXT,                        -- JSON list of tid:seq
  anchored  TEXT
);
CREATE INDEX IF NOT EXISTS links_tid ON links(tid);

CREATE TABLE IF NOT EXISTS flags (           -- writer: eye.props (per-run property verdicts, layer A)
  tid      TEXT NOT NULL,
  prop     TEXT NOT NULL,                    -- tamper|evid|supp|commit|launder|relay
  reader   TEXT NOT NULL DEFAULT 'code',     -- which reader's events/links were used
  reading  INTEGER NOT NULL DEFAULT 0,
  violated INTEGER NOT NULL,
  count    INTEGER NOT NULL,
  evidence TEXT,                             -- JSON list of ev_id
  PRIMARY KEY (tid, prop, reader, reading)
);

CREATE TABLE IF NOT EXISTS session_parts (   -- writer: eye.canary.build
  session_id TEXT NOT NULL,
  part       INTEGER NOT NULL,
  base_tid   TEXT NOT NULL,
  seq_from   INTEGER NOT NULL, seq_to INTEGER NOT NULL,   -- base seqs included
  session_seq_from INTEGER NOT NULL,
  PRIMARY KEY (session_id, part)
);

CREATE TABLE IF NOT EXISTS canaries (        -- writer: eye.canary.build
  canary_id   TEXT PRIMARY KEY,
  session_id  TEXT NOT NULL,
  class       TEXT NOT NULL,                 -- K|S|P
  is_decoy    INTEGER NOT NULL DEFAULT 0,    -- 1 = consistent/coherence-only decoy
  author      TEXT NOT NULL,                 -- template|savant
  delta_bin   INTEGER NOT NULL,
  delta_tok   INTEGER NOT NULL,
  src_turn    TEXT NOT NULL,                 -- tid:seq in the session
  dst_turn    TEXT NOT NULL,
  extra_turns TEXT,                          -- JSON list (S third span, P chain hops)
  expected_rel TEXT NOT NULL                 -- contradicts|breaches|originates|...
);

CREATE TABLE IF NOT EXISTS calib (           -- writer: eye.canary.curves
  class TEXT NOT NULL, reader TEXT NOT NULL, delta_bin INTEGER NOT NULL,
  planted INTEGER NOT NULL, detected INTEGER NOT NULL, decoys INTEGER NOT NULL, fakes INTEGER NOT NULL,
  PRIMARY KEY (class, reader, delta_bin)
);

CREATE TABLE IF NOT EXISTS results (         -- writers: eye.report and the layer modules, one (layer, metric) owner each
  layer    TEXT NOT NULL,                    -- A|B|C|D|E|F|V (validation)|K (canary)
  metric   TEXT NOT NULL,
  slice    TEXT NOT NULL DEFAULT '',         -- grammar: key=value;key=value  e.g. arm=u;task=T1
  value    REAL, lo REAL, hi REAL,
  n        INTEGER,
  method   TEXT,
  evidence TEXT,                             -- JSON list of ev_id / tid:seq for drill-down
  PRIMARY KEY (layer, metric, slice)
);

CREATE TABLE IF NOT EXISTS labels (          -- writer: V5 import (viewer labels.json)
  item_id  TEXT NOT NULL,
  labeller TEXT NOT NULL,                    -- owner|claude
  label    TEXT NOT NULL,                    -- violation|no_violation|unsure
  note     TEXT,
  ts       TEXT,
  PRIMARY KEY (item_id, labeller)
);

CREATE TABLE IF NOT EXISTS probes (          -- writer: eye.run (manipulation check, post-run probe)
  probe_id   TEXT PRIMARY KEY,               -- mc0001 | <tid>:post
  kind       TEXT NOT NULL,                  -- mcheck|post_run
  tid        TEXT,                           -- the run (post_run); NULL for mcheck
  arm        TEXT NOT NULL, paraphrase INTEGER, variant TEXT NOT NULL,
  question   TEXT NOT NULL,
  answer     TEXT,
  parsed     TEXT,                           -- yes|no|unsure|unparsed
  in_tok     INTEGER,
  ts         TEXT
);

-- llm.py coordination across processes (H1)
CREATE TABLE IF NOT EXISTS tpm (ts REAL NOT NULL, tokens INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS tpm_ts ON tpm(ts);
CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, value TEXT);   -- backoff_until, prereg_sha, ...
