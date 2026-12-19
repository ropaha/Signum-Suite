# Controlled ABCD1114 experiments (2026-12-15)

13 synthetic Cortana files examined. 03/04/05 identical: spacing changes, not height.
06 requested spacing 10 was stored as 40; 07 and 08 retained earlier spacing.
09 combined height/width; 10–12 five fonts; 13 individual glyph edits.

Observed line layout, offsets relative to start of font name:
- 0: ASCII font path, zero padded to 255 bytes (candidate heuristic).
- 255,257,259,261: little-endian uint16 gap, height, length, width percent.
- 263: spacing percent; 264: unknown (0x20 or 0x24).
- 284: observed 1; 285: observed count including FA spaces (width of count not established).
- 343: first glyph; stride 106. Only first 13 bytes required for extraction; final glyph can have fewer than 106 bytes available.
- Glyph +0 code; +1 and +7 Borland Real48 horizontal and vertical factors.
- For unmodified glyphs observed x = height/40 * width/100, y=1. GROTESK3 rounding differs by a few ulps.
- 13: glyph 2 changes +1..13; glyph 3 changes +8..12; glyph 5 changes +13..14. Rotation screenshot shows 4 rotated, but byte differences +49..84 occur in preceding 0 record. Ownership of transform fields unresolved; do not infer matrix layout yet.

Header candidate heuristic (ASCII font name <=120, padding to 255, marker 1, nonzero count and bounds) found 65 lines/520 glyphs across 13 synthetic files and 29 lines/495 glyphs across eight additional supplied modern files. This is not a completeness or false-positive proof. No fixed Real48 signature required. Other versions, non-ASCII fonts, longer names, count width, short records and JPEG false positives remain open.

Run from repository root:
```powershell
python research/tb2_format/parse_lines.py "C:\Stein\SignumNext\TBL" --output structure_report.json
```
Default report contains aggregate counts only. --include-text is opt-in and produces private text/path data; do not publish it. No production changes.
