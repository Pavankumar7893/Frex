# Changelog

## 3.5.0

- Added a desktop Omni Converter workspace for batches of up to 100 files, one selected target format per batch.
- Added capability-aware local engine discovery for Pillow, FFmpeg, openpyxl, PyYAML, LibreOffice, Pandoc, and optional HEIC/PDF engines.
- Added image conversions with Pillow, including JPEG/WebP/AVIF and multi-frame GIF/WebP/TIFF handling where supported by the installed build.
- Added audio/video conversions through FFmpeg. Output formats are offered only when the required encoders are detected.
- Added document, presentation and markup conversions through optional LibreOffice or Pandoc.
- Added structured data conversion between JSON, JSONL, CSV, TSV, XML and YAML, plus XLSX conversion via openpyxl.
- Added ZIP/TAR/TAR.GZ/TAR.BZ2/TAR.XZ archive repacking with traversal checks and extraction-size/file-count limits.
- Added native multi-file picker, output-folder selection, per-item statuses, batch polling/cancellation, unique filenames and preservation of source files.
- Added Omni Converter Windows CI coverage for data, image, spreadsheet and archive conversion paths.
- Documented engine requirements, supported families, lossy conversion caveats and unsupported universal-format claims.

## 3.4.0

- Added an explicit GPU acceleration toggle that exposes only hardware encoders which pass a real FFmpeg test encode.
- Added CPU thread recommendations based on detected logical CPU count and verified GPU capability reporting.
- Added clearer CPU/GPU trade-offs and retained CPU two-pass encoding for target percentage/MB modes.
- Added a Google Colab GPU notebook handoff for lower-powered devices; users upload their video copy to their own Colab runtime.
- Added a dedicated YouTube Thumbnail Extractor workspace to the Windows desktop app with max-resolution, standard and high-quality previews and per-size downloads.
- Documented Colab's dynamic GPU availability and free-runtime limits.


## 3.3.0

- Added a dedicated YouTube Thumbnail Downloader workspace.
- Added previews for max-resolution, standard, and high-quality thumbnail variants.
- Added individual image downloads with actual preview dimensions and unavailable-quality handling.
- Restricted thumbnail retrieval to YouTube video metadata and YouTube image hosts.

## 3.2.0

- Added Batch Frame Studio for sequential frame extraction from up to 25 video URLs per batch.
- Added shared FPS, time-range, and PNG/JPG format settings for each batch.
- Added per-video progress, cancellation, partial-result packaging, and a 50,000-frame aggregate safety cap.
- Added structured batch ZIP folders with source-resolution frames and per-video `metadata.json`.
- Added batch-level `manifest.json`, `manifest.csv`, and README for organized downstream workflows.

## 3.1.1

- Added a dedicated Frame Extractor workspace.
- Added custom frame sampling rate from 0.1 to 30 FPS.
- Added paginated frame previews and individual selection controls.
- Added selected-frame and full-range ZIP exports.
- Added PNG and high-quality JPG export options.
- Retained single downloads, sequential batch queue, trimming, and opt-in advanced account settings.
- Renamed application branding to Frex.
- Added Windows WebView2 desktop installer and shortcuts.
