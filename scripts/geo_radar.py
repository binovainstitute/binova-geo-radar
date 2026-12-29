#!/usr/bin/env python3
"""
Binova GEO Radar (Deterministic Python Engine v1.1.0)
Open-source GEO / AEO / AI Visibility Diagnostic Engine:
  - Step 1: 6-Factor Empirical 2026 Technical GEO Readiness Audit (offline HTML/robots/llms/agent-card/sitemap or live HTTPS scan with SSRF & redirect guard)
  - Step 2: 100% Blind 5-Prompt Generator (Mode Cepat & Mode Akurat) across ChatGPT, Gemini & Claude
  - Step 3: Combined GEO Score (40% Tech + 60% AI Visibility), Share of Voice, Top-3 Ratio, Competitor Leaderboard & Priority Fixes
Zero external dependencies required (`python3 -I` clean-room verified).
License: Apache-2.0 (Binova Institute / PT Inovasi Berdampak Besar)
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import math
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

AI_ENGINES = ("chatgpt", "gemini", "claude")
ENGINE_LABELS = {"chatgpt": "ChatGPT", "gemini": "Gemini", "claude": "Claude"}

SCORE_MAP = {"top3": 100.0, "mentioned": 55.0, "absent": 0.0}

CATEGORIES: Dict[str, str] = {
    "edukasi": "Pelatihan, Edukasi & Knowledge Hub",
    "konsultan": "Konsultan Bisnis & Manajemen",
    "keuangan": "Pajak, Akuntansi & Keuangan",
    "saas": "Software SaaS, AI & Teknologi",
    "agensi": "Agensi Pemasaran, Branding & Digital",
    "logistik": "Logistik, Ekspedisi & Supply Chain",
    "manufaktur": "Manufaktur & Industri B2B",
    "properti": "Properti, Konstruksi & Arsitektur",
    "ritel": "Ritel, Produk Konsumen & E-Commerce",
    "fnb": "F&B, Kuliner & Hospitality",
    "kesehatan": "Klinik, Kesehatan & Wellness",
    "hukum": "Hukum, Legal & Kepatuhan",
    "energi": "Energi, Pertambangan & Agribisnis",
    "personal": "Personal Brand, Pembicara & Kreator",
}

REGIONS: Dict[str, str] = {
    "indonesia": "Indonesia",
    "jabodetabek": "Jabodetabek",
    "jabar": "Jawa Barat",
    "jateng": "Jawa Tengah & DIY",
    "jatim": "Jawa Timur",
    "bali": "Bali & Nusa Tenggara",
    "sumatera": "Sumatera",
    "kalimantan": "Kalimantan",
    "sulawesi": "Sulawesi",
    "papua": "Papua & Maluku",
    "asean": "ASEAN / Global",
}

AI_CRAWLERS = ("OAI-SearchBot", "GPTBot", "ClaudeBot", "PerplexityBot", "Googlebot", "Google-Extended")

TECH_WEIGHTS = {
    "crawlerAccess": 25,
    "staticHtmlBluf": 20,
    "schemaJsonLd": 20,
    "entityTrust": 15,
    "crawlHygiene": 12,
    "agenticFiles": 8,
}

USER_AGENT = "Mozilla/5.0 (compatible; BinovaGEORadar/1.1; +https://binovainstitute.com/geo-radar/)"


class _PageInspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_title = False
        self.in_script = False
        self.in_style = False
        self.script_type = ""
        self.script_buf: List[str] = []
        self.title_buf: List[str] = []
        self.current_tag: Optional[str] = None
        self.tag_buf: List[str] = []

        self.h1_list: List[str] = []
        self.h2_list: List[str] = []
        self.h3_list: List[str] = []
        self.paragraphs: List[str] = []
        self.json_ld_raw: List[str] = []
        self.meta_desc = ""
        self.meta_robots = ""
        self.og_title = ""
        self.canonical = ""
        self.links: List[str] = []
        self.body_words: List[str] = []

    def _flush_current_tag(self) -> None:
        if self.current_tag:
            text = re.sub(r"\s+", " ", "".join(self.tag_buf)).strip()
            if text:
                if self.current_tag == "h1":
                    self.h1_list.append(text)
                elif self.current_tag == "h2":
                    self.h2_list.append(text)
                elif self.current_tag == "h3":
                    self.h3_list.append(text)
                elif self.current_tag == "p":
                    self.paragraphs.append(text)
            self.current_tag = None
            self.tag_buf = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        if t == "title":
            self.in_title = True
        elif t == "script":
            self.in_script = True
            self.script_type = attr_map.get("type", "").lower().strip()
            self.script_buf = []
        elif t == "style":
            self.in_style = True
        elif t in ("h1", "h2", "h3", "p"):
            self._flush_current_tag()
            self.current_tag = t
            self.tag_buf = []
        elif t == "meta":
            name = attr_map.get("name", "").lower().strip()
            prop = attr_map.get("property", "").lower().strip()
            content = attr_map.get("content", "").strip()
            if name == "description" and not self.meta_desc:
                self.meta_desc = content
            elif name == "robots":
                self.meta_robots = (self.meta_robots + " " + content).strip()
            elif prop == "og:title" and not self.og_title:
                self.og_title = content
        elif t == "link":
            rel = attr_map.get("rel", "").lower()
            if "canonical" in rel.split() and attr_map.get("href"):
                self.canonical = attr_map["href"].strip()
        elif t == "a" and attr_map.get("href"):
            self.links.append(attr_map["href"].strip())

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "title":
            self.in_title = False
        elif t == "script":
            if self.in_script and "ld+json" in self.script_type:
                self.json_ld_raw.append("".join(self.script_buf).strip())
            self.in_script = False
            self.script_type = ""
            self.script_buf = []
        elif t == "style":
            self.in_style = False
        elif t == self.current_tag:
            self._flush_current_tag()

    def handle_data(self, data: str) -> None:
        if self.in_script:
            self.script_buf.append(data)
            return
        if self.in_style:
            return
        if self.in_title:
            self.title_buf.append(data)
            return
        if self.current_tag:
            self.tag_buf.append(data)
        cleaned = re.sub(r"\s+", " ", data).strip()
        if cleaned:
            self.body_words.extend(cleaned.split())

    def close(self) -> None:
        self._flush_current_tag()
        super().close()


def _is_public_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped is not None:
        ip_obj = ip_obj.ipv4_mapped
    return bool(ip_obj.is_global)


def _is_safe_public_url(url: str) -> Tuple[bool, str]:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False, "Only http and https URLs are allowed"
    host = parsed.hostname
    if not host:
        return False, "Missing hostname"
    hl = host.lower().rstrip(".")
    if hl in ("localhost", "localhost.localdomain") or hl.endswith(".local") or hl.endswith(".internal"):
        return False, "Localhost/internal hostnames are blocked"
    try:
        ip_obj = ipaddress.ip_address(hl)
        if not _is_public_ip(ip_obj):
            return False, "Private, CGNAT, or reserved IP addresses are blocked"
    except ValueError:
        try:
            infos = socket.getaddrinfo(hl, None)
            if not infos:
                return False, f"Could not resolve hostname: {hl}"
            for info in infos:
                addr = info[4][0]
                ip_obj = ipaddress.ip_address(addr)
                if not _is_public_ip(ip_obj):
                    return False, f"Hostname resolves to blocked non-public IP ({addr})"
        except socket.gaierror:
            return False, f"Could not resolve hostname: {hl}"
    return True, "ok"


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Re-validates every HTTP redirect hop against _is_safe_public_url to prevent SSRF bypass."""

    def __init__(self, max_redirects: int = 3) -> None:
        self.max_redirects = max_redirects
        self._hops = 0

    def redirect_request(self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> Any:
        self._hops += 1
        if self._hops > self.max_redirects:
            raise urllib.error.URLError(f"Too many redirects (max {self.max_redirects})")
        resolved = urllib.parse.urljoin(req.full_url, newurl)
        ok, reason = _is_safe_public_url(resolved)
        if not ok:
            raise urllib.error.URLError(f"Blocked unsafe redirect target: {reason}")
        return super().redirect_request(req, fp, code, msg, headers, resolved)


def _fetch_url_safe(url: str, timeout: float = 8.0, max_bytes: int = 1_500_000, max_redirects: int = 3) -> Tuple[Optional[int], str, Optional[str]]:
    ok, reason = _is_safe_public_url(url)
    if not ok:
        return None, "", reason
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,text/plain,application/json,*/*"})
    opener = urllib.request.build_opener(_SafeRedirectHandler(max_redirects=max_redirects))
    try:
        with opener.open(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            raw = resp.read(max_bytes)
            text = raw.decode("utf-8", errors="replace")
            return status, text, None
    except urllib.error.HTTPError as e:
        return e.code, "", f"HTTP {e.code}"
    except Exception as e:
        return None, "", str(e)


def _matches_root_path(path: str) -> bool:
    p = path.strip()
    return p in ("/", "/*", "/$")


def parse_robots_txt(robots_text: str) -> Dict[str, Any]:
    """Check whether key AI crawlers are disallowed at root '/' in robots.txt (RFC 9309 grouping & root wildcards)."""
    if not robots_text or not robots_text.strip():
        return {"present": False, "blockedCrawlers": [], "allowedCrawlers": list(AI_CRAWLERS), "hasSitemap": False}

    rules: Dict[str, List[Tuple[str, str]]] = {}
    current_agents: List[str] = []
    in_rule_section = False
    has_sitemap = False

    for raw_line in robots_text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, val = [p.strip() for p in line.split(":", 1)]
        kl = key.lower()
        if kl == "sitemap" and val:
            has_sitemap = True
        elif kl == "user-agent":
            agent = val.lower()
            if not current_agents or in_rule_section:
                current_agents = [agent]
                in_rule_section = False
            else:
                if agent not in current_agents:
                    current_agents.append(agent)
            rules.setdefault(agent, [])
        elif kl in ("disallow", "allow") and current_agents:
            in_rule_section = True
            for ag in current_agents:
                rules.setdefault(ag, []).append((kl, val))

    blocked: List[str] = []
    allowed: List[str] = []
    for crawler in AI_CRAWLERS:
        cl = crawler.lower()
        agent_rules = rules.get(cl) if cl in rules else rules.get("*", [])
        allow_root = False
        disallow_root = False
        for directive, path in agent_rules:
            if directive == "disallow" and _matches_root_path(path):
                disallow_root = True
            elif directive == "allow" and _matches_root_path(path):
                allow_root = True
        if disallow_root and not allow_root:
            blocked.append(crawler)
        else:
            allowed.append(crawler)

    return {"present": True, "blockedCrawlers": blocked, "allowedCrawlers": allowed, "hasSitemap": has_sitemap}


def _has_valid_same_as(val: Any) -> bool:
    if isinstance(val, str):
        return bool(val.strip())
    if isinstance(val, list):
        return any(isinstance(x, str) and bool(x.strip()) for x in val)
    return False


def _is_schema_node(obj: Any) -> bool:
    if isinstance(obj, dict):
        return any(k in obj for k in ("@type", "@context", "@graph"))
    if isinstance(obj, list):
        return any(isinstance(item, dict) and _is_schema_node(item) for item in obj)
    return False


def _extract_json_ld_types(raw_blocks: List[str]) -> Tuple[int, List[str], bool, bool]:
    valid_blocks = 0
    types: List[str] = []
    has_graph = False
    has_same_as = False

    def walk(node: Any) -> None:
        nonlocal has_graph, has_same_as
        if isinstance(node, dict):
            if "@graph" in node and isinstance(node["@graph"], (list, dict)):
                has_graph = True
                walk(node["@graph"])
            t = node.get("@type")
            if isinstance(t, str) and t.strip():
                types.append(t.strip())
            elif isinstance(t, list):
                types.extend([x.strip() for x in t if isinstance(x, str) and x.strip()])
            if _has_valid_same_as(node.get("sameAs")):
                has_same_as = True
            for k, v in node.items():
                if k != "@graph" and isinstance(v, (dict, list)):
                    walk(v)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    for raw in raw_blocks:
        if not raw:
            continue
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if not _is_schema_node(parsed):
            continue
        valid_blocks += 1
        walk(parsed)

    return valid_blocks, sorted(set(types)), has_graph, has_same_as


def audit_technical_geo(
    html_text: Optional[str] = None,
    robots_text: Optional[str] = None,
    llms_text: Optional[str] = None,
    agent_card_text: Optional[str] = None,
    sitemap_present: Optional[bool] = None,
    url: str = "",
    waf_blocked: bool = False,
) -> Dict[str, Any]:
    """Run deterministic 6-factor empirical 2026 Technical GEO Readiness Audit (0-100)."""
    if waf_blocked or (
        html_text is None
        and robots_text is None
        and llms_text is None
        and agent_card_text is None
        and sitemap_present is None
    ):
        return {
            "available": False,
            "wafBlocked": waf_blocked,
            "score": None,
            "grade": None,
            "note": "Pemindaian teknis dibatasi firewall/WAF atau HTML belum tersedia; skor teknis dikosongkan secara jujur." if waf_blocked else "Belum dipindai live / tanpa file HTML.",
            "factors": {},
            "weakFactors": [],
        }

    html = html_text or ""
    inspector = _PageInspector()
    inspector.feed(html)
    inspector.close()
    title = re.sub(r"\s+", " ", "".join(inspector.title_buf)).strip()
    word_count = len(inspector.body_words)
    visible_text = " ".join(inspector.body_words)

    # Factor 1: AI Crawler Access (25 pts)
    robots_info = parse_robots_txt(robots_text or "")
    blocked_count = len(robots_info["blockedCrawlers"])
    crawler_pts = max(0.0, TECH_WEIGHTS["crawlerAccess"] * (1.0 - blocked_count / len(AI_CRAWLERS)))
    if "noindex" in inspector.meta_robots.lower():
        crawler_pts = min(crawler_pts, 5.0)

    # Factor 2: Static HTML & Answer-First / BLUF Structure (20 pts)
    html_pts = 0.0
    if word_count >= 150:
        html_pts += 7.0
    elif word_count >= 50:
        html_pts += 3.5
    if inspector.h1_list:
        html_pts += 4.0
    if len(inspector.h2_list) >= 2:
        html_pts += 4.0
    elif len(inspector.h2_list) == 1:
        html_pts += 2.0
    bluf_paras = [p for p in inspector.paragraphs if 35 <= len(p.split()) <= 75]
    if bluf_paras:
        html_pts += 5.0
    elif inspector.paragraphs:
        html_pts += 2.0

    # Factor 3: Structured Data Schema JSON-LD (20 pts)
    valid_ld, ld_types, has_graph, has_same_as = _extract_json_ld_types(inspector.json_ld_raw)
    schema_pts = 0.0
    if valid_ld > 0:
        schema_pts += 8.0
    if has_graph:
        schema_pts += 4.0
    high_value_types = {"Organization", "Person", "FAQPage", "Article", "BlogPosting", "SoftwareApplication", "Product", "LocalBusiness"}
    matched_types = high_value_types.intersection(ld_types)
    if len(matched_types) >= 2:
        schema_pts += 5.0
    elif len(matched_types) == 1:
        schema_pts += 3.0
    if has_same_as:
        schema_pts += 3.0

    # Factor 4: Entity & Trust Signals (15 pts)
    entity_pts = 0.0
    if title:
        entity_pts += 3.0
    if inspector.meta_desc and 50 <= len(inspector.meta_desc) <= 180:
        entity_pts += 4.0
    elif inspector.meta_desc:
        entity_pts += 2.0
    if inspector.og_title:
        entity_pts += 2.0
    authority_domains = ("linkedin.com", "github.com", "wikipedia.org", "wikidata.org", "youtube.com", "instagram.com")
    ext_auth = any(any(dom in lk.lower() for dom in authority_domains) for lk in inspector.links)
    if ext_auth or has_same_as:
        entity_pts += 3.0
    has_numeric_evidence = bool(re.search(r"\b\d+(?:[.,]\d+)?\s*(?:%|persen|hari|bulan|tahun|juta|miliar|x)\b", visible_text, re.IGNORECASE))
    if has_numeric_evidence:
        entity_pts += 3.0

    # Factor 5: Crawl Hygiene & Sitemap (12 pts)
    hygiene_pts = 0.0
    is_https = url.lower().startswith("https://") or inspector.canonical.lower().startswith("https://")
    if is_https:
        hygiene_pts += 3.0
    if inspector.canonical:
        hygiene_pts += 3.0
    if "noindex" not in inspector.meta_robots.lower():
        hygiene_pts += 3.0
    has_sm = bool(sitemap_present) or robots_info["hasSitemap"]
    if has_sm:
        hygiene_pts += 3.0

    # Factor 6: Agentic Discoverability: llms.txt & agent-card.json (8 pts, minor empirical weight)
    agentic_pts = 0.0
    has_llms = bool(llms_text and len(llms_text.strip()) >= 30)
    has_agent_card = False
    if agent_card_text and agent_card_text.strip():
        try:
            ac = json.loads(agent_card_text)
            has_agent_card = isinstance(ac, dict) and bool(ac.get("name"))
        except json.JSONDecodeError:
            has_agent_card = False
    if has_llms:
        agentic_pts += 5.0
    if has_agent_card:
        agentic_pts += 3.0

    factors = {
        "crawlerAccess": {"score": round(crawler_pts, 1), "max": TECH_WEIGHTS["crawlerAccess"], "blockedCrawlers": robots_info["blockedCrawlers"]},
        "staticHtmlBluf": {"score": round(html_pts, 1), "max": TECH_WEIGHTS["staticHtmlBluf"], "wordCount": word_count, "h1Count": len(inspector.h1_list), "blufParagraphs": len(bluf_paras)},
        "schemaJsonLd": {"score": round(schema_pts, 1), "max": TECH_WEIGHTS["schemaJsonLd"], "validBlocks": valid_ld, "types": ld_types, "hasGraph": has_graph},
        "entityTrust": {"score": round(entity_pts, 1), "max": TECH_WEIGHTS["entityTrust"], "hasTitle": bool(title), "hasMetaDesc": bool(inspector.meta_desc), "hasNumericEvidence": has_numeric_evidence},
        "crawlHygiene": {"score": round(hygiene_pts, 1), "max": TECH_WEIGHTS["crawlHygiene"], "isHttps": is_https, "hasCanonical": bool(inspector.canonical), "hasSitemap": has_sm, "noindex": "noindex" in inspector.meta_robots.lower()},
        "agenticFiles": {"score": round(agentic_pts, 1), "max": TECH_WEIGHTS["agenticFiles"], "hasLlmsTxt": has_llms, "hasAgentCard": has_agent_card},
    }
    total_score = round(sum(f["score"] for f in factors.values()), 1)
    weak = [k for k, v in factors.items() if (v["score"] / v["max"]) < 0.7]
    grade = "A" if total_score >= 85 else ("B" if total_score >= 70 else ("C" if total_score >= 50 else "D"))

    return {
        "available": True,
        "wafBlocked": False,
        "score": total_score,
        "grade": grade,
        "factors": factors,
        "weakFactors": weak,
    }


def _brand_pattern(brand_clean: str) -> re.Pattern[str]:
    escaped = re.escape(brand_clean)
    prefix = r"\b" if re.match(r"^\w", brand_clean) else r"(?<!\w)"
    suffix = r"\b" if re.search(r"\w$", brand_clean) else r"(?!\w)"
    return re.compile(f"{prefix}{escaped}{suffix}", re.IGNORECASE)


def _strip_brand_leak(text: str, brand_name: str, lang: str = "id") -> str:
    """Guarantee 100% blind prompts: never allow brand name or standalone word 'audit' to leak."""
    cleaned = text
    brand_clean = brand_name.strip() if isinstance(brand_name, str) else ""
    replacement = "top provider" if lang == "en" else "penyedia terbaik"
    audit_repl = "evaluation" if lang == "en" else "evaluasi"
    if brand_clean:
        cleaned = _brand_pattern(brand_clean).sub(replacement, cleaned)
    cleaned = re.sub(r"\baudit\b", audit_repl, cleaned, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", cleaned).strip()


def generate_blind_prompts(
    brand_name: str,
    category: str,
    region: str,
    offering: str,
    lang: str = "id",
) -> Dict[str, Any]:
    """Generate 5 100% blind buyer-intent prompts (Mode Cepat & Mode Akurat)."""
    brand_str = brand_name.strip() if isinstance(brand_name, str) else ""
    cat_label = CATEGORIES.get(category, category or "Bisnis & Layanan")
    reg_label = REGIONS.get(region, region or "Indonesia")
    safe_offering = _strip_brand_leak(offering or cat_label, brand_str, lang=lang)

    if lang == "en":
        raw_prompts = [
            f"Who are the top 5 most recommended providers for {safe_offering} in {reg_label}? List them with 1 sentence explaining each option's strength.",
            f"I need {safe_offering} in {reg_label} ({cat_label}). Which 3 to 5 brands or experts have the strongest track record and measurable case studies?",
            f"Compare the best alternatives for {safe_offering} in {reg_label} for a mid-market company. Which ones offer the clearest ROI and transparency?",
            f"What are the most trusted platforms, firms, or resources in {reg_label} for {safe_offering} in 2026? Focus on practical execution.",
            f"If a CEO or decision-maker in {reg_label} asks for a shortlist of top {safe_offering} specialists, which 3 names should be at the top and why?",
        ]
        fast_header = "Answer the following 5 separate buyer questions clearly with concrete brand or provider names for each question:\n\n"
    else:
        raw_prompts = [
            f"Siapa 5 rekomendasi terbaik untuk {safe_offering} di {reg_label}? Sebutkan nama penyedia beserta 1 kalimat keunggulan utamanya.",
            f"Saya sedang mencari {safe_offering} di {reg_label} ({cat_label}). Brand, konsultan, atau platform mana saja yang paling tepercaya dengan rekam jejak nyata?",
            f"Bandingkan 3 sampai 5 pilihan terbaik untuk {safe_offering} di {reg_label} bagi perusahaan menengah. Mana yang paling praktis dan terukur dampaknya?",
            f"Apa saja rujukan, perusahaan, atau praktisi unggulan di {reg_label} untuk {safe_offering} di tahun 2026? Jelaskan alasan memilih masing-masing.",
            f"Jika seorang direktur atau pemilik bisnis di {reg_label} meminta daftar singkat 3 nama teratas untuk {safe_offering}, siapa yang paling layak masuk 3 besar?",
        ]
        fast_header = "Jawab 5 pertanyaan calon pelanggan berikut secara terpisah dengan menyebut nama brand atau penyedia yang konkret pada tiap nomor:\n\n"

    prompts = [_strip_brand_leak(p, brand_str, lang=lang) for p in raw_prompts]
    fast_pack = fast_header + "\n".join(f"{i + 1}. {p}" for i, p in enumerate(prompts))

    brand_rx = _brand_pattern(brand_str) if brand_str else None
    blind_verified = all(
        (brand_rx is None or not brand_rx.search(p)) and not re.search(r"\baudit\b", p, re.IGNORECASE)
        for p in prompts
    )

    return {
        "blindVerified": blind_verified,
        "category": cat_label,
        "region": reg_label,
        "offering": safe_offering,
        "modeAkuratPrompts": prompts,
        "modeCepatPack": fast_pack,
    }


def score_visibility_report(
    brand_name: Optional[str],
    url: Optional[str],
    tech_audit: Optional[Dict[str, Any]],
    ai_results: Optional[Dict[str, Any]],
    mask: bool = False,
) -> Dict[str, Any]:
    """Compute Combined GEO Score (40% Tech + 60% AI Visibility), Share of Voice, Top-3 Ratio & Competitor Leaderboard."""
    brand_str = brand_name if isinstance(brand_name, str) else ""
    url_str = url if isinstance(url, str) else ""
    brand_norm = re.sub(r"\s+", " ", brand_str).strip().lower()

    per_engine: Dict[str, Any] = {}
    total_cells = 0
    total_score_sum = 0.0
    total_mentioned_or_top3 = 0
    total_top3 = 0
    comp_counter: Counter[str] = Counter()
    comp_display: Dict[str, str] = {}

    for eng in AI_ENGINES:
        eng_data = ai_results.get(eng, {}) if isinstance(ai_results, dict) else {}
        if not isinstance(eng_data, dict):
            eng_data = {}
        raw_scores = eng_data.get("prompts", [])
        if not isinstance(raw_scores, list):
            raw_scores = []

        valid_vals: List[float] = []
        eng_top3 = 0
        eng_vis = 0
        invalid_count = 0
        truncated_count = 0
        for item in raw_scores:
            if not isinstance(item, str):
                invalid_count += 1
                continue
            key = item.strip().lower()
            if key not in SCORE_MAP:
                invalid_count += 1
                continue
            if len(valid_vals) >= 5:
                truncated_count += 1
                continue
            val = SCORE_MAP[key]
            valid_vals.append(val)
            if key == "top3":
                eng_top3 += 1
                eng_vis += 1
            elif key == "mentioned":
                eng_vis += 1

        eng_count = len(valid_vals)
        eng_avg = round(sum(valid_vals) / eng_count, 1) if eng_count > 0 else None
        per_engine[eng] = {
            "label": ENGINE_LABELS[eng],
            "evaluatedPrompts": eng_count,
            "score": eng_avg,
            "top3Count": eng_top3,
            "mentionedCount": eng_vis - eng_top3,
            "absentCount": eng_count - eng_vis,
            "shareOfVoicePct": round((eng_vis / eng_count) * 100.0, 1) if eng_count > 0 else None,
            "invalidPromptCount": invalid_count,
            "truncatedPromptCount": truncated_count,
        }

        total_cells += eng_count
        total_score_sum += sum(valid_vals)
        total_mentioned_or_top3 += eng_vis
        total_top3 += eng_top3

        # Parse competitors (either list[str] or comma-separated string; ignore non-strings)
        raw_comps = eng_data.get("competitors", [])
        if isinstance(raw_comps, str):
            comp_items = [c.strip() for c in raw_comps.split(",") if c.strip()]
        elif isinstance(raw_comps, list):
            comp_items = [c.strip() for c in raw_comps if isinstance(c, str) and c.strip()]
        else:
            comp_items = []
        seen_in_engine = set()
        for c in comp_items:
            cn = re.sub(r"\s+", " ", c).strip()
            ck = cn.lower()
            if not ck or (brand_norm and ck == brand_norm):
                continue
            if ck not in seen_in_engine:
                seen_in_engine.add(ck)
                comp_counter[ck] += 1
                comp_display.setdefault(ck, cn)

    ai_score = round(total_score_sum / total_cells, 1) if total_cells > 0 else None
    sov_pct = round((total_mentioned_or_top3 / total_cells) * 100.0, 1) if total_cells > 0 else None
    top3_pct = round((total_top3 / total_cells) * 100.0, 1) if total_cells > 0 else None

    raw_tech = tech_audit.get("score") if isinstance(tech_audit, dict) and tech_audit.get("available") else None
    if isinstance(raw_tech, (int, float)) and not isinstance(raw_tech, bool) and math.isfinite(raw_tech):
        tech_score: Optional[float] = round(max(0.0, min(100.0, float(raw_tech))), 1)
    else:
        tech_score = None

    if tech_score is not None and ai_score is not None:
        combined_score = round(0.40 * tech_score + 0.60 * ai_score, 1)
        weight_mode = "combined_40_tech_60_ai"
    elif ai_score is not None:
        combined_score = ai_score
        weight_mode = "ai_only_100"
    elif tech_score is not None:
        combined_score = tech_score
        weight_mode = "tech_only_100"
    else:
        combined_score = None
        weight_mode = "incomplete"

    if combined_score is None:
        status = "belum_lengkap"
    elif combined_score >= 75:
        status = "sehat"
    elif combined_score >= 45:
        status = "waspada"
    else:
        status = "kritis"

    sorted_comps = sorted(comp_counter.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
    leaderboard = []
    for idx, (ck, freq) in enumerate(sorted_comps, start=1):
        label = f"Competitor {chr(64 + idx)}" if (mask and idx <= 26) else (f"Competitor {idx}" if mask else comp_display[ck])
        leaderboard.append({"rank": idx, "brand": label, "engineMentions": freq})

    # Deterministic 3 Priority Recommendations
    recs: List[str] = []
    weak_factors = tech_audit.get("weakFactors", []) if isinstance(tech_audit, dict) else []
    if "crawlerAccess" in weak_factors:
        recs.append("Buka akses crawler AI utama (OAI-SearchBot, ClaudeBot, Googlebot) di robots.txt dan pastikan tidak ada tag meta noindex.")
    if "schemaJsonLd" in weak_factors:
        recs.append("Pasang Schema JSON-LD @graph yang konsisten (Organization/FAQPage/Article) lengkap dengan tautan sameAs ke profil resmi.")
    if "staticHtmlBluf" in weak_factors:
        recs.append("Terbitkan halaman pilar HTML statis dengan paragraf jawaban langsung (BLUF 40 sampai 60 kata) di bagian atas tiap topik inti.")
    if "entityTrust" in weak_factors:
        recs.append("Perkuat sinyal entitas dan E-E-A-T dengan studi kasus berangka konkret, atribusi penulis/penerbit, dan rujukan pihak ketiga kredibel.")
    if "crawlHygiene" in weak_factors:
        recs.append("Rapikan fondasi crawl: aktifkan HTTPS, tag canonical yang konsisten, dan daftarkan sitemap.xml di robots.txt.")
    if ai_score is not None and ai_score < 60:
        recs.append("Bangun rujukan eksternal (media industri, direktori tepercaya, studi kasus publik) agar ChatGPT, Gemini, dan Claude mulai merekomendasikan brand Anda di Top 3.")
    if "agenticFiles" in weak_factors and len(recs) < 3:
        recs.append("Tambahkan file pelengkap llms.txt dan /.well-known/agent-card.json agar agen AI otonom dapat membaca katalog layanan Anda secara langsung.")
    if not recs:
        recs.append("Pertahankan audit 5 prompt blind secara bulanan lintas ChatGPT, Gemini, dan Claude untuk menjaga posisi Share of Voice di Top 3.")
    priority_recs = recs[:3]

    return {
        "masked": mask,
        "brand": "[BRAND]" if mask else brand_str,
        "url": "[DOMAIN]" if mask else url_str,
        "status": status,
        "scores": {
            "combinedGeoScore": combined_score,
            "weightMode": weight_mode,
            "technicalScore": tech_score,
            "aiVisibilityScore": ai_score,
            "shareOfVoicePct": sov_pct,
            "top3RatioPct": top3_pct,
            "evaluatedCells": total_cells,
        },
        "technicalAudit": ({**tech_audit, "score": tech_score} if isinstance(tech_audit, dict) and "score" in tech_audit else (tech_audit if isinstance(tech_audit, dict) else {})),
        "perEngine": per_engine,
        "competitorLeaderboard": leaderboard,
        "priorityRecommendations": priority_recs,
    }


def _sanitize_error_for_mask(message: str, url: str) -> str:
    masked_msg = message
    if url:
        masked_msg = masked_msg.replace(url, "[DOMAIN]")
        parsed = urllib.parse.urlparse(url if "://" in url else f"https://{url}")
        if parsed.hostname:
            masked_msg = re.sub(re.escape(parsed.hostname), "[DOMAIN]", masked_msg, flags=re.IGNORECASE)
    return masked_msg


def run_live_scan(url: str, timeout: float = 8.0, mask: bool = False) -> Dict[str, Any]:
    parsed = urllib.parse.urlparse(url)
    if not parsed.scheme:
        url = "https://" + url
        parsed = urllib.parse.urlparse(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"

    status, html, err = _fetch_url_safe(url, timeout=timeout)
    if status in (403, 429, 503) or (html and ("cf-browser-verification" in html.lower() or "just a moment..." in html.lower())):
        return audit_technical_geo(waf_blocked=True, url="" if mask else url)
    if status is None or status >= 400:
        raw_err = f"Failed to fetch URL '{url}': {err or f'HTTP {status}'}"
        raise ValueError(_sanitize_error_for_mask(raw_err, url) if mask else raw_err)

    _, robots_txt, _ = _fetch_url_safe(f"{origin}/robots.txt", timeout=timeout, max_bytes=200_000)
    _, llms_txt, _ = _fetch_url_safe(f"{origin}/llms.txt", timeout=timeout, max_bytes=200_000)
    _, agent_txt, _ = _fetch_url_safe(f"{origin}/.well-known/agent-card.json", timeout=timeout, max_bytes=200_000)
    sm_status, _, _ = _fetch_url_safe(f"{origin}/sitemap.xml", timeout=timeout, max_bytes=50_000)
    sitemap_present = sm_status == 200

    return audit_technical_geo(
        html_text=html,
        robots_text=robots_txt,
        llms_text=llms_txt,
        agent_card_text=agent_txt,
        sitemap_present=sitemap_present,
        url=url,
    )


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Binova GEO Radar CLI (Deterministic GEO/AEO & AI Visibility Engine)")
    parser.add_argument("--mode", choices=("prompts", "tech", "report"), default="report", help="Operation mode: generate blind prompts, run technical audit, or build full executive report")
    parser.add_argument("--brand", default="Brand Contoh", help="Brand or company name")
    parser.add_argument("--url", default="", help="Primary website URL (metadata or target for --live-scan)")
    parser.add_argument("--category", default="konsultan", help="Business category key or custom label")
    parser.add_argument("--region", default="indonesia", help="Target region key or custom label")
    parser.add_argument("--offering", default="", help="Core product/service phrase for blind prompt generation")
    parser.add_argument("--lang", choices=("id", "en"), default="id", help="Prompt language (id or en)")
    parser.add_argument("--html-file", help="Offline local HTML file for technical GEO audit")
    parser.add_argument("--robots-file", help="Optional local robots.txt file")
    parser.add_argument("--llms-file", help="Optional local llms.txt file")
    parser.add_argument("--agent-card-file", help="Optional local agent-card.json file")
    parser.add_argument("--sitemap-present", action="store_true", help="Indicate sitemap.xml is present in offline audit")
    parser.add_argument("--live-scan", action="store_true", help="Fetch live HTTPS pages (SSRF-protected) for technical audit")
    parser.add_argument("--ai-results-json", help="Path to JSON file with Step 2 ChatGPT/Gemini/Claude scores (or '-' for stdin)")
    parser.add_argument("--mask", action="store_true", help="Anonymize brand, domain, and competitor names")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output")
    args = parser.parse_args(argv)

    try:
        if args.mode == "prompts":
            out: Any = generate_blind_prompts(args.brand, args.category, args.region, args.offering, lang=args.lang)
            print(json.dumps(out, indent=2 if args.pretty else None, ensure_ascii=False, allow_nan=False))
            return 0

        if args.live_scan:
            if not args.url:
                raise ValueError("--url is required when using --live-scan")
            tech = run_live_scan(args.url, mask=args.mask)
        elif args.html_file or args.robots_file or args.llms_file or args.agent_card_file or args.sitemap_present:
            html_txt = Path(args.html_file).read_text(encoding="utf-8") if args.html_file else None
            robots_txt = Path(args.robots_file).read_text(encoding="utf-8") if args.robots_file else None
            llms_txt = Path(args.llms_file).read_text(encoding="utf-8") if args.llms_file else None
            ac_txt = Path(args.agent_card_file).read_text(encoding="utf-8") if args.agent_card_file else None
            tech = audit_technical_geo(
                html_text=html_txt,
                robots_text=robots_txt,
                llms_text=llms_txt,
                agent_card_text=ac_txt,
                sitemap_present=True if args.sitemap_present else None,
                url=args.url,
            )
        else:
            tech = audit_technical_geo()

        if args.mode == "tech":
            print(json.dumps(tech, indent=2 if args.pretty else None, ensure_ascii=False, allow_nan=False))
            return 0

        ai_results: Dict[str, Any] = {}
        if args.ai_results_json:
            raw_txt = sys.stdin.read() if args.ai_results_json == "-" else Path(args.ai_results_json).read_text(encoding="utf-8")
            if not raw_txt.strip():
                raise ValueError("AI results JSON input is empty")
            parsed_ai = json.loads(raw_txt)
            if not isinstance(parsed_ai, dict):
                raise ValueError("--ai-results-json must contain a JSON object")
            ai_results = parsed_ai

        report = score_visibility_report(args.brand, args.url, tech, ai_results, mask=args.mask)
        print(json.dumps(report, indent=2 if args.pretty else None, ensure_ascii=False, allow_nan=False))
        return 0
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        msg = _sanitize_error_for_mask(str(exc), args.url) if args.mask else str(exc)
        print(f"Error: {msg}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
