# Official source bytes match all 101 retained fatigue entries

The [corrected raw-source reconciliation](../../../../successors/nist-raw-reconciliation-v1.0.1/README.md)
now retains the exact official data-file and background-page HTTP bodies.
All 101 values, occurrence counts, web-grid positions and prior cycle-unit
conversions agree. This closes the direct-body consistency gap left by the old
DNS failures. It adds **zero observations and zero physical tests**. The old
models, tail coordinates and physical-use refusals remain unchanged.

Read [analysis](nist-raw-analysis.json), [all locator links](nist-raw-locator-links.csv),
[value groups](nist-raw-value-groups.csv), [source bodies and metadata](nist-raw-sources.csv),
[method](../../../../successors/nist-raw-reconciliation-v1/reference.md) and
[verification receipt](nist-raw-verification.json).

## What is now checked

| Check | Retained result |
| --- | --- |
| Raw data-file lifetime occurrences | 101 |
| Background HTML numeric entries | 101 |
| Old transcription entries matched | 101 |
| Old study cycle-unit conversions matched | 101 |
| Distinct printed lifetimes | 95 |
| Repeated-value groups | 6 |
| Old locators with two raw candidates | 12 |
| Candidate locator edges | 113 |
| Compatible numeric bijections | 64 |
| New physical tests or observations | 0 |

The raw file follows the web grid's row-major order, not column-major order.
Its printed values are not nondecreasing. Neither ordering establishes test
chronology. The raw file header begins with `BIRBSAUN.DAT`, while its read command
and official URL use `BIRNSAUN.DAT`. Both literals remain, without a silent
spelling correction, alternative source or replacement dataset.

Six lifetimes occur twice: 886, 1102, 1200, 1420, 1522 and 1750 in the printed
thousand-cycle unit. Each pair permits two numeric matchings, so the complete
pairwise matching count is `2^6 = 64`. All occurrences stay separate. Twelve
old locators have two raw candidates; the other 89 have one numerical match.
Even those unique numeric matches remain source locators, not authenticated
physical specimen IDs.

For example, the printed lifetime 886 corresponds to two raw positions and
two old web locators. The CSV lists both candidates for both old locators;
it does not arbitrarily assign the first occurrence. These are two possible
numeric pairings, not two probabilities or reconstructed physical histories.
No duplicate is removed and no old sample denominator is increased.

## Two retained bodies and one explicit typing correction

The two logical requests both finished HTTP200 without redirects or retries.
The data body is 1,378 bytes and the background HTML is 8,418 bytes, totaling
9,796 bytes retained once. Exact URLs, effective URLs, status chains, hashes and
selected response metadata remain in the original acquisition. The task-owned
transfer directory, temporary headers and stderr files were removed.

The first frozen admission remains `INCOMPLETE`: the data response supplies no
Content-Type. Its complete body and successful transport are retained under
the original failed-admission name. The original study source gate then refused
to proceed, as recorded in the first phase receipt. The old result is not edited
or relabeled as a pass.

Version 1.0.1 freezes an explicit ASCII contract for that specific retained
response, requiring the same URL/hash/length, successful terminal/HTTP status,
absent rather than conflicting MIME, and exactly 101 positive integer values.
The new typed view says that the source MIME was not declared. It does not invent
an HTTP header, copy either body or perform another request. It preserves the
original reconciliation kernels and all statistical outcomes. Both prior
DNS failures and the new first admission refusal remain historical evidence.

The [NIST source page](https://itl.nist.gov/div898/handbook/eda/section4/eda4291.htm)
describes rectangular 6061-T6 sheet specimens, printed thousand-cycle rupture
lives and a maximum stress of 21,000 psi. Direct retrieval and file hashes bind
the representations obtained here. They do not independently authenticate the
original 1958 experiment, specimen identities or complete test methods. No
original article has been acquired or read by this recovery.

## Independent checks and preservation

The primary path uses HTMLParser, trailing-block scanning and Counter/multimap
accounting. The independent path uses a separate HTML/entity grammar, trailing
numeric-block regular expression, sorted occurrence lists and relational joins.
It reconstructs all 101 raw values, 101 HTML values, 101 old entries, 101 unit
conversions, 95 value groups, 101 locator links and 113 candidate edges. It imports
no primary parser. The source view and driver metadata are shared explicitly.

Twenty-two original and eight corrective authored controls pass per Python
3.11/3.12 runtime. Four exact corrected study/audit replays pass. Twelve corrupted
complete reports are refused. Eight artifact and two dataset FND envelopes pass
with 30 tamper refusals. The two manifests contain 202 representation locators
for the **same 101 entries**, not 202 independent observations.

Native 17 units per runtime and all 13 native checks pass. Pinned Python3.12
replays preserve 36 pilot and 96 main synthetic units, 840 and 5040 forecast
slots, 1296 corrected policy slots and 100,467 Decimal-accounted intervals.
All 15 native FND envelopes remain checked. The historical strict Python3.11
replay refusal is not erased or replaced by the new source-reconciliation replays.

The workspace receipt verifies 24 repository identities, all prior nonnavigation
bindings and old owner file hashes/lengths/timestamps. Old source-card flags
remain historical: its `raw_HTTP_body_acquired=false` is not retroactively changed
inside its frozen source. The new receipt separately records current retained
HTTP bodies. No commits, publication, hardware or recovered-laptop merge occurs.

## What remains unproved

Physical IDs, lot, stress minimum/R, temperature, frequency, rounding,
censoring/omission and representative IID sampling remain unverified. The old
sample-support calculation remains hypothetical; the raw match cannot promote
it into empirical tail confidence. Equal numeric source content is neither
independent replication nor validation of lognormal/Weibull model tails.

The source remains a curated marginal lifetime example, not chronological
crack growth or a qualified S-N/material/component-life data set. No stress
amplitude, mean stress, blade geometry, crack law, fatigue life, maintenance
decision or operating limit is inferred. NIST/SEMATECH and original-study
attribution are preserved without inferring a blanket third-party republication
license. Storage Guard still gates installation, large work and source export;
those proof boundaries remain pending.

Next: obtain independently identified specimen/load/metrology/history evidence
before physical tail inference or a material/component-life transfer. This
recovery improves traceability of existing evidence; the full research objective
remains active.
