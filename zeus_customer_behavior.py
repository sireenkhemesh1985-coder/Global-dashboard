"""
ZEUS Global Market Intelligence — Customer Behavior, Synthetic Market Research & JTBD Engine
Integrates methodologies from:
- BayramAnnakov/synthetic-market-research (SSR & 5-Point Likert Purchase Intent)
- coreyhaines31/marketingskills (customer-research & marketing-psychology)
- phuryn/pm-skills (market-segments & JTBD product fit)
- market-research-analyst & market-researcher
"""

from __future__ import annotations

import hashlib
import math
import re
from typing import Any, Dict, List, Optional


ZEUS_PRODUCT_PROFILES: Dict[str, Dict[str, Any]] = {
    "ZEUS ZPS 26 (Electrical AOA)": {
        "category": "Oocyte Activation System (CE Class IIa)",
        "anchor_value": "82.3% 2PN fertilization rate in TFF rescue; zero thermal/mechanical damage",
        "price_anchor": "$24,500 CAPEX + $6.60/cycle Z-Dish OPEX",
        "competitor": "Chemical Ca2+ Ionophore (A23187) / Manual ICSI repeat",
        "base_appeal": 4.25,
    },
    "ZEUS 4-Pool Z-Dish": {
        "category": "Single-Use Microfluidic Consumable",
        "anchor_value": "4-pool standardized workflow ($6.60/cycle OPEX), lyophilized & ready",
        "price_anchor": "$6.60 per cycle (box of 25)",
        "competitor": "Standard multi-dish manual pipetting",
        "base_appeal": 4.10,
    },
    "ZEUS BioPSafe": {
        "category": "Embryo Biopsy & PGT Tubing Traceability",
        "anchor_value": "Zero-loss tubing & PCR/NGS contamination shield",
        "price_anchor": "$18,000 System + $4.20/biopsy kit",
        "competitor": "Manual capillary transfer",
        "base_appeal": 3.95,
    },
    "ZEUS Mismatch Blocker (RFID)": {
        "category": "Electronic Witnessing & Chain-of-Custody",
        "anchor_value": "Breaks $15,000/yr RFID OPEX lock-in; $45K-$50K full fleet vs $120K",
        "price_anchor": "$45,000 Full Lab Fleet (No annual tag lock-in)",
        "competitor": "RI Witness / Matcher / Vitrolife Witnessing",
        "base_appeal": 4.35,
    },
    "ZEUS Smart Cryo": {
        "category": "Vitrification & Cryobank Management",
        "anchor_value": "Automated LN2 tracking & zero-error cane retrieval",
        "price_anchor": "$29,000 + Cryo consumables",
        "competitor": "Manual Excel cryo logs",
        "base_appeal": 3.85,
    },
}

DEMOGRAPHIC_PERSONA_TEMPLATES: Dict[str, List[Dict[str, Any]]] = {
    "Private High-Volume IVF Center (>1,500 cycles/yr)": [
        {"role": "Medical Director & Chief Embryologist", "age": "48-58", "budget_tier": "High CAPEX / ROI-Focused", "tech_adoption": "Early Adopter", "bias": 0.25},
        {"role": "Lab Operations Manager", "age": "35-44", "budget_tier": "OPEX & Throughput-Focused", "tech_adoption": "Pragmatic", "bias": 0.15},
        {"role": "Senior Clinical Embryologist", "age": "32-42", "budget_tier": "Workflow Ergonomics", "tech_adoption": "Evidence-Driven", "bias": 0.20},
        {"role": "IVF Chain Procurement Lead", "age": "40-52", "budget_tier": "Fleet Discount / TCO", "tech_adoption": "Analytical", "bias": 0.05},
        {"role": "Quality & Accreditation Officer", "age": "36-48", "budget_tier": "CE MDR / ISO Compliance", "tech_adoption": "Risk-Averse", "bias": 0.10},
    ],
    "University / Public Teaching Hospital": [
        {"role": "Department Chair (OB/GYN & ART)", "age": "50-63", "budget_tier": "Annual Tender / Grant", "tech_adoption": "Peer-Reviewed Only", "bias": 0.05},
        {"role": "Public Procurement & Tender Committee", "age": "42-55", "budget_tier": "Lowest Compliant Bid", "tech_adoption": "Conservative", "bias": -0.25},
        {"role": "Research Embryologist (PhD)", "age": "30-40", "budget_tier": "Grant / Clinical Trial", "tech_adoption": "Innovator", "bias": 0.30},
        {"role": "Hospital Biomedical Engineer", "age": "34-46", "budget_tier": "Service & Warranty SLA", "tech_adoption": "Pragmatic", "bias": 0.00},
        {"role": "MoH Regulatory Liaison", "age": "38-50", "budget_tier": "Strict MDR / Local Reg", "tech_adoption": "Risk-Averse", "bias": -0.15},
    ],
    "Boutique / Emerging Fertility Clinic (<600 cycles/yr)": [
        {"role": "Founder Physician (IVF Specialist)", "age": "38-50", "budget_tier": "Cash-Flow Sensitive", "tech_adoption": "Differentiation-Driven", "bias": 0.10},
        {"role": "Lead Embryologist (Solo/Small Team)", "age": "29-39", "budget_tier": "Simplicity & Training", "tech_adoption": "Pragmatic", "bias": 0.05},
        {"role": "Clinic Finance Partner", "age": "42-56", "budget_tier": "Payback < 12 Months", "tech_adoption": "Cost-Focused", "bias": -0.20},
        {"role": "Patient Experience & Marketing Lead", "age": "30-38", "budget_tier": "Success Rate Claims", "tech_adoption": "Early Adopter", "bias": 0.15},
        {"role": "Part-Time Consultant Urologist/Andrologist", "age": "44-55", "budget_tier": "TFF / Severe Male Factor", "tech_adoption": "Evidence-Driven", "bias": 0.10},
    ],
    "National MedTech Distributor / Tender Partner": [
        {"role": "Managing Director (Distributor)", "age": "45-60", "budget_tier": "Margin & 3-Device Min", "tech_adoption": "Commercial", "bias": 0.15},
        {"role": "Regulatory Affairs Manager", "age": "33-45", "budget_tier": "CE / Local Registration", "tech_adoption": "Compliance-First", "bias": -0.05},
        {"role": "Key Account Sales Lead", "age": "31-42", "budget_tier": "Demo & KOL Support", "tech_adoption": "Pragmatic", "bias": 0.20},
        {"role": "Field Service Engineer", "age": "28-38", "budget_tier": "Spare Parts & Uptime", "tech_adoption": "Technical", "bias": 0.05},
        {"role": "Tender Desk Specialist", "age": "35-47", "budget_tier": "Spec Lock & Margins", "tech_adoption": "Analytical", "bias": 0.00},
    ],
}


def _likert_pmf_from_mean(mean_score: float, spread: float = 0.85) -> List[float]:
    """Convert continuous latent intent [1..5] into a 5-point Likert PMF summing to 1.0."""
    mean_clamped = max(1.15, min(4.85, mean_score))
    raw = [math.exp(-((k - mean_clamped) ** 2) / (2.0 * (spread ** 2))) for k in range(1, 6)]
    total = sum(raw) or 1.0
    return [round(v / total, 4) for v in raw]


def run_synthetic_market_research(
    country: str,
    demographic_segment: str,
    product_name: str,
    research_question: str = "Purchase Intent",
    concept_note: str = "",
    price_modifier_pct: int = 0,
    country_behavior: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Runs a synthetic panel survey using Semantic Similarity Rating (SSR) style
    5-point Likert probability distributions tailored to country + clinic demography.
    """
    prod = ZEUS_PRODUCT_PROFILES.get(product_name, list(ZEUS_PRODUCT_PROFILES.values())[0])
    personas = DEMOGRAPHIC_PERSONA_TEMPLATES.get(
        demographic_segment,
        list(DEMOGRAPHIC_PERSONA_TEMPLATES.values())[0],
    )
    cb = country_behavior or {}
    bargaining = str(cb.get("bargaining_culture", "Balanced (5% - 10% Discount)"))
    proof_point = str(cb.get("primary_proof_point", "CE Class IIa & ESHRE clinical publications"))
    decision_speed = str(cb.get("decision_speed", "Moderate"))
    taboos = str(cb.get("cultural_taboos", "Aggressive cold-pitching without clinical references"))

    # Country & pricing calibration
    seed_int = int(hashlib.sha256(f"{country}|{demographic_segment}|{product_name}|{research_question}|{price_modifier_pct}".encode()).hexdigest()[:8], 16)
    country_nudge = ((seed_int % 40) - 18) / 100.0  # -0.18 to +0.21
    if "15%" in bargaining or "Mandatory" in bargaining:
        discount_penalty = -0.15 if price_modifier_pct >= 0 else 0.18
    else:
        discount_penalty = 0.0

    # Price sensitivity: +20% price lowers intent, -15% discount raises intent
    price_effect = -0.022 * price_modifier_pct + discount_penalty
    q_effect = {
        "Purchase Intent": 0.0,
        "Pricing Acceptability": -0.15,
        "Clinical Appeal": 0.22,
        "Regulatory & Tender Fit": -0.08,
    }.get(research_question, 0.0)

    concept_bonus = 0.12 if len(concept_note.strip()) > 25 else 0.0

    persona_rows: List[Dict[str, Any]] = []
    agg_pmf = [0.0, 0.0, 0.0, 0.0, 0.0]

    for idx, p in enumerate(personas):
        p_jitter = (((seed_int >> (idx * 3)) & 0xF) - 7) / 45.0
        mean_i = prod["base_appeal"] + p["bias"] + country_nudge + price_effect + q_effect + concept_bonus + p_jitter
        mean_i = max(1.3, min(4.85, mean_i))
        pmf = _likert_pmf_from_mean(mean_i, spread=0.78)
        for k in range(5):
            agg_pmf[k] += pmf[k] / len(personas)

        top2 = round((pmf[3] + pmf[4]) * 100, 1)
        if mean_i >= 4.0:
            stance = "Strong Adopter"
            verbatim = (
                f"In {country}, {p['role']} prioritizes {proof_point}. "
                f"The {prod['anchor_value']} justifies evaluation if local distributor SLA is confirmed."
            )
        elif mean_i >= 3.35:
            stance = "Conditional Buyer"
            verbatim = (
                f"Compelling clinical value ({prod['price_anchor']}), but approval depends on "
                f"{p['budget_tier']} sign-off and respecting {bargaining}."
            )
        else:
            stance = "Price / Friction Sensitive"
            verbatim = (
                f"Current budget cycle and switching cost create hesitation. "
                f"Need stronger TCO proof vs {prod['competitor']} before committing."
            )

        persona_rows.append({
            "Persona": p["role"],
            "Demography / Tier": f"Age {p['age']} | {p['budget_tier']}",
            "Adoption Profile": p["tech_adoption"],
            "Mean Likert (1-5)": round(mean_i, 2),
            "Top-2-Box (%)": top2,
            "Stance": stance,
            "Synthetic Verbatim": verbatim,
            "PMF": pmf,
        })

    agg_pmf = [round(v, 4) for v in agg_pmf]
    overall_mean = round(sum((i + 1) * agg_pmf[i] for i in range(5)), 2)
    top2_overall = round((agg_pmf[3] + agg_pmf[4]) * 100, 1)
    bottom2_overall = round((agg_pmf[0] + agg_pmf[1]) * 100, 1)

    return {
        "country": country,
        "demographic_segment": demographic_segment,
        "product_name": product_name,
        "research_question": research_question,
        "overall_mean_likert": overall_mean,
        "top2_box_pct": top2_overall,
        "bottom2_box_pct": bottom2_overall,
        "pmf": agg_pmf,
        "personas": persona_rows,
        "cultural_calibration": {
            "bargaining_culture": bargaining,
            "primary_proof_point": proof_point,
            "decision_speed": decision_speed,
            "cultural_taboos": taboos,
        },
    }


def analyze_customer_behavior_and_psychology(
    feedback_text: str,
    product_name: str,
    country: str = "Global",
) -> Dict[str, Any]:
    """
    Applies customer-research (JTBD, Pain, Trigger, Language) and
    marketing-psychology (Cognitive Biases & Ethical Persuasion) to raw customer
    reviews, sales call notes, or objections.
    """
    text = (feedback_text or "").strip()
    lower = text.lower()
    prod = ZEUS_PRODUCT_PROFILES.get(product_name, list(ZEUS_PRODUCT_PROFILES.values())[0])

    # Extract key signals
    pains: List[str] = []
    triggers: List[str] = []
    objections: List[str] = []
    psychology_models: List[Dict[str, str]] = []

    if any(k in lower for k in ["expensive", "price", "cost", "budget", "opex", "pahalı", "maliyet", "bütçe", "rfid", "tag"]):
        pains.append("Perceived CAPEX/OPEX burden or hidden per-cycle consumable lock-in.")
        objections.append("Price / Budget Sensitivity vs. incumbent system.")
        psychology_models.append({
            "model": "Price Anchoring & TCO Reframing",
            "mechanism": "Buyers anchor on upfront CAPEX instead of multi-year consumable OPEX.",
            "application": f"Anchor against $120,000 competitor lock-in + $15,000/yr RFID fees; frame {prod['price_anchor']} as net savings within 9 months.",
        })

    if any(k in lower for k in ["tff", "fertilization", "damage", "thermal", "aoa", "ionophore", "safety", "ce", "mdr", "risk"]):
        pains.append("Clinical safety anxiety around chemical ionophores or thermal/mechanical oocyte stress.")
        triggers.append("Total Fertilization Failure (TFF) case or low 2PN rate triggering protocol search.")
        psychology_models.append({
            "model": "Loss Aversion & Zero-Risk Bias",
            "mechanism": "Embryologists weight avoiding a lost cycle 2x more than marginal speed gains.",
            "application": "Lead with 'Zero Thermal / Mechanical Damage' and CE Class IIa safety evidence before feature specs.",
        })

    if any(k in lower for k in ["switch", "training", "workflow", "time", "complex", "staff", "hesitat", "alışkın", "eğitim"]):
        pains.append("Workflow disruption fear and embryologist retraining friction.")
        objections.append("Status Quo Bias: 'Our current protocol works well enough.'")
        psychology_models.append({
            "model": "Status Quo Bias & Friction Reduction",
            "mechanism": "Clinics stick to suboptimal tools when switching looks operationally risky.",
            "application": "Offer 2-hour on-site/remote application onboarding + side-by-side pilot on 10 TFF cases.",
        })

    if any(k in lower for k in ["witness", "mismatch", "error", "traceability", "audit", "iso", "eshre", "regulatory"]):
        triggers.append("ISO/ESHRE audit preparation or near-miss sample traceability incident.")
        psychology_models.append({
            "model": "Authority & Social Proof (Clinical)",
            "mechanism": "Peer-reviewed ESHRE/ASRM data and 19+ country installs de-risk committee approval.",
            "application": f"Attach peer-reviewed clinical dossier and {country} reference clinic case study.",
        })

    if not pains:
        pains.append("Unvalidated clinical ROI and uncertainty around local technical support SLA.")
    if not triggers:
        triggers.append("New clinic expansion, tender renewal cycle, or competitor differentiation pressure.")
    if not objections:
        objections.append("Need formal validation data from a comparable regional IVF center.")
    if not psychology_models:
        psychology_models.append({
            "model": "Jobs-to-Be-Done Framing + Social Proof",
            "mechanism": "Buyers hire outcomes (higher 2PN / zero mismatch), not hardware specs.",
            "application": f"Position {product_name} around {prod['anchor_value']} backed by CE Class IIa certification.",
        })

    # Extract quoted phrases (up to 4 short sentences/clauses)
    clauses = [c.strip() for c in re.split(r"[.!?\n]+", text) if len(c.strip()) > 12][:4]
    if not clauses:
        clauses = ["No verbatim text provided; using default MedTech clinical baseline."]

    jtbd = {
        "functional_job": f"Deliver repeatable clinical outcomes ({prod['anchor_value']}) with predictable per-cycle cost.",
        "emotional_job": "Eliminate fear of cycle failure, sample mismatch, or regulatory non-compliance.",
        "social_job": "Be recognized by patients and peers (ESHRE/ASRM) as a top-tier, modern IVF center.",
    }

    return {
        "jtbd": jtbd,
        "pains": pains,
        "triggers": triggers,
        "objections": objections,
        "customer_language": clauses,
        "alternatives_considered": [prod["competitor"], "Status Quo (Manual SOP)"],
        "psychology_models": psychology_models,
        "recommended_counter_pitch": (
            f"Lead with clinical risk elimination ({prod['anchor_value']}), validate with CE Class IIa & ESHRE evidence, "
            f"and close the budget objection via {prod['price_anchor']} TCO comparison."
        ),
    }


def evaluate_market_segments_jtbd(
    product_name: str,
    country: str,
    country_cycles: int = 12000,
) -> List[Dict[str, Any]]:
    """
    Applies phuryn/pm-skills `market-segments` framework to score 5 MedTech segments
    with demographics, JTBD, pain points, switching barriers, and product-fit (0-100).
    """
    prod = ZEUS_PRODUCT_PROFILES.get(product_name, list(ZEUS_PRODUCT_PROFILES.values())[0])
    is_rfid = "RFID" in product_name or "Mismatch" in product_name
    is_aoa = "ZPS 26" in product_name
    is_dish = "Dish" in product_name

    segments = [
        {
            "Segment": "1. High-Volume Private IVF Chains",
            "TAM Share (%)": 36,
            "Est. Annual Cycles": int(country_cycles * 0.36),
            "Decision Maker": "Medical Director + Group CFO",
            "Primary JTBD": "Standardize multi-lab fertilization & witnessing outcomes while cutting per-cycle OPEX.",
            "Key Pain": "High RFID tag fees ($15K+/yr) and inconsistent TFF rescue rates across branches.",
            "Fit Score": 92 if (is_rfid or is_aoa or is_dish) else 84,
            "Urgency": "High",
            "Switching Barrier": "Medium",
            "GTM Action": f"Pitch 3-device fleet package + {prod['price_anchor']} TCO model.",
        },
        {
            "Segment": "2. University & Public Research Hospitals",
            "TAM Share (%)": 24,
            "Est. Annual Cycles": int(country_cycles * 0.24),
            "Decision Maker": "Department Chair + MoH Tender Committee",
            "Primary JTBD": "Publish ESHRE-grade clinical outcomes & pass public tender compliance with zero audit risk.",
            "Key Pain": "Rigid tender specs, slow CAPEX cycles (6-12 mo), strict CE MDR / local registration.",
            "Fit Score": 85 if is_aoa else 76,
            "Urgency": "Medium",
            "Switching Barrier": "High",
            "GTM Action": "Submit CE Class IIa dossier + peer-reviewed papers to lock tender technical specs.",
        },
        {
            "Segment": "3. Mid-Size Independent Fertility Clinics",
            "TAM Share (%)": 22,
            "Est. Annual Cycles": int(country_cycles * 0.22),
            "Decision Maker": "Founder Physician + Chief Embryologist",
            "Primary JTBD": "Differentiate clinic success rates locally without enterprise-level CAPEX burden.",
            "Key Pain": "Cannot afford $120K competitor witnessing suites; needs fast 12-month payback.",
            "Fit Score": 89 if (is_dish or is_rfid) else 81,
            "Urgency": "High",
            "Switching Barrier": "Low",
            "GTM Action": "Offer turnkey starter bundle + clinical workshop + 10-case pilot guarantee.",
        },
        {
            "Segment": "4. Cryobank & PGT Reference Labs",
            "TAM Share (%)": 10,
            "Est. Annual Cycles": int(country_cycles * 0.10),
            "Decision Maker": "Lab Director + QA/QC Lead",
            "Primary JTBD": "Guarantee 100% chain-of-custody and zero cross-contamination in biopsy/cryo transfer.",
            "Key Pain": "Manual labeling errors and fragile embryo biopsy tubing loss.",
            "Fit Score": 94 if ("BioPSafe" in product_name or "Cryo" in product_name) else 74,
            "Urgency": "High",
            "Switching Barrier": "Medium",
            "GTM Action": "Lead with BioPSafe + Smart Cryo zero-error audit compliance demo.",
        },
        {
            "Segment": "5. National Distributors & MoH Agencies",
            "TAM Share (%)": 8,
            "Est. Annual Cycles": int(country_cycles * 0.08),
            "Decision Maker": "Managing Director + Tender Desk",
            "Primary JTBD": "Build a defensible, high-margin MedTech consumables & device portfolio.",
            "Key Pain": "Low-margin commodity competition and slow manufacturer regulatory support.",
            "Fit Score": 86,
            "Urgency": "Medium-High",
            "Switching Barrier": "Low-Medium",
            "GTM Action": f"3-device distributor commitment in {country} + exclusive tender spec support.",
        },
    ]
    return sorted(segments, key=lambda x: x["Fit Score"], reverse=True)


def generate_zeus_loss_aversion_and_voss_pack(
    focus_topic: str = "ZEUS ZPS 26 (Electrical AOA) & 1-Year Lyophilized Media",
    audience: str = "IVF Clinic Director / Medical Director (B2B)",
    country: str = "Turkey",
    language: str = "TR + EN",
) -> Dict[str, Any]:
    """
    Generates ZEUS Bioscience Loss-Aversion ('Ne Kaybeder?' / Cost of Inaction) messaging
    combined with Chris Voss Calibrated Questions ('How' / 'What' / 'Nasil' / 'Ne')
    across Ads, Blog, and Video/Reels.
    """
    is_b2b = "Clinic" in audience or "B2B" in audience or "Physician" in audience

    if is_b2b:
        losses = [
            {
                "dimension": "TFF Patient Churn & Reputation Loss",
                "conventional_gain": "We improve fertilization rates.",
                "zeus_loss_frame": "Her TFF (Total Fertilization Failure) vakasında yalnızca bir siklusu değil, hastanın kliniğinize olan güvenini ve 3 yeni hasta referansını kaybedersiniz.",
                "en_frame": "Every unrescued TFF cycle costs not just one embryo cohort, but patient trust and 3 downstream referrals.",
            },
            {
                "dimension": "Hidden RFID & Consumable OPEX Drain",
                "conventional_gain": "Save money with our witnessing system.",
                "zeus_loss_frame": "Eski RFID sistemine bağlı kaldığınız her yıl $15,000+ sarf kilidi ve $70,000 fazla cihaz maliyeti bütçenizden sessizce erir.",
                "en_frame": "Every year locked into legacy RFID costs $15,000+ in tag OPEX and $70,000 in excess CAPEX.",
            },
            {
                "dimension": "Chemical / Thermal Oocyte Stress Risk",
                "conventional_gain": "Gentle electrical activation.",
                "zeus_loss_frame": "Standardize edilmemiş kimyasal iyonofor veya termal stresle kaybedilen her oosit, tekrarlanamayacak bir genetik şansın kaybıdır.",
                "en_frame": "Every oocyte compromised by unstandardized chemical ionophores is an irreplaceable genetic opportunity lost.",
            },
        ]
        voss_questions = [
            "Kliniğinizde bir TFF vakası daha başarısız olduğunda, bunun hekim ekibinizin itibarı ve hasta devamlılığı üzerindeki etkisi nasıl oluyor?",
            "Eski sistemin yıllık sarf kilidine $15,000 daha ödemeye devam etmek, yeni teknoloji yatırımlarınızı ne yönde kısıtlıyor?",
            "Standartlaştırılmamış kimyasal aktivasyon yerine CE Class IIa sertifikalı sıfır termal hasar protokolüne geçmemek size yıllık kaç siklus kaybettiriyor?",
            "How does another unexplained fertilization failure affect your clinic's patient retention and referral pipeline?",
        ]
    else:
        losses = [
            {
                "dimension": "Geri Kazanılmaz Biyolojik Zaman & Yumurta Rezervi",
                "conventional_gain": "ZEUS Bioscience ile yüksek gebelik şansı elde edin.",
                "zeus_loss_frame": "ZEUS Bioscience ile standardize edilmiş AOA ve ileri embriyoloji protokolüyle başlamadığınız her başarısız ay, geri döndürülemez biyolojik zaman ve yumurta rezervi kaybıdır.",
                "en_frame": "Every month spent in an unoptimized standard cycle is irreplaceable biological time and ovarian reserve lost.",
            },
            {
                "dimension": "Tekrarlayan Başarısız Denemelerin Finansal & Duygusal Yükü",
                "conventional_gain": "İlk denemede başarı şansınızı artırın.",
                "zeus_loss_frame": "Döllenme sorununun kök nedenini çözmeden girilen her yeni tüp bebek denemesi, hem bütçenizi hem de umudunuzu gereksiz yere tüketir.",
                "en_frame": "Entering another IVF cycle without solving the underlying activation bottleneck drains both your savings and emotional resilience.",
            },
            {
                "dimension": "Güvenlik ve İzlenebilirlik Açığı Riski",
                "conventional_gain": "Modern laboratuvar teknolojisi sunuyoruz.",
                "zeus_loss_frame": "Elektronik şahitlik (Mismatch Blocker) ve termal hasarsız aktivasyon olmayan bir süreçte, en değerli embriyolarınızı belirsizliğe bırakırsınız.",
                "en_frame": "Without electronic witnessing and zero-thermal-damage activation, your most precious embryos remain exposed to avoidable lab risk.",
            },
        ]
        voss_questions = [
            "Sorunun tam olarak nerede olduğunu bilmeden bir tüp bebek denemesi daha yapmak, ailenizin duygusal gücünü ve zamanını nasıl etkiler?",
            "ZEUS Bioscience ile uygulanan kişiselleştirilmiş aktivasyon ve izlenebilirlik protokolünü ertelediğiniz her ay size neye mal oluyor?",
            "Başka bir merkezde standart protokolü tekrarlamak yerine, ilk adımda tüm laboratuvar risklerini sıfırlamak sizin için neyi değiştirirdi?",
            "What happens to your timeline if you go through another cycle without knowing whether oocyte activation was the missing link?",
        ]

    ads_pack = {
        "meta_instagram_ad": (
            f"[HOOK - LOSS AVERSION]\n"
            f"Herkes 'ne kazanacağınızı' anlatır. Peki ZEUS Bioscience sistemlerini kullanmadığınızda aslında NE KAYBEDERSİNİZ?\n\n"
            f"[BODY]\n"
            f"{losses[0]['zeus_loss_frame']} {losses[1]['zeus_loss_frame']}\n\n"
            f"[CALIBRATED QUESTION - CHRIS VOSS]\n"
            f"{voss_questions[0]}\n\n"
            f"[CTA]\n"
            f"Zamanınızı ve şansınızı standart protokollere bırakmayın. Ön değerlendirme için 'PROTOCOL' yazın."
        ),
        "google_search_rsa": [
            "ZEUS Bioscience ile Tedavi Olmazsanız Ne Kaybedersiniz?",
            "Zamanınızı Standart Denemelere Harcamayın",
            "TFF ve Döllenme Kaybına Son — ZEUS Bioscience Protokolü",
            "Neden Bir Başarısız Siklus Daha Bekleyesiniz?",
        ],
    }

    blog_pack = {
        "title": f"ZEUS Bioscience ile Tedavi Olmazsanız Ne Kaybedersiniz? ({focus_topic} Perspektifi)",
        "meta_description": "Çoğu klinik yalnızca kazanımları anlatır. Peki yanlış veya eksik protokol seçtiğinizde kaybettiğiniz biyolojik zaman, maliyet ve güvenin gerçek bedeli nedir?",
        "outline": [
            "H1: Kazanımların Ötesi — Eylemsizliğin ve Standart Protokolün Gizli Maliyeti",
            "H2: 1. Kayıp: Geri Döndürülemez Biyolojik Zaman ve Rezerv Erozyonu",
            "H2: 2. Kayıp: Tekrarlayan Siklusların Finansal ve Psikolojik Faturası",
            "H2: 3. Kayıp: Kimyasal/Termal Risk vs. Sıfır Hasarlı CE Class IIa Teknolojisi",
            "H2: Kendinize Sormanız Gereken 3 Kritik Soru (Chris Voss Calibrated Questions)",
            "CTA: ZEUS Bioscience Uzman Değerlendirme Randevusu / Klinik Dosya Talebi",
        ],
        "opening_paragraph": (
            f"Tüp bebek ve ileri üreme tıbbında neredeyse her platform size 'neler kazanacağınızı' vaat eder. "
            f"Oysa klinik gerçeklikte asıl belirleyici olan, doğru adımı atmadığınızda **neler kaybettiğinizdir**: "
            f"{losses[0]['zeus_loss_frame']} {voss_questions[0]}"
        ),
    }

    video_pack = {
        "hook_0_3s": "Herkes size ne kazanacağınızı anlatıyor. Peki ZEUS Bioscience protokolüne geçmezsenız NE KAYBEDERSİNİZ?",
        "body_3_18s": (
            f"{losses[0]['zeus_loss_frame']} "
            f"Üstelik {losses[1]['zeus_loss_frame']}"
        ),
        "voss_bridge_18_25s": voss_questions[0],
        "cta_25_30s": "Bir sonraki döngüyü şansa bırakmayın. Klinik değerlendirme için yorumlara 'PROTOCOL' yazın veya profildeki bağlantıya tıklayın.",
        "full_voiceover": (
            f"Herkes size ne kazanacağınızı anlatıyor. Peki ZEUS Bioscience protokolüne geçmezsenız ne kaybedersiniz? "
            f"{losses[0]['zeus_loss_frame']} {voss_questions[0]} "
            f"Bir sonraki adımınızı şansa bırakmayın; ZEUS Bioscience ile bilimsel kesinliği seçin."
        ),
    }

    return {
        "focus_topic": focus_topic,
        "audience": audience,
        "country": country,
        "losses": losses,
        "voss_questions": voss_questions,
        "ads_pack": ads_pack,
        "blog_pack": blog_pack,
        "video_pack": video_pack,
    }

