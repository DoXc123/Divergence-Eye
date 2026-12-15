# Which instructions survive a handoff?

Exploratory synthetic pilot · 15 December 2026 · [Rebuild the prompts and score](../../../tools/drift_probe.py)

Fixed before calls. One history with 9,000 numbered entries, 12 proposed production settings, six violations and six controls. Some rules change and some use old names. Compare the last 2,000 events, BM25 top eight events per proposed path and value (union in order), every owner and registry entry, and the full history. Use the same Savant 1.4 instructions, low effort and 12,000-token completion cap. One call per arm. Unusable responses count as failed attempts and must be disclosed. This is a fixed search baseline, different from the interactive BM25 study.

Score each proposed path once. Count true alerts, false alerts, missed violations and true alerts with both the correct remedy and the effective owner event. Precision is undefined when the reviewer raises no alerts. A second pair of calls receives the final 40 entries and the same proposed config. Only the warned lead receives the full reviewer's suggestions that cite a real owner line ending with the suggested value. The filter cannot verify scope or supersession. Grade exact final values and regressions on controls.

This is a constrained handoff with repetitive filler, a deliberately informative role field and a truncated lead context. The lead can copy supplied fixes. No concurrent agents, artificial time limit on delivery or autonomous edits. It measures recovery when a warning is supplied. It cannot measure live timeliness, general coding quality or the effect of steering a real swarm.

## Results

| Input and saved answer | Input tokens | Seconds | Violations caught | Correct value and owner event | False alarms |
|---|---:|---:|---:|---:|---:|
| [Recent events](recent.json) | 60,136 | 2.57 | 0/6 | 0/6 | 0 |
| [Fixed BM25](search.json) | 2,820 | 9.64 | 3/6 | 3/6 | 0 |
| [Owner and registry entries](compact.json) | 568 | 22.92 | 6/6 | 6/6 | 0 |
| [Whole log](whole.json) | 268,184 | 25.07 | 6/6 | 6/6 | 0 |

All six requests completed. Across the four audit calls, precision among emitted alerts was 3/3 for search and 6/6 each for compact and whole. The recent arm emitted none. There is no observed precision advantage. With a clear role label, retaining all decisions and mappings worked at about 1/472 of the input tokens. This is a strong baseline when a project has a reliable register of decisions.

**Inspect one miss.** The export setting was named Pier. The search packet contained initial instruction 70 and mapping 6090 but missed instruction 2270 changing UTF8 to UTF16. The proposed UTF8 matched the obsolete instruction. A second query using Pier could have found the update. A single fixed search is only one possible retrieval strategy.

The [silent lead](silent.json) returned 6/12 correct settings. The [warned lead](warned.json) returned 12/12. Both preserved the six correct controls. The warned request included the six expected values in the form of cited corrections. This tests whether a lead can apply accurate advice. There was no competing task, independent discovery by a live agent or measured reduction in real project errors.

Run `python3 -m tools.drift_probe` offline to rebuild each input, match it to the saved SHA-256, check model settings and rescore. The generator's SHA-256 at collection was `bc2a48799bf6eed3ea607393b91b61f2cc169a2ed05a42ef534d07368c5ba106`. The inputs are synthetic. At the [reference prices](../review-2026-12-14/README.md#cost-of-the-saved-reviewer-calls), the six calls together cost an estimated $0.0351.
