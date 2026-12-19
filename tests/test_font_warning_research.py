from research.tb2_format.check_font_warnings import classify, index_fonts, investigate
from tb2.document_model import Document, Glyph, ParseStatus, TextGroup, TextLine


def test_font_warning_candidate():
    index = index_fonts([dict(path="FNT/TEXTUR.FN3", character_codes=[65], sha256="a")])
    line = TextLine("TEXTUR", 0, (Glyph(65, 0, 80), Glyph(44, 80, 80),
                                  Glyph(250, 160, 80)))
    doc = Document("ABCD0350", ParseStatus.COMPLETE, (TextGroup(0, (line,)),),
                   expected_glyphs=2)
    result = investigate(doc, bytes(240), index)
    assert result["outcome"] == "candidate_explained"
    assert result["counts"] == {"present": 1, "absent": 1, "space": 1}


def test_ambiguous_font():
    index = index_fonts([dict(path="FNT/A.FN3", character_codes=[65], sha256="a"),
                         dict(path="FNT/A.FN2", character_codes=[44], sha256="b")])
    assert classify("A", 44, index)[0] == "ambiguous"
    assert classify("missing", 44, index)[0] == "unresolved"


def test_uppercase_fallback():
    index = index_fonts([dict(path="FNT/A.FN3", character_codes=[65])])
    assert classify("A", 97, index)[0] == "uppercase"


def test_control_with_absent_character():
    index = index_fonts([dict(path="FNT/A.FN3", character_codes=[65])])
    line = TextLine("A", 0, (Glyph(65, 0, 80), Glyph(44, 80, 80)))
    doc = Document("ABCD0350", ParseStatus.COMPLETE, (TextGroup(0, (line,)),),
                   expected_glyphs=2)
    assert investigate(doc, bytes(160), index)["outcome"] == "control_absent"


def test_control_matching_and_uncertain():
    index = index_fonts([dict(path="FNT/A.FN3", character_codes=[65])])
    line = TextLine("A", 0, (Glyph(65, 0, 80),))
    doc = Document("ABCD0725", ParseStatus.COMPLETE, (TextGroup(0, (line,)),),
                   expected_glyphs=1)
    assert investigate(doc, bytes(80), index)["outcome"] == "control_matching"
    assert investigate(doc, bytes(80), {})["outcome"] == "control_uncertain"


def test_graphical_replacements():
    index = index_fonts([
        dict(path="FNT/BREITNUT.FN3", character_codes=[0x55, 0x42]),
        dict(path="FNT/ABLAGE/EHRWAL.FN3", character_codes=[0x75]),
        dict(path="FNT/OTHER.FN3", character_codes=[0x42]),
    ])
    assert classify("BREITNUT", 0x9a, index)[0] == "replacement"
    assert classify("BREITNUT", 0xe1, index)[0] == "replacement"
    assert classify("ABLAGE\\EHRWAL", 0x81, index)[0] == "replacement"
    assert classify("BREITNUT", 0x99, index)[0] == "absent"
    assert classify("OTHER", 0xe1, index)[0] == "absent"


def test_verified_grotesk2():
    from research.tb2_format.check_font_warnings import GROTESK2_SHA256

    index = index_fonts([
        dict(path="FNT/GROTESK2.FN3", sha256=GROTESK2_SHA256,
             character_codes=[0x3f, 0x73, 0x53, 0x42, 0x55]),
        dict(path="FNT/OTHER/GROTESK2.FN3", sha256="other",
             character_codes=[0x3f, 0x73, 0x42]),
    ])
    assert classify("GROTESK2", 0x3f, index)[0] == "absent"
    assert classify("GROTESK2", 0x73, index)[0] == "absent"
    assert classify("GROTESK2", 0xe1, index)[0] == "replacement"
    assert classify("OTHER/GROTESK2", 0x3f, index)[0] == "present"
    assert classify("OTHER/GROTESK2", 0xe1, index)[0] == "absent"
