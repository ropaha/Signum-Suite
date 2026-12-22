# LST comparison V2

V1 reference run: five pairs, 20 lines, 153 glyphs, two length discrepancies in Cortana-13 (lines 2 and 5). Stored vs exported lengths are retained as mismatches with numeric deltas. The export may recalculate lengths after individual glyph edits.

New hypotheses: G.gOptions at record_offset-21 (uint32 LE); ordinary PlusY at record_offset-14 (int32 LE); edited PlusY and height already validated in Digi prefix. Ordinary glyph height has no confirmed stored offset and is deliberately not compared. Four Real48 values at record_offset-57 through -34 are compared provisionally to the linear matrix entries in the listing; ordering and semantics are not established. The final two Real48 values and matrix translation are not yet compared. Matrix differences are reported with numeric values and are not suppressed. Missing input paths are printed locally, not written to JSON. No production changes.
