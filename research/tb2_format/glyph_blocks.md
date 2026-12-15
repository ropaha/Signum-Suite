# Prefix-oriented glyph model

LST V2: 153 glyph options matched, four ordinary PlusY differences (spaces), four matrix component differences (rotated final glyph of Cortana-13 line 4), two stored/exported length differences. The matrix belongs provisionally to the following code, not the preceding code. The listing may expose a different transform stage.

Relative to block start: 0..35 six Real48 values, 36..39 options, 43..46 PlusY, 57 code, 58..63 ZooX, 64..69 ZooY, 70..73 VX, 74..77 VY, 88..91 width. Ordinary next block begins at +106. Digi prefix at +57 shifts code by 20+payload length; next block begins at code+80 instead of code+49. Unknown bytes and ownership of the extra 31 bytes remain provisional. Final glyph may have a short tail. No ordinary height offset established.

parse_blocks.py independently walks glyph prefixes but deliberately shares V4 line candidate discovery, Real48 decoding and plausibility filtering. Its comparison tests structural equivalence, not independent correctness of those shared components. No production changes. Aggregate JSON only. Example: python research/tb2_format/parse_blocks.py "C:\\Stein\\SignumNext\\TBL\\Cortana" --output blocks_report.json
