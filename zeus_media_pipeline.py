"""
ZEUS Global Market Intelligence — Integrated Media & Video Pipeline
Combines:
- yt-dlp (URL video/metadata/audio extraction for YouTube, Instagram, TikTok, X)
- ffmpeg (via imageio-ffmpeg or system PATH for real duration, resolution, audio extraction)
- faster-whisper (local speech-to-text transcription for real video analysis)
- edge-tts (FREE Microsoft Neural TTS voiceovers — Turkish, English, German, Arabic)
- HyperFrames (HTML5 animated composition generator ready for `hyperframes render`)
"""

from __future__ import annotations

import asyncio
import html
import os
import re
import shutil
import subprocess
import tempfile
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple


EDGE_TTS_VOICES: Dict[str, str] = {
    "Turkish Male — Ahmet (Authoritative)": "tr-TR-AhmetNeural",
    "Turkish Female — Emel (Warm Clinical)": "tr-TR-EmelNeural",
    "English Male — Andrew (Executive)": "en-US-AndrewNeural",
    "English Female — Ava (Clear Scientific)": "en-US-AvaNeural",
    "German Male — Conrad": "de-DE-ConradNeural",
    "Arabic Male — Hamed (GCC)": "ar-SA-HamedNeural",
}


def get_ffmpeg_path() -> Optional[str]:
    """Resolve ffmpeg executable from system PATH or imageio-ffmpeg."""
    sys_ff = shutil.which("ffmpeg")
    if sys_ff:
        return sys_ff
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def get_hyperframes_cli_script() -> Optional[str]:
    """Locate the installed HyperFrames plugin-cli.mjs script if present."""
    candidates = [
        os.path.expanduser(r"~\.gemini\config\skills\hyperframes\scripts\plugin-cli.mjs"),
        os.path.join(".agents", "skills", "hyperframes", "scripts", "plugin-cli.mjs"),
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


def get_media_stack_status() -> Dict[str, bool]:
    """Return availability status of all 5 integrated media tools."""
    def _has_mod(name: str) -> bool:
        try:
            __import__(name)
            return True
        except Exception:
            return False

    return {
        "yt-dlp": _has_mod("yt_dlp"),
        "ffmpeg": bool(get_ffmpeg_path()),
        "whisper": _has_mod("faster_whisper") or _has_mod("whisper"),
        "edge-tts": _has_mod("edge_tts"),
        "HyperFrames": bool(get_hyperframes_cli_script()) or bool(shutil.which("hyperframes")),
    }


def synthesize_edge_tts(
    text: str,
    voice: str = "tr-TR-AhmetNeural",
    rate: str = "+0%",
) -> Tuple[Optional[bytes], Optional[str]]:
    """
    Generate free neural voiceover MP3 bytes using Microsoft Edge TTS.
    Returns (mp3_bytes, error_message).
    """
    clean = (text or "").strip()
    if not clean:
        return None, "Voiceover text is empty."
    try:
        import edge_tts
    except Exception as exc:
        return None, f"edge-tts is not installed: {exc}"

    async def _run() -> bytes:
        comm = edge_tts.Communicate(clean, voice=voice, rate=rate)
        chunks = bytearray()
        async for msg in comm.stream():
            if msg["type"] == "audio":
                chunks.extend(msg["data"])
        return bytes(chunks)

    try:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                mp3 = pool.submit(lambda: asyncio.run(_run())).result(timeout=45)
        else:
            mp3 = asyncio.run(_run())
        return (mp3, None) if mp3 else (None, "EdgeTTS returned empty audio.")
    except Exception as exc:
        return None, f"EdgeTTS error: {exc}"


def _probe_video_with_ffmpeg(video_path: str) -> Dict[str, Any]:
    """Extract duration (sec) and resolution using ffmpeg stderr output."""
    ff = get_ffmpeg_path()
    info = {"duration_sec": 0.0, "resolution": "Unknown"}
    if not ff or not os.path.exists(video_path):
        return info
    try:
        proc = subprocess.run(
            [ff, "-i", video_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=15,
        )
        err = proc.stderr or ""
        dm = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", err)
        if dm:
            info["duration_sec"] = round(int(dm.group(1)) * 3600 + int(dm.group(2)) * 60 + float(dm.group(3)), 1)
        rm = re.search(r"Video:.*?,\s*(\d{3,4}x\d{3,4})", err)
        if rm:
            info["resolution"] = rm.group(1)
    except Exception:
        pass
    return info


def _extract_audio_wav(video_path: str, wav_path: str) -> bool:
    """Extract mono 16kHz WAV audio from video using ffmpeg for Whisper."""
    ff = get_ffmpeg_path()
    if not ff:
        return False
    try:
        proc = subprocess.run(
            [ff, "-y", "-i", video_path, "-vn", "-ac", "1", "-ar", "16000", "-f", "wav", wav_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=60,
        )
        return proc.returncode == 0 and os.path.exists(wav_path) and os.path.getsize(wav_path) > 500
    except Exception:
        return False


def transcribe_audio_whisper(audio_path: str, model_size: str = "tiny") -> Tuple[str, List[Dict[str, Any]], Optional[str]]:
    """Transcribe audio file using faster-whisper (local CPU)."""
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel(model_size, device="cpu", compute_type="int8")
        segs, info = model.transcribe(audio_path, beam_size=1)
        out_segs = []
        texts = []
        for s in segs:
            t = (s.text or "").strip()
            if t:
                texts.append(t)
                out_segs.append({"start": round(s.start, 1), "end": round(s.end, 1), "text": t})
        return " ".join(texts).strip(), out_segs, None
    except Exception as exc:
        return "", [], f"Whisper transcription skipped: {exc}"


def analyze_video_source(
    video_url: str = "",
    uploaded_bytes: Optional[bytes] = None,
    uploaded_filename: str = "",
    run_whisper: bool = True,
) -> Dict[str, Any]:
    """
    Analyze a real video from either:
    - A URL (YouTube, Instagram, TikTok, X via yt-dlp)
    - An uploaded local video file (.mp4/.mov/.webm via ffmpeg + faster-whisper)
    Returns real duration, resolution, title, metadata, and spoken transcript.
    """
    tmp_dir = tempfile.mkdtemp(prefix="zeus_vid_")
    result: Dict[str, Any] = {
        "ok": False,
        "source_type": "",
        "title": "",
        "duration_sec": 0.0,
        "resolution": "Unknown",
        "transcript": "",
        "segments": [],
        "views": None,
        "likes": None,
        "uploader": "",
        "warning": "",
    }

    if uploaded_bytes:
        ext = os.path.splitext(uploaded_filename or "video.mp4")[1] or ".mp4"
        vid_path = os.path.join(tmp_dir, f"input{ext}")
        with open(vid_path, "wb") as f:
            f.write(uploaded_bytes)
        probe = _probe_video_with_ffmpeg(vid_path)
        result.update({
            "ok": True,
            "source_type": "Uploaded Video File",
            "title": uploaded_filename or "Uploaded Video",
            "duration_sec": probe["duration_sec"] or 30.0,
            "resolution": probe["resolution"],
        })
        if run_whisper:
            wav_path = os.path.join(tmp_dir, "audio.wav")
            if _extract_audio_wav(vid_path, wav_path):
                txt, segs, w_err = transcribe_audio_whisper(wav_path)
                result["transcript"] = txt
                result["segments"] = segs
                if w_err:
                    result["warning"] = w_err
            else:
                result["warning"] = "No audio track detected or ffmpeg extraction skipped."
        return result

    u = (video_url or "").strip()
    if not u:
        result["warning"] = "Provide a video URL or upload a video file."
        return result

    try:
        import yt_dlp
    except Exception as exc:
        result["warning"] = f"yt-dlp is not installed: {exc}"
        return result

    try:
        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": not run_whisper,
            "format": "bestaudio/best",
            "outtmpl": os.path.join(tmp_dir, "dl.%(ext)s"),
            "noplaylist": True,
        }
        ff = get_ffmpeg_path()
        if ff:
            ydl_opts["ffmpeg_location"] = os.path.dirname(ff)

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(u, download=run_whisper)

        result.update({
            "ok": True,
            "source_type": "URL via yt-dlp",
            "title": str(info.get("title") or "Untitled Video"),
            "duration_sec": float(info.get("duration") or 30.0),
            "resolution": f"{info.get('width') or '?'}x{info.get('height') or '?'}",
            "views": info.get("view_count"),
            "likes": info.get("like_count"),
            "uploader": str(info.get("uploader") or info.get("channel") or ""),
        })

        # Fallback description if no audio downloaded
        desc = str(info.get("description") or "").strip()
        if run_whisper:
            dl_files = [os.path.join(tmp_dir, fn) for fn in os.listdir(tmp_dir) if fn.startswith("dl.")]
            if dl_files:
                wav_path = os.path.join(tmp_dir, "audio.wav")
                if _extract_audio_wav(dl_files[0], wav_path):
                    txt, segs, w_err = transcribe_audio_whisper(wav_path)
                    result["transcript"] = txt
                    result["segments"] = segs
                    if w_err:
                        result["warning"] = w_err
        if not result["transcript"] and desc:
            result["transcript"] = f"{result['title']}. {desc[:800]}"
    except Exception as exc:
        result["warning"] = f"yt-dlp fetch error: {exc}"

    return result


def export_hyperframes_html(
    scenes: List[Dict[str, Any]],
    aspect: str = "9:16",
    title: str = "ZEUS Bioscience Video",
) -> Tuple[str, str]:
    """
    Build a HyperFrames-compatible animated HTML composition (`index.html`)
    with GSAP-style CSS keyframe choreography, kinetic headlines, and clinical badges.
    Returns (saved_html_path, html_source).
    """
    width, height = (1080, 1920) if "9:16" in aspect else (1920, 1080)
    total_dur = round(sum(max(2.0, float(s.get("sec", 4.0))) for s in scenes), 1) or 20.0

    scene_blocks = []
    cur_t = 0.0
    for idx, s in enumerate(scenes):
        d = max(2.0, float(s.get("sec", 4.0)))
        tag = html.escape(str(s.get("tag", "ZEUS BIOSCIENCE")))
        head = html.escape(str(s.get("headline", "")))
        body = html.escape(str(s.get("body", "")))
        metric = html.escape(str(s.get("metric", "CE CLASS IIa")))
        scene_blocks.append(f"""
        <section class="hf-scene" data-start="{cur_t:.2f}" data-end="{cur_t + d:.2f}" style="animation-delay:{cur_t:.2f}s; animation-duration:{d:.2f}s;">
            <div class="hf-tag">{tag}</div>
            <h1 class="hf-head">{head}</h1>
            <p class="hf-body">{body}</p>
            <div class="hf-badge">{metric}</div>
        </section>""")
        cur_t += d

    html_src = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>{html.escape(title)} — HyperFrames Composition</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: {width}px; height: {height}px; overflow: hidden;
    background: radial-gradient(circle at 20% 20%, #16243A 0%, #0B111C 68%);
    color: #F8FAFC; font-family: 'Inter', system-ui, sans-serif;
    position: relative;
  }}
  .hf-top-bar {{
    position: absolute; top: 56px; left: 64px; right: 64px;
    display: flex; justify-content: space-between; align-items: center;
    border-bottom: 1px solid #263347; padding-bottom: 18px;
    font-size: 22px; letter-spacing: 0.1em; color: #7DA8DF; font-weight: 700;
  }}
  .hf-scene {{
    position: absolute; inset: 0; padding: 240px 84px 200px 84px;
    display: flex; flex-direction: column; justify-content: center; gap: 34px;
    opacity: 0; animation-name: hfFade; animation-timing-function: ease-in-out;
  }}
  @keyframes hfFade {{
    0% {{ opacity: 0; transform: translateY(36px) scale(0.97); }}
    12% {{ opacity: 1; transform: translateY(0) scale(1); }}
    88% {{ opacity: 1; transform: translateY(0) scale(1.02); }}
    100% {{ opacity: 0; transform: translateY(-24px) scale(1.03); }}
  }}
  .hf-tag {{
    display: inline-block; width: fit-content; padding: 10px 22px;
    background: rgba(56, 189, 248, 0.14); border: 1px solid #38BDF8;
    border-radius: 8px; color: #38BDF8; font-size: 24px; font-weight: 700;
    letter-spacing: 0.08em;
  }}
  .hf-head {{ font-size: 72px; line-height: 1.12; font-weight: 800; color: #F8FAFC; }}
  .hf-body {{ font-size: 36px; line-height: 1.45; color: #CBD5E1; }}
  .hf-badge {{
    margin-top: 24px; width: fit-content; padding: 16px 32px;
    background: #0B111C; border: 2px solid #10B981; border-radius: 12px;
    color: #34D399; font-size: 30px; font-weight: 700; letter-spacing: 0.06em;
  }}
</style>
</head>
<body>
  <div id="root" data-composition-id="zeus-reel" data-width="{width}" data-height="{height}" data-duration="{total_dur}" data-fps="30">
    <div class="hf-top-bar"><span>ZEUS BIOSCIENCE</span><span>CE MDR CLASS IIa · ISO 13485</span></div>
    {"".join(scene_blocks)}
  </div>
</body>
</html>"""

    out_dir = os.path.join("assets", "hyperframes_projects")
    os.makedirs(out_dir, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = os.path.join(out_dir, f"zeus_hf_{ts}.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_src)
    return out_path, html_src
