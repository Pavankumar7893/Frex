# Frex 3.5.0 — Omni Converter

## What it does

Omni Converter is a desktop-only, local conversion workspace. It accepts up to 100 input files per batch, applies one chosen output format to each file, and writes results into a destination folder. The original input files are not overwritten. The converter does not upload content to a Frex cloud service.

The format catalogue is assembled from the engines actually detected on the computer. FFmpeg output choices are filtered against the encoder names in the detected FFmpeg build. A listed engine does not mean every input/output pairing is supported; Frex reports a failure for a file if that engine cannot handle that pairing.

## Conversion families

| Family | Engine | Example output formats | Notes |
|---|---|---|---|
| Images | Pillow | PNG, JPEG, WebP, AVIF, BMP, TIFF, GIF, ICO, PDF | Actual writers depend on the installed Pillow build. Lossy output quality can be adjusted. Animated GIF/WebP/TIFF inputs are preserved for supported animated targets. JPEG flattens transparency onto white. |
| Audio/video | FFmpeg | MP4, MKV, MOV, WebM, AVI, GIF, MP3, M4A, AAC, WAV, FLAC, OGG, Opus, AIFF | Only targets whose required encoders are detected are displayed. MP4 uses H.264/AAC, WebM uses VP9/Opus when available. Audio cannot be turned into a meaningful video without a visual track. |
| Documents/presentations | LibreOffice or Pandoc | PDF, DOCX, ODT, RTF, HTML, TXT, XLSX, ODS, PPTX, ODP, Markdown, EPUB, LaTeX, reStructuredText | Catalogue depends on which external engine is installed. Some conversions are lossy and complex layout, fonts, page breaks, macros, or embedded objects may change. |
| Structured data | Python built-ins + PyYAML | JSON, JSONL, CSV, TSV, XML, YAML | Converts common tabular and structured representations. Type information may be flattened when writing CSV/TSV. |
| Spreadsheets | openpyxl | XLSX, CSV, JSON | XLSX-to-CSV/JSON reads the active worksheet only. CSV/TSV/JSON/XML/YAML to XLSX creates a single worksheet. Complex formulas, formatting, macros and workbook features are not retained by the data-table route. |
| Archives | Python built-ins | ZIP, TAR, TAR.GZ, TAR.BZ2, TAR.XZ | Converts/repackages archives. A non-archive input can be wrapped into an archive. Archive entries are path-checked before extraction. |

Optional input support:
- HEIC/HEIF requires the separate `pillow-heif` plugin and a compatible Python/Pillow installation.
- PDF page-to-image conversion requires PyMuPDF. The optional PDF renderer currently exports one-page PDFs to one image; it does not split multi-page documents into a ZIP.
- LibreOffice and Pandoc are external desktop applications. Install them separately and make sure their command-line executable is discoverable on PATH, then restart Frex.

## Engine detection

| Engine | Required for |
|---|---|
| FFmpeg | Audio/video conversion |
| Pillow | Raster image conversion |
| openpyxl | XLSX conversion |
| PyYAML | YAML data input/output |
| LibreOffice (`soffice`) | Office, spreadsheet, presentation and PDF document conversions |
| Pandoc | Markup and document conversions |
| pillow-heif | HEIC/HEIF input support |
| PyMuPDF (`fitz`) | PDF page rendering to images |

The Python packages Pillow, openpyxl and PyYAML are installed by `requirements.txt`. FFmpeg is supplied through the existing `imageio-ffmpeg` dependency when a system FFmpeg executable is not found. LibreOffice, Pandoc, pillow-heif and PyMuPDF are optional and are not bundled in this source release.

## Using the workspace

1. Open **OMNI CONVERTER** in Frex.
2. Choose one or more files (up to 100).
3. Choose the destination folder.
4. Select the desired output format from the engine-grouped catalogue.
5. Adjust image quality if converting to JPEG, WebP or AVIF.
6. Start the batch. The list shows each file's status and any engine error. Cancel stops the current external process where possible and skips queued items.

Use one input family per batch where possible. Selecting mixed families is allowed, but files without a valid conversion path for the chosen output format will fail individually while the rest of the batch continues.

## Safety and correctness

- Input paths must be existing local files. The local API accepts requests only from loopback addresses.
- Output names are generated with a `_converted` suffix and collision-safe numeric suffixes. Source files are never overwritten.
- Archive extraction rejects absolute and parent-traversal paths, skips non-file TAR entries, and caps each source archive at 10,000 files and 4 GiB of uncompressed data.
- External tools run locally. User files are not transmitted to Frex.
- Converter capability detection does not validate every possible source/target combination in advance; each file conversion is checked and failures are shown instead of silently changing the file extension.
- Conversion is not lossless by default. Re-encoding video/audio, reducing image palette size, converting rich documents to plain text/markup, or flattening spreadsheets can discard quality, metadata or application-specific features.

## Known boundaries

There is no universal, lossless converter for every arbitrary binary format. Formats such as DRM-protected or encrypted content, proprietary design projects, complex 3D/CAD files, executable files, app databases and unsupported camera RAW formats need specialised software or licensed codecs. Frex intentionally does not pretend that renaming a file changes its format.
