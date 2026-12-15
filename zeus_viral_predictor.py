"""
ZEUS Global Market Intelligence — MedTech Video Virality Predictor & A/B Confidence Engine.

Adapts Azure-Vision/viral-predictor statistical A/B confidence testing (proportions_ztest)
with MedTech B2B video/script scoring (0-100), concrete evaluation, and optimization recommendations.
"""

import json
import os
import re
import numpy as np
from statsmodels.stats.proportion import proportions_ztest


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
