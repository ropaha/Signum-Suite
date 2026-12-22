# Controlled Real48 experiment

Hypothesis, not a confirmed format specification: the six bytes at glyph offset +1 may be Borland Real48 rather than a marker plus five unrelated bytes. Offset +7 may start another such field. The observed bytes 80 00 00 00 00 60 decode to 0.875; 81 00 00 00 00 00 decodes to 1. This alone does not establish semantics.

Create synthetic TB2 files in a separate test directory, using the same font and text (e.g. ABCDE). Save a baseline, then change only one property per copy:
- character height (e.g. 20, 40, 80 mm)
- width factor (e.g. 50%, 100%, 150%)
- spacing
- rotation
- position

Record actual UI values. Keep all other settings unchanged where possible. Do not edit production files. Run from repository root:

```powershell
python -m unittest research.tb2_format.test_probe_real48
python research/tb2_format/probe_real48.py "C:\Test\baseline.TB2" "C:\Test\height40.TB2" > real48.json
```

The probe reads only explicitly supplied files, emits no decoded text, and reports raw six-byte windows and tentative numeric interpretations. Candidate runs require the known +7 signature and ASCII/FA characters, so this is not a general parser: short runs, extended characters, alternative signatures and historical versions can be missed; false positives are possible. No JPEG exclusion is applied. Windows at +1, +7, +13 etc. are exploratory, not confirmed field boundaries. Compare repeated values, proportional changes and unchanged controls before assigning meanings. Never commit customer files or generated reports.
