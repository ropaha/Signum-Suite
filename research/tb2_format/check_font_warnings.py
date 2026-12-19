"""V97: read-only investigation of historical glyph count warnings."""
import argparse
import hashlib
import json
import ntpath
from collections import Counter, defaultdict
from pathlib import Path

from tb2.document_model import GlyphKind, ParseStatus
from tb2.document_parser import parse_document
from tb2.resource_catalog import catalog_path

FORMATS = {"ABCD0350", "ABCD0725"}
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
GROTESK2_SHA256 = "eb3a4900ed574aeb5529aed49a40142db8a264c11d0d00f49fe785acb6b7bdc4"
GROTESK2_INVALID = {0x3f, 0x73}
GROTESK2_FALLBACK = {0x84: 0x41, 0x8e: 0x41, 0x94: 0x4f,
                     0x99: 0x4f, 0x81: 0x55, 0x9a: 0x55, 0xe1: 0x42}


def recover_verified_tables(entries, root):
    for entry in entries:
        if entry.get("sha256") != GROTESK2_SHA256:
            continue
        try:
            data = (Path(root) / entry["path"]).read_bytes()
        except (OSError, KeyError, TypeError):
            continue
        if hashlib.sha256(data).hexdigest() == GROTESK2_SHA256:
            entry["character_codes"] = sorted(set(data[122:165]) - GROTESK2_INVALID)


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


def classify(font, code, index):
    candidates = index.get(key(font), [])
    if not candidates:
        return "unresolved", []
    hashes = {e.get("sha256") for e in candidates}
    paths = [e["path"] for e in candidates]
    if len(candidates) > 1 and (len(hashes) != 1 or None in hashes):
        return "ambiguous", paths
    tables = [e.get("character_codes") for e in candidates]
    if any(not isinstance(t, list) or not t for t in tables):
        return "unresolved", paths
    if any(set(t) != set(tables[0]) for t in tables):
        return "ambiguous", paths
    codes = set(tables[0])
    upper = {0x84: 0x8e, 0x94: 0x99, 0x81: 0x9a}.get(
        code, code - 32 if 0x61 <= code <= 0x7a else code)
    special = hashes == {GROTESK2_SHA256}
    if special and code in GROTESK2_INVALID:
        return "absent", paths
    if code in codes:
        return "present", paths
    replacement = (GROTESK2_FALLBACK if special else GLYPH_FALLBACKS.get(key(font), {})).get(code)
    if replacement in codes:
        return "replacement", paths
    if upper in codes:
        return "uppercase", paths
    return "absent", paths


def investigate(doc, data, index):
    counts = Counter()
    details = []
    for line in doc.lines:
        for glyph in line.glyphs:
            if glyph.code == 0xfa:
                counts["space"] += 1
                continue
            if glyph.kind != GlyphKind.ORDINARY:
                state, paths = "edited", []
            else:
                state, paths = classify(line.font, glyph.code, index)
            counts[state] += 1
            if state != "present":
                details.append(dict(font=line.font, code=f"{glyph.code:02X}",
                                    offset=glyph.offset, state=state, candidates=paths,
                                    plus_y_raw=data[glyph.offset+44:glyph.offset+48].hex()))
    delta = doc.stored_count - doc.expected_glyphs
    uncertain = sum(counts[k] for k in ("unresolved", "ambiguous", "edited"))
    if delta == 0:
        outcome = ("control_absent" if counts["absent"] else
                   "control_uncertain" if uncertain else "control_matching")
    else:
        outcome = ("uncertain" if uncertain else
                   "candidate_explained" if delta > 0 and counts["absent"] == delta
                   else "unexplained")
    return dict(format=doc.format_id, expected=doc.expected_glyphs,
                stored=doc.stored_count, delta=delta, counts=dict(counts),
                outcome=outcome, details=details)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--fonts", type=Path, default=catalog_path().with_name("FNT.json"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--controls", action="store_true")
    args = parser.parse_args()
    if not args.folder.is_dir():
        parser.error("folder must be a directory")
    catalog = json.loads(args.fonts.read_text(encoding="utf-8"))
    if catalog.get("resource_root"):
        recover_verified_tables(catalog["fonts"], catalog["resource_root"])
    index = index_fonts(catalog["fonts"])
    totals = Counter()
    rows = []
    errors = []
    warnings = 0
    controls = 0
    by_format = defaultdict(Counter)
    for path in sorted(args.folder.rglob("*")):
        if not path.is_file() or path.suffix.casefold() not in {".tb2", ".tbl"}:
            continue
        totals["files"] += 1
        try:
            data = path.read_bytes()
            doc = parse_document(data)
            if (doc.format_id not in FORMATS or doc.status != ParseStatus.COMPLETE
                    or doc.expected_glyphs is None):
                continue
            warning = any(d.code == "glyph_count_mismatch" for d in doc.diagnostics)
            if not warning and not args.controls:
                continue
            warnings += int(warning)
            controls += int(not warning)
            row = investigate(doc, data, index)
            row["file"] = str(path.absolute())
            if warning or row["outcome"] != "control_matching":
                rows.append(row)
            totals[row["outcome"]] += 1
            by_format[doc.format_id][row["outcome"]] += 1
        except (OSError, ValueError) as exc:
            errors.append(dict(file=str(path), error=str(exc)))
    report = dict(font_catalog=str(args.fonts), catalog_root=catalog.get("resource_root"),
                  catalog_errors=catalog.get("errors"), totals=dict(totals),
                  warnings=warnings, controls=controls, by_format=by_format, files=rows, errors=errors)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
    print(f"Warnings: {warnings}; controls: {controls}; {dict(totals)}; errors: {len(errors)}")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
