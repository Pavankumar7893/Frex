"""Frex Omni Converter — local, capability-aware file conversion.

The converter is intentionally modular: Pillow handles raster images, FFmpeg handles
audio/video, Pandoc and LibreOffice handle documents when installed, openpyxl handles
XLSX, and Python's standard library handles common structured data and archives.
It never uploads user files to a cloud service.
"""
from __future__ import annotations

import csv
import io
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import threading
import time
import uuid
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Any


IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".avif", ".bmp", ".tif", ".tiff", ".gif", ".ico", ".jfif", ".jp2", ".j2k", ".pcx", ".ppm", ".pgm", ".pbm", ".sgi", ".heic", ".heif"}
VIDEO_EXTS = {".mp4", ".m4v", ".mkv", ".mov", ".webm", ".avi", ".gif", ".mpg", ".mpeg", ".ts", ".mts", ".m2ts", ".flv", ".wmv", ".3gp", ".ogv", ".vob", ".mxf"}
AUDIO_EXTS = {".mp3", ".m4a", ".aac", ".wav", ".flac", ".ogg", ".opus", ".aiff", ".aif", ".wma", ".amr", ".alac", ".caf"}
DOCUMENT_EXTS = {".pdf", ".doc", ".docx", ".odt", ".rtf", ".txt", ".md", ".markdown", ".html", ".htm", ".epub", ".tex", ".latex", ".rst", ".asciidoc", ".ppt", ".pptx", ".odp", ".xls", ".xlsx", ".ods", ".csv"}
DATA_EXTS = {".json", ".jsonl", ".ndjson", ".csv", ".tsv", ".xml", ".yaml", ".yml"}
SPREADSHEET_EXTS = {".xlsx"}
ARCHIVE_EXTS = {".zip", ".tar", ".tgz", ".tar.gz", ".tar.bz2", ".tbz2", ".tar.xz", ".txz"}
MAX_FILES = 100
MAX_ARCHIVE_ENTRIES = 10000
MAX_ARCHIVE_UNPACK_BYTES = 4 * 1024 * 1024 * 1024
NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def _extension(path: Path) -> str:
    name = path.name.lower()
    for ext in (".tar.gz", ".tar.bz2", ".tar.xz"):
        if name.endswith(ext):
            return ext
    return path.suffix.lower()


def _unique_path(folder: Path, stem: str, suffix: str) -> Path:
    candidate = folder / (stem + suffix)
    index = 2
    while candidate.exists():
        candidate = folder / (stem + f" ({index})" + suffix)
        index += 1
    return candidate


class OmniConverter:
    def __init__(self, ffmpeg: str | None = None) -> None:
        self.ffmpeg = ffmpeg or shutil.which("ffmpeg")
        self.ffmpeg_encoders: set[str] = set()
        if self.ffmpeg:
            try:
                probe = subprocess.run([self.ffmpeg, "-hide_banner", "-encoders"], capture_output=True,
                    text=True, encoding="utf-8", errors="replace", timeout=18, creationflags=NO_WINDOW)
                import re
                self.ffmpeg_encoders = set(re.findall(
                    r"\b(libx264|aac|libmp3lame|pcm_s16le|flac|libvorbis|libopus|pcm_s16be|libvpx-vp9|mpeg4|gif)\b",
                    (probe.stdout or "") + "\n" + (probe.stderr or "")
                ))
            except Exception:
                self.ffmpeg_encoders = set()
        self.pandoc = shutil.which("pandoc")
        self.libreoffice = shutil.which("soffice") or shutil.which("libreoffice")
        try:
            from PIL import Image
            Image.init()
            self.pillow = True
        except Exception:
            self.pillow = False
        try:
            import openpyxl  # noqa: F401
            self.openpyxl = True
        except Exception:
            self.openpyxl = False
        try:
            import pillow_heif  # noqa: F401
            self.heif = True
        except Exception:
            self.heif = False
        try:
            import yaml  # noqa: F401
            self.yaml = True
        except Exception:
            self.yaml = False
        try:
            import fitz  # noqa: F401
            self.pymupdf = True
        except Exception:
            self.pymupdf = False
        self.lock = threading.RLock()
        self.job: dict[str, Any] | None = None
        self.thread: threading.Thread | None = None
        self.process: subprocess.Popen | None = None
        self.cancel_requested = False

    def capabilities(self) -> dict[str, Any]:
        groups: list[dict[str, Any]] = []
        engines = {
            "Pillow": {"available": self.pillow, "detail": "Image conversion; writable formats are checked against the installed Pillow build."},
            "pillow-heif": {"available": self.heif, "detail": "Optional HEIC/HEIF decoding and encoding plugin."},
            "FFmpeg": {"available": bool(self.ffmpeg), "detail": "Audio/video transcodes; actual codecs depend on this FFmpeg build."},
            "Pandoc": {"available": bool(self.pandoc), "detail": "Text and document markup conversion."},
            "LibreOffice": {"available": bool(self.libreoffice), "detail": "Office document, spreadsheet and presentation conversion."},
            "openpyxl": {"available": self.openpyxl, "detail": "XLSX workbook read/write."},
            "PyMuPDF": {"available": self.pymupdf, "detail": "Optional PDF page rendering to images."},
            "PyYAML": {"available": self.yaml, "detail": "Optional YAML parsing and writing."},
            "Python built-in": {"available": True, "detail": "JSON, CSV, TSV, XML and ZIP/TAR archives."},
        }
        if self.pillow:
            from PIL import Image
            Image.init()
            image_formats = [
                ("png", "PNG", "Lossless · transparency", "PNG"),
                ("jpg", "JPEG", "Photo · universal compatibility", "JPEG"),
                ("webp", "WebP", "Modern · compact", "WEBP"),
                ("avif", "AVIF", "Modern AV1 image", "AVIF"),
                ("bmp", "BMP", "Uncompressed bitmap", "BMP"),
                ("tiff", "TIFF", "Print and archival", "TIFF"),
                ("gif", "GIF", "Animated image · 256 colours", "GIF"),
                ("ico", "ICO", "Icon", "ICO"),
                ("pdf", "PDF", "Images to PDF", "PDF"),
            ]
            groups.append({"name": "Images", "engine": "Pillow", "formats": [
                {"ext": ext, "label": label, "note": note}
                for ext, label, note, key in image_formats if key in Image.SAVE
            ]})
        if self.ffmpeg:
            media_formats = [
                ("mp4", "MP4", "H.264 + AAC · broad compatibility", {"libx264", "aac"}),
                ("mkv", "MKV", "Matroska · H.264 + AAC", {"libx264", "aac"}),
                ("mov", "MOV", "QuickTime · H.264 + AAC", {"libx264", "aac"}),
                ("webm", "WebM", "VP9 + Opus", {"libvpx-vp9", "libopus"}),
                ("avi", "AVI", "Legacy compatibility", {"mpeg4", "libmp3lame"}),
                ("gif", "GIF", "Video to animated GIF", {"gif"}),
                ("mp3", "MP3", "Compressed audio", {"libmp3lame"}),
                ("m4a", "M4A / AAC", "AAC audio", {"aac"}),
                ("aac", "AAC", "AAC audio stream", {"aac"}),
                ("wav", "WAV", "Uncompressed audio", {"pcm_s16le"}),
                ("flac", "FLAC", "Lossless audio", {"flac"}),
                ("ogg", "OGG", "Vorbis audio", {"libvorbis"}),
                ("opus", "Opus", "Efficient speech/music", {"libopus"}),
                ("aiff", "AIFF", "Uncompressed audio", {"pcm_s16be"}),
            ]
            groups.append({"name": "Audio & Video", "engine": "FFmpeg", "formats": [
                {"ext": ext, "label": label, "note": note}
                for ext, label, note, required in media_formats if required.issubset(self.ffmpeg_encoders)
            ]})
        document_formats = []
        if self.libreoffice:
            document_formats = [
                {"ext": "pdf", "label": "PDF", "note": "Portable document"},
                {"ext": "docx", "label": "DOCX", "note": "Word document"},
                {"ext": "odt", "label": "ODT", "note": "OpenDocument text"},
                {"ext": "rtf", "label": "RTF", "note": "Rich text"},
                {"ext": "html", "label": "HTML", "note": "Web document"},
                {"ext": "txt", "label": "TXT", "note": "Plain text"},
                {"ext": "xlsx", "label": "XLSX", "note": "Excel workbook"},
                {"ext": "ods", "label": "ODS", "note": "OpenDocument spreadsheet"},
                {"ext": "pptx", "label": "PPTX", "note": "PowerPoint presentation"},
                {"ext": "odp", "label": "ODP", "note": "OpenDocument presentation"},
            ]
        elif self.pandoc:
            document_formats = [
                {"ext": "docx", "label": "DOCX", "note": "Word document"},
                {"ext": "odt", "label": "ODT", "note": "OpenDocument text"},
                {"ext": "rtf", "label": "RTF", "note": "Rich text"},
                {"ext": "html", "label": "HTML", "note": "Web document"},
                {"ext": "txt", "label": "TXT", "note": "Plain text"},
                {"ext": "md", "label": "Markdown", "note": "Markdown"},
                {"ext": "epub", "label": "EPUB", "note": "E-book"},
                {"ext": "tex", "label": "LaTeX", "note": "Typesetting source"},
                {"ext": "rst", "label": "reStructuredText", "note": "Technical docs"},
            ]
        if document_formats:
            groups.append({"name": "Documents & Presentations", "engine": "LibreOffice" if self.libreoffice else "Pandoc", "formats": document_formats})
        data_formats = [
            {"ext": "json", "label": "JSON", "note": "Structured data"},
            {"ext": "jsonl", "label": "JSONL", "note": "One JSON value per line"},
            {"ext": "csv", "label": "CSV", "note": "Comma-separated table"},
            {"ext": "tsv", "label": "TSV", "note": "Tab-separated table"},
            {"ext": "xml", "label": "XML", "note": "Markup data"},
        ]
        if self.yaml:
            data_formats.append({"ext": "yaml", "label": "YAML", "note": "YAML data"})
        groups.append({"name": "Data", "engine": "Python built-in" + (" + PyYAML" if self.yaml else ""), "formats": data_formats})
        if self.openpyxl:
            groups.append({"name": "Spreadsheets", "engine": "openpyxl", "formats": [
                {"ext": "xlsx", "label": "XLSX", "note": "Excel workbook"},
                {"ext": "csv", "label": "CSV", "note": "Active sheet to CSV"},
            ]})
        groups.append({"name": "Archives", "engine": "Python built-in", "formats": [
            {"ext": "zip", "label": "ZIP", "note": "Compressed archive"},
            {"ext": "tar", "label": "TAR", "note": "Uncompressed TAR"},
            {"ext": "tar.gz", "label": "TAR.GZ", "note": "Gzip-compressed TAR"},
            {"ext": "tar.bz2", "label": "TAR.BZ2", "note": "Bzip2-compressed TAR"},
            {"ext": "tar.xz", "label": "TAR.XZ", "note": "XZ-compressed TAR"},
        ]})
        return {
            "engines": engines,
            "groups": groups,
            "max_files": MAX_FILES,
            "local_only": True,
            "note": "Conversion is limited to formats supported by the installed engines. Rich document layout and some metadata may change."
        }

    def pick_inputs(self) -> dict[str, Any]:
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            selected = filedialog.askopenfilenames(
                parent=root, title="Choose files to convert",
                filetypes=[("All files", "*.*")]
            )
            root.destroy()
        except Exception as exc:
            raise RuntimeError(f"Could not open the file picker: {exc}")
        paths = [str(Path(p).resolve()) for p in selected]
        if len(paths) > MAX_FILES:
            raise ValueError(f"Choose no more than {MAX_FILES} files in one batch.")
        return {"paths": paths, "files": [self._file_info(Path(p)) for p in paths]}

    def pick_output_folder(self) -> dict[str, Any]:
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            selected = filedialog.askdirectory(parent=root, title="Choose converted-file destination")
            root.destroy()
            return {"path": str(Path(selected).resolve()) if selected else "", "cancelled": not bool(selected)}
        except Exception as exc:
            raise RuntimeError(f"Could not open the destination picker: {exc}")

    @staticmethod
    def _file_info(path: Path) -> dict[str, Any]:
        try:
            stat = path.stat()
            size = stat.st_size
        except OSError:
            size = 0
        return {"name": path.name, "path": str(path), "size": size, "size_text": _human_size(size)}

    def start(self, paths: list[str], output_dir: str, target_format: str, options: dict | None = None) -> dict[str, Any]:
        options = options or {}
        if not isinstance(paths, list) or not paths:
            raise ValueError("Choose one or more input files first.")
        if len(paths) > MAX_FILES:
            raise ValueError(f"Frex supports up to {MAX_FILES} files per conversion batch.")
        fmt = str(target_format or "").lower().lstrip(".")
        if fmt not in {x["ext"] for group in self.capabilities()["groups"] for x in group["formats"]}:
            raise ValueError("That output format is not available with the installed conversion engines.")
        folder = Path(output_dir).expanduser().resolve()
        if not folder.exists() or not folder.is_dir():
            raise ValueError("Choose an existing output folder.")
        sources = []
        for raw in paths:
            source = Path(str(raw)).expanduser().resolve()
            if not source.is_file():
                raise ValueError(f"Input file not found: {source.name}")
            if source.stat().st_size <= 0:
                raise ValueError(f"Input file is empty: {source.name}")
            sources.append(source)
        with self.lock:
            if self.job and self.job.get("status") in ("queued", "running"):
                raise RuntimeError("A conversion batch is already running.")
            job_id = uuid.uuid4().hex[:12]
            items = []
            for index, source in enumerate(sources, 1):
                items.append({
                    "index": index, "name": source.name, "source": str(source),
                    "source_size": source.stat().st_size, "status": "queued",
                    "progress": 0, "detail": "Waiting in batch", "error": None,
                    "output": "", "output_size": 0,
                })
            self.cancel_requested = False
            self.job = {
                "id": job_id, "status": "queued", "target_format": fmt,
                "output_dir": str(folder), "total": len(items), "completed": 0,
                "failed": 0, "progress": 0, "detail": "Queued",
                "items": items, "started_at": datetime.now().isoformat(timespec="seconds"),
            }
            self.thread = threading.Thread(target=self._worker, args=(job_id, options), daemon=True, name="FrexOmniConverter")
            self.thread.start()
        return {"id": job_id, "total": len(items), "status": "queued"}

    def state(self) -> dict[str, Any]:
        with self.lock:
            return json.loads(json.dumps(self.job or {"status": "idle", "items": []}))

    def cancel(self) -> None:
        with self.lock:
            self.cancel_requested = True
            proc = self.process
        if proc and proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass

    def _set_item(self, job_id: str, index: int, **updates: Any) -> None:
        with self.lock:
            if not self.job or self.job.get("id") != job_id:
                return
            item = self.job["items"][index]
            item.update(updates)
            done = sum(x["status"] in ("complete", "failed", "cancelled") for x in self.job["items"])
            self.job["completed"] = sum(x["status"] == "complete" for x in self.job["items"])
            self.job["failed"] = sum(x["status"] == "failed" for x in self.job["items"])
            self.job["progress"] = round(done * 100 / max(1, self.job["total"]))
            self.job["detail"] = item.get("detail") or item.get("status", "").title()

    def _worker(self, job_id: str, options: dict) -> None:
        with self.lock:
            job = self.job
            if not job or job.get("id") != job_id:
                return
            job["status"] = "running"
            items = list(job["items"])
            output_dir = Path(job["output_dir"])
            target = job["target_format"]
        for index, item in enumerate(items):
            with self.lock:
                cancelled = self.cancel_requested
            if cancelled:
                self._set_item(job_id, index, status="cancelled", detail="Cancelled before conversion")
                continue
            self._set_item(job_id, index, status="running", progress=10, detail="Checking source and conversion engine")
            source = Path(item["source"])
            try:
                output = self._output_path(source, output_dir, target)
                self._convert_one(source, output, target, options)
                if not output.is_file() or output.stat().st_size <= 0:
                    raise RuntimeError("The conversion engine did not create a valid output file.")
                self._set_item(job_id, index, status="complete", progress=100, detail="Converted", output=str(output), output_size=output.stat().st_size)
            except Exception as exc:
                with self.lock:
                    was_cancelled = self.cancel_requested
                status = "cancelled" if was_cancelled else "failed"
                self._set_item(job_id, index, status=status, progress=0, detail="Cancelled" if was_cancelled else "Conversion failed", error=None if was_cancelled else str(exc)[:1200])
        with self.lock:
            if self.job and self.job.get("id") == job_id:
                statuses = {x["status"] for x in self.job["items"]}
                if statuses <= {"cancelled"}:
                    self.job["status"] = "cancelled"
                elif "running" in statuses or "queued" in statuses:
                    self.job["status"] = "cancelled" if self.cancel_requested else "failed"
                elif "failed" in statuses and "complete" in statuses:
                    self.job["status"] = "partial"
                elif "failed" in statuses:
                    self.job["status"] = "failed"
                else:
                    self.job["status"] = "complete"
                self.job["progress"] = 100 if self.job["status"] in ("complete", "partial", "failed", "cancelled") else self.job["progress"]
                self.job["detail"] = f'{self.job["completed"]} converted · {self.job["failed"]} failed'
                self.job["finished_at"] = datetime.now().isoformat(timespec="seconds")
            self.process = None

    @staticmethod
    def _output_path(source: Path, folder: Path, target: str) -> Path:
        suffix = "." + target
        if target == "tar.gz":
            suffix = ".tar.gz"
        elif target == "tar.bz2":
            suffix = ".tar.bz2"
        elif target == "tar.xz":
            suffix = ".tar.xz"
        return _unique_path(folder, source.stem + "_converted", suffix)

    def _run(self, command: list[str], timeout: int = 86400) -> None:
        proc = subprocess.Popen(
            command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", errors="replace", creationflags=NO_WINDOW
        )
        with self.lock:
            self.process = proc
        start = time.monotonic()
        while proc.poll() is None:
            with self.lock:
                cancelled = self.cancel_requested
            if cancelled:
                try:
                    proc.terminate()
                except Exception:
                    pass
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                raise RuntimeError("Conversion cancelled.")
            if time.monotonic() - start > timeout:
                proc.kill()
                raise RuntimeError("Conversion timed out.")
            time.sleep(0.2)
        stdout, stderr = proc.communicate()
        with self.lock:
            self.process = None
        if proc.returncode:
            details = (stderr or stdout or "Conversion engine returned an error.").strip()
            raise RuntimeError(details[-1400:])

    def _convert_one(self, source: Path, output: Path, target: str, options: dict) -> None:
        src_ext = _extension(source)
        image_targets = {"png", "jpg", "jpeg", "webp", "avif", "bmp", "tiff", "gif", "ico", "pdf"}
        data_targets = {"json", "jsonl", "ndjson", "csv", "tsv", "xml", "yaml", "yml"}
        archive_targets = {"zip", "tar", "tar.gz", "tar.bz2", "tar.xz"}
        media_targets = {"mp4", "m4v", "mkv", "mov", "webm", "avi", "gif", "mp3", "m4a", "aac", "wav", "flac", "ogg", "opus", "aiff"}
        if target in archive_targets:
            self._convert_archive(source, output, target)
            return
        if src_ext in DATA_EXTS and target in data_targets:
            self._convert_data(source, output, src_ext, target)
            return
        if self.openpyxl and (
            (src_ext == ".xlsx" and target in {"csv", "json"}) or
            (target == "xlsx" and src_ext in DATA_EXTS)
        ):
            self._convert_spreadsheet(source, output, src_ext, target)
            return
        if src_ext == ".pdf" and target in image_targets - {"pdf"} and self.pymupdf:
            self._pdf_to_image(source, output, target)
            return
        if src_ext in IMAGE_EXTS and target in image_targets and self.pillow and (src_ext not in {".heic", ".heif"} or self.heif):
            self._convert_image(source, output, target, options)
            return
        if src_ext in VIDEO_EXTS | AUDIO_EXTS and target in media_targets and self.ffmpeg:
            self._convert_media(source, output, src_ext, target)
            return
        if src_ext in DOCUMENT_EXTS and target in DOCUMENT_EXTS and (self.libreoffice or self.pandoc):
            self._convert_document(source, output, target)
            return
        raise RuntimeError(
            f"No compatible local engine is available for .{src_ext.lstrip('.')} → .{target}. "
            "Check the engine status and supported input/output families."
        )

    def _convert_image(self, source: Path, output: Path, target: str, options: dict) -> None:
        from PIL import Image, ImageOps
        try:
            from pillow_heif import register_heif_opener
            register_heif_opener()
        except Exception:
            pass
        Image.init()
        with Image.open(source) as original:
            image = ImageOps.exif_transpose(original)
            save_format = "JPEG" if target in ("jpg", "jpeg") else ("TIFF" if target == "tiff" else target.upper())
            save_options: dict[str, Any] = {}
            if save_format == "JPEG":
                if image.mode in ("RGBA", "LA", "P"):
                    rgba = image.convert("RGBA")
                    background = Image.new("RGB", rgba.size, (255, 255, 255))
                    background.paste(rgba, mask=rgba.getchannel("A"))
                    image = background
                else:
                    image = image.convert("RGB")
                save_options.update(quality=max(1, min(100, int(options.get("quality", 90)))), optimize=True)
            elif save_format == "WEBP":
                save_options.update(quality=max(1, min(100, int(options.get("quality", 88)))), method=4)
            elif save_format == "AVIF":
                save_options.update(quality=max(1, min(100, int(options.get("quality", 70)))), speed=6)
            elif save_format == "PNG":
                save_options.update(optimize=True)
            elif save_format == "PDF":
                image = image.convert("RGB")
                save_options.update(resolution=150.0)
            multi = save_format in ("GIF", "WEBP", "TIFF") and getattr(original, "n_frames", 1) > 1
            if multi:
                frames = []
                durations = []
                for frame_index in range(original.n_frames):
                    original.seek(frame_index)
                    frame = ImageOps.exif_transpose(original.copy())
                    if save_format == "TIFF":
                        frame = frame.copy()
                    elif save_format == "WEBP":
                        frame = frame.convert("RGBA")
                    elif save_format == "GIF":
                        frame = frame.convert("P", palette=Image.Palette.ADAPTIVE)
                    frames.append(frame)
                    durations.append(original.info.get("duration", 100))
                animation_options = {}
                if save_format in ("GIF", "WEBP"):
                    animation_options = {"duration": durations, "loop": original.info.get("loop", 0)}
                frames[0].save(output, format=save_format, save_all=True, append_images=frames[1:],
                               **animation_options, **save_options)
            else:
                image.save(output, format=save_format, **save_options)

    def _pdf_to_image(self, source: Path, output: Path, target: str) -> None:
        import fitz
        from PIL import Image
        document = fitz.open(source)
        if len(document) != 1:
            raise RuntimeError("PDF-to-image currently exports one page. Split the PDF first or use an image sequence workflow.")
        pix = document[0].get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
        image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        fmt = "JPEG" if target in ("jpg", "jpeg") else ("TIFF" if target == "tiff" else target.upper())
        save_options = {"quality": 92} if fmt == "JPEG" else {}
        image.save(output, format=fmt, **save_options)

    def _convert_media(self, source: Path, output: Path, src_ext: str, target: str) -> None:
        source_is_video = src_ext in VIDEO_EXTS
        target_is_audio = target in {"mp3", "m4a", "aac", "wav", "flac", "ogg", "opus", "aiff"}
        target_is_video = target in {"mp4", "m4v", "mkv", "mov", "webm", "avi", "gif"}
        if target_is_video and not source_is_video and src_ext in AUDIO_EXTS:
            raise RuntimeError("Audio cannot be converted into a video without a visual track.")
        cmd = [self.ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(source), "-map_metadata", "0"]
        if target_is_audio:
            cmd += ["-vn"]
            codec = {
                "mp3": ["-c:a", "libmp3lame", "-b:a", "192k"],
                "m4a": ["-c:a", "aac", "-b:a", "192k"],
                "aac": ["-c:a", "aac", "-b:a", "192k"],
                "wav": ["-c:a", "pcm_s16le"],
                "flac": ["-c:a", "flac"],
                "ogg": ["-c:a", "libvorbis", "-q:a", "5"],
                "opus": ["-c:a", "libopus", "-b:a", "128k"],
                "aiff": ["-c:a", "pcm_s16be"],
            }[target]
            cmd += codec
        else:
            codec = {
                "mp4": ["-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart"],
                "m4v": ["-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k"],
                "mov": ["-c:v", "libx264", "-preset", "medium", "-crf", "21", "-c:a", "aac", "-b:a", "160k"],
                "mkv": ["-c:v", "libx264", "-preset", "medium", "-crf", "21", "-c:a", "aac", "-b:a", "160k"],
                "webm": ["-c:v", "libvpx-vp9", "-crf", "31", "-b:v", "0", "-c:a", "libopus", "-b:a", "128k"],
                "avi": ["-c:v", "mpeg4", "-q:v", "4", "-c:a", "libmp3lame", "-b:a", "160k"],
                "gif": ["-vf", "fps=15,scale=960:-1:flags=lanczos", "-an"],
            }[target]
            cmd += codec
        cmd += [str(output)]
        self._run(cmd)

    def _convert_document(self, source: Path, output: Path, target: str) -> None:
        src_ext = _extension(source).lstrip(".")
        target_ext = target
        pandoc_inputs = {"md", "markdown", "txt", "html", "htm", "rst", "tex", "latex", "asciidoc", "docx", "odt", "rtf", "epub"}
        pandoc_outputs = {"md", "html", "txt", "rst", "tex", "rtf", "docx", "odt", "epub"}
        if self.pandoc and src_ext in pandoc_inputs and target_ext in pandoc_outputs and target_ext != "pdf":
            self._run([self.pandoc, "--standalone", "--output", str(output), str(source)])
            return
        if self.libreoffice:
            with tempfile.TemporaryDirectory(prefix="frex-lo-") as temp:
                cmd = [self.libreoffice, "--headless", "--convert-to", target_ext, "--outdir", temp, str(source)]
                self._run(cmd, timeout=1800)
                generated = Path(temp) / (source.stem + "." + target_ext)
                if not generated.is_file():
                    candidates = list(Path(temp).glob("*"))
                    if not candidates:
                        raise RuntimeError("LibreOffice did not produce an output file. Check whether the selected format is supported.")
                    generated = candidates[0]
                shutil.move(str(generated), str(output))
            return
        raise RuntimeError("This conversion needs LibreOffice or a compatible Pandoc reader/writer. Install one and restart Frex.")

    @staticmethod
    def _read_data(source: Path, src_ext: str) -> Any:
        raw = source.read_text(encoding="utf-8-sig")
        if src_ext in (".json",):
            return json.loads(raw)
        if src_ext in (".jsonl", ".ndjson"):
            return [json.loads(line) for line in raw.splitlines() if line.strip()]
        if src_ext == ".xml":
            root = ET.fromstring(raw)
            def node(el: ET.Element) -> Any:
                result: dict[str, Any] = {}
                if el.attrib:
                    result["@attributes"] = dict(el.attrib)
                for child in el:
                    value = node(child)
                    if child.tag in result:
                        if not isinstance(result[child.tag], list):
                            result[child.tag] = [result[child.tag]]
                        result[child.tag].append(value)
                    else:
                        result[child.tag] = value
                text = (el.text or "").strip()
                if text:
                    if result:
                        result["#text"] = text
                    else:
                        return text
                return result
            return {root.tag: node(root)}
        if src_ext in (".csv", ".tsv"):
            delimiter = "\t" if src_ext == ".tsv" else ","
            return list(csv.DictReader(io.StringIO(raw), delimiter=delimiter))
        if src_ext in (".yaml", ".yml"):
            import yaml
            return yaml.safe_load(raw)
        raise RuntimeError(f"Unsupported structured-data input: {src_ext}")

    @staticmethod
    def _to_rows(data: Any) -> list[dict[str, Any]]:
        if isinstance(data, list):
            if all(isinstance(row, dict) for row in data):
                return data
            return [{"value": item} for item in data]
        if isinstance(data, dict):
            if data and all(isinstance(value, dict) for value in data.values()):
                return [{"key": key, **value} for key, value in data.items()]
            return [{"key": key, "value": value} for key, value in data.items()]
        return [{"value": data}]

    def _convert_data(self, source: Path, output: Path, src_ext: str, target: str) -> None:
        data = self._read_data(source, src_ext)
        target_ext = "." + target
        if target in ("json", "jsonl", "ndjson"):
            if target == "json":
                output.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
            else:
                rows = data if isinstance(data, list) else [data]
                output.write_text("".join(json.dumps(row, ensure_ascii=False, default=str) + "\n" for row in rows), encoding="utf-8")
        elif target in ("csv", "tsv"):
            rows = self._to_rows(data)
            fields = list(dict.fromkeys(key for row in rows for key in row.keys()))
            delimiter = "\t" if target == "tsv" else ","
            with output.open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields or ["value"], delimiter=delimiter, extrasaction="ignore")
                writer.writeheader()
                for row in rows:
                    writer.writerow({key: json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value for key, value in row.items()})
        elif target == "xml":
            root = ET.Element("root")
            def add(parent: ET.Element, key: str, value: Any) -> None:
                safe_key = key if key and key.replace("_", "a").replace("-", "a").isalnum() and not key[0].isdigit() else "item"
                el = ET.SubElement(parent, safe_key)
                if isinstance(value, dict):
                    for child_key, child_value in value.items():
                        add(el, str(child_key), child_value)
                elif isinstance(value, list):
                    for child in value:
                        add(el, "item", child)
                elif value is not None:
                    el.text = str(value)
            add(root, "data", data)
            ET.indent(root, space="  ")
            output.write_bytes(ET.tostring(root, encoding="utf-8", xml_declaration=True))
        elif target in ("yaml", "yml"):
            import yaml
            output.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
        else:
            raise RuntimeError(f"Unsupported data output: {target}")

    def _convert_spreadsheet(self, source: Path, output: Path, src_ext: str, target: str) -> None:
        import openpyxl
        if src_ext == ".xlsx":
            workbook = openpyxl.load_workbook(source, read_only=True, data_only=False)
            sheet = workbook.active
            rows = sheet.iter_rows(values_only=True)
            values = list(rows)
            workbook.close()
            if target == "csv":
                with output.open("w", encoding="utf-8-sig", newline="") as stream:
                    writer = csv.writer(stream)
                    writer.writerows(values)
            elif target == "json":
                if not values:
                    data = []
                else:
                    headers = [str(x) if x is not None else f"column_{i+1}" for i, x in enumerate(values[0])]
                    data = [dict(zip(headers, row)) for row in values[1:]]
                output.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
            else:
                raise RuntimeError("XLSX can be converted here to CSV/JSON. Use LibreOffice for other workbook formats.")
        else:
            if target != "xlsx":
                raise RuntimeError("Structured data to spreadsheet conversion outputs XLSX.")
            if src_ext in (".csv", ".tsv"):
                raw = source.read_text(encoding="utf-8-sig")
                delimiter = "\t" if src_ext == ".tsv" else ","
                rows = list(csv.reader(io.StringIO(raw), delimiter=delimiter))
            else:
                data = self._read_data(source, src_ext)
                records = self._to_rows(data)
                headers = list(dict.fromkeys(key for record in records for key in record.keys()))
                rows = [headers]
                for record in records:
                    rows.append([
                        json.dumps(record.get(key), ensure_ascii=False, default=str)
                        if isinstance(record.get(key), (dict, list)) else record.get(key)
                        for key in headers
                    ])
            workbook = openpyxl.Workbook(write_only=True)
            sheet = workbook.create_sheet(title="Converted")
            for row in rows:
                sheet.append(row)
            workbook.save(output)

    def _convert_archive(self, source: Path, output: Path, target: str) -> None:
        with tempfile.TemporaryDirectory(prefix="frex-archive-") as temp:
            root = Path(temp)
            src_ext = _extension(source)
            if src_ext in ARCHIVE_EXTS:
                self._safe_extract(source, root, src_ext)
                base = root
            else:
                base = root / "contents"
                base.mkdir()
                shutil.copy2(source, base / source.name)
            self._pack_archive(base, output, target)

    @staticmethod
    def _safe_target(root: Path, member_name: str) -> Path:
        name = member_name.replace("\\", "/")
        pure = PurePosixPath(name)
        if pure.is_absolute() or any(part in ("..", "") for part in pure.parts):
            raise RuntimeError("Archive contains an unsafe path and was not extracted.")
        destination = (root / Path(*pure.parts)).resolve()
        if root.resolve() not in destination.parents and destination != root.resolve():
            raise RuntimeError("Archive path escapes its extraction folder.")
        return destination

    def _safe_extract(self, source: Path, root: Path, src_ext: str) -> None:
        total = 0
        count = 0
        if src_ext == ".zip":
            with zipfile.ZipFile(source) as archive:
                for info in archive.infolist():
                    if info.is_dir():
                        continue
                    count += 1
                    total += info.file_size
                    if count > MAX_ARCHIVE_ENTRIES or total > MAX_ARCHIVE_UNPACK_BYTES:
                        raise RuntimeError("Archive exceeds the safe extraction limits (10,000 files / 4 GiB).")
                    target = self._safe_target(root, info.filename)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open(info) as inp, target.open("wb") as out:
                        shutil.copyfileobj(inp, out, 1024 * 1024)
        else:
            mode = "r:gz" if src_ext in (".tgz", ".gz", ".tar.gz") else ("r:bz2" if src_ext in (".tar.bz2", ".tbz2") else ("r:xz" if src_ext in (".tar.xz", ".txz") else "r:"))
            with tarfile.open(source, mode) as archive:
                for member in archive.getmembers():
                    if not member.isfile():
                        continue
                    count += 1
                    total += member.size
                    if count > MAX_ARCHIVE_ENTRIES or total > MAX_ARCHIVE_UNPACK_BYTES:
                        raise RuntimeError("Archive exceeds the safe extraction limits (10,000 files / 4 GiB).")
                    target = self._safe_target(root, member.name)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    stream = archive.extractfile(member)
                    if stream:
                        with stream, target.open("wb") as out:
                            shutil.copyfileobj(stream, out, 1024 * 1024)

    @staticmethod
    def _pack_archive(source_dir: Path, output: Path, target: str) -> None:
        files = [p for p in source_dir.rglob("*") if p.is_file()]
        if target == "zip":
            with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
                for path in files:
                    archive.write(path, path.relative_to(source_dir).as_posix())
        else:
            mode = {"tar": "w", "tar.gz": "w:gz", "tar.bz2": "w:bz2", "tar.xz": "w:xz"}[target]
            with tarfile.open(output, mode) as archive:
                for path in files:
                    archive.add(path, arcname=path.relative_to(source_dir).as_posix(), recursive=False)

    def close(self) -> None:
        self.cancel()
