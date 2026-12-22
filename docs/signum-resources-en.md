# Signum Suite – Resource catalog

[Contents](signum-suite-en.md)

![Application interface](../images/screenshots/signum-settings-resources-en.png)

The shared catalog records font files (FNT, FN2, FN3), stones (STN), ornaments (ORN) and building blocks (BAU), including paths, file sizes, modification times and SHA-256 checksums.

- **Check resources at program startup:** Accounts for new, modified and removed resources. Unchanged files are not hashed again.
- **Rebuild resource catalog:** Recalculates all checksums. A changed Signum folder must be saved first.

If automatic checks are disabled, changes to resources may go unnoticed. The applications display a corresponding notice. A missing or incompatible catalog is still rebuilt when a valid root folder is configured.

The resources themselves are not modified. Automatic catalog updates are independent of the Analyzer's resource checks.

## Usage

Textcounter groups unambiguously resolved fonts with identical SHA-256 checksums. Analyzer can check resource references. For historical file versions ABCD0350 and ABCD0725, recognized character tables (schema 4) also support glyph validation during counting. Without a suitable catalog, structure-based counting remains unchanged.

The catalog is stored in `%LOCALAPPDATA%\Signum Textfinder\resources.json`. Read errors leave the previous catalog intact.

Further information: [Settings](signum-settings-en.md#settings-resources) · [File formats and versions](signum-formats-en.md).
