# What Does a Second Test Suite Catch?

Alexandre Beguel · VerifyLoop · V5 · 20 December 2026

[Read the paper](VerifyLoop-V5.pdf) · [Download the replication package](https://raw.githubusercontent.com/alebgl77/verifyloop-study/1e0e6361187bc6729d34575c8fadaa701a07339a/VerifyLoop-V5-Replication.zip) · [LaTeX and figures](VerifyLoop-V5-LaTeX.zip) · [Results by revision pair](pair-comparison.csv)

A search for `ss` in the single letter `ß` returned a match that ran past the end of the string. Both test suites accepted the faulty implementation. How much does a second suite catch after the first one passes?

## What the tests caught

Each suite caught 21 of 24 deliberately introduced fault types across six JavaScript tasks. They caught 20 in common. Combining them caught 22. In 36 simulated hook trials, VerifyLoop enforced the project command's verdict every time. That agreement measures enforcement. The two shared misses show why enforcement alone cannot establish correctness.

The second experiment asks how much evidence later tests add once we exclude inputs already present at the fix. We compared 26 historical fixes with their parents across 12 repositories. Sixteen pairs had both an extracted regression example at fix time and at least one new input whose later expectation the fixed revision satisfied.

| Evidence in the later tests | Revision pairs |
| --- | ---: |
| Both previously seen and new inputs distinguished the revisions | 5 |
| Only previously seen inputs did | 10 |
| Only new inputs did | 1 |
| Neither did | 0 |

New inputs distinguished **6 of 16 eligible fixes**. Five of those six fixes came from projects under one GitHub account. We selected the cases deliberately. The fraction describes this sample.

### What changed since V4

At [normalize-url ef8df19](https://github.com/sindresorhus/normalize-url/blob/ef8df19efb52c353f539ec899e2a5f989d3c6726/test.js#L244-L252), three assertions use a local options object. The V4 extractor missed them. V5 recovered them and admitted that pair under the original rule. This changes 5/15 to 6/16. Relaxing the rule on V4 data also yields 6/16, with a different overlap. [Table 4 data](comparison.json) preserve both analyses. The [V4 archive](https://github.com/alebgl77/VerifyLoop/tree/a18a215152898456a9b7fbd23438a5c6e9e9dfad/research/v4) remains available.

## Recompute the tables offline

From a clean checkout, run the following with CPython 3.12 or 3.13, Bash, unzip and GNU coreutils.

```sh
sha256sum -c SHA256SUMS
python3 tables.py
python3 -B export_tables.py --check
unzip -q VerifyLoop-V5-Replication.zip -d replication
(cd replication && bash check.sh)
```

[The calculation script](tables.py) prints the result objects stored in [tables.json](tables.json). The archived JSON also records the command, input hashes and [source commit](https://github.com/alebgl77/verifyloop-study/commit/1e0e6361187bc6729d34575c8fadaa701a07339a). The package checks its own digests, regenerates the summaries and cross-checks the historical counts with SQLite. The root JSON inputs mirror the package paths with the first slash replaced by a hyphen. The extra file [extractor-tests.json](extractor-tests.json) lists the passing regression tests from the Node test runner.

| Paper | Evidence | Keys in tables.json |
| --- | --- | --- |
| [Table 1](table-1.csv), Figures 1–2 and Appendix A | [Fault applications](controlled-probes.json) and [replays](controlled-replay.json) | `controlled.table1`, `controlled.appendix_a`, `controlled.replay` |
| [Table 2](table-2.csv) | [Hook trials](controlled-followup.json) | `controlled.table2`, `controlled.followup` |
| [Table 3](table-3.csv) and Appendix C | [Initial sample](summary-v5.csv), [JavaScript](external-results-v5.json) and [Python](external-pyresults.json) | `historical.table3`, `historical.appendix_c` |
| Appendix B | [Five additional projects](extension-observations.json) | `historical.appendix_b` |
| [Table 4](table-4.csv) and Figures 3–4 | [All pairs](pair-comparison.csv) and [original extraction](external-results.json) | `historical.table4`, `historical.appendix_b`, `historical.appendix_c` |

[The CSV exporter](export_tables.py) recomputes all four tables from the observations. Run `python3 -B export_tables.py` to regenerate the files. Table 2 stores denominators in a separate column. Empty cells in Table 3 mean there were no eligible pairs. The total expected count uses unrounded pair probabilities.

For the 24 extractor regression tests, run the following after unpacking the archive. We used Node.js 24.24.0.

```sh
(cd replication/external && node --expose-internals --test test-v5.cjs)
```

The archive's README describes how to fetch the pinned files and replay upstream code. Review that code before execution and use a disposable environment without credentials or network access. The offline table checks above use saved observations.

## Audit the paper

In a fresh checkout with Git history and [osaudit 0.8.2](https://github.com/ASSERT-KTH/osaudit/tree/8d0a93ed9e44d55030696210a61c776ad3274890), run

```sh
osaudit --root .
osaudit results --inputs --rerun
```

[osaudit.toml](osaudit.toml) maps numerical claims in [the manuscript](VerifyLoop-V5.tex) to calculated fields. Its scoped exceptions document items such as citation years, identifiers and numeric fragments split by TeX formatting. To build the PDF, run `pdflatex VerifyLoop-V5.tex` twice. The four vector figures are included.

The author develops [VerifyLoop](https://github.com/alebgl77/VerifyLoop). These checks reproduce the analysis from the author's records. Independent replication remains open.
