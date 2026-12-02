# Frex

**Frex** is a Windows desktop video downloader and frame-extraction studio. It combines a local Python service with a dark WebView2 interface.

> Documentation version: **3.4.0**  
> Source release: **v3.4.0** (the matching Windows installer is not yet rebuilt).  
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

## Install (no terminal required)

1. Download `Frex_Windows_Desktop_Installer.zip` from the latest GitHub Release.
2. In File Explorer, right-click the ZIP and choose **Extract All**.
3. Open the extracted folder and double-click `Setup_Frex.vbs`.
4. The setup checks for Python and WebView2, installs the required Python components, and creates Desktop and Start Menu shortcuts.
5. Launch Frex from its Desktop or Start Menu shortcut.

See [`installer/README_Frex.txt`](installer/README_Frex.txt) for troubleshooting and install details.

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
- `imageio-ffmpeg` — FFmpeg helper used by frame extraction if system FFmpeg is unavailable.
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
- Some trim / merge / format combinations require FFmpeg.
- Video compression is CPU-intensive. H.265 software encoding can take substantially longer than H.264, especially on low-power processors. Target-size modes use two-pass encoding and produce an approximate target size; container overhead and audio encoding mean byte-exact sizes cannot be guaranteed. GPU encoders are offered only when detected and successfully initialized by the installed FFmpeg build.

## Project status

The `release/v3.4.0` branch contains source updates for hardware-aware video compression, the Google Colab notebook handoff, and the desktop YouTube Thumbnail Extractor. The matching Windows installer ZIP has not yet been rebuilt and tested against this source revision; the v3.4.0 release will therefore be labelled as a source release unless a refreshed installer is generated and verified separately. The Android Studio project and Android release are not included in this repository version.

## License

This project is distributed under the MIT License. See [`LICENSE`](LICENSE). Third-party dependencies retain their own licenses.
