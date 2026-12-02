# Frex 3.4.0 — Video Size Studio Guide

## Choose the compression method

- **Target size (percentage):** targets a percentage of the original file size. Use a value of 1–10,000%; 0% cannot produce a valid video. The final size is approximate.
- **Target size (MB):** targets an approximate MP4 size in megabytes. Audio and container overhead mean it is not byte-exact.
- **Target video quality:** uses quality-based encoding (CRF/CQ); higher compression values generally reduce quality and file size.
- **Target resolution:** sets a maximum output height. Frex preserves the aspect ratio and does not upscale smaller sources.
- **Maximum bitrate:** caps the peak video bitrate; it does not force every frame to use that bitrate.

## CPU and GPU encoding

Frex checks the encoders in the installed FFmpeg build and runs a small test encode before displaying a hardware encoder. A listed encoder is not treated as proof that the GPU driver/device is usable. Enable **Use GPU acceleration** only when a verified hardware encoder is available. The actual choices depend on your GPU, driver and FFmpeg build.

H.264 is the broad-compatibility default. H.265/HEVC and AV1 can reduce size further in some cases, but savings vary with the source and settings and playback compatibility differs. Target percentage and MB modes use two-pass CPU encoding for more predictable file sizes, so Frex switches GPU acceleration off for those modes. GPU bitrate targeting is one-pass and can deviate more from the requested size.

## Older-device compatibility

Enable this only when targeting older phones, TVs or media players. It uses conservative H.264, 8-bit 4:2:0, AAC-LC audio and fast-start MP4 settings. It may reduce compression efficiency. Compatibility mode requires H.264.

## Use Google Colab on a low-powered computer

1. Open **Video Size Studio** and use **Open Frex in Colab** when the local computer has no verified GPU encoder or has a low CPU-core count.
2. In Colab, select **Runtime → Change runtime type → GPU** if a GPU option is available.
3. Run the notebook cells, upload one copy of your source video to your own temporary Colab runtime, then choose a codec and compression method.
4. Compress and download the resulting MP4 before disconnecting the runtime.

The notebook works inside the user's own Colab session. The video is uploaded to that temporary Colab runtime, not to Frex. Free GPU access is not guaranteed; availability and session limits change dynamically. If no NVIDIA GPU or usable NVENC encoder is available, the notebook offers CPU encoders instead. Target-size mode on GPU is approximate; CPU target-size mode uses two passes.

## YouTube Thumbnail Extractor

Paste a YouTube watch, youtu.be, Shorts, live or embed URL. Frex checks the maximum-resolution, standard and high-quality thumbnail variants individually, shows the actual dimensions of available images, and enables a download for each available variant. Some videos do not have every size. No video download is required for thumbnail extraction.

## Keep in mind

Compression is resource-intensive. Keep the source file unchanged and choose a separate output destination. Make sure you have enough free disk space. Only process media you have permission to use.
