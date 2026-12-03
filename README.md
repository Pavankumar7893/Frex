# Frex

**Frex** is a Windows desktop media downloader, frame-extraction studio, video compressor and local-first file conversion studio. It combines a Python service with a dark WebView2 interface.

> Documentation version: **3.5.0**  
> Source release: **v3.5.0** (the matching Windows installer is not yet rebuilt).  
> Platform: **Windows 10/11**  
> Processing: **local on your PC**

## Features

- Single-video downloads and sequential batch queues powered by `yt-dlp`.
- Video quality and output-format selection.
- Fast and precise trim options where supported by the source and FFmpeg.
- Opt-in advanced account/cookie controls. They remain disabled unless explicitly enabled in the UI.
- Frame Extractor with custom sampling rate (0.1–30 FPS), paginated previews, per-frame selection, select/deselect/invert, selected-frame export, and full-range extraction.
- PNG and high-quality JPG frame exports packaged as ZIP files.
- **Video Size Studio:** local FFmpeg-based MP4 compression with H.264/H.265 CPU and verified H.264/H.265/AV1 hardware encoders when the installed FFmpeg build and GPU driver support them.
- CPU/GPU encoder toggle with live hardware probing; suggested CPU thread count is based on detected logical cores.
- Five compression modes: target size by percentage, target size in MB, quality (CRF/CQ), output resolution, and maximum bitrate. Percentage/MB modes use two-pass CPU encoding for more predictable size; byte-exact output sizing is not guaranteed.
- Compression progress, cancellation, output-size comparison, and older-device compatibility (H.264, 8-bit 4:2:0, AAC-LC, MP4 fast-start).
- **Google Colab GPU handoff:** open the notebook in the user's own Colab session, upload a local video copy, choose an available encoder, and download the result. Frex does not receive or store that file.
- **Desktop YouTube Thumbnail Extractor:** preview available max-resolution, standard and high-quality thumbnail images and download each size directly from YouTube.
- Batch Frame Studio: sequential extraction for up to 25 video URLs, with shared FPS/time-range/format settings and cancellation.
- YouTube Thumbnail Downloader with three previewable variants: max resolution (`maxresdefault`), standard (`sddefault`), and high quality (`hqdefault`); download each available image directly.
- Structured batch ZIP: numbered per-video folders, full-resolution frames, per-video `metadata.json`, plus batch `manifest.json` and `manifest.csv`; aggregate cap of 50,000 frames per batch.
- Native Windows desktop window using `pywebview` and Microsoft Edge WebView2.
- **Omni Converter (desktop):** batch conversion for common image, audio/video, document, presentation, spreadsheet, structured-data and archive formats. The output catalogue is based on local engine detection.
- Image conversion through Pillow: PNG, JPEG, WebP, AVIF, BMP, TIFF, GIF, ICO and image-to-PDF where the installed build supports the writer.
- Audio/video conversion through FFmpeg: common MP4/MKV/MOV/WebM/AVI/GIF outputs and MP3/M4A/AAC/WAV/FLAC/OGG/Opus/AIFF outputs, but only when the installed FFmpeg binary exposes the required encoders.
- Structured data conversion using Python's built-in JSON/JSONL/CSV/TSV/XML support plus PyYAML for YAML. Supports JSON/JSONL/CSV/TSV/XML/YAML interchange.
- XLSX conversion through openpyxl: CSV/TSV/JSON/XML/YAML table data to XLSX, and XLSX active worksheet to CSV/JSON. Office formats beyond XLSX use LibreOffice when installed.
- Document and presentation conversion through optional LibreOffice or Pandoc. The available output formats vary by detected engine.
- Archive repacking through Python's standard library: ZIP, TAR, TAR.GZ, TAR.BZ2 and TAR.XZ. Archive extraction is path-checked and bounded to 10,000 files / 4 GiB per input.
- Multi-file batches up to 100 items, one output format per batch, output folder selection, per-file status, cancellation, unique output names and preservation of original files.
- Optional HEIC/HEIF decoding through pillow-heif and optional PDF-to-image rendering through PyMuPDF, when installed and compatible with the user's Python version.


## Frex Web Studio (GitHub Pages + Render)

The public web interface is hosted by GitHub Pages. It now has:
- Browser-local frame extraction for video files selected from the user's device. The files are processed in the browser and are not uploaded to Frex.
- YouTube thumbnail preview and download.
- A cloud video-download tab that calls the optional Render API in `render_api/`.

The Render API is **experimental and is not deployed yet**. To deploy it, sign in to Render, connect the GitHub repository, create a Blueprint from this repository's `render.yaml`, and keep the web service on the **Free** plan. The API is designed for temporary public-media downloads; it does not support account cookies, DRM, private videos, permanent hosting, or persistent user files.

Render Free is suitable for a hobby/demo backend, not reliable production. Free web services have limited CPU/RAM, sleep after 15 minutes without traffic, and use an ephemeral filesystem. Render may restart them at any time, so in-progress jobs and temporary output can be lost. The Hobby workspace currently includes 5 GB monthly outbound bandwidth; exceeding it can suspend free services if no payment method is attached, or incur overage charges if a payment method is attached. Check Render's current usage and pricing before using large downloads.

## Google Colab GPU handoff

Open the notebook from Video Size Studio or directly at:
[Frex GPU Compressor on Google Colab](https://colab.research.google.com/github/Pavankumar7893/Frex/blob/main/colab/Frex_GPU_Compressor.ipynb).

The notebook runs in the user's own Google Colab session. The user uploads a copy of the source video to that runtime and downloads the compressed result from Colab; Frex does not receive or store the video. The notebook checks `nvidia-smi` and FFmpeg's NVENC encoder availability before offering NVIDIA GPU encoding, and offers CPU encoders when a supported GPU encoder is unavailable.

**Free Colab GPU access is not guaranteed.** Google dynamically restricts free-tier GPU availability, does not publish fixed usage limits, and may end idle or long-running sessions. The official FAQ currently says free runtimes can run for at most 12 hours depending on availability and usage patterns; actual sessions may be shorter. See the [official Colab FAQ](https://research.google.com/colaboratory/faq.html). The notebook uses Colab's notebook interface; it does not expose a Colab worker as a Frex web service.

## Windows installer status

The v3.5.0 release is currently **source-only**. A matching one-click Windows installer has not yet been rebuilt and tested, so there is no v3.5.0 installer ZIP attached to the release. Do not use the older `release/Frex_Windows_Desktop_Installer.zip` as a v3.5.0 build; it does not include the Omni Converter or the other current release features.

To use the v3.5.0 source now, follow the developer setup below. A refreshed no-terminal Windows installer should be published only after it has been regenerated and tested against this source revision.

## Developer setup

Requirements: Windows 10/11, Python 3.10+, Microsoft Edge WebView2 Runtime, and an internet connection for Python packages / downloader updates.

```powershell
py -m pip install -r requirements.txt
py app/Frex_3_1.py --desktop
```

The installer is a VBScript wrapper for user-level setup; source files are in `app/` and installer files are in `installer/`.

## Runtime dependencies

- `pywebview` — native desktop window.
- `yt-dlp` — supported-source metadata and media downloads.
- `imageio-ffmpeg` — FFmpeg helper used by frame extraction and media conversion if system FFmpeg is unavailable.
- `Pillow` — image conversion.
- `openpyxl` — XLSX workbook conversion.
- `PyYAML` — YAML structured-data conversion.
- Optional `LibreOffice` — office, PDF and presentation conversions.
- Optional `Pandoc` — markup and document conversions.
- Optional `pillow-heif` — HEIC/HEIF image support.
- Optional `PyMuPDF` — PDF page rendering to images.
- Microsoft Edge WebView2 Runtime — Windows web rendering.

These dependencies are installed on the user's machine by the installer or via `requirements.txt` for development.

## Privacy and local processing

- The local application service binds to `127.0.0.1` (loopback); it is not intended as a network server.
- Media processing and frame generation happen locally.
- Account/cookie support is opt-in. Keep browser sessions and exported cookie files private. Frex does not intentionally write cookie contents to its activity log.
- Video URLs are passed to `yt-dlp`; the media host/platform may receive the requests required to retrieve the media.

## Limitations

- This is a Python-powered Windows desktop app, not a self-contained or publisher-signed installer executable.
- Download availability depends on `yt-dlp` support, source accessibility, and the user's rights/access to the media.
- Frame export is limited by source duration, FPS, available storage, and the app's built-in frame-count safeguards.
- Thumbnail Downloader currently supports YouTube video URLs and only offers image variants that YouTube actually serves; some videos do not have all three sizes.
- Omni Converter is capability-aware, not a magical universal translator. Proprietary, encrypted, DRM-protected, application-specific and unsupported binary formats cannot be converted by a generic extension change. LibreOffice and Pandoc are optional external installs; document layout and metadata can change. XLSX-to-CSV/JSON reads the active worksheet only. PDF-to-image supports one-page export per file when optional PyMuPDF is installed.
- Some trim / merge / format combinations require FFmpeg.
- Video compression is CPU-intensive. H.265 software encoding can take substantially longer than H.264, especially on low-power processors. Target-size modes use two-pass encoding and produce an approximate target size; container overhead and audio encoding mean byte-exact sizes cannot be guaranteed. GPU encoders are offered only when detected and successfully initialized by the installed FFmpeg build.

## Project status

The 3.5.0 source adds the capability-aware Omni Converter to v3.4.0's hardware-aware video compression, Google Colab notebook handoff and desktop YouTube Thumbnail Extractor. The matching Windows installer ZIP has not yet been rebuilt and tested against this source revision; v3.5.0 is therefore a source release until a refreshed installer is generated and verified separately. The public Frex Web Studio remains separate; this Omni Converter workspace is part of the Windows desktop app. The Android Studio project and Android release are not included in this repository version.

## License

This project is distributed under the MIT License. See [`LICENSE`](LICENSE). Third-party dependencies retain their own licenses.
