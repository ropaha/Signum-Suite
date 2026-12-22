"""Locate candidate format-related strings without executing the binary."""
import argparse
import json
from pathlib import Path

TERMS = (
    "TBLVersion1013_DontLoadFNTBlockMatrix", "TBLGetZiTextShown",
    "TBLGetZiBi_BData", "TBLGetZiFontID", "TBLOpen", "NoCoFNT",
    "Signum DOS Dateiformat erzeugen",
)


def inspect(data):
    result = {}
    for term in TERMS:
        hits = {}
        for encoding in ("ascii", "utf-16le"):
            needle = term.encode(encoding)
            offsets = []
            start = 0
            while (offset := data.find(needle, start)) >= 0:
                offsets.append(hex(offset))
                start = offset + len(needle)
            hits[encoding] = offsets
        result[term] = hits
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(args.exe.read_bytes()), indent=2))
