# Modern glyph validity (V64–V66)

## Scope

ABCD1114 only. V64 and V65 use the sequential object and group readers and the historical FN3 catalog. This is research, not a production parser. Ordinary glyphs occupy 106 bytes, edited glyphs 157 + N and Balken glyphs 341 + N; see ABCD1114.md for structural details.

## Corpus results

| Metric | V64 | V65 |
| --- | ---: | ---: |
| Files scanned | 14601 | 14602 |
| ABCD1114 files | 2175 | 2176 |
| Resolved files | 2162 | 2163 |
| Files with missing glyphs | 10 | 10 |
| Object unreadable | 3 | 3 |
| Errors | 0 | 0 |
| Glyph records | 118139 | 118160 |
| Missing glyphs | 17 | 23 |
| Unknown glyphs | 0 | 0 |

V65 adds Test-04 and the BREITNUT lowercase ü replacement (81 -> 55). Historical V65 results remain unchanged: 5370 matching, 42 explained warnings, two GROTESK2 discrepancies and two LEHR unresolved files among 5416 files. The three modern unreadable objects are the previously identified incomplete IMAGESTN cases.

## V65 glyph classification

| Kind | Direct | Fallback | Space | Missing |
| --- | ---: | ---: | ---: | ---: |
| Ordinary | 104440 | 3656 | 10026 | 23 |
| Edited | 12 | 0 | 0 | 0 |
| Balken | 2 | 1 | 0 | 0 |
| Total | 104454 | 3657 | 10026 | 23 |

All 15 edited/Balken records resolve under the resource model; this does not prove that edited glyphs require the original font. No unknown glyphs were reported. The catalog contains 1802 keys and two rejected resources (KASI and sw721lc).

## Geometry

All 108111 resolved non-space records have nonzero PlusY and width. Of 23 missing records, 19 have both fields nonzero and four have both zero. Of 10026 spaces, five have zero PlusY but nonzero width. Geometry alone cannot determine validity.

## Controlled tests

Test-04 adds 21 records: 12 directly resolved, two resolved by substitution, seven missing. The Signum text-list control confirms missing punctuation in EVA4, EVA2, EVA12, EVA2P14 and EVA14, and missing lowercase s and question mark in GROTESK2. The former can retain nonzero dimensions with no contour points; the latter have zero dimensions and no contour points. BREITNUT Ü and ü resolve to U. The three EVA2P14 resource copies have identical hashes according to the user's local check. No generic basename fallback is justified.

Test-03 and Test-04 account for 14 missing records; nine remain in the ordinary corpus. Counts describe physical records, not independent samples. See HISTORICAL_GLYPH_VALIDITY.md for catalog rules and caveats.

## Integration requirements

Preserve original stored character codes independently of display substitutions. Distinguish spaces, resolved glyphs, missing glyphs and unknown resources. Keep structural errors separate from resource validity. Do not equate stored counts or historical header counts with billable counts without separate validation. Resource-based classification is not a complete independent comparison with Signum for every glyph.

Next: define a format-independent data model and shared parser interface, implement structural readers incrementally, compare against the existing parser in regression tests, then integrate the selectable detection method. No production changes in V66.
