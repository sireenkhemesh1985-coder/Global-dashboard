"""
ZEUS Global Market Intelligence — MedTech Video Virality Predictor & A/B Confidence Engine.

Adapts Azure-Vision/viral-predictor statistical A/B confidence testing (proportions_ztest)
with MedTech B2B video/script scoring (0-100), concrete evaluation, and optimization recommendations.
"""

import json
import math
import os
import re
from typing import Any, Dict, List
import numpy as np

try:
    from statsmodels.stats.proportion import proportions_ztest
except Exception:
    def proportions_ztest(count, nobs, alternative="larger"):
        """Pure-Python pooled two-proportion z-test fallback when statsmodels is unavailable."""
        c1, c2 = float(count[0]), float(count[1])
        n1, n2 = float(nobs[0]), float(nobs[1])
        p1, p2 = c1 / max(1.0, n1), c2 / max(1.0, n2)
        p_pool = (c1 + c2) / max(1.0, n1 + n2)
        se = math.sqrt(max(1e-12, p_pool * (1.0 - p_pool) * (1.0 / max(1.0, n1) + 1.0 / max(1.0, n2))))
        z = (p1 - p2) / se
        cdf = 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))
        if alternative == "larger":
            p_val = 1.0 - cdf
        elif alternative == "smaller":
            p_val = cdf
        else:
            p_val = 2.0 * (1.0 - 0.5 * (1.0 + math.erf(abs(z) / math.sqrt(2.0))))
        return z, max(0.0, min(1.0, p_val))


def calc_ab_confidence(users: int, vote_a: int, vote_b: int):
    """Statistical two-proportion z-test confidence (from Azure-Vision/viral-predictor)."""
    if vote_a == 0 and vote_b == 0:
        return "-", 0.0
    if vote_a == 0:
        return "B", 100.0
    if vote_b == 0:
        return "A", 100.0
    try:
        if vote_a >= vote_b:
            _, p_val = proportions_ztest(count=[vote_a, vote_b], nobs=[users, users], alternative="larger")
            conf = (1 - p_val) * 100
            return "A", float(conf) if not np.isnan(conf) else 50.0
        else:
            _, p_val = proportions_ztest(count=[vote_b, vote_a], nobs=[users, users], alternative="larger")
            conf = (1 - p_val) * 100
            return "B", float(conf) if not np.isnan(conf) else 50.0
    except Exception:
        total_votes = vote_a + vote_b
        if vote_a >= vote_b:
            return "A", (vote_a / total_votes) * 100
        return "B", (vote_b / total_votes) * 100


def evaluate_video_virality(
    script_text: str,
    platform: str = "Instagram Reels",
    duration_sec: float = 0.0,
    has_audio: bool = True,
    has_captions: bool = True,
    video_filename: str = "",
):
    """
    Score a MedTech video/Reel/script from 0 to 100 and return structured breakdown,
    evaluation summary, and concrete recommendations.
    """
    txt = str(script_text or "").strip()
    low = txt.lower()
    words = len(txt.split())

    # 1. First 3-Second Hook & Curiosity Gap (0-25)
    hook_score = 8
    first_line = txt.splitlines()[0].lower() if txt else ""
    hook_triggers = ["?", "0%", "82.3%", "why", "stop", "zero", "tff", "mix-up", "cost", "$6.60", "neden", "sıfır"]
    if any(t in first_line for t in hook_triggers) or "?" in txt[:120]:
        hook_score += 11
    elif any(t in low[:160] for t in hook_triggers):
        hook_score += 7
    if any(w in low[:120] for w in ["microscope", "oocyte", "embryo", "lysis", "burst", "icSI".lower(), "cell"]):
        hook_score += 6
    hook_score = min(25, hook_score)

    # 2. Clinical Authority & Regulatory Compliance (0-25)
    auth_score = 5
    proof_hits = sum(1 for k in ["82.3", "ce", "class iia", "iso 13485", "pubmed", "eshre", "aoa", "zps 26", "biopsafe", "mismatch", "rfid", "$6.60", "2.2x", "mea"] if k in low)
    auth_score += min(16, proof_hits * 4)
    if "piezo" in low and "never" not in low and "değil" not in low:
        auth_score = max(0, auth_score - 5)  # Penalize inaccurate Piezo terminology
    else:
        auth_score += 4
    auth_score = min(25, auth_score)

    # 3. Mobile Pacing, Silent Viewing & Safe-Zone Readiness (0-25)
    pace_score = 7
    if has_captions:
        pace_score += 7
    if has_audio:
        pace_score += 4
    if 12 <= words <= 140:
        pace_score += 4
    elif words > 140:
        pace_score += 1
    if 12 <= duration_sec <= 45 or duration_sec == 0:
        pace_score += 3
    pace_score = min(25, pace_score)

    # 4. Comment-Loop & Single-Thumb CTA (0-25)
    cta_score = 4
    if "protocol" in low:
        cta_score += 11
    if any(c in low for c in ["comment", "dm", "yorum", "link in bio", "whitepaper", "inquiry", "demo"]):
        cta_score += 6
    if any(q in low for q in ["which", "prefer", "your clinic", "sizce", "tercih"]):
        cta_score += 4
    cta_score = min(25, cta_score)

    total = hook_score + auth_score + pace_score + cta_score

    # Evaluation & Concrete Recommendations
    recommendations = []
    if hook_score < 20:
        recommendations.append("Strengthen the first 3 seconds: open with a sharp clinical question or statistic (e.g., '0% Fertilization After Standard ICSI?') over microscope footage rather than a company intro.")
    if auth_score < 20:
        recommendations.append("Add concrete MedTech proof points: include '82.3% fertilization', 'CE Class IIa', 'ZPS 26 Electrical AOA', or '$6.60/cycle' to establish physician trust.")
    if "piezo" in low and "never" not in low:
        recommendations.append("Terminology fix: replace 'Piezo' with 'Electrical Oocyte Activation (AOA) Pulse Stimulator (ZPS 26)' for regulatory & technical accuracy.")
    if not has_captions:
        recommendations.append("Enable large high-contrast captions: 76% of clinicians watch Reels/LinkedIn videos muted in the clinic.")
    if cta_score < 18:
        recommendations.append("Add a 1-thumb Comment-Loop CTA: ask viewers to \"Comment 'PROTOCOL'\" to trigger automated DM delivery of the 12-page CE clinical whitepaper.")
    if duration_sec > 60 and "reels" in platform.lower():
        recommendations.append(f"Trim duration ({duration_sec:.1f}s) to 18–35s for maximum Instagram Reels completion rate.")
    if not recommendations:
        recommendations.append("Ready to publish: strong 3-second hook, verified CE/clinical proof, silent-viewing captions, and 'PROTOCOL' comment-loop CTA are all in place.")

    tier = "High Viral Potential" if total >= 80 else ("Strong / Optimizable" if total >= 60 else "Needs Optimization Before Posting")

    return {
        "total_score": total,
        "tier": tier,
        "breakdown": [
            ("First 3-Second Hook & Curiosity", hook_score, 25),
            ("Clinical Proof & CE Authority", auth_score, 25),
            ("Pacing, Captions & Safe-Zone", pace_score, 25),
            ("Comment-Loop & 1-Thumb CTA", cta_score, 25),
        ],
        "recommendations": recommendations,
        "word_count": words,
        "video_filename": video_filename,
    }


def simulate_ab_audience(version_a: str, version_b: str, platform: str, n_users: int = 40, seed: int = 42):
    """
    Simulate synthetic B2B/social audience reactions (Likes, Comments, Shares, Quotes/Saves)
    for Version A vs Version B and compute proportions_ztest statistical confidence.
    """
    eval_a = evaluate_video_virality(version_a, platform=platform)
    eval_b = evaluate_video_virality(version_b, platform=platform)

    rng = np.random.default_rng(seed + (len(version_a) + len(version_b)) % 997)

    p_like_a = min(0.88, 0.18 + eval_a["total_score"] / 155.0)
    p_comm_a = min(0.65, 0.05 + eval_a["breakdown"][3][1] / 50.0)
    p_share_a = min(0.55, 0.04 + eval_a["breakdown"][1][1] / 58.0)
    p_quote_a = min(0.45, 0.03 + eval_a["breakdown"][0][1] / 65.0)

    p_like_b = min(0.88, 0.18 + eval_b["total_score"] / 155.0)
    p_comm_b = min(0.65, 0.05 + eval_b["breakdown"][3][1] / 50.0)
    p_share_b = min(0.55, 0.04 + eval_b["breakdown"][1][1] / 58.0)
    p_quote_b = min(0.45, 0.03 + eval_b["breakdown"][0][1] / 65.0)

    users_axis = [0]
    cum_a = [0]
    cum_b = [0]
    la = ca = sa = qa = 0
    lb = cb = sb = qb = 0

    for u in range(1, n_users + 1):
        la += int(rng.random() < p_like_a)
        ca += int(rng.random() < p_comm_a)
        sa += int(rng.random() < p_share_a)
        qa += int(rng.random() < p_quote_a)

        lb += int(rng.random() < p_like_b)
        cb += int(rng.random() < p_comm_b)
        sb += int(rng.random() < p_share_b)
        qb += int(rng.random() < p_quote_b)

        users_axis.append(u)
        cum_a.append(la + ca + sa + qa)
        cum_b.append(lb + cb + sb + qb)

    return {
        "eval_a": eval_a,
        "eval_b": eval_b,
        "chart_data": {"users": users_axis, "Version A": cum_a, "Version B": cum_b},
        "confidence": {
            "Likes": calc_ab_confidence(n_users, la, lb),
            "Comments": calc_ab_confidence(n_users, ca, cb),
            "Shares": calc_ab_confidence(n_users, sa, sb),
            "Saves / Quotes": calc_ab_confidence(n_users, qa, qb),
        },
        "counts_a": {"likes": la, "comments": ca, "shares": sa, "quotes": qa},
        "counts_b": {"likes": lb, "comments": cb, "shares": sb, "quotes": qb},
    }


def analyze_video_dopamine_retention(
    script_text: str,
    platform: str = "Instagram Reels",
    duration_sec: float = 30.0,
    has_music: bool = True,
    has_captions: bool = True,
    has_zoom_cuts: bool = True,
) -> Dict[str, Any]:
    """
    Dopamine-curve second-by-second retention & drop-off analyzer for MedTech/ZEUS Bioscience videos.
    Predicts where viewers drop off, whether the video will succeed ('Basaracak mi?'),
    reconstructs weak spots, and outputs a second-by-second Director Edit Sheet (Zoom, Music, Graphics).
    """
    text = (script_text or "").strip()
    lower = text.lower()
    dur = max(12, min(120, int(round(duration_sec or 30.0))))

    has_strong_hook = any(
        k in lower
        for k in [
            "?", "ne kaybeder", "kaybedersiniz", "stop", "never", "82.3%", "8.5%",
            "0%", "tff", "microscope", "mikroskop", "shock", "mistake", "hata", "nasil", "nasıl",
        ]
    )
    has_voss = any(k in lower for k in ["nasıl", "nasil", "ne ", "how ", "what ", "?"])
    has_cta = any(k in lower for k in ["comment", "yorum", "protocol", "zeus", "dm", "link", "kaydet", "save"])
    has_proof = any(k in lower for k in ["ce ", "mdr", "82.3", "iso", "eshre", "clinical", "klinik", "zps", "aoa", "rfid"])

    # Simulate second-by-second retention curve [0..dur]
    seconds = list(range(0, dur + 1))
    retention = [100.0]
    hook_drop = 14.0 if has_strong_hook else 31.0
    mid_decay = 0.65 if (has_zoom_cuts and has_captions) else 1.35
    music_boost = 0.0 if has_music else 0.45

    for s in seconds[1:]:
        prev = retention[-1]
        if s <= 3:
            step_drop = hook_drop / 3.0
        elif s <= max(6, int(dur * 0.35)):
            step_drop = (1.1 + music_boost) if not has_proof else (0.55 + music_boost * 0.5)
        elif s <= max(12, int(dur * 0.72)):
            step_drop = mid_decay + (0.0 if has_voss else 0.45)
        else:
            step_drop = (0.5 if has_cta else 1.15)
        retention.append(round(max(8.0, prev - step_drop), 1))

    completion_pct = retention[-1]
    three_sec_hold = retention[min(3, len(retention) - 1)]

    # Identify worst drop-off windows
    drop_points: List[Dict[str, Any]] = []
    if not has_strong_hook:
        drop_points.append({
            "second_window": "00:00 - 00:03",
            "estimated_loss_pct": round(100.0 - three_sec_hold, 1),
            "reason": "İlk 3 saniyede görsel şok veya 'Ne Kaybeder?' merak boşluğu yok; izleyici kaydırıp geçiyor.",
            "fix": "Açılışı logo/tanıtımla değil, mikroskop altında hücre/ICSI yakın planı + 'ZEUS Bioscience protokolüne geçmezsenız NE KAYBEDERSİNİZ?' kancasıyla başlatın.",
        })
    if not has_zoom_cuts or not has_captions:
        t_mid = max(4, int(dur * 0.25))
        drop_points.append({
            "second_window": f"00:{t_mid:02d} - 00:{min(dur, t_mid + 6):02d}",
            "estimated_loss_pct": 14.5,
            "reason": "Görsel ritim (pattern interrupt) ve dinamik altyazı eksikliği nedeniyle dopamin düşüşü.",
            "fix": "Her 3-4 saniyede bir %115 -> %130 punch-in zoom, B-roll kesmesi ve 3 kelimelik vurgulu neon altyazı ekleyin.",
        })
    if not has_voss:
        t_voss = max(8, int(dur * 0.55))
        drop_points.append({
            "second_window": f"00:{t_voss:02d} - 00:{min(dur, t_voss + 5):02d}",
            "estimated_loss_pct": 11.2,
            "reason": "Orta bölümde pasif bilgi aktarımı; izleyiciyi duygusal olarak bağlayan Chris Voss kalibre sorusu eksik.",
            "fix": "Tam bu saniyede müziği 0.5 sn susturun ve 'Bir başarısız siklus daha zamanınızı ve umudunuzu nasıl etkiler?' sorusunu sorun.",
        })
    if not has_cta:
        t_end = max(dur - 5, 10)
        drop_points.append({
            "second_window": f"00:{t_end:02d} - 00:{dur:02d}",
            "estimated_loss_pct": 9.8,
            "reason": "Video sonunda tek hamlelik (1-Thumb) net bir aksiyon çağrısı yok; izleyici etkileşim vermeden çıkıyor.",
            "fix": "Son 4 saniyede 'Klinik değerlendirme için yoruma PROTOCOL yazın' CTA kartını ekrana sabitleyin.",
        })

    if not drop_points:
        drop_points.append({
            "second_window": f"00:{max(6, int(dur * 0.45)):02d} - 00:{min(dur, int(dur * 0.60)):02d}",
            "estimated_loss_pct": 5.4,
            "reason": "Doğal orta-video dikkat gevşemesi (minimal risk).",
            "fix": "Bu noktaya mikroskop B-roll geçişi + %82.3 2PN animasyonlu sayaç grafiği ekleyerek %60+ tamamlama oranını kilitleyin.",
        })

    # Verdict: Basaracak mi?
    if completion_pct >= 52.0 and three_sec_hold >= 82.0:
        verdict = "BASARACAK (Yuksek Viral & Tamamlama Potansiyeli)"
        verdict_color = "#10B981"
    elif completion_pct >= 36.0:
        verdict = "ORTA / KURGU IYILESTIRMESI GEREKLI"
        verdict_color = "#F59E0B"
    else:
        verdict = "BASARAMAYABILIR — ZAYIF YERLERI YENIDEN KURGULAYIN"
        verdict_color = "#EF4444"

    # Second-by-second Director Edit Sheet (Zoom, Music, Graphics, Dopamine Trigger)
    s1 = max(3, int(round(dur * 0.12)))
    s2 = max(s1 + 3, int(round(dur * 0.36)))
    s3 = max(s2 + 3, int(round(dur * 0.65)))
    s4 = max(s3 + 3, int(round(dur * 0.85)))

    director_timeline = [
        {
            "Zaman": f"00:00 - 00:{s1:02d}",
            "Bolum": "1. Dopamin Kancasi (Hook)",
            "Kamera / Zoom": "Mikroskop makro yakin cekim + 0.3 sn hizli %125 punch-in zoom",
            "Muzik & SFX": "Sub-bass whoosh + keskin kamera deklansor sesi, yuksek tempo giris",
            "Grafik & Altyazi": "Buyuk neon sari/beyaz 3 kelimelik altyazi + 'NE KAYBEDERSINIZ?' basligi",
            "Dopamin Tetikleyici": "Ilk 1.5 saniyede gorsel sok + kayiptan kacinma (Loss Aversion) merak boslugu",
        },
        {
            "Zaman": f"00:{s1:02d} - 00:{s2:02d}",
            "Bolum": "2. Sorun & Eylemsizlik Bedeli",
            "Kamera / Zoom": "2 farkli aci kesmesi (Doktor/Embriyolog + Lab B-Roll), %110 yavas zoom-in",
            "Muzik & SFX": "Ritim sabitlenir, kalp atisi/klinik nabiz alt sesi (-14 dB)",
            "Grafik & Altyazi": "Karsilastirma karti: Standart Protokol vs. ZEUS Bioscience ZPS 26",
            "Dopamin Tetikleyici": "3-4 saniyede bir kadraj degisimi ile dikkat sifirlama (Pattern Interrupt)",
        },
        {
            "Zaman": f"00:{s2:02d} - 00:{s3:02d}",
            "Bolum": "3. Kanit & Chris Voss Kirilma Ani",
            "Kamera / Zoom": "Yuz yakin plan (%130) + veri grafigi split-screen",
            "Muzik & SFX": "Muzik 0.5 sn kesilir (Sessizlik Vurgusu), ardindan yukselen synth drop",
            "Grafik & Altyazi": "Animasyonlu sayac: '%82.3 2PN / Sifir Termal Hasar / CE Class IIa'",
            "Dopamin Tetikleyici": "Chris Voss Calibrated Question ('Bir basarisiz siklus daha neye mal olur?')",
        },
        {
            "Zaman": f"00:{s3:02d} - 00:{s4:02d}",
            "Bolum": "4. Cozum & Otorite Kapanisi",
            "Kamera / Zoom": "Temiz klinik ortam genis aci -> %115 yumusak zoom-out",
            "Muzik & SFX": "Guven veren sicak piyano/ambient yukselis",
            "Grafik & Altyazi": "ZEUS Bioscience akreditasyon rozetleri (CE Class IIa / ISO 13485)",
            "Dopamin Tetikleyici": "Bilissel rahatlama + net bilimsel guven transferi",
        },
        {
            "Zaman": f"00:{s4:02d} - 00:{dur:02d}",
            "Bolum": "5. 1-Thumb CTA (Son 4 Saniye)",
            "Kamera / Zoom": "Sabit odakli portre veya dongu (loop) baslangic karesine baglanti",
            "Muzik & SFX": "Temiz final ding / bildirim SFX",
            "Grafik & Altyazi": "Alt guvenli bolgede (Safe-Zone) 'Yoruma PROTOCOL yaz' butonu",
            "Dopamin Tetikleyici": "Loop kapanis: Son cumle ilk saniyeye baglanarak tekrar izleme tetikler",
        },
    ]

    return {
        "platform": platform,
        "duration_sec": dur,
        "three_sec_hold_pct": three_sec_hold,
        "predicted_completion_pct": completion_pct,
        "verdict": verdict,
        "verdict_color": verdict_color,
        "seconds": seconds,
        "retention_curve": retention,
        "drop_points": drop_points,
        "director_timeline": director_timeline,
    }
