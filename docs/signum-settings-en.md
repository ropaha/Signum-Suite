# Signum – Settings

[Contents](signum-suite-en.md)

Textfinder, Textcounter and Analyzer use a shared settings dialog. Settings are stored locally and shared across applications. Open the dialog using **Settings**.

## General {#settings-general}

![Application interface](../images/screenshots/signum-settings-general-en.png)

- **Language:** Select German or English. The interface language can be changed without restarting. Previously selected retired languages fall back to English if available, otherwise German.
- **Remember last window size:** Saves the size of individual windows (enabled by default). Window positions are not saved. When disabled, windows open at their minimum size. Previously saved sizes are retained.

## Directories {#settings-directories}

![Application interface](../images/screenshots/signum-settings-directories-en.png)

- **Signum folder:** Root folder of the Signum installation. It must contain the subfolders `TBL`, `FNT`, `STN`, `ORN` and `BAU`. The TBL folder is derived automatically.
- **Export folder:** Shared directory for exports, including the list of unsupported file versions.
- **Select folder …:** Opens the folder selection dialog. Entered directories are validated when saving.

The folder selector in the main window offers the TBL folder and up to ten recently used subfolders. History is stored separately for each root folder. When the Signum folder changes, the resource catalog is rebuilt before saving.

## Resource catalog {#settings-resources}

![Application interface](../images/screenshots/signum-settings-resources-en.png)

The shared catalog records font files (FNT, FN2, FN3), stones (STN), ornaments (ORN) and building blocks (BAU), including paths, file sizes, modification times and SHA-256 checksums.

- **Check resources at program startup:** Accounts for new, modified and removed resources. Unchanged files are not hashed again.
- **Rebuild resource catalog:** Recalculates all checksums. A changed Signum folder must be saved first.

If automatic checks are disabled, changes to resources may go unnoticed. The applications display a corresponding notice. A missing or incompatible catalog is still rebuilt when a valid root folder is configured.

The resources themselves are not modified. Automatic catalog updates are independent of the Analyzer's resource checks.


Further information: [Resource catalog](signum-resources-en.md).

## Search and processing {#settings-search}

![Application interface](../images/screenshots/signum-settings-search-en.png)

- **Include subfolders:** Includes subfolders of the selected directory in processing.
- **Whole words only:** Restricts text searches to matches at word boundaries.
- **Match case:** Distinguishes uppercase and lowercase letters when searching.

The last two options apply to text searches; not every setting is relevant to every application.

## Analyzer {#settings-analyzer}

![Application interface](../images/screenshots/signum-settings-analyzer-en.png)

- **Include ignored review items:** Includes previously ignored review items in warning and review counts again. File, character and line totals remain unchanged.
- **Check resources:** Checks resource references in the examined files during analysis. Results are then available via **Resources**.

For more information, see [Signum Analyzer](signum-analyzer-en.md).

## Save and cancel

**Save** applies changed settings. **Cancel**, Escape or closing the window discards unsaved changes after confirmation if changes exist. A manual catalog rebuild that has already been performed is independent of this.

Shared settings are stored in `%LOCALAPPDATA%\Signum Suite\settings.json`. An existing `TB2-Textfinder.json` is automatically migrated if the new file does not exist. The old file remains unchanged.

## User guides

- [Signum Textfinder](signum-textfinder-en.md)
- [Signum Textcounter](signum-textcounter-en.md)
- [Signum Analyzer](signum-analyzer-en.md)

For more information, see [File formats and versions](signum-formats-en.md).

## Migration to Signum Suite

On first access, settings, the ignore list and a catalog with the current schema are copied from the former `%LOCALAPPDATA%\Signum Textfinder` directory. An existing new directory takes precedence. The old directory is unchanged; offline help is rebuilt. If copying fails, migration is not published and is retried on the next access.
