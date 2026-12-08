"""
ZEUS Global Market Intelligence — ElevenLabs + MoviePy Reels & Video Production Studio.

Generates 9:16 vertical (Instagram Reels / YouTube Shorts) and 16:9 horizontal (LinkedIn / YouTube)
MP4 videos with optional ElevenLabs AI voiceover and Safe-Zone compliant clinical captions.
"""

import json
import os
import tempfile
import textwrap
import urllib.error
import urllib.request
from datetime import datetime

from PIL import Image, ImageDraw, ImageFont

ELEVENLABS_VOICES = {
    "George (Authoritative Clinical Male)": "JBFqnCBsd6RMkjVDRZzb",
    "Rachel (Clear Scientific Female)": "21m00Tcm4TlvDq8ikWAM",
    "Adam (Deep Executive Male)": "pNInz6obpgDQGcFmaJgB",
    "Bella (Warm MedTech Female)": "EXAVITQu4vr4xnSDxMaL",
}

ELEVENLABS_MODELS = [
    "eleven_multilingual_v2",
    "eleven_v4",
    "eleven_flash_v2_5",
]

REEL_PRESETS = {
    "TFF Rescue & 82.3% Fertilization (Electrical AOA)": {
        "hook": "0% Fertilization After Standard ICSI?",
        "voiceover": (
            "Zero fertilization after standard ICSI is every embryologist's toughest challenge. "
            "Instead of chemical ionophores, the CE-certified ZEUS Pulse Stimulator ZPS 26 uses "
            "precision electrical oocyte activation to trigger natural calcium oscillations with zero thermal damage. "
            "Peer-reviewed clinical data demonstrates 82.3 percent fertilization and 2.2 times higher blastocyst formation. "
            "Comment PROTOCOL to receive our 12-page CE clinical brief."
        ),
        "scenes": [
            {"tag": "CLINICAL CHALLENGE", "headline": "0% Fertilization in TFF?", "body": "Standard ICSI alone leaves severe oocyte activation failure unresolved.", "metric": "TFF RESCUE", "sec": 4.0},
            {"tag": "ELECTRICAL AOA", "headline": "ZEUS ZPS 26 Precision Pulse", "body": "Micro-current activation triggers physiological calcium release with zero thermal damage.", "metric": "CE CLASS IIa", "sec": 5.0},
            {"tag": "PEER-REVIEWED PROOF", "headline": "82.3% Fertilization Rate", "body": "2.2x blastocyst development vs. 24.6% standard ICSI baseline.", "metric": "+57.7% GAIN", "sec": 4.5},
            {"tag": "DIRECT ACCESS", "headline": "Comment 'PROTOCOL'", "body": "Receive the 12-page CE clinical whitepaper and parameters via DM.", "metric": "@zeus.bioscience", "sec": 3.5},
        ],
    },
    "ZPS 26 & 4-Pool Dish ($6.60/Cycle Workflow)": {
        "hook": "Cut AOA Consumable Cost to $6.60 per Cycle",
        "voiceover": (
            "High consumable costs should never limit clinical oocyte activation. "
            "With ZEUS 4-Pool Electro Dish and 1-year shelf-life lyophilized solution powder, "
            "embryologists process up to 20 oocytes per dish at just 6.60 dollars per cycle. "
            "Zero RFID lock-in, full ISO 13485 traceability. Comment PROTOCOL for clinic ROI breakdown."
        ),
        "scenes": [
            {"tag": "LAB EFFICIENCY", "headline": "4-Pool Single Dish Design", "body": "4 independent micro-pools x 5 oocytes = 20 oocytes per sterile dish.", "metric": "20 OOCYTES/DISH", "sec": 4.0},
            {"tag": "LYOPHILIZED MEDIA", "headline": "1-Year Shelf Life Powder", "body": "Reconstitutes cleanly for consistent conductivity without cold-chain waste.", "metric": "12-MO STABILITY", "sec": 4.5},
            {"tag": "CLINICAL ECONOMICS", "headline": "$6.60 USD Per Cycle OPEX", "body": "Eliminates proprietary RFID traps while delivering >80% MEA biocompatibility.", "metric": "$0.33 / OOCYTE", "sec": 4.5},
            {"tag": "DIRECT ACCESS", "headline": "Comment 'PROTOCOL'", "body": "Request clinic ROI calculator & technical datasheet via DM.", "metric": "ISO 13485", "sec": 3.5},
        ],
    },
    "ZEUS Mismatch Blocker (Zero Mix-Up RFID)": {
        "hook": "Zero Sample Mix-Up in Your IVF Laboratory",
        "voiceover": (
            "One witnessing error in an IVF lab is one too many. "
            "ZEUS Mismatch Blocker provides continuous 7-station RFID electronic witnessing from oocyte retrieval to embryo transfer, "
            "protecting patients and embryologists without slowing down lab throughput. "
            "Comment PROTOCOL for witnessing architecture details."
        ),
        "scenes": [
            {"tag": "BIOSAFETY MANDATE", "headline": "Zero-Error IVF Witnessing", "body": "Manual double-witnessing creates bottlenecks during peak clinic hours.", "metric": "LAB SAFETY", "sec": 4.0},
            {"tag": "7-STATION RFID", "headline": "ZEUS Mismatch Blocker", "body": "Automated chain-of-custody from T1 Patient ID through Embryo Transfer.", "metric": "7 STATIONS", "sec": 4.5},
            {"tag": "OPEN ARCHITECTURE", "headline": "Zero RFID Dish Lock-In", "body": "Save up to $15,000 annually compared to closed proprietary consumables.", "metric": "OPEX FREEDOM", "sec": 4.5},
            {"tag": "DIRECT ACCESS", "headline": "Comment 'PROTOCOL'", "body": "Get the full Mismatch Blocker workflow specification via DM.", "metric": "@zeus.bioscience", "sec": 3.5},
        ],
    },
}


def synthesize_elevenlabs_tts(
    text: str,
    api_key: str,
    voice_id: str = "JBFqnCBsd6RMkjVDRZzb",
    model_id: str = "eleven_multilingual_v2",
):
    """Synthesize speech using ElevenLabs REST API. Returns (mp3_bytes, error_message)."""
    if not api_key or not api_key.strip():
        return None, "No ElevenLabs API key provided."
    if not text or not text.strip():
        return None, "Voiceover text is empty."

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    payload = json.dumps({
        "text": text.strip(),
        "model_id": model_id,
        "voice_settings": {"stability": 0.55, "similarity_boost": 0.78},
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "xi-api-key": api_key.strip(),
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            return resp.read(), None
    except urllib.error.HTTPError as e:
        err_body = ""
        try:
            err_body = e.read().decode("utf-8", errors="ignore")[:240]
        except Exception:
            pass
        return None, f"ElevenLabs HTTP {e.code}: {err_body or e.reason}"
    except Exception as e:
        return None, f"ElevenLabs request failed: {e}"


def _load_font(size: int, bold: bool = False):
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for fp in candidates:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _render_scene_frame(scene: dict, width: int, height: int, idx: int, total: int, bg_img_bytes: bytes = None) -> Image.Image:
    """Render a single Safe-Zone compliant Enterprise MedTech frame."""
    img = Image.new("RGB", (width, height), (11, 17, 28))  # #0B111C

    if bg_img_bytes:
        try:
            import io
            bg = Image.open(io.BytesIO(bg_img_bytes)).convert("RGB")
            # Cover-crop to target aspect
            bg_ratio = bg.width / bg.height
            tgt_ratio = width / height
            if bg_ratio > tgt_ratio:
                new_h = height
                new_w = int(height * bg_ratio)
            else:
                new_w = width
                new_h = int(width / bg_ratio)
            bg = bg.resize((new_w, new_h), Image.Resampling.LANCZOS)
            left = (new_w - width) // 2
            top = (new_h - height) // 2
            bg = bg.crop((left, top, left + width, top + height))
            # Darken overlay for readable captions
            overlay = Image.new("RGBA", (width, height), (11, 17, 28, 178))
            img = Image.alpha_composite(bg.convert("RGBA"), overlay).convert("RGB")
        except Exception:
            pass

    draw = ImageDraw.Draw(img)
    is_vert = height > width

    # Safe zones for 9:16 Reels/Shorts (Top 15%, Bottom 20% kept clean)
    safe_top = int(height * (0.16 if is_vert else 0.12))
    safe_bot = int(height * (0.78 if is_vert else 0.86))
    margin_x = int(width * 0.08)
    card_w = width - 2 * margin_x

    f_tag = _load_font(22 if is_vert else 20, bold=True)
    f_head = _load_font(44 if is_vert else 42, bold=True)
    f_body = _load_font(28 if is_vert else 26, bold=False)
    f_metric = _load_font(30 if is_vert else 28, bold=True)
    f_foot = _load_font(19 if is_vert else 18, bold=False)

    # Top brand header inside safe zone
    draw.text((margin_x, safe_top), "ZEUS BIOSCIENCE  |  CE CLASS IIa", font=f_foot, fill=(125, 168, 223))
    draw.text((width - margin_x - 70, safe_top), f"0{idx+1}/0{total}", font=f_foot, fill=(148, 163, 184))

    # Main content card (#121C2B with #263347 border)
    card_y1 = safe_top + 46
    card_y2 = safe_bot - 30
    draw.rounded_rectangle([margin_x, card_y1, margin_x + card_w, card_y2], radius=14, fill=(18, 28, 43), outline=(38, 51, 71), width=2)
    # Left accent bar (#7DA8DF)
    draw.rectangle([margin_x, card_y1 + 24, margin_x + 6, card_y2 - 24], fill=(125, 168, 223))

    inner_x = margin_x + 32
    cur_y = card_y1 + 36

    # Tag pill
    tag_txt = str(scene.get("tag", "CLINICAL BRIEF")).upper()
    draw.rounded_rectangle([inner_x, cur_y, inner_x + 280, cur_y + 38], radius=6, fill=(11, 17, 28), outline=(125, 168, 223), width=1)
    draw.text((inner_x + 14, cur_y + 7), tag_txt, font=f_tag, fill=(125, 168, 223))
    cur_y += 66

    # Headline (wrapped)
    wrap_chars = 22 if is_vert else 36
    for line in textwrap.wrap(str(scene.get("headline", "")), width=wrap_chars):
        draw.text((inner_x, cur_y), line, font=f_head, fill=(248, 250, 252))
        cur_y += 54
    cur_y += 18

    # Body text (wrapped)
    body_wrap = 32 if is_vert else 52
    for line in textwrap.wrap(str(scene.get("body", "")), width=body_wrap):
        draw.text((inner_x, cur_y), line, font=f_body, fill=(203, 213, 225))
        cur_y += 38

    # Bottom metric badge inside card
    metric_txt = str(scene.get("metric", "ZEUS AOA"))
    m_y1 = card_y2 - 84
    draw.rounded_rectangle([inner_x, m_y1, margin_x + card_w - 32, card_y2 - 26], radius=8, fill=(11, 17, 28), outline=(16, 185, 129), width=2)
    draw.text((inner_x + 20, m_y1 + 12), metric_txt, font=f_metric, fill=(52, 211, 153))

    return img


def render_zeus_reel_mp4(
    scenes: list,
    aspect: str = "9:16",
    mp3_bytes: bytes = None,
    bg_images: list = None,
    out_dir: str = None,
):
    """
    Build an MP4 Reel/Video from scenes + optional ElevenLabs MP3 audio + optional background images.
    Returns (mp4_path, mp3_path, total_duration_sec).
    """
    from moviepy import AudioFileClip, ImageClip, concatenate_videoclips
    import numpy as np

    if out_dir is None:
        out_dir = os.path.join("assets", "generated_reels")
    os.makedirs(out_dir, exist_ok=True)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    mp4_path = os.path.join(out_dir, f"zeus_reel_{ts}.mp4")
    mp3_path = None

    width, height = (720, 1280) if "9:16" in aspect else (1280, 720)

    audio_clip = None
    total_audio_dur = None
    if mp3_bytes:
        mp3_path = os.path.join(out_dir, f"zeus_voice_{ts}.mp3")
        with open(mp3_path, "wb") as f_a:
            f_a.write(mp3_bytes)
        audio_clip = AudioFileClip(mp3_path)
        total_audio_dur = float(audio_clip.duration)

    raw_durs = [max(1.5, float(sc.get("sec", 4.0))) for sc in scenes]
    sum_raw = sum(raw_durs) or 1.0
    if total_audio_dur and total_audio_dur > 0:
        durs = [total_audio_dur * (d / sum_raw) for d in raw_durs]
    else:
        durs = raw_durs

    clips = []
    n_scenes = len(scenes)
    for idx, sc in enumerate(scenes):
        bg_b = bg_images[idx % len(bg_images)] if bg_images else None
        pil_frame = _render_scene_frame(sc, width, height, idx, n_scenes, bg_img_bytes=bg_b)
        arr = np.array(pil_frame)
        clip = ImageClip(arr).with_duration(durs[idx])
        clips.append(clip)

    final_video = concatenate_videoclips(clips, method="compose")
    if audio_clip is not None:
        final_video = final_video.with_audio(audio_clip)

    final_video.write_videofile(
        mp4_path,
        fps=24,
        codec="libx264",
        audio_codec="aac" if audio_clip is not None else None,
        logger=None,
    )
    total_dur = float(final_video.duration)

    try:
        final_video.close()
        if audio_clip is not None:
            audio_clip.close()
        for c in clips:
            c.close()
    except Exception:
        pass

    return mp4_path, mp3_path, total_dur
