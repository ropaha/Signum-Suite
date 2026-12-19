"""Read-only Real48 hypothesis probe for modern 106-byte candidate runs."""
import argparse
import json
import re
from pathlib import Path


def real48(raw):
    if len(raw) != 6:
        raise ValueError("Real48 requires six bytes")
    if raw[0] == 0:
        return 0.0
    mantissa = int.from_bytes(raw[1:], "little")
    return (-1 if mantissa >> 39 else 1) * (1 + (mantissa & ((1 << 39)-1)) / 2**39) * 2.0**(raw[0]-129)


def inspect(data):
    positions = {m.start()-7 for m in re.finditer(b"\\x81\\x00\\x00", data)
                 if m.start() >= 7 and m.start()-7+106 <= len(data)}
    for start in sorted(positions):
        if start-106 in positions:
            continue
        run = []
        p = start
        while p in positions:
            run.append(p)
            p += 106
        if len(run) < 3 or not all(32 <= data[p] <= 126 or data[p] == 250 for p in run):
            continue
        fields = {}
        for offset in range(1, 101, 6):
            raw = [data[p+offset:p+offset+6] for p in run]
            fields[str(offset)] = {"constant": len(set(raw)) == 1,
                                   "hex": [v.hex() for v in raw],
                                   "values": [real48(v) for v in raw]}
        yield {"offset": start, "length": len(run), "fields": fields}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    args = parser.parse_args()
    reports = []
    for path in args.files:
        try:
            data = path.read_bytes()
            reports.append({"file": str(path), "size": len(data),
                            "runs": list(inspect(data)) if data.startswith(bytes.fromhex("1411cdab")) else [],
                            "modern_header": data.startswith(bytes.fromhex("1411cdab"))})
        except OSError as exc:
            reports.append({"file": str(path), "error": str(exc)})
    print(json.dumps(reports, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
