# File formats and versions

[Contents](signum-suite-en.md)

Textfinder, Textcounter and Analyzer use the same structure-based parser for TB2 and TBL files. The file extension alone does not determine the file version.

## Supported file versions

`FA408904`, `ABCD0350`, `ABCD0500`, `ABCD0725`, `ABCD0820`, `ABCD0830`, `ABCD0850`, `ABCD0851`, `ABCD0853`, `ABCD0854`, `ABCD1114`.

These identifiers come from the first four bytes of the file. They are not the version number of the installed Signum application. Support is based on examined sample files, not an official format specification.

## Unsupported file versions

After processing, the **Unsupported file versions** dialog opens automatically if affected files were found. If processing is cancelled, it lists the cases detected so far.

- **File version:** unknown identifier in the ABCD format family.
- **Unknown file header:** another unrecognized identifier.
- A header that is too short or an incomplete structure of a known version is reported through the usual errors and warnings, not in this list.

The list groups files by identifier and includes full paths. Use **Save list …** to export a UTF-8 TXT file. The shared export folder is used. The list is not transmitted automatically.

## Effect on results

Documents that cannot be read completely do not produce search matches or partial counts. Analyzer reports them as warnings. A missing match or a low character count therefore does not prove that the corresponding text is absent.

## Font-based glyph validation

For historical file versions `ABCD0350` and `ABCD0725`, glyph validation checks stored characters against the character tables of unambiguously resolved Signum fonts in the matching resource catalog. Known character substitutions are taken into account. Characters confirmed to be non-renderable are excluded from counts; unresolved characters are retained and may trigger warnings. Without a suitable catalog, structure-based counting remains unchanged. Text searches continue to use the original stored characters. Files are not modified.

## Report unknown formats

See [Report a bug](../README_EN.md#report-a-bug). The version list can help identify the issue. Check its paths for confidential information before sharing. Send sample files privately and only if you have permission to share them.

## User guides

[Textfinder](signum-textfinder-en.md) · [Textcounter](signum-textcounter-en.md) · [Analyzer](signum-analyzer-en.md) · [Settings](signum-settings-en.md)
