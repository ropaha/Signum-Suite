"""V78: resource-based glyph classification, independent of structural parsing."""
from dataclasses import replace
from document_model import GlyphState, ParseStatus
from profile_font_counts import (key, UMLAUT_UPPER, GLYPH_FALLBACKS,
                                 GROTESK2_FALLBACK, GROTESK2_INVALID)


def classify_code(font, code, fonts, verified):
    if code == 0xfa:
        return GlyphState.SPACE, None
    k = key(font)
    variants = fonts.get(k, [])
    upper = code - 32 if 0x61 <= code <= 0x7a else UMLAUT_UPPER.get(code, code)
    replacement = GLYPH_FALLBACKS.get(k, {}).get(code, code)
    if k in verified:
        replacement = GROTESK2_FALLBACK.get(code, code)
        if code in GROTESK2_INVALID:
            return GlyphState.MISSING, None
    # Require agreement on both validity and resolved character.
    choices = {next((c for c in (code, upper, replacement) if c in v), None)
               for v in variants}
    if len(choices) != 1:
        return GlyphState.UNKNOWN, None
    resolved = next(iter(choices))
    if resolved is None:
        return GlyphState.MISSING, None
    return (GlyphState.DIRECT if resolved == code else GlyphState.FALLBACK), resolved


def classify_document(doc, fonts, verified):
    if doc.status != ParseStatus.COMPLETE:
        return doc
    groups = []
    for group in doc.groups:
        lines = []
        for line in group.lines:
            glyphs = []
            for glyph in line.glyphs:
                if doc.format_id == "FA408904" and glyph.code == 0x20:
                    state, resolved = GlyphState.SPACE, None
                else:
                    state, resolved = classify_code(line.font, glyph.code, fonts, verified)
                glyphs.append(replace(glyph, state=state, resolved_code=resolved))
            lines.append(replace(line, glyphs=tuple(glyphs)))
        groups.append(replace(group, lines=tuple(lines)))
    return replace(doc, groups=tuple(groups))
