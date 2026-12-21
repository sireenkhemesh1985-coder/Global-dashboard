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


def generate_creative_video_scenario(
    idea_notes: str,
    audience: str = "IVF Clinic / Embryologist (B2B)",
    platform: str = "Instagram Reels (9:16)",
    creative_angle: str = "Loss Aversion ('Ne Kaybeder?') + Chris Voss",
    duration_sec: int = 30,
    language: str = "Turkish",
    gemini_api_key: str = "",
) -> dict:
    """
    Turns raw user notes/ideas into a complete, creative, production-ready video scenario
    combining Marketing Psychology (Loss Aversion), Chris Voss Calibrated Questions,
    Dopamine Retention pacing, and Copy-Editing (zero AI tells).
    Also outputs scene dicts directly ready for render_zeus_reel_mp4().
    """
    idea = (idea_notes or "").strip() or "ZEUS Bioscience IVF tedavisinde zaman kaybetmeden doğru protokolü seçmek ve ZEUS ZPS 26 ile döllenme başarısını artırmak."
    dur = max(15, min(90, int(duration_sec or 30)))
    is_tr = "Turkish" in language or "TR" in language
    is_b2b = "Clinic" in audience or "B2B" in audience or "Distributor" in audience

    # Try Gemini AI first if key is provided
    api_k = (gemini_api_key or os.environ.get("GEMINI_API_KEY") or "").strip()
    if api_k:
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_k)
            model = genai.GenerativeModel("gemini-2.0-flash")
            prompt = f"""You are a world-class MedTech Creative Video Director combining:
1. Marketing Psychology (Loss Aversion: what the audience LOSES if they don't act, not just what they gain)
2. Chris Voss Calibrated Questions ('How...' / 'What...' / 'Nasıl...' / 'Ne...')
3. Dopamine Retention Pacing (visual pattern interrupt every 3-5 seconds)
4. Zero AI-tells copy-editing (never use 'it's not X, it's Y', no clichés)

User's raw video idea / notes:
{idea}

Target Audience: {audience}
Platform: {platform}
Creative Angle: {creative_angle}
Target Duration: {dur} seconds
Language: {language}

Return STRICT JSON only (no markdown fences) with this exact schema:
{{
  "title": "short punchy title",
  "hook_options": ["hook 1 (0-3s)", "hook 2 (0-3s)", "hook 3 (0-3s)"],
  "voiceover_script": "complete natural spoken script for {dur}s",
  "caption_and_cta": "post caption + 1-thumb CTA",
  "scenes": [
    {{
      "timecode": "00:00 - 00:03",
      "stage": "1. Hook",
      "tag": "SHORT UPPERCASE TAG",
      "headline": "Short On-Screen Headline (max 6 words)",
      "body": "Short supporting visual caption (max 14 words)",
      "metric": "BADGE TEXT",
      "sec": 4.0,
      "visual_direction": "what is shown on screen",
      "camera_zoom": "zoom/movement note",
      "music_sfx": "music and sound effect cue",
      "spoken_line": "exact voiceover line for this scene"
    }}
  ]
}}
Generate exactly 5 scenes whose `sec` values sum close to {dur}."""
            resp = model.generate_content(prompt)
            raw_txt = (resp.text or "").strip()
            if raw_txt.startswith("```"):
                raw_txt = raw_txt.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
            parsed = json.loads(raw_txt)
            if isinstance(parsed, dict) and parsed.get("scenes"):
                parsed["source_engine"] = "Gemini 2.0 Flash Creative Director"
                return parsed
        except Exception:
            pass

    # Creative Multi-Skill Engine (Zero-dependency, guaranteed rich output)
    short_topic = idea[:68].rstrip(".,;:") + ("..." if len(idea) > 68 else "")
    s1 = max(3.0, round(dur * 0.13, 1))
    s2 = max(4.0, round(dur * 0.24, 1))
    s3 = max(4.0, round(dur * 0.25, 1))
    s4 = max(4.0, round(dur * 0.22, 1))
    s5 = max(3.0, round(dur - (s1 + s2 + s3 + s4), 1))

    t1 = int(s1)
    t2 = int(s1 + s2)
    t3 = int(s1 + s2 + s3)
    t4 = int(s1 + s2 + s3 + s4)

    if is_tr:
        if is_b2b:
            hooks = [
                f"Kliniğinizde bu hatayı yapmaya devam ederseniz her ay kaç hasta kaybedersiniz? ({short_topic})",
                "Herkes cihazın ne kazandırdığını anlatır. Peki eski protokolde kalmanın kliniğinize gizli faturası ne?",
                "Bir TFF vakası daha başarısız olduğunda laboratuvarınızın itibarı bundan nasıl etkilenir?",
            ]
            cta_word = "PROTOCOL"
            scenes = [
                {
                    "timecode": f"00:00 - 00:{t1:02d}",
                    "stage": "1. Dopamin Kancası (0-3s Hook)",
                    "tag": "NE KAYBEDERSINIZ?",
                    "headline": "Eski Protokolün Gizli Maliyeti",
                    "body": short_topic,
                    "metric": "0-3s HOOK",
                    "sec": s1,
                    "visual_direction": "Mikroskop altında yakın plan embriyo/ICSI görüntüsü, ekranda kırmızı uyarı barı",
                    "camera_zoom": "0.3 sn hızlı %125 punch-in zoom",
                    "music_sfx": "Sub-bass whoosh + keskin deklanşör SFX",
                    "spoken_line": hooks[0],
                },
                {
                    "timecode": f"00:{t1:02d} - 00:{t2:02d}",
                    "stage": "2. Acı Noktası & Eylemsizlik Bedeli",
                    "tag": "KAYIP ANALIZI",
                    "headline": "Görünmeyen Siklus & Bütçe Kaybı",
                    "body": "Standart yöntemlerde kalan klinikler hem zaman hem hasta güveni kaybeder.",
                    "metric": "LOSS AVERSION",
                    "sec": s2,
                    "visual_direction": "Bölünmüş ekran: Sol tarafta başarısız/yavaş süreç, sağda net veri grafiği",
                    "camera_zoom": "Yavaş %110 zoom-in + 3. saniyede B-roll kesmesi",
                    "music_sfx": "Klinik nabız ritmi (-14 dB) + yumuşak gerilim synth",
                    "spoken_line": f"Fikrinizdeki temel gerçek şu: {idea} Doğru teknoloji olmadan her tekrar siklus, kliniğinizin bütçesinden ve itibarından eksilir.",
                },
                {
                    "timecode": f"00:{t2:02d} - 00:{t3:02d}",
                    "stage": "3. Chris Voss Kalibre Sorusu",
                    "tag": "CHRIS VOSS",
                    "headline": "Bu Kayıp Ekibinizi Nasıl Etkiler?",
                    "body": "Aynı protokolü 6 ay daha sürdürmek size neye mal oluyor?",
                    "metric": "CALIBRATED Q",
                    "sec": s3,
                    "visual_direction": "Konuşmacı göz teması yakın plan, arkada yumuşak blur laboratuvar",
                    "camera_zoom": "%130 yüz yakın plan (dikkat kilidi)",
                    "music_sfx": "Müzik 0.5 sn tamamen susar (sessizlik vurgusu), sonra beat drop",
                    "spoken_line": "Kendinize şu soruyu sorun: Mevcut süreci değiştirmeden 6 ay daha devam etmek kliniğinizin başarı oranını ve hasta referanslarını nasıl etkiler?",
                },
                {
                    "timecode": f"00:{t3:02d} - 00:{t4:02d}",
                    "stage": "4. Bilimsel Çözüm & Otorite Kanıtı",
                    "tag": "CE CLASS IIa",
                    "headline": "ZEUS ile Ölçülebilir Klinik Kesinlik",
                    "body": "%82.3 2PN döllenme, sıfır termal hasar ve sarf kilitsiz özgürlük.",
                    "metric": "82.3% 2PN",
                    "sec": s4,
                    "visual_direction": "ZEUS cihazı + animasyonlu %82.3 sayaç + CE Class IIa / ISO 13485 rozetleri",
                    "camera_zoom": "Temiz klinik geniş açı -> %115 yumuşak zoom-out",
                    "music_sfx": "Güven veren yükselen ambient piyano",
                    "spoken_line": "CE Class IIa sertifikalı ZEUS protokolü; sıfır termal hasar, %82.3 2PN klinik kanıtı ve öngörülebilir maliyetle riski ortadan kaldırır.",
                },
                {
                    "timecode": f"00:{t4:02d} - 00:{dur:02d}",
                    "stage": "5. 1-Thumb CTA (Son 4 Saniye)",
                    "tag": "HEMEN BASLA",
                    "headline": f"Yoruma '{cta_word}' Yazın",
                    "body": "12 sayfalık klinik vaka dosyası ve ROI hesabını DM'den alın.",
                    "metric": "@zeus.bioscience",
                    "sec": s5,
                    "visual_direction": "Safe-Zone alt kartta net CTA butonu + loop geçiş karesi",
                    "camera_zoom": "Sabit odak + ilk kareye döngü (loop) kesmesi",
                    "music_sfx": "Temiz bildirim 'ding' SFX",
                    "spoken_line": f"Klinik vaka dosyasını ve karşılaştırmalı ROI tablosunu hemen almak için yoruma {cta_word} yazın.",
                },
            ]
        else:
            hooks = [
                f"Herkes ne kazanacağınızı anlatır. Peki ZEUS Bioscience protokolüne geçmezsenız NE KAYBEDERSİNİZ?",
                f"Zamanınız ve umudunuz standart bir denemeye bırakılmayacak kadar değerli: {short_topic}",
                "Sorunun gerçek nedenini bilmeden bir tüp bebek denemesi daha yapmak size neye mal olur?",
            ]
            cta_word = "PROTOCOL"
            scenes = [
                {
                    "timecode": f"00:00 - 00:{t1:02d}",
                    "stage": "1. Dopamin Kancası (0-3s Hook)",
                    "tag": "NE KAYBEDERSINIZ?",
                    "headline": "ZEUS Bioscience Olmazsa Ne Kaybedersiniz?",
                    "body": short_topic,
                    "metric": "0-3s HOOK",
                    "sec": s1,
                    "visual_direction": "Yüksek çözünürlüklü mikroskop görüntüsü + net 'NE KAYBEDERSİNİZ?' başlığı",
                    "camera_zoom": "0.3 sn hızlı %125 punch-in zoom",
                    "music_sfx": "Yumuşak ama vurucu sub-bass giriş",
                    "spoken_line": hooks[0],
                },
                {
                    "timecode": f"00:{t1:02d} - 00:{t2:02d}",
                    "stage": "2. Kayıp Çerçevesi (Loss Aversion)",
                    "tag": "ZAMAN & REZERV",
                    "headline": "Geri Dönmeyen Biyolojik Zaman",
                    "body": "Yanlış protokolde geçen her ay, yumurta rezervi ve umut kaybıdır.",
                    "metric": "LOSS AVERSION",
                    "sec": s2,
                    "visual_direction": "Takvim yaprakları geçişi + laboratuvar uzmanının dikkatli incelemesi",
                    "camera_zoom": "2 farklı açı kesmesi, %110 yavaş zoom-in",
                    "music_sfx": "Duygusal nabız ritmi (-14 dB)",
                    "spoken_line": f"Notunuzdaki odak noktası tam burada: {idea} Kişiselleştirilmemiş her standart deneme, geri kazanılamayan biyolojik zaman ve duygusal güç kaybıdır.",
                },
                {
                    "timecode": f"00:{t2:02d} - 00:{t3:02d}",
                    "stage": "3. Chris Voss Kalibre Sorusu",
                    "tag": "CHRIS VOSS",
                    "headline": "Bir Deneme Daha Neye Mal Olur?",
                    "body": "Kök nedeni çözmeden beklemek ailenizi nasıl etkiler?",
                    "metric": "CALIBRATED Q",
                    "sec": s3,
                    "visual_direction": "Hekim / anlatıcı doğrudan kameraya sıcak ve net göz teması",
                    "camera_zoom": "%130 yakın plan (samimi güven çerçevesi)",
                    "music_sfx": "Müzik 0.5 sn susar (sessizlik vurgusu), sonra umutlu piyano akoru",
                    "spoken_line": "Kendinize şunu sorun: Asıl engelin ne olduğunu bilmeden bir deneme daha yapmak ailenizin zamanını ve enerjisini nasıl etkiler?",
                },
                {
                    "timecode": f"00:{t3:02d} - 00:{t4:02d}",
                    "stage": "4. ZEUS Bioscience Bilimsel Güvence",
                    "tag": "ZEUS PROTOKOL",
                    "headline": "Sıfır Termal Hasar, Yüksek Kesinlik",
                    "body": "İleri embriyoloji, elektriksel AOA ve tam izlenebilir laboratuvar.",
                    "metric": "CE CLASS IIa",
                    "sec": s4,
                    "visual_direction": "ZEUS Bioscience modern laboratuvarı + %82.3 2PN klinik başarı grafiği",
                    "camera_zoom": "Aydınlık klinik çekimi -> %115 yumuşak zoom-out",
                    "music_sfx": "Sıcak, güven veren yükselen melodi",
                    "spoken_line": "ZEUS Bioscience ile uygulanan ileri embriyoloji ve sıfır termal hasarlı CE Class IIa aktivasyon protokolüyle şansınızı belirsizliğe bırakmıyoruz.",
                },
                {
                    "timecode": f"00:{t4:02d} - 00:{dur:02d}",
                    "stage": "5. 1-Thumb CTA (Son 4 Saniye)",
                    "tag": "ON DEGERLENDIRME",
                    "headline": f"Yoruma '{cta_word}' Yazın",
                    "body": "Uzman ekibimizden ön değerlendirme ve bilgi alın.",
                    "metric": "ZEUS BIOSCIENCE",
                    "sec": s5,
                    "visual_direction": "Safe-Zone alt kartta net CTA + ilk kareye döngü (loop) bağlantısı",
                    "camera_zoom": "Sabit net odak",
                    "music_sfx": "Temiz final 'ding' SFX",
                    "spoken_line": f"Bir sonraki adımınızı şansa bırakmayın. Kişisel ön değerlendirme için yoruma {cta_word} yazın.",
                },
            ]
        full_vo = " ".join(sc["spoken_line"] for sc in scenes)
        caption = (
            f"{hooks[0]}\n\n"
            f"Odak: {idea}\n\n"
            f"Detaylı protokol ve uzman değerlendirmesi için yoruma '{cta_word}' yazın.\n"
            f"#ZEUSBioscience #IVF #Embriyoloji #TupBebek #MedTech"
        )
    else:
        hooks = [
            f"Everyone talks about what you gain. What do you LOSE if you ignore this? ({short_topic})",
            f"Stop repeating standard protocols that drain time and outcomes: {short_topic}",
            "How does one more unoptimized cycle affect your clinic's reputation and patient trust?",
        ]
        cta_word = "PROTOCOL" if is_b2b else "PROTOCOL"
        scenes = [
            {
                "timecode": f"00:00 - 00:{t1:02d}",
                "stage": "1. Dopamine Hook (0-3s)",
                "tag": "COST OF INACTION",
                "headline": "What Do You Lose By Waiting?",
                "body": short_topic,
                "metric": "0-3s HOOK",
                "sec": s1,
                "visual_direction": "Macro microscope visual shock + bold high-contrast headline",
                "camera_zoom": "Fast 0.3s 125% punch-in zoom",
                "music_sfx": "Sub-bass whoosh + crisp shutter hit",
                "spoken_line": hooks[0],
            },
            {
                "timecode": f"00:{t1:02d} - 00:{t2:02d}",
                "stage": "2. Loss Aversion Breakdown",
                "tag": "HIDDEN COST",
                "headline": "Irreplaceable Time & Failed Cycles",
                "body": "Standard workflows hide preventable biological and financial losses.",
                "metric": "LOSS AVERSION",
                "sec": s2,
                "visual_direction": "Split-screen comparison: outdated protocol vs. precision lab workflow",
                "camera_zoom": "110% slow push-in with 3s B-roll pattern interrupt",
                "music_sfx": "Steady clinical pulse (-14 dB)",
                "spoken_line": f"Here is the reality behind your note: {idea} Every delayed or unstandardized cycle quietly costs irreplaceable biological time and trust.",
            },
            {
                "timecode": f"00:{t2:02d} - 00:{t3:02d}",
                "stage": "3. Chris Voss Calibrated Question",
                "tag": "CHRIS VOSS",
                "headline": "How Would Another Failure Feel?",
                "body": "What happens if nothing changes over the next 6 months?",
                "metric": "CALIBRATED Q",
                "sec": s3,
                "visual_direction": "Direct-to-camera speaker close-up with clean clinical depth of field",
                "camera_zoom": "130% tight frame lock",
                "music_sfx": "0.5s total music silence for emphasis, then rising synth",
                "spoken_line": "Ask yourself: How would one more preventable failure impact your timeline, your confidence, and the people counting on you?",
            },
            {
                "timecode": f"00:{t3:02d} - 00:{t4:02d}",
                "stage": "4. Clinical Proof & Authority",
                "tag": "CE CLASS IIa",
                "headline": "82.3% 2PN & Zero Thermal Damage",
                "body": "Peer-reviewed ZEUS Bioscience precision backed by ISO 13485.",
                "metric": "82.3% 2PN",
                "sec": s4,
                "visual_direction": "ZEUS ZPS 26 / lab footage + animated 82.3% counter + CE badge",
                "camera_zoom": "Clean wide clinical shot -> 115% smooth zoom-out",
                "music_sfx": "Warm, reassuring upward ambient progression",
                "spoken_line": "With CE Class IIa electrical activation and zero-error lab witnessing, you replace guesswork with peer-reviewed clinical precision.",
            },
            {
                "timecode": f"00:{t4:02d} - 00:{dur:02d}",
                "stage": "5. 1-Thumb CTA",
                "tag": "TAKE ACTION",
                "headline": f"Comment '{cta_word}' Below",
                "body": "Receive the clinical brief and protocol guide directly via DM.",
                "metric": "@zeus.bioscience",
                "sec": s5,
                "visual_direction": "Safe-Zone bottom CTA pill + seamless loop back to frame 1",
                "camera_zoom": "Static crisp focus",
                "music_sfx": "Clean notification chime",
                "spoken_line": f"Stop leaving outcomes to chance. Comment {cta_word} below and we will send the full clinical brief right away.",
            },
        ]
        full_vo = " ".join(sc["spoken_line"] for sc in scenes)
        caption = (
            f"{hooks[0]}\n\n"
            f"Core Idea: {idea}\n\n"
            f"Comment '{cta_word}' for the clinical protocol & ROI guide.\n"
            f"#ZEUSBioscience #IVF #Embryology #MedTech #Fertility"
        )

    return {
        "title": f"{creative_angle.split('+')[0].strip()} — {short_topic}",
        "hook_options": hooks,
        "voiceover_script": full_vo,
        "caption_and_cta": caption,
        "scenes": scenes,
        "source_engine": "ZEUS Multi-Skill Creative Engine (Loss Aversion + Chris Voss + Dopamine + Copy-Editing)",
    }
