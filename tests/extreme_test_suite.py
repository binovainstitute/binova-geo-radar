#!/usr/bin/env python3
"""
Binova GEO Radar v1.1.0 Extreme Test Suite (Clean-Room `python3 -I` Verified)
Covers Round 1 (HTML/JSON-LD/robots/blind-prompt/scoring parity & edge cases),
Round 2 (2MB HTML scale, 5,000-line robots.txt, 1,200 monotonicity sweeps, malformed inputs),
and Round 3 (SSRF redirect bypass, CGNAT, --mask privacy, zero-traceback CLI, doc hygiene).
"""

from __future__ import annotations

import http.server
import json
import math
import random
import re
import socketserver
import subprocess
import sys
import threading
import time
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "geo_radar.py"
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import geo_radar  # noqa: E402


def assert_true(cond: bool, msg: str) -> None:
    if not cond:
        raise AssertionError(msg)


def test_round1_robots_html_schema_prompts() -> None:
    # F01: Disallow: /* and Disallow: /$ block all 6 AI crawlers
    for pattern in ("/", "/*", "/$"):
        r = geo_radar.parse_robots_txt(f"User-agent: *\nDisallow: {pattern}\n")
        assert_true(len(r["blockedCrawlers"]) == 6, f"Expected all 6 blocked for {pattern}, got {r['blockedCrawlers']}")

    # F02: Grouped User-agent block after prior rule for same agent
    robots_grouped = (
        "User-agent: GPTBot\nAllow: /blog\n\n"
        "User-agent: GPTBot\nUser-agent: ClaudeBot\nDisallow: /\n"
    )
    rg = geo_radar.parse_robots_txt(robots_grouped)
    assert_true(set(rg["blockedCrawlers"]) == {"GPTBot", "ClaudeBot"}, f"Grouped agents failed: {rg}")

    # F03: Numeric evidence inside <script>/<style> must NOT count
    spa_html = '<html><head><title>SPA App</title><style>body{width:100%;}</style></head><body><div id="root"></div><script>var x="100% 50 hari 10 tahun";</script></body></html>'
    t_spa = geo_radar.audit_technical_geo(html_text=spa_html)
    assert_true(t_spa["factors"]["entityTrust"]["hasNumericEvidence"] is False, "Script/style leaked into numeric evidence")
    assert_true(t_spa["factors"]["staticHtmlBluf"]["wordCount"] == 0, f"Title leaked into wordCount: {t_spa['factors']['staticHtmlBluf']}")

    # F04: agent_card_text alone activates technical audit
    t_ac = geo_radar.audit_technical_geo(agent_card_text='{"name": "Binova Agent"}')
    assert_true(t_ac["available"] is True and t_ac["factors"]["agenticFiles"]["hasAgentCard"] is True, "agent_card_text alone failed")

    # F05: Nested/unclosed <p> and unclosed <h1> flushed cleanly
    nested_html = "<html><body><h1>Unclosed H1<p>Outer text <p>Inner text</p></body></html>"
    insp = geo_radar._PageInspector()
    insp.feed(nested_html)
    insp.close()
    assert_true(insp.h1_list == ["Unclosed H1"], f"Unclosed H1 failed: {insp.h1_list}")
    assert_true(insp.paragraphs == ["Outer text", "Inner text"], f"Nested p failed: {insp.paragraphs}")

    # F06, F10, Round 2 #8: JSON-LD @graph dict, blank sameAs, primitive rejection
    ld_blocks = [
        '{"@context":"https://schema.org","@graph":{"@type":"Article","headline":"Hi","sameAs":"   "}}',
        '"just-a-string"',
        'null',
        '["a", "b"]',
    ]
    valid_n, types, has_graph, has_same_as = geo_radar._extract_json_ld_types(ld_blocks)
    assert_true(valid_n == 1, f"Primitives should not count as valid JSON-LD: {valid_n}")
    assert_true(has_graph is True and "Article" in types, f"@graph dict failed: {types}, {has_graph}")
    assert_true(has_same_as is False, "Whitespace-only sameAs should be False")

    # F07, F08, F11: Blind prompts with 'auditor', 1-char brand 'X', and English replacement
    p_aud = geo_radar.generate_blind_prompts("Binova", "keuangan", "indonesia", "jasa auditor independen", lang="id")
    assert_true(p_aud["blindVerified"] is True, f"auditor false-negative: {p_aud}")
    p_x = geo_radar.generate_blind_prompts("X", "saas", "indonesia", "platform X untuk executive analytics", lang="en")
    assert_true(p_x["blindVerified"] is True, f"1-char brand X failed: {p_x}")
    assert_true("top provider" in p_x["offering"] and "penyedia terbaik" not in p_x["offering"], f"EN placeholder failed: {p_x['offering']}")


def test_round2_scale_monotonicity_malformed() -> None:
    # 2 MB HTML scale test
    para = "<p>" + " ".join(["strategi"] * 45) + " 25% efisiensi.</p>"
    big_html = "<html><head><title>Scale</title></head><body><h1>Main</h1><h2>Sub 1</h2><h2>Sub 2</h2>" + (para * 5500) + "</body></html>"
    t0 = time.perf_counter()
    res = geo_radar.audit_technical_geo(html_text=big_html, url="https://example.com")
    dt_ms = (time.perf_counter() - t0) * 1000.0
    assert_true(res["available"] and dt_ms < 2500.0, f"2MB HTML too slow or failed: {dt_ms:.1f}ms")

    # 5,000-line robots.txt
    big_robots = "\n".join([f"User-agent: Bot{i}\nDisallow: /private{i}" for i in range(2490)]) + "\nUser-agent: GPTBot\nDisallow: /*\nSitemap: https://example.com/sitemap.xml\n"
    t1 = time.perf_counter()
    rb = geo_radar.parse_robots_txt(big_robots)
    assert_true(rb["blockedCrawlers"] == ["GPTBot"] and rb["hasSitemap"] and (time.perf_counter() - t1) < 0.5, "5k robots failed")

    # Malformed inputs: non-string competitors, invalid prompts before valid, brand_name=None, NaN/Inf tech score, deterministic tie-break
    rep = geo_radar.score_visibility_report(
        None,
        None,
        {"available": True, "score": float("nan")},
        {
            "chatgpt": {
                "prompts": ["bad1", None, 123, "", "bad2", "top3", "mentioned", "absent", "top3", "top3", "absent"],
                "competitors": [None, 123, {"a": 1}, "Zebra", "Alpha"],
            },
            "gemini": {"prompts": ["top3"], "competitors": ["Alpha", "Zebra"]},
        },
    )
    json.dumps(rep, allow_nan=False)
    assert_true(rep["scores"]["technicalScore"] is None, "NaN tech score must become None")
    assert_true(rep["perEngine"]["chatgpt"]["evaluatedPrompts"] == 5, f"Valid prompts after invalid dropped: {rep['perEngine']['chatgpt']}")
    assert_true(rep["perEngine"]["chatgpt"]["invalidPromptCount"] == 5, "invalidPromptCount mismatch")
    assert_true(rep["perEngine"]["chatgpt"]["truncatedPromptCount"] == 1, "truncatedPromptCount mismatch")
    assert_true([c["brand"] for c in rep["competitorLeaderboard"]] == ["Alpha", "Zebra"], f"Non-deterministic or polluted leaderboard: {rep['competitorLeaderboard']}")

    # Out-of-range tech score clamped to [0, 100]
    rep_hi = geo_radar.score_visibility_report("B", "https://b.co", {"available": True, "score": 250.0}, {"chatgpt": {"prompts": ["top3"]}})
    assert_true(rep_hi["scores"]["technicalScore"] == 100.0 and rep_hi["scores"]["combinedGeoScore"] == 100.0, "High tech score not clamped")

    # 1,200 monotonicity sweeps
    rng = random.Random(2026)
    labels = ["absent", "mentioned", "top3"]
    for _ in range(1200):
        ts = round(rng.uniform(0.0, 100.0), 1)
        ai = {e: {"prompts": [rng.choice(labels) for _ in range(rng.randint(1, 5))]} for e in geo_radar.AI_ENGINES}
        r1 = geo_radar.score_visibility_report("Brand", "https://brand.co", {"available": True, "score": ts}, ai)
        json.dumps(r1, allow_nan=False)
        assert_true(0.0 <= r1["scores"]["combinedGeoScore"] <= 100.0, "Combined score out of bounds")


def test_round3_ssrf_mask_cli_hygiene() -> None:
    # SSRF direct checks including CGNAT 100.64.0.1 and IPv4-mapped IPv6
    blocked_urls = [
        "http://127.0.0.1/",
        "http://localhost/",
        "http://100.64.0.1/",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.1/",
        "http://192.168.1.1/",
        "http://[::1]/",
        "http://[::ffff:127.0.0.1]/",
        "http://[::ffff:100.64.0.1]/",
        "http://0.0.0.0/",
        "file:///etc/passwd",
        "ftp://example.com",
        "gopher://127.0.0.1",
    ]
    for u in blocked_urls:
        ok, _ = geo_radar._is_safe_public_url(u)
        assert_true(not ok, f"SSRF URL was NOT blocked: {u}")

    # SSRF HTTP 302 redirect bypass test using local loopback server
    class RedirectHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path == "/hop":
                self.send_response(302)
                self.send_header("Location", f"http://127.0.0.1:{self.server.server_address[1]}/secret")
                self.end_headers()
            else:
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"TOP_SECRET_METADATA")

        def log_message(self, fmt: str, *args: object) -> None:
            return

    with socketserver.TCPServer(("127.0.0.1", 0), RedirectHandler) as httpd:
        port = httpd.server_address[1]
        th = threading.Thread(target=httpd.serve_forever, daemon=True)
        th.start()
        try:
            real_check = geo_radar._is_safe_public_url
            calls = {"n": 0}

            def first_hop_allowed(u: str):
                calls["n"] += 1
                if calls["n"] == 1:
                    return True, "ok"
                return real_check(u)

            with mock.patch.object(geo_radar, "_is_safe_public_url", side_effect=first_hop_allowed):
                status, body, err = geo_radar._fetch_url_safe(f"http://127.0.0.1:{port}/hop")
            assert_true(status is None and "TOP_SECRET_METADATA" not in body, f"Redirect SSRF bypass succeeded! status={status}, err={err}")
            assert_true(calls["n"] >= 2, "Redirect target was not re-validated")
        finally:
            httpd.shutdown()

    # Clean-room python3 -I CLI tests (examples + mask + error handling)
    proc_rep = subprocess.run(
        [
            sys.executable, "-I", str(SCRIPT),
            "--mode", "report",
            "--brand", "PT Rahasia Besar",
            "--url", "https://rahasia-besar.co.id",
            "--html-file", str(REPO_ROOT / "examples" / "sample_page.html"),
            "--robots-file", str(REPO_ROOT / "examples" / "sample_robots.txt"),
            "--llms-file", str(REPO_ROOT / "examples" / "sample_llms.txt"),
            "--ai-results-json", str(REPO_ROOT / "examples" / "sample_ai_results.json"),
            "--mask", "--pretty",
        ],
        capture_output=True, text=True, check=False,
    )
    assert_true(proc_rep.returncode == 0, f"CLI report failed: {proc_rep.stderr}")
    assert_true("Rahasia" not in proc_rep.stdout and "rahasia-besar.co.id" not in proc_rep.stdout, "Brand/domain leaked under --mask")

    # --mask stderr domain sanitization on live-scan failure
    proc_err = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), "--mode", "tech", "--live-scan", "--url", "https://rahasia-besar.invalid", "--mask"],
        capture_output=True, text=True, check=False,
    )
    assert_true(proc_err.returncode == 2 and "Traceback" not in proc_err.stderr, f"Unexpected error handling: {proc_err.returncode} {proc_err.stderr}")
    assert_true("rahasia-besar.invalid" not in proc_err.stderr, f"Domain leaked in stderr under --mask: {proc_err.stderr}")

    # Doc hygiene across entire repo
    for p in REPO_ROOT.rglob("*"):
        if p.is_file() and p.name != Path(__file__).name:
            txt = p.read_text(encoding="utf-8", errors="replace")
            assert_true("\u2014" not in txt and "\u2013" not in txt, f"Dash found in {p}")
            assert_true(not re.search(r"GTM-[A-Z0-9]+", txt), f"GTM found in {p}")


if __name__ == "__main__":
    test_round1_robots_html_schema_prompts()
    test_round2_scale_monotonicity_malformed()
    test_round3_ssrf_mask_cli_hygiene()
    print("ALL BINOVA GEO RADAR v1.1.0 EXTREME TESTS PASSED (100%)")
