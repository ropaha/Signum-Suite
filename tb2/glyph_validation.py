"""Shared font-based validation; original document bytes remain unchanged."""
import ntpath
from collections import defaultdict
from dataclasses import replace

from .document_model import Diagnostic, GlyphKind, GlyphState, ParseStatus
from .fonts import FONT_EXTENSIONS, GROTESK2_SHA256

VALIDATED_FORMATS = {"ABCD0350", "ABCD0725"}
EXTENSIONS = {".fnt", ".fn2", ".fn3"}

# Font-specific replacements established in V65.
BREITNUT_FALLBACK = {0x81: 0x55, 0x8e: 0x41, 0x99: 0x4f, 0x9a: 0x55, 0xe1: 0x42}
GLYPH_FALLBACKS = {
    "breitnut": BREITNUT_FALLBACK,
    "signum standard\\breitnut": BREITNUT_FALLBACK,
    "ablage\\grotesk": {0xe1: 0x42},
    "ablage\\ehrwal": {0x99: 0x4f, 0x94: 0x6f, 0x9a: 0x55, 0x81: 0x75},
    "grotesk3": {0xe1: 0x42},
    "signum standard\\grotesk3": {0xe1: 0x42},
}

# V65 verified this exceptional table by exact resource identity.
GROTESK2_INVALID = {0x3f, 0x73}
GROTESK2_FALLBACK = {0x84: 0x41, 0x8e: 0x41, 0x94: 0x4f,
                     0x99: 0x4f, 0x81: 0x55, 0x9a: 0x55, 0xe1: 0x42}


def catalog_fonts(catalog):
    return [entry for ext in FONT_EXTENSIONS
            for entry in catalog["resources"][ext]]


def key(value):
    value = value.replace("/", "\\").casefold()
    if value.startswith("fnt\\"):
        value = value[4:]
    stem, ext = ntpath.splitext(value)
    return stem if ext in EXTENSIONS else value


def index_fonts(entries):
    index = defaultdict(list)
    for entry in entries:
        if isinstance(entry.get("path"), str):
            index[key(entry["path"])].append(entry)
    return index


def resolve_character(font, code, index):
    candidates = index.get(key(font), [])
    if not candidates:
        return "unresolved", [], None
    hashes = {e.get("sha256") for e in candidates}
    paths = [e["path"] for e in candidates]
    if len(candidates) > 1 and (len(hashes) != 1 or None in hashes):
        return "ambiguous", paths, None
    tables = [e.get("character_codes") for e in candidates]
    if any(not isinstance(t, list) or not t for t in tables):
        return "unresolved", paths, None
    if any(set(t) != set(tables[0]) for t in tables):
        return "ambiguous", paths, None
    codes = set(tables[0])
    upper = {0x84: 0x8e, 0x94: 0x99, 0x81: 0x9a}.get(
        code, code - 32 if 0x61 <= code <= 0x7a else code)
    special = hashes == {GROTESK2_SHA256}
    if special and code in GROTESK2_INVALID:
        return "absent", paths, None
    if code in codes:
        return "present", paths, code
    replacement = (GROTESK2_FALLBACK if special else GLYPH_FALLBACKS.get(key(font), {})).get(code)
    if replacement in codes:
        return "replacement", paths, replacement
    if upper in codes:
        return "uppercase", paths, upper
    return "absent", paths, None


def classify(font, code, index):
    """Research-compatible classification without changing the original code."""
    state, paths, _ = resolve_character(font, code, index)
    return state, paths


def validate_glyph(font, glyph, index):
    if glyph.code == 0xfa:
        return replace(glyph, state=GlyphState.SPACE, resolved_code=None)
    if glyph.kind != GlyphKind.ORDINARY:
        return replace(glyph, state=GlyphState.UNKNOWN, resolved_code=None)
    reason, _, resolved = resolve_character(font, glyph.code, index)
    state = {
        "present": GlyphState.DIRECT,
        "replacement": GlyphState.FALLBACK,
        "uppercase": GlyphState.FALLBACK,
        "absent": GlyphState.MISSING,
        "unresolved": GlyphState.UNKNOWN,
        "ambiguous": GlyphState.UNKNOWN,
    }[reason]
    return replace(glyph, state=state, resolved_code=resolved)


def validate_document(document, index):
    """Annotate only the historical formats validated against the corpus."""
    if document.status != ParseStatus.COMPLETE or document.format_id not in VALIDATED_FORMATS:
        return document
    return replace(document, groups=tuple(
        replace(group, lines=tuple(
            replace(line, glyphs=tuple(validate_glyph(line.font, glyph, index)
                                       for glyph in line.glyphs))
            for line in group.lines))
        for group in document.groups))


def load_font_index(root):
    """Use only a valid catalog belonging to the configured installation."""
    from .resource_catalog import load_catalog

    return font_index_for_catalog(root, load_catalog()) if root else None


def font_index_for_catalog(root, catalog):
    from pathlib import Path

    if not root:
        return None
    if not catalog or catalog["errors"]:
        return None
    try:
        if Path(catalog["resource_root"]).resolve() != Path(root).resolve():
            return None
    except (OSError, RuntimeError):
        return None
    return index_fonts(catalog_fonts(catalog))


def assess_document(document, index):
    """Return annotated document, actionable diagnostics and explained mismatch flag."""
    if index is None or document.status != ParseStatus.COMPLETE or document.format_id not in VALIDATED_FORMATS:
        return document, document.diagnostics, False
    doc = validate_document(document, index)
    unknown = doc.count_state(GlyphState.UNKNOWN)
    missing = doc.count_state(GlyphState.MISSING)
    diagnostics = doc.diagnostics
    explained = (
        not unknown and missing > 0 and doc.expected_glyphs is not None
        and doc.stored_count - doc.expected_glyphs == missing
        and any(d.code == "glyph_count_mismatch" for d in diagnostics)
    )
    if explained:
        diagnostics = tuple(d for d in diagnostics if d.code != "glyph_count_mismatch")
    if unknown:
        diagnostics += (Diagnostic("glyph_validation_unknown", ""),)
    return doc, diagnostics, explained
