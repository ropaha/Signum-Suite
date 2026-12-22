# V5 baseline and group-first discovery

Archive report: 14584 files, 2158 ABCD1114, 2158 equal, 0 errors, 2175 groups, 9333 lines, 117899 glyphs, 0 failed anchors. Equality is against the existing experimental scanner, not proof of completeness.

Observed in controlled samples: four bytes immediately before the first group encode 1 for single-group files and 2 for the two-group example. First group offsets 587, 640, 653 and 1832 in the inspected examples. Hypothesis: little-endian uint32 group count. New discovery scans for the exact IEEE754 1.0 at matrix offset 120, then validates the preceding count and all declared sequential groups. No line scanner used to discover entry points; it remains the comparison oracle. Count cap 10000 is provisional. No claim that this is a complete object parser.

The one LST mismatch remains open pending the report. No production changes.
