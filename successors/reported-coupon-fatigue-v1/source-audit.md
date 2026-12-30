# Source admission: reported 6061 coordinates

Inspected 2026-11-17. The source is [NASA/TP-20260001601, March 2026](https://ntrs.nasa.gov/citations/20260001601), DOI 10.64631/GJBM4158. The metadata reports public distribution and public use. The canonical [29-page PDF](https://ntrs.nasa.gov/api/citations/20260001601/downloads/NASA-TP-20260001601.pdf) fetched by one assessor was 1,746,502 bytes, SHA256 `9a74878a508f5431e855b6b024417ab4d04b2a43fc0135ca0384302bfd715545`.

One assessor viewed six local Poppler page renders and transcribed Table 2. A second assessor independently transcribed extracted PDF text without viewing pixels. The coordinator compared their 18 ordered (orientation, stress token, cycle token, star) tuples: every tuple agreed with data.json. This is one visual audit plus independent text agreement, not two independent visual audits or a laboratory-data audit. Local source-order locators are not specimen IDs.

| Render | PDF index / printed page | Image SHA256 | Observed evidence |
|---|---|---|---|
| page-09.png | 8 / 2 | `622e70c3bb9649e74904ca7d0dd1032da6a2db56555221d44f9e33d54a2460bc` | Cylinder/material and prior T6 context |
| page-11.png | 10 / 4 | `f549eaa61180a677eca33cb0d621311555164ad7eeed6c63bc65128c27c9e8dc` | Mean-stress wording, R=0.1, 5 Hz, preparation |
| page-12.png | 11 / 5 | `41bf51c3dcf8b79e9f8d8c51d6fb6e1d831e39f6b356dbb56039bc22c131c8db` | Table 1, 10+10, mean-stress heading, 70 F |
| page-16.png | 15 / 9 | `9d06d022e113a6276e79ed7e372e818a9417eee401cb861c74abb2f21fb997ed` | Figure 8 generic stress axis and adjacent symbolic Basquin relation |
| page-28.png | 27 / 21 | `0c70b8c77dc4baecc69ca186b4bf0f433b3f3a8d6e5ca112c8ef67afe10419dd` | Generic Table 2 stress heading; stars in preceding 2195 rows |
| page-29.png | 28 / 22 | `68e4582be0fade0887ba6d0e8b019a4dbe3657227029db0d99b07a3e156d9bff` | All 10 axial and 8 circumferential 6061 rows; none starred; runout footnote |

Table 1 lists 20 coupons, while Table 2 reports 18 coordinates. The two unreported circumferential identities, outcomes and reasons remain unknown. Absence of a star is preserved as a table annotation; independently verified fracture labels are absent. The analysis describes coordinates and does not estimate an uncensored failure-time distribution.

Methods/Table 1 explicitly refer to mean stress. Table 2/Figure 8 instead label the quantity generically. No explicit conversion uniquely maps these rows to mechanical mean, maximum or amplitude. We admit only the reported coordinate. A conditional common scaling can test arithmetic invariance; it cannot resolve that evidence gap. Published numerical curve coefficients and the fitting/R2 method remain unverified; exact reproduction is not claimed.

The prior [readiness assessment](https://github.com/alvarovillalbaa/propulsion-architectures/blob/bc4cafc1d7ea93d91138bc42209a8b7ec82bdaef/docs/research/2026/2026-11-17/6061-fatigue-source-readiness-v1.md) remains unchanged. Its text-only status describes that earlier assessment. This admission adds one later visual audit and a narrow coordinate analysis; it does not close the absolute-fatigue transfer gates. Nominal 70 F corresponds to 294.261111... K, distinct from the existing blade adapter's 288.15 K point. Matching the 6061 label does not establish matched form, process, lot, R, finish, geometry or local stress.

Transport evidence is retained without claiming universal access. The coordinator's screenshot request returned 403; other screenshot results exposed no pixels. Browser fallback was unavailable. The visual assessor's first subprocess curl failed DNS (exit 6), then an ordinary canonical curl succeeded (exit 0) before the transport stop; it used no alternate URL, authentication or header workaround. No later transport occurred. The assessor deleted the task-owned PDF and six renders (combined 3,206,942 bytes) before the coordinator's later retention message arrived. A second coordinator visual read therefore remained unavailable. Only hashes and audited facts are retained, not recoverable images. No workspace source PDF, dependency or environment was created.
