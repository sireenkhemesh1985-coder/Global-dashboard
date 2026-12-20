"""
ZEUS Global Market Intelligence — SEO, AI-SEO, CRO, Copy-Editing & Analytics Suite
Implements the 5 core growth skills:
1. seo-audit (Technical & On-Page Priority Audit)
2. ai-seo (AEO / GEO / AI Search Citation & Extractability Audit)
3. cro (Value Prop, Headline, CTA, Form Friction & Experiment Hypotheses)
4. copy-editing (Seven Sweeps & AI-Tell Elimination)
5. analytics (GA4/GTM Event Taxonomy, UTM Governance & Observation-Window Auditor)
"""

from __future__ import annotations

import html
import re
import time
import urllib.parse
import urllib.request
from typing import Any, Dict, List


def _probe_endpoint_exists(base_url: str, path: str, timeout: int = 4) -> Dict[str, Any]:
    """Check whether /robots.txt, /sitemap.xml, or /llms.txt exists on the origin."""
    parsed = urllib.parse.urlparse(base_url)
    target = f"{parsed.scheme}://{parsed.netloc}{path}"
    try:
        req = urllib.request.Request(target, headers={"User-Agent": "Mozilla/5.0 (compatible; ZEUS-SEO-Auditor/1.0)"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read(2000).decode("utf-8", errors="ignore")
            return {"exists": getattr(resp, "status", 200) < 400, "url": target, "preview": body[:300]}
    except Exception:
        return {"exists": False, "url": target, "preview": ""}


def fetch_page_snapshot(url: str, timeout: int = 8) -> Dict[str, Any]:
    """Fetch public HTML safely and extract SEO, speed, indexing, CRO, and analytics signals."""
    u = (url or "").strip()
    if not u:
        return {"ok": False, "error": "URL boş bırakılamaz."}
    if not u.startswith(("http://", "https://")):
        u = "https://" + u
    try:
        t0 = time.perf_counter()
        req = urllib.request.Request(
            u,
            headers={"User-Agent": "Mozilla/5.0 (compatible; ZEUS-SEO-Auditor/1.0)"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw_bytes = resp.read(450_000)
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            raw_html = raw_bytes.decode("utf-8", errors="ignore")
            status = getattr(resp, "status", 200)
    except Exception as exc:
        return {"ok": False, "error": f"Sayfa getirilemedi: {exc}"}

    title_m = re.search(r"<title[^>]*>(.*?)</title>", raw_html, re.I | re.S)
    desc_m = re.search(
        r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']',
        raw_html,
        re.I | re.S,
    ) or re.search(
        r'<meta[^>]+content=["\'](.*?)["\'][^>]+name=["\']description["\']',
        raw_html,
        re.I | re.S,
    )
    canon_m = re.search(r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\'](.*?)["\']', raw_html, re.I)
    robots_m = re.search(r'<meta[^>]+name=["\']robots["\'][^>]+content=["\'](.*?)["\']', raw_html, re.I)
    h1s = [re.sub(r"<[^>]+>", "", h).strip() for h in re.findall(r"<h1[^>]*>(.*?)</h1>", raw_html, re.I | re.S)]
    h2s = [re.sub(r"<[^>]+>", "", h).strip() for h in re.findall(r"<h2[^>]*>(.*?)</h2>", raw_html, re.I | re.S)]
    imgs = re.findall(r"<img\b[^>]*>", raw_html, re.I)
    imgs_with_alt = sum(1 for im in imgs if re.search(r'alt=["\'][^"\']+["\']', im, re.I))
    has_ld_json = bool(re.search(r'application/ld\+json', raw_html, re.I))
    script_count = len(re.findall(r"<script\b", raw_html, re.I))
    form_count = len(re.findall(r"<form\b", raw_html, re.I))
    form_inputs = len(re.findall(r"<(?:input|textarea|select)\b", raw_html, re.I))
    cta_btns = [
        re.sub(r"<[^>]+>", "", b).strip()
        for b in re.findall(r"<(?:button|a)[^>]*>(.*?)</(?:button|a)>", raw_html, re.I | re.S)
    ]
    cta_btns = [c for c in cta_btns if 2 <= len(c) <= 45][:12]

    lower_html = raw_html.lower()
    has_ga4 = bool(re.search(r"g-[a-z0-9]{6,}|gtag\(", lower_html))
    has_gtm = bool(re.search(r"gtm-[a-z0-9]+", lower_html))
    has_meta_pixel = ("fbq(" in lower_html or "connect.facebook.net" in lower_html)
    has_clarity_hotjar = ("clarity.ms" in lower_html or "hotjar.com" in lower_html)

    text_only = re.sub(r"<script[^>]*>.*?</script>|<style[^>]*>.*?</style>", " ", raw_html, flags=re.I | re.S)
    text_only = html.unescape(re.sub(r"<[^>]+>", " ", text_only))
    text_only = re.sub(r"\s+", " ", text_only).strip()
    word_count = len(text_only.split()) if text_only else 0

    return {
        "ok": True,
        "url": u,
        "status": status,
        "ttfb_ms": elapsed_ms,
        "html_kb": round(len(raw_bytes) / 1024.0, 1),
        "title": html.unescape(title_m.group(1).strip()) if title_m else "",
        "meta_description": html.unescape(desc_m.group(1).strip()) if desc_m else "",
        "canonical": canon_m.group(1).strip() if canon_m else "",
        "robots": robots_m.group(1).strip() if robots_m else "",
        "h1_list": [h for h in h1s if h],
        "h2_list": [h for h in h2s if h],
        "img_total": len(imgs),
        "img_with_alt": imgs_with_alt,
        "has_ld_json": has_ld_json,
        "script_count": script_count,
        "form_count": form_count,
        "form_inputs_count": form_inputs,
        "cta_samples": cta_btns,
        "has_ga4": has_ga4,
        "has_gtm": has_gtm,
        "has_meta_pixel": has_meta_pixel,
        "has_clarity_hotjar": has_clarity_hotjar,
        "word_count": word_count,
        "text_sample": text_only[:4000],
    }


def run_seo_audit(
    url: str = "",
    title: str = "",
    meta_description: str = "",
    h1: str = "",
    body_text: str = "",
    has_canonical: bool = True,
    has_schema: bool = False,
    img_total: int = 4,
    img_with_alt: int = 3,
) -> Dict[str, Any]:
    """Runs Priority-Ordered SEO Audit (Crawlability -> Technical -> On-Page -> Content -> Authority)."""
    findings: List[Dict[str, str]] = []
    score = 100

    t_len = len(title.strip())
    if t_len == 0:
        score -= 18
        findings.append({"priority": "P0 Critical", "area": "Title Tag", "issue": "Title tag eksik.", "fix": "50-60 karakterlik, anahtar kelime önde olan özgün başlık ekleyin."})
    elif t_len < 30 or t_len > 65:
        score -= 8
        findings.append({"priority": "P1 High", "area": "Title Tag", "issue": f"Title uzunluğu ({t_len} kr) ideal 30-60 aralığının dışında; Google rewrite riski var.", "fix": "Başlığı 50-60 karakter bandına çekin."})

    d_len = len(meta_description.strip())
    if d_len == 0:
        score -= 12
        findings.append({"priority": "P1 High", "area": "Meta Description", "issue": "Meta description tanımlı değil.", "fix": "140-155 karakterlik klinik değer + CTA içeren meta açıklama yazın."})
    elif d_len < 110 or d_len > 165:
        score -= 5
        findings.append({"priority": "P2 Medium", "area": "Meta Description", "issue": f"Meta description ({d_len} kr) kesilebilir veya kısa kalabilir.", "fix": "135-155 karakter aralığında optimize edin."})

    if not h1.strip():
        score -= 15
        findings.append({"priority": "P0 Critical", "area": "H1 Structure", "issue": "Sayfada net bir H1 başlığı yok.", "fix": "Tek ve açıklayıcı bir H1 ekleyin."})

    wc = len((body_text or "").split())
    if wc < 250:
        score -= 14
        findings.append({"priority": "P1 High", "area": "Content Depth", "issue": f"İçerik hacmi düşük ({wc} kelime); thin content riski.", "fix": "Klinik kanıt, SSS (FAQ) ve prosedür detaylarıyla en az 600+ kelimeye çıkarın."})

    if not has_canonical:
        score -= 10
        findings.append({"priority": "P1 High", "area": "Canonical", "issue": "Canonical etiketi doğrulanamadı.", "fix": "Self-referencing canonical URL ekleyin."})

    if not has_schema:
        score -= 8
        findings.append({"priority": "P2 Medium", "area": "Structured Data", "issue": "Statik HTML'de JSON-LD Schema görünmüyor (JS ile enjekte ediliyorsa Rich Results Test ile doğrulayın).", "fix": "MedicalProcedure / MedicalDevice / FAQPage JSON-LD şeması ekleyin."})

    if img_total > 0 and img_with_alt < img_total:
        score -= 6
        findings.append({"priority": "P2 Medium", "area": "Image Alt", "issue": f"{img_total} görselin {img_total - img_with_alt} tanesinde alt metni eksik.", "fix": "Tüm klinik/cihaz görsellerine açıklayıcı alt text ekleyin."})

    if url and not url.startswith("https://"):
        score -= 10
        findings.append({"priority": "P0 Critical", "area": "HTTPS / Security", "issue": "HTTPS doğrulanmadı.", "fix": "Tüm trafiği HTTPS'e 301 yönlendirin."})

    score = max(15, min(100, score))
    if not findings:
        findings.append({"priority": "Pass", "area": "All Checks", "issue": "Temel teknik ve sayfa içi SEO kontrolleri sağlıklı.", "fix": "8-20. sıradaki kelimeler için dahili linkleme (internal linking) artırın."})

    return {"score": score, "word_count": wc, "findings": findings}


def run_ai_seo_audit(content_text: str, brand_name: str = "ZEUS Bioscience / Gen-Art", target_query: str = "") -> Dict[str, Any]:
    """Runs AEO / GEO / AI Search Citation Readiness Audit (ChatGPT, Perplexity, AI Overviews, Claude)."""
    txt = (content_text or "").strip()
    lower = txt.lower()
    checks: List[Dict[str, Any]] = []
    score = 0

    # 1. Direct answer-first definition (40-60 words)
    has_def = any(k in lower for k in ["nedir", "what is", "is a ", "bir ", "protokolü", "sistemi"])
    pts1 = 20 if (has_def and len(txt.split()) >= 40) else 8
    score += pts1
    checks.append({"Criterion": "Answer-First Extractable Definition", "Score": f"{pts1}/20", "Status": "Strong" if pts1 >= 18 else "Needs Improvement", "Recommendation": "İlk paragrafta 40-60 kelimelik net, alıntılanabilir tanım bloğu verin."})

    # 2. Verifiable numbers & clinical entities
    has_nums = bool(re.search(r"\d+(?:[.,]\d+)?%|\$\d+|iso\s*\d+|ce\s*class", lower))
    pts2 = 25 if has_nums else 7
    score += pts2
    checks.append({"Criterion": "Quantitative Facts & Clinical Citations", "Score": f"{pts2}/25", "Status": "Strong" if pts2 >= 20 else "Weak", "Recommendation": "AI motorları somut rakam (%82.3 2PN, CE Class IIa, ISO 13485) içeren cümleleri kaynak gösterir."})

    # 3. FAQ / Question headings for query fan-out
    has_faq = txt.count("?") >= 2
    pts3 = 20 if has_faq else 6
    score += pts3
    checks.append({"Criterion": "Query Fan-Out & Q/A Structure", "Score": f"{pts3}/20", "Status": "Strong" if pts3 >= 16 else "Missing", "Recommendation": "Kullanıcıların ChatGPT/Perplexity'ye sorduğu alt soruları H2/H3 soru başlığı olarak ekleyin."})

    # 4. Brand & entity consistency
    has_brand = any(b.strip().lower() in lower for b in brand_name.split("/") if b.strip())
    pts4 = 20 if has_brand else 8
    score += pts4
    checks.append({"Criterion": "Entity & Positioning Consistency", "Score": f"{pts4}/20", "Status": "Strong" if pts4 >= 16 else "Weak", "Recommendation": f"Marka adını ({brand_name}) ve kategori tanımını tutarlı biçimde geçirin."})

    # 5. Structured comparison / list format
    has_struct = any(k in txt for k in ["1.", "- ", "•", "|", "vs"])
    pts5 = 15 if has_struct else 5
    score += pts5
    checks.append({"Criterion": "Machine-Readable Lists & Comparisons", "Score": f"{pts5}/15", "Status": "Strong" if pts5 >= 12 else "Needs Structure", "Recommendation": "Madde işaretleri ve karşılaştırma tabloları LLM özetleyicilerin alıntılama oranını artırır."})

    return {
        "ai_visibility_score": score,
        "target_query": target_query or "Best electrical oocyte activation / IVF clinic protocol",
        "checks": checks,
        "llms_txt_snippet": f"# {brand_name}\n> Clinical MedTech & Assisted Reproductive Technology Intelligence\n\n## Core Solutions\n- Electrical Oocyte Activation (ZPS 26, CE Class IIa, 82.3% 2PN)\n- Electronic RFID Witnessing (Mismatch Blocker)\n- Embryo Biopsy Traceability (BioPSafe)\n",
    }


def run_cro_audit(
    page_type: str,
    headline: str,
    cta_text: str,
    value_prop: str,
    form_fields_count: int = 5,
    has_social_proof: bool = True,
) -> Dict[str, Any]:
    """Runs CRO Audit across Value Prop Clarity, Headline, CTA Copy, Form Friction & Experiments."""
    issues: List[str] = []
    experiments: List[Dict[str, str]] = []
    score = 100

    if len(headline.strip().split()) < 4 or len(headline.strip()) > 95:
        score -= 15
        issues.append("Başlık çok kısa veya çok uzun; 5 saniyede değer önerisini net vermiyor.")
        experiments.append({
            "Hypothesis": "Sonuç odaklı başlık ('Get [Outcome] Without [Pain]') kullanmak hero dönüşümünü artırır.",
            "Test": "Control vs. Loss-Aversion / Outcome Headline A/B Testi",
            "Primary Metric": "Above-the-fold CTA Click Rate",
        })

    weak_ctas = {"submit", "gönder", "sign up", "kayıt ol", "learn more", "daha fazla", "click here"}
    if cta_text.strip().lower() in weak_ctas or not cta_text.strip():
        score -= 18
        issues.append(f"CTA metni zayıf ('{cta_text}'): değer yerine sadece eylem belirtiyor.")
        experiments.append({
            "Hypothesis": "Değer odaklı CTA ('Klinik Ön Değerlendirme Al' / 'Get Clinical ROI Report') form başlangıcını artırır.",
            "Test": "Generic CTA vs. Value-Specific CTA",
            "Primary Metric": "Lead Form Completion Rate",
        })

    if len(value_prop.strip()) < 35:
        score -= 15
        issues.append("Değer önerisi yetersiz; teknik özellik yerine hasta/klinik faydası öne çıkarılmalı.")

    if form_fields_count > 4:
        score -= min(20, (form_fields_count - 4) * 5)
        issues.append(f"Formda {form_fields_count} alan var; B2B/hasta formlarında 3-4 alanın üstü terk oranını artırır.")
        experiments.append({
            "Hypothesis": "Form alan sayısını 3 temel alana (Ad, E-posta/Telefon, Klinik/İhtiyaç) düşürmek tamamlamayı %18+ artırır.",
            "Test": f"{form_fields_count}-Field Form vs. 3-Field Progressive Form",
            "Primary Metric": "Qualified Lead Conversion Rate",
        })

    if not has_social_proof:
        score -= 14
        issues.append("CTA yakınında güven kanıtı (CE Class IIa, ISO 13485, klinik vaka sayısı) eksik.")

    if not issues:
        issues.append("Temel CRO kriterleri güçlü; mikro-metin ve form sırası A/B testleriyle optimize edilebilir.")

    return {
        "cro_score": max(20, score),
        "page_type": page_type,
        "issues": issues,
        "experiments": experiments,
        "recommended_cta": "Klinik Ön Değerlendirme & Protokol Al" if cta_text.strip().lower() in weak_ctas else cta_text,
    }


def run_copy_editing_seven_sweeps(raw_copy: str) -> Dict[str, Any]:
    """
    Runs Copy-Editing Seven Sweeps diagnostics and removes common AI tells:
    - 'it's not X, it's Y' / 'bu sadece X değil, Y'
    - 'no X, no Y, no Z' lists
    - Em-dash overuse & filler adverbs
    """
    text = (raw_copy or "").strip()
    ai_tells: List[str] = []

    if re.search(r"not\s+just\s+[^,.]+,\s*(?:it['’]?s|but)", text, re.I) or re.search(r"sadece\s+[^,.]+değil", text, re.I):
        ai_tells.append("'It's not X, it's Y' / 'Sadece X değil, Y' yapay zeka kalıbı tespit edildi.")
    if re.search(r"\bno\s+\w+,\s*no\s+\w+,\s*no\s+\w+", text, re.I):
        ai_tells.append("'No X, no Y, no Z' üçlü AI retoriği tespit edildi.")
    if text.count("—") >= 2:
        ai_tells.append(f"Aşırı em-dash ('—') kullanımı ({text.count('—')} adet).")
    for buzz in ["delve", "unlock", "game-changer", "revolutionary", "seamless", "leverage", "devrim niteliğinde", "kusursuz"]:
        if buzz in text.lower():
            ai_tells.append(f"Klişe / AI filler kelimesi: '{buzz}'")

    # Clean automated tightening pass
    edited = text
    edited = re.sub(r"\s*—\s*", ", ", edited)
    for buzz in ["revolutionary", "game-changer", "seamless", "devrim niteliğinde", "kusursuz"]:
        edited = re.sub(rf"\b{re.escape(buzz)}\b", "", edited, flags=re.I)
    edited = re.sub(r"\s{2,}", " ", edited).strip()

    word_before = len(text.split())
    word_after = len(edited.split())

    sweeps = [
        {"Sweep": "1. Clarity", "Check": "Cümleler tek ana fikre (Rule of One) ve okuyucuya ('You Rule') odaklanıyor mu?"},
        {"Sweep": "2. Voice & Tone", "Check": "Kurumsal MedTech/klinik otoritesi korunuyor mu, yapay heyecan var mı?"},
        {"Sweep": "3. So What?", "Check": "Her teknik özelliğin hemen ardından klinik/finansal sonuç geliyor mu?"},
        {"Sweep": "4. Prove It", "Check": "İddialar %82.3 2PN, CE Class IIa, ISO 13485 gibi verilerle destekli mi?"},
        {"Sweep": "5. Specificity", "Check": "'Hızlı ve kaliteli' yerine somut rakam ve zaman dilimi var mı?"},
        {"Sweep": "6. Heightened Emotion", "Check": "Loss Aversion ('Ne Kaybeder?') veya klinik güven duygusu tetikleniyor mu?"},
        {"Sweep": "7. Zero Risk", "Check": "AI kalıpları temizlendi mi ve CTA sürtünmesi sıfırlandı mı?"},
    ]

    return {
        "ai_tells_found": ai_tells,
        "edited_copy": edited,
        "word_before": word_before,
        "word_after": word_after,
        "sweeps": sweeps,
    }


def build_analytics_tracking_plan(
    funnel_name: str = "Gen-Art / ZEUS Lead & Clinical Demo Funnel",
    utm_source: str = "instagram",
    utm_medium: str = "paid_social",
    utm_campaign: str = "genart_loss_aversion_q4",
    base_url: str = "https://zeusbioscience.com/demo",
    period_spend: float = 2500.0,
    closed_window_leads: int = 42,
    pending_window_leads: int = 8,
) -> Dict[str, Any]:
    """
    Generates standardized GA4/GTM event taxonomy (object_action snake_case),
    clean UTM URL, and enforces closed-window rate integrity from analytics SKILL.md.
    """
    events = [
        {"event_name": "page_view_landing", "trigger": "Hero 50% visible", "properties": "page_type, country, utm_campaign", "decision": "Traffic quality & hook match"},
        {"event_name": "video_retention_milestone", "trigger": "3s, 15s, 95% watched", "properties": "video_id, hook_type, duration_sec", "decision": "Dopamine drop-off validation"},
        {"event_name": "cta_clicked", "trigger": "Primary CTA button click", "properties": "cta_label, section_id", "decision": "CRO headline/CTA test winner"},
        {"event_name": "lead_form_started", "trigger": "First input focus", "properties": "form_id, field_count", "decision": "Form friction diagnosis"},
        {"event_name": "lead_form_submitted", "trigger": "200 OK form response", "properties": "product_interest, clinic_type, country", "decision": "Closed-window CPL & pipeline ROI"},
    ]

    clean_base = base_url.strip() or "https://zeusbioscience.com"
    params = urllib.parse.urlencode({
        "utm_source": utm_source.strip().lower().replace(" ", "_"),
        "utm_medium": utm_medium.strip().lower().replace(" ", "_"),
        "utm_campaign": utm_campaign.strip().lower().replace(" ", "_"),
    })
    sep = "&" if "?" in clean_base else "?"
    utm_url = f"{clean_base}{sep}{params}"

    # Closed-window CPL rule: never divide full spend by partial/pending cohort
    cpl_closed = round(period_spend / max(1, closed_window_leads), 2)

    return {
        "funnel_name": funnel_name,
        "events": events,
        "utm_url": utm_url,
        "cpl_closed_window": cpl_closed,
        "closed_window_leads": closed_window_leads,
        "pending_excluded": pending_window_leads,
        "integrity_note": f"Kapalı gözlem penceresindeki {closed_window_leads} lead üzerinden CPL = ${cpl_closed}. Penceresi henüz kapanmamış {pending_window_leads} pending lead paydadan hariç tutuldu.",
    }


def run_full_site_diagnostic(
    url: str,
    brand_name: str = "ZEUS Bioscience / Gen-Art",
    target_keyword: str = "IVF oocyte activation & embryology clinic",
) -> Dict[str, Any]:
    """
    One-click Full Site Audit combining:
    1. Ranking Headings (Title, H1, H2) + Rank #1 rewrites
    2. Indexing & Crawlability (robots.txt, sitemap.xml, canonical, meta robots)
    3. Speed & Core Web Vitals Signals (TTFB ms, HTML KB, script bloat)
    4. ChatGPT & Perplexity Readiness ('What is the site missing?')
    5. CRO & Conversion Audit (forms, CTAs, social proof)
    6. Analytics & Measurement Audit (GA4, GTM, Meta Pixel, Clarity/Hotjar)
    """
    snap = fetch_page_snapshot(url)
    if not snap.get("ok"):
        return {"ok": False, "error": snap.get("error", "Siteye erişilemedi."), "url": url}

    u = snap["url"]
    robots_p = _probe_endpoint_exists(u, "/robots.txt")
    sitemap_p = _probe_endpoint_exists(u, "/sitemap.xml")
    llms_p = _probe_endpoint_exists(u, "/llms.txt")

    h1_first = snap["h1_list"][0] if snap["h1_list"] else ""
    seo_res = run_seo_audit(
        url=u,
        title=snap["title"],
        meta_description=snap["meta_description"],
        h1=h1_first,
        body_text=snap["text_sample"],
        has_canonical=bool(snap["canonical"]),
        has_schema=snap["has_ld_json"],
        img_total=snap["img_total"],
        img_with_alt=snap["img_with_alt"],
    )
    ai_res = run_ai_seo_audit(snap["text_sample"], brand_name=brand_name, target_query=target_keyword)

    first_cta = snap["cta_samples"][0] if snap["cta_samples"] else "Learn More"
    cro_res = run_cro_audit(
        page_type="Live Site Landing Page",
        headline=h1_first or snap["title"],
        cta_text=first_cta,
        value_prop=snap["meta_description"] or snap["text_sample"][:120],
        form_fields_count=max(1, snap["form_inputs_count"]) if snap["form_count"] > 0 else 4,
        has_social_proof=("ce" in snap["text_sample"].lower() or "iso" in snap["text_sample"].lower() or "clinic" in snap["text_sample"].lower()),
    )

    # Speed grading
    ttfb = snap["ttfb_ms"]
    html_kb = snap["html_kb"]
    scripts = snap["script_count"]
    speed_score = 100
    speed_issues: List[str] = []
    if ttfb > 800:
        speed_score -= 25
        speed_issues.append(f"Sunucu yanıt süresi (TTFB) yüksek: {ttfb} ms (Hedef < 500 ms — CDN / Cache ekleyin).")
    elif ttfb > 450:
        speed_score -= 10
        speed_issues.append(f"Sunucu yanıt süresi (TTFB) orta: {ttfb} ms (Hedef < 400 ms).")
    if html_kb > 150:
        speed_score -= 15
        speed_issues.append(f"HTML boyutu büyük ({html_kb} KB); gereksiz inline CSS/SVG temizlenmeli.")
    if scripts > 18:
        speed_score -= 15
        speed_issues.append(f"Sayfada {scripts} adet <script> etiketi var; defer/async uygulanmazsa LCP ve INP düşer.")
    if snap["img_total"] > snap["img_with_alt"]:
        speed_issues.append("Görsellerde WebP/AVIF + loading='lazy' ve alt etiketi optimizasyonu önerilir.")
    if not speed_issues:
        speed_issues.append("TTFB ve HTML yükü sağlıklı; görseller için WebP ve lazy-load koruyun.")

    # Indexing checklist
    noindex_flag = "noindex" in (snap["robots"] or "").lower()
    indexing_checks = [
        {"Check": "HTTP Status", "Status": f"HTTP {snap['status']}", "OK": snap["status"] == 200},
        {"Check": "Meta Robots (Indexable)", "Status": "BLOCKED (noindex!)" if noindex_flag else "Indexable", "OK": not noindex_flag},
        {"Check": "Canonical Tag", "Status": snap["canonical"] or "MISSING", "OK": bool(snap["canonical"])},
        {"Check": "/robots.txt", "Status": "Found" if robots_p["exists"] else "MISSING", "OK": robots_p["exists"]},
        {"Check": "/sitemap.xml", "Status": "Found" if sitemap_p["exists"] else "MISSING", "OK": sitemap_p["exists"]},
    ]

    # ChatGPT & Perplexity missing gaps
    ai_missing: List[str] = []
    if not llms_p["exists"]:
        ai_missing.append("/llms.txt dosyası yok — ChatGPT/Claude/Perplexity ajanlarının sitenizi özetlemesi zorlaşıyor.")
    for chk in ai_res["checks"]:
        if chk["Status"] != "Strong":
            ai_missing.append(f"{chk['Criterion']} ({chk['Score']}): {chk['Recommendation']}")
    if not snap["has_ld_json"]:
        ai_missing.append("JSON-LD Structured Data (Organization / MedicalDevice / FAQPage) statik HTML'de tespit edilmedi.")

    # Analytics / Measurement Audit
    analytics_checks = [
        {"Tool": "Google Analytics 4 (GA4 / gtag)", "Detected": snap["has_ga4"], "Action": "Kurulu" if snap["has_ga4"] else "EKSIK — GA4 G-XXXX etiketi ekleyin."},
        {"Tool": "Google Tag Manager (GTM)", "Detected": snap["has_gtm"], "Action": "Kurulu" if snap["has_gtm"] else "EKSIK — Form/CTA eventleri için GTM kurun."},
        {"Tool": "Meta Pixel (Retargeting)", "Detected": snap["has_meta_pixel"], "Action": "Kurulu" if snap["has_meta_pixel"] else "EKSIK — Reklam dönüşümü ve remarketing için Pixel ekleyin."},
        {"Tool": "Heatmap / Session (Clarity/Hotjar)", "Detected": snap["has_clarity_hotjar"], "Action": "Kurulu" if snap["has_clarity_hotjar"] else "EKSIK — Kullanıcıların nerede terk ettiğini görmek için Microsoft Clarity (ücretsiz) kurun."},
    ]

    # Concrete Rank #1 Headline & CTA suggestions
    rank_suggestions = [
        f"Title Önerisi: {brand_name} | {target_keyword.title()} (CE Class IIa & Klinik Sonuçlar)",
        f"H1 Önerisi: Zaman ve Siklus Kaybını Durdurun — {target_keyword.title()} ile %82.3 Klinik Başarı",
        "H2 SSS Önerisi: Standart Protokol Yerine Neden Bu Yöntem? (Tedavi Olmazsanız Ne Kaybedersiniz?)",
    ]

    return {
        "ok": True,
        "url": u,
        "snapshot": snap,
        "seo": seo_res,
        "speed": {"score": max(20, speed_score), "ttfb_ms": ttfb, "html_kb": html_kb, "scripts": scripts, "issues": speed_issues},
        "indexing": indexing_checks,
        "ai_seo": ai_res,
        "ai_missing": ai_missing,
        "llms_exists": llms_p["exists"],
        "cro": cro_res,
        "analytics_checks": analytics_checks,
        "rank_suggestions": rank_suggestions,
    }
