# Historical glyph validity (V51–V62)

## Scope and evidence

Research only; no production parser changes. ABCD0350 uses 80-byte glyph records and 49-byte line headers; ABCD0725 uses 587-byte glyph records and 287-byte line headers. Both use a 36-byte file header, a little-endian uint16 glyph total at offset 32 and an original character byte at glyph offset 57. See the format-specific documents and profile_glyph_counts.py.

V62 scanned 14,601 files, including 5,416 historical files, with zero reported errors. Outcomes:

| Format | Matching | Warning explained | Unresolved font | New discrepancy |
| --- | ---: | ---: | ---: | ---: |
| ABCD0350 | 4990 | 32 | 2 | 2 |
| ABCD0725 | 380 | 10 | 0 | 0 |

5,412 of 5,416 files (99.93%) have counts consistent with the current resource model. Physical archive copies are included; these are not independent samples.

## FN3 resource model

The observed FN3 character table has a one-byte count at offset 121 and entries starting at 122. The research catalog accepts SIGNUM FONT and NoCoFNT signatures and observed versions 1602cdab and 00000000 at offset 85. Bounds and uniqueness checks apply except for the exact GROTESK2 resource below. These are observed constraints, not a complete FN3 specification. Resource keys preserve relative paths (case-insensitive); ABLAGE variants must not be conflated with root fonts.

ASCII lowercase may resolve to uppercase; CP850 umlaut lowercase may resolve to uppercase umlauts. Additional font-specific replacements are recorded in GLYPH_FALLBACKS in profile_font_counts.py (BREITNUT, ABLAGE\\GROTESK, ABLAGE\\EHRWAL, GROTESK3). Original stored codes must not be overwritten by display substitutions. FA is treated as a space, separately from glyph validity.

GROTESK2 is accepted only for SHA256 eb3a4900ed574aeb5529aed49a40142db8a264c11d0d00f49fe785acb6b7bdc4. Its declared 43-entry table includes a duplicate T. The current research model excludes 3F and 73 and blocks uppercase fallback for these codes; Test-03 confirmed the missing lowercase s in the current display. Test-04 confirms both lowercase s and question mark are invalid (V=F, zero width, height, PlusY and contour points). Umlaut and sharp-s replacements are scoped to this resource identity.

V62 catalog: 1,802 keys; two rejected files: Demo-Bandzug/KASI.FN3 (unknown signature) and TTF/sw721lc.FN3 (font table not loaded). KASI is not generalized into the accepted signature rules.

## Header counts and remaining cases

Stored glyph records, current resource-defined glyphs, spaces and billable characters are distinct concepts. The historical header total is a consistency check, not an authoritative current validity count. The billing rule requires separate validation.

9500198.TB2 occurs twice: GROTESK2 lowercase s is missing in the current resource model but the historical total includes it (24 stored, 24 expected). 90000552.TB2 occurs twice: LEHR is unavailable, with two I records per copy and a header delta of +2. Do not infer invalidity solely from a missing resource.

## Geometry and statistical tests

V61 compared a signed little-endian 32-bit candidate PlusY field at glyph offset 44 with resource-derived labels. V62 retained that comparison and added per-position byte histograms, single-byte and single-bit candidates (excluding the character byte), and raw exceptional records.

| Format | Valid nonzero | Valid zero | Missing nonzero | Missing zero | Unknown nonzero | Space nonzero | Space zero |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ABCD0350 | 204733 | 32 | 42 | 2 | 4 | 17667 | 0 |
| ABCD0725 | 14978 | 2 | 10 | 0 | 0 | 1358 | 12 |

PlusY zero is neither necessary nor sufficient for missing glyphs. Resource-derived labels are not independent ground truth for historical rendering. V62 tests marginal distributions, not arbitrary joint byte patterns. No general validity rule should be inferred from rare values or duplicate archive samples.

## Parser implications

Finder should preserve original stored text independently of font availability. Textcounter and Analyzer should distinguish stored records, spaces, resolved glyphs, missing glyphs and unresolved resources. Do not silently classify unknown resources as invalid or silently fall back to another parser. Structural EOF validation is separate from semantic validity.

Next: validate modern formats against controlled Signum text lists and resource availability before adopting these rules in production.

## V65 control: Test-04

SignumNext 11.48 text list confirms 14 valid and seven invalid glyphs across seven lines. EVA4 comma, EVA2 apostrophe, EVA12 comma, ABLAGE/EVA2P14 acute accent and EVA14 hyphen resolve to a middle-dot placeholder with V=F and zero contour points despite nonzero dimensions. GROTESK2 s and ? have V=F and zero dimensions and contour points. BREITNUT U, Ü and ü all resolve to U with V=T and 129 contour points; add 81 -> 55 to the font-specific fallback. The user verified identical SHA256 hashes for the three EVA2P14 FN3 copies (root, ABLAGE, Signum Standard); no path fallback is needed. V65 reruns both historical and modern profiles; corpus validation pending.
