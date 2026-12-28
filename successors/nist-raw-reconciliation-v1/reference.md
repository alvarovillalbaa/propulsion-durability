# What a raw-source match establishes

The [NIST background page](https://itl.nist.gov/div898/handbook/eda/section4/eda4291.htm)
describes 6061-T6 sheet-strip fatigue lives in thousands of cycles at a reported
maximum stress of 21,000 psi. It links
[BIRNSAUN.DAT](https://itl.nist.gov/div898/handbook/datasets/BIRNSAUN.DAT).
The earlier intake retained normalized values while its direct HTTP requests
failed. The URL basename and previously exposed internal `BIRBSAUN.DAT` literal
are kept separately; neither spelling is silently repaired.

This study asks about printed-value and source-byte consistency. The whole old
list was exposed before registration. Official HTTPS retrieval, retained response
metadata and hashes bind the obtained representation; they do not independently
authenticate the 1958 experiment, specimen serials, complete history or original
article. A hash alone is not proof of physical authenticity.

The raw data file's isolated trailing numeric block must contain exactly 101
positive integers. The preceding header is retained in full. The HTML page must
contain exactly one numeric preformatted block with sixteen six-value rows and
one five-value row, plus the expected material/unit/stress context. Missing,
extra, noninteger or unsupported data remain a whole-source refusal. There is
no suffix trimming to force the expected count.

Three representations have different locators: integer source positions in the
raw file, row/column positions in the web table, and the old frozen study's
row/column IDs. The HTML grid is checked in order against the old transcription
and all old `life_cycles = printed_value * 1000` conversions. The raw file is
compared by complete value multiplicities. Row-major and column-major equality
are separate reported properties; sorted order or table layout is not chronology.

## Why repeated values do not identify specimens

For every old source locator, retain all raw positions having the same printed
value. Choosing the first match would invent an identity. For a value occurring
m times, there are m! numeric bijections between the two occurrence sets. Across
distinct values the count is the product of those factorials. This is a finite
matching count for printed values, not a posterior probability or count of
physical histories. Even a unique numerical match is still only a locator
correspondence; it supplies no authenticated physical specimen ID.

For example, two raw positions and two web locators with the same printed value
allow two numeric pairings. Neither pairing resolves whether the values belong
to independently sampled units, reused measurements, rounded outcomes or a
common lot. A source match must not deduplicate the observations or upgrade
the old hypothetical IID/continuous-sampling support into empirical confidence.

## Independent reconstruction and immutable statistics

The primary parser uses HTMLParser and explicit trailing-block scanning, then
Counter/multimap occurrence accounting. The independent implementation uses a
separate HTML/entity grammar and numeric-block regular expression, sorted-list
comparison and relational joins. It reconstructs each header, raw/table value,
unit conversion, occurrence group, candidate edge and matching count without
importing the primary parser or study. Shared source semantics and the written
reconciliation question remain explicit; neither is an independent instrument.

The old source card must retain its historical `raw_HTTP_body_acquired=false`
and the old failed requests. New acquired bodies belong to this successor and
are not inserted retroactively into an earlier freeze. Fits, quantiles, support
coordinates and all old scientific outcomes remain exact. Replaying them checks
their former meaning, not an expanded physical validity claim.

Missing specimen identity, minimum stress/R, temperature, frequency, rounding,
sampling/censoring and material/component transfer evidence remain missing after
a perfect printed-value reconciliation. No new fatigue law, qualified S-N curve,
physical tail coverage, component life, maintenance action or operating limit
follows. The original article's rights and complete methods are not assessed by
this small source recovery; no blanket republication license is inferred.
