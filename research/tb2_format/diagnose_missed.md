# Diagnose entirely missed ABCD1114 files

Run from repository root:
```powershell
python research/tb2_format/diagnose_missed.py "C:\Stein\SignumNext\TBL" --output missed_report.json
```

Only files with no structure lines are passed to production extraction.
For files with production glyphs, inspect production header candidates (not necessarily accepted lines). Report font names, padding statistics, count, marker, stride and rejection reasons. Reasons may overlap and are diagnostic hypotheses, not proof. No glyph text or raw header bytes exported. Relative paths optional via --include-paths. Font names may contain custom names; review report before sharing. No production changes.
