# TB2 format research

Independent, read-only console experiments. Python 3.10+; no extra dependencies for this first stage. Run from repository root:

    py -3 research/tb2_format/inspect_exe.py "C:\Stein\SignumNext\SignumNext.exe"
    py -3 research/tb2_format/inspect_glyphs.py "C:\Stein\SignumNext\TBL" --recursive > glyphs.json

The JSON contains aggregate candidate counts, not customer text or filenames. Candidate signatures are not proof of glyph boundaries. JPEG payloads may produce false positives. Do not commit proprietary binaries or customer documents. See findings.md.
