"""Prepare official release notes without publishing or creating tags."""
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def release_section(changelog, version):
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("Expected release version X.Y.Z")
    headings = list(re.finditer(r"^##[ \t]+([^\n]+)$", changelog, re.MULTILINE))
    matches = [i for i, h in enumerate(headings)
               if re.match(r"^\[" + re.escape(version) + r"\](?:\s|$)", h.group(1))]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one changelog section for {version}")
    i = matches[0]
    end = headings[i + 1].start() if i + 1 < len(headings) else len(changelog)
    section = changelog[headings[i].end():end].strip()
    if not section:
        raise ValueError(f"Empty changelog section for {version}")
    return section


def compose_notes(section, generated):
    if not isinstance(generated, str) or not generated.strip():
        raise ValueError("Missing generated GitHub notes")
    body = re.sub(r"^## What's Changed[ \t]*\r?$", "## Pull Requests",
                  generated.strip(), count=1, flags=re.MULTILINE)
    if body == generated.strip():
        body = "## Pull Requests\n\n" + body
    return "## What's Changed\n\n" + section + "\n\n" + body + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version")
    parser.add_argument("--validate", action="store_true")
    parser.add_argument("--generated", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        section = release_section((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), args.version)
        if args.validate:
            return
        if not args.generated or not args.output:
            parser.error("--generated and --output are required")
        generated = json.loads(args.generated.read_text(encoding="utf-8-sig"))
        args.output.write_text(compose_notes(section, generated["body"]), encoding="utf-8")
    except (ValueError, KeyError, OSError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
