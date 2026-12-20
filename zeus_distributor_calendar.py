"""
ZEUS Global Market Intelligence — Daily Global Distributor Calendar
Assigns one target country per calendar day and surfaces the #1 highest-potential
MedTech distributor with Name, Contact Person, Email, Phone, Strategic Info,
Monthly Calendar Grid, CSV export, and .ICS calendar export.
"""

from __future__ import annotations

import calendar
import datetime
import html
import re
from typing import Any, Callable, Dict, List, Optional


def _clean_text(val: Any) -> str:
    txt = str(val or "").strip()
    # Strip decorative emojis for clean enterprise display
    txt = re.sub(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]+", "", txt).strip()
    return txt


def pick_top_distributor_for_country(
    country_name: str,
    country_row: Any,
    get_country_prospects_fn: Callable[[str, Any], List[Dict[str, Any]]],
) -> Dict[str, Any]:
    """Select the #1 highest-potential distributor (or top Tier-1 prospect) for a country."""
    try:
        prospects = get_country_prospects_fn(country_name, country_row) or []
    except Exception:
        prospects = []

    def _score_prospect(p: Dict[str, Any]) -> int:
        s = 0
        cat = str(p.get("category", "")).lower()
        tier = str(p.get("tier", "")).lower()
        name = str(p.get("name", "")).lower()
        if "distributor" in cat or "distributor" in name or "medtech" in cat or "trading" in name or "medical" in name:
            s += 50
        if "tier 1" in tier or "priority" in tier or "leader" in tier:
            s += 25
        if p.get("email") and "@" in str(p.get("email")):
            s += 15
        if p.get("phone"):
            s += 10
        if p.get("contact_person"):
            s += 5
        return s

    if prospects:
        best = sorted(prospects, key=_score_prospect, reverse=True)[0]
        return {
            "country": country_name,
            "distributor_name": _clean_text(best.get("name", f"{country_name} MedTech Partner")),
            "contact_person": _clean_text(best.get("contact_person") or best.get("decision_maker") or "Managing Director / Procurement Lead"),
            "email": _clean_text(best.get("email") or "Verify via LinkedIn / Corporate Site"),
            "phone": _clean_text(best.get("phone") or "Switchboard / Direct via Website"),
            "city": _clean_text(best.get("city") or country_name),
            "category": _clean_text(best.get("category") or "MedTech & Laboratory Distributor"),
            "tier": _clean_text(best.get("tier") or "Tier 1 Priority"),
            "website": _clean_text(best.get("website") or ""),
            "est_revenue": _clean_text(best.get("est_revenue") or "$35,000+ USD / Year"),
            "product_match": _clean_text(best.get("product_match") or "ZEUS ZPS 26 (AOA) + 4-Pool Z-Dish + Mismatch Blocker"),
            "info": _clean_text(best.get("why_target") or best.get("volume") or f"High-potential IVF & ART distribution partner in {country_name}."),
            "pitch_template": _clean_text(best.get("pitch_template") or f"Dear {country_name} MedTech Partner, we would like to discuss exclusive ZEUS Bioscience IVF & AOA distribution."),
        }

    return {
        "country": country_name,
        "distributor_name": f"{country_name} Regional MedTech & IVF Distributor",
        "contact_person": "Managing Director / Business Development Lead",
        "email": "Verify via LinkedIn Decision-Maker Finder",
        "phone": "Direct Switchboard",
        "city": country_name,
        "category": "MedTech & Laboratory Distributor",
        "tier": "Priority Target",
        "website": "",
        "est_revenue": "$30,000+ USD / Year",
        "product_match": "ZEUS ZPS 26 (AOA) + 4-Pool Z-Dish",
        "info": f"Priority IVF distribution expansion market in {country_name}.",
        "pitch_template": f"Dear {country_name} Team, we are expanding ZEUS Bioscience's CE Class IIa IVF portfolio in {country_name}.",
    }


def build_month_distributor_schedule(
    year: int,
    month: int,
    country_records: List[Dict[str, Any]],
    get_country_prospects_fn: Callable[[str, Any], List[Dict[str, Any]]],
) -> List[Dict[str, Any]]:
    """
    Build a day-by-day schedule for (year, month) where each day features a distinct
    country and its #1 highest-potential distributor.
    """
    if not country_records:
        return []

    num_days = calendar.monthrange(year, month)[1]
    schedule: List[Dict[str, Any]] = []
    n_c = len(country_records)

    for day in range(1, num_days + 1):
        dt = datetime.date(year, month, day)
        idx = (dt.timetuple().tm_yday - 1) % n_c
        c_rec = country_records[idx]
        c_name = c_rec["country"]
        c_row = c_rec.get("row")
        top_dist = pick_top_distributor_for_country(c_name, c_row, get_country_prospects_fn)
        top_dist["date"] = dt
        top_dist["date_str"] = dt.strftime("%Y-%m-%d")
        top_dist["day"] = day
        top_dist["weekday"] = dt.strftime("%a")
        schedule.append(top_dist)

    return schedule


def render_calendar_grid_html(
    year: int,
    month: int,
    schedule: List[Dict[str, Any]],
    selected_day: int,
) -> str:
    """Render an Enterprise dark-navy monthly calendar grid showing each day's country & distributor."""
    by_day = {item["day"]: item for item in schedule}
    cal = calendar.Calendar(firstweekday=0)
    weeks = cal.monthdayscalendar(year, month)
    day_headers = ["Pzt (Mon)", "Sal (Tue)", "Çar (Wed)", "Per (Thu)", "Cum (Fri)", "Cmt (Sat)", "Paz (Sun)"]

    header_html = "".join(
        f"<div style='text-align:center;font-size:11px;font-weight:700;color:#7DA8DF;padding:8px 4px;border-bottom:1px solid #263347;'>{h}</div>"
        for h in day_headers
    )

    cells_html = []
    for wk in weeks:
        for d in wk:
            if d == 0:
                cells_html.append("<div style='background:#0B111C;border:1px solid #1E293B;min-height:84px;border-radius:6px;opacity:0.4;'></div>")
            else:
                item = by_day.get(d, {})
                c_lbl = html.escape(item.get("country", ""))
                d_lbl = html.escape(item.get("distributor_name", ""))
                if len(d_lbl) > 28:
                    d_lbl = d_lbl[:26] + "..."
                is_sel = (d == selected_day)
                border = "2px solid #38BDF8" if is_sel else "1px solid #263347"
                bg = "#16243A" if is_sel else "#121C2B"
                badge_col = "#38BDF8" if is_sel else "#94A3B8"
                cells_html.append(
                    f"<div style='background:{bg};border:{border};border-radius:6px;padding:7px 8px;min-height:84px;display:flex;flex-direction:column;justify-content:space-between;'>"
                    f"<div style='display:flex;justify-content:space-between;align-items:center;'>"
                    f"<span style='font-family:Geist Mono,monospace;font-size:12px;font-weight:700;color:{badge_col};'>{d:02d}</span>"
                    f"<span style='font-size:10px;font-weight:600;color:#10B981;background:rgba(16,185,129,0.12);padding:1px 5px;border-radius:4px;'>{c_lbl}</span>"
                    f"</div>"
                    f"<div style='font-size:11px;color:#E2E8F0;line-height:1.3;margin-top:6px;font-weight:500;'>{d_lbl}</div>"
                    f"</div>"
                )

    grid_body = "".join(cells_html)
    month_title = f"{calendar.month_name[month]} {year}"
    return (
        f"<div style='background:#0B111C;border:1px solid #263347;border-radius:10px;padding:14px;'>"
        f"<div style='font-size:14px;font-weight:700;color:#F8FAFC;margin-bottom:10px;'>{month_title} — Daily Country &amp; Top Distributor Radar</div>"
        f"<div style='display:grid;grid-template-columns:repeat(7,1fr);gap:6px;margin-bottom:6px;'>{header_html}</div>"
        f"<div style='display:grid;grid-template-columns:repeat(7,1fr);gap:6px;'>{grid_body}</div>"
        f"</div>"
    )


def build_ics_calendar(schedule: List[Dict[str, Any]]) -> str:
    """Export the monthly distributor schedule as a standard .ics calendar file."""
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//ZEUS Bioscience//Daily Distributor Calendar//EN",
    ]
    for item in schedule:
        dt_str = item["date"].strftime("%Y%m%d")
        summary = f"ZEUS Outreach ({item['country']}): {item['distributor_name']}"
        desc = (
            f"Country: {item['country']}\\n"
            f"Distributor: {item['distributor_name']}\\n"
            f"Contact: {item['contact_person']}\\n"
            f"Email: {item['email']}\\n"
            f"Phone: {item['phone']}\\n"
            f"Info: {item['info']}"
        )
        lines.extend([
            "BEGIN:VEVENT",
            f"UID:zeus-dist-{dt_str}@zeusbioscience.com",
            f"DTSTART;VALUE=DATE:{dt_str}",
            f"SUMMARY:{summary}",
            f"DESCRIPTION:{desc}",
            "END:VEVENT",
        ])
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines)
