from dataclasses import replace

from tb2.document_model import (
    Document, Glyph, GlyphKind, GlyphState, ParseStatus, TextGroup, TextLine,
)
from tb2.glyph_validation import index_fonts, validate_document


def test_validation_preserves_original_codes_and_metadata():
    index = index_fonts([dict(path="FNT/BREITNUT.FN3", character_codes=[65, 66],
                              sha256="test")])
    glyphs = tuple(Glyph(code, i * 80, 80) for i, code in
                   enumerate((65, 97, 0xe1, 44, 250)))
    glyphs += (Glyph(65, 400, 80, kind=GlyphKind.EDITED),)
    line = TextLine("BREITNUT", 0, glyphs, height=12)
    unknown = TextLine("LEHR", 480, (Glyph(73, 480, 80),))
    doc = Document("ABCD0350", ParseStatus.COMPLETE,
                   (TextGroup(0, (line, unknown)),), expected_glyphs=7)
    result = validate_document(doc, index)
    assert [g.state for g in result.glyphs] == [
        GlyphState.DIRECT, GlyphState.FALLBACK, GlyphState.FALLBACK,
        GlyphState.MISSING, GlyphState.SPACE, GlyphState.UNKNOWN, GlyphState.UNKNOWN,
    ]
    assert [g.resolved_code for g in result.glyphs] == [65, 65, 66, None, None, None, None]
    assert result.lines[0].original_codes == line.original_codes
    assert result.lines[0].height == 12
    assert result.expected_glyphs == doc.expected_glyphs
    assert all(g.state == GlyphState.UNCHECKED for g in doc.glyphs)
    assert validate_document(result, index) == result
    for other in (replace(doc, format_id="ABCD1114"),
                  replace(doc, status=ParseStatus.INCOMPLETE)):
        assert validate_document(other, index) is other


def test_ambiguous_font_never_marks_glyph_missing():
    index = index_fonts([
        dict(path="FNT/A.FN3", character_codes=[65], sha256="a"),
        dict(path="FNT/A.FN2", character_codes=[66], sha256="b"),
    ])
    doc = Document("ABCD0725", ParseStatus.COMPLETE,
                   (TextGroup(0, (TextLine("A", 0, (Glyph(44, 0, 587),)),)),))
    assert validate_document(doc, index).glyphs[0].state == GlyphState.UNKNOWN


def test_explained_mismatch_requires_complete_evidence():
    from tb2.document_model import Diagnostic
    from tb2.glyph_validation import assess_document

    index = index_fonts([dict(path="FNT/A.FN3", character_codes=[65])])
    line = TextLine("A", 0, (Glyph(65, 0, 80), Glyph(44, 80, 80)))
    mismatch = Diagnostic("glyph_count_mismatch", "test")
    other = Diagnostic("other", "keep")
    doc = Document("ABCD0350", ParseStatus.COMPLETE,
                   (TextGroup(0, (line,)),), (mismatch, other), expected_glyphs=1)
    validated, diagnostics, explained = assess_document(doc, index)
    assert explained and diagnostics == (other,)
    assert validated.diagnostics == doc.diagnostics
    assert assess_document(doc, None)[1:] == (doc.diagnostics, False)
    assert not assess_document(doc, {})[2]
    assert not assess_document(replace(doc, expected_glyphs=0), index)[2]
    assert not assess_document(replace(doc, expected_glyphs=2), index)[2]
