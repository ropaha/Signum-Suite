# V79/V80 – Pattern matching versus structural parsing

## V79 corpus comparison

14602 files, zero runtime errors. Pattern: 60839 lines, 681322 glyphs, 1204.1746174 seconds. Structure: 63475 lines, 694113 glyphs, 3.1279117 seconds. Timings exclude file I/O and font resolution; execution order alternates. Ratio approximately 385. This is not an end-to-end Finder benchmark.

Outcomes: 13078 equal, 866 line_boundaries, 653 text_difference, 2 pattern_empty (FA408904), 3 structure_incomplete (known image fragments).

## V80 independent SignumNext text-list validation

Original TB2 samples from TB2-V80.zip and corresponding LST exports. Compared E-column codes (CP1252 to CP850, middle dot mapped to FA), font names and line order against V79 structural results, excluding empty lines. All four samples match, 411 glyphs total: 9918034e 22, Fiedler 01 66, Rogall 27, puls 2010a 296. This is a sample, not proof for every corpus difference.

### Fiedler 01 (ABCD0854)

98-byte glyphs. Second line header at 3685210 (length byte). First four codes 1922 have suffix 81 00 00; fifth glyph FA and following g/e/b have suffix 81 55 55. Pattern stops at four. Fourth line exhibits same transition. Pattern 38 vs structure/LST 66 glyphs.

### Rogall (ABCD0854)

Line header at 3366402 (length byte). First four codes 1931 have suffix 81 00 00; fifth FA and following H/A/N have suffix 81 AB AA. Pattern stops at four; structure/LST 27.

### 9918034e (ABCD0500)

UNZIALE1 name starts at 1303. Legacy pattern candidate at name+105=1408 has bytes 80 80 f8 fc f8 00 80 80 80 00; next 80-byte candidate at 1488 also satisfies legacy marker predicate. False codes 80 00. Actual glyph start name+343=1646, 80-byte records at 1646/1726/1806/1886 yield KARL. LST confirms all four valid. Pattern 20 vs structure/LST 22.

### puls 2010a (ABCD0854)

Pattern and LST contain 24 nonempty lines, structural report 34 lines including ten empty lines. All 296 glyphs match. Preserve empty lines internally; consider filtering in presentation adapters.

## Next steps

No production parser changes. Compare font validity and user-facing output separately; measure end-to-end performance including I/O and resource lookup. Unit-test status for V79 not explicitly reported.
