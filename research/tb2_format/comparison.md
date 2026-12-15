# Production comparison

Run from the repository root:

```powershell
python research/tb2_format/compare_parsers.py "C:\Stein\SignumNext\TBL" --output comparison_report.json
```

Only ABCD1114 files are compared. Production counter full mode versus experimental line reader. Categories compare concatenated raw glyph bytes in document order, including FA spaces. More/less require ordered subsequence containment; otherwise different. Line boundaries and font names are compared separately (case-insensitive, slash normalization only). Counts excluding FA are also reported. Neither parser is ground truth. No text from either parser is exported. Optional --include-paths adds private relative paths for diagnosis. Default output is aggregate only. No production changes.
