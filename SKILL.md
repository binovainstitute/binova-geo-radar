---
name: binova-geo-radar
description: Open-source GEO, AEO, and AI Visibility Radar for auditing technical website readiness (6 empirical 2026 factors), generating 100% blind 5-prompt test packs for ChatGPT, Gemini, and Claude, and computing Combined GEO Scores (40% Tech + 60% AI Visibility), Share of Voice, Top-3 Ratio, and Competitor Leaderboards. Use when auditing AI search visibility, checking robots.txt AI crawler access, validating Schema JSON-LD/llms.txt/BLUF structure, or building executive GEO visibility reports.
---

# Binova GEO Radar (Public AI Skill)

**Bilingual Standard (English + Bahasa Indonesia)** | **Version:** `1.1.0` | **License:** Apache-2.0 (Code) & CC BY-SA 4.0 (Framework)
**Live Browser-Local App:** `https://binovainstitute.com/geo-radar/`

## Purpose / Tujuan
Provide 100% deterministic, honest, and zero-hallucination GEO (Generative Engine Optimization), AEO, and AI Visibility diagnostics across 3 steps:
1. **Technical GEO Readiness Audit (0 to 100):** 6 empirical 2026 factors (`crawlerAccess` 25, `staticHtmlBluf` 20, `schemaJsonLd` 20, `entityTrust` 15, `crawlHygiene` 12, `agenticFiles` 8). If blocked by a WAF/firewall, technical score returns `null` honestly rather than guessing.
2. **100% Blind 5-Prompt Generator:** Generates unbiased buyer-intent prompts (stripped of brand name and the word "audit") in **Mode Cepat** (5-in-1 pack) and **Mode Akurat** (1-per-1 isolated checks) for ChatGPT, Gemini, and Claude.
3. **Executive GEO Visibility Report:** Computes **Combined GEO Score** (`40% Tech + 60% AI Visibility`, or `100% AI` if tech scan is unavailable), **Share of Voice AI (%)**, **Top-3 Ratio (%)**, **Competitor Leaderboard**, and **3 Priority Recommendations**.

## Mandatory Execution Protocol (Anti-Hallucination Rule)
1. **Never estimate GEO scores, Share of Voice, or crawler permissions by hand.** Always execute `scripts/geo_radar.py` to compute deterministic scores and verify blind prompt hygiene.
2. **Respect Honest WAF Handling:** If a live site blocks automated scanners (`403`/`429`/WAF challenge), never fabricate a technical score. Proceed cleanly with Step 2 AI Visibility scoring (`100% AI` weighting).
3. **Scoring Weights (Step 2):** `top3 = 100`, `mentioned = 55`, `absent = 0`.
4. **Privacy Anonymization (`--mask`):** Pass `--mask` when sharing client or competitor reports externally to replace brand, domain, and competitor names with `[BRAND]`, `[DOMAIN]`, and `Competitor A/B/C`.

## Quick CLI Commands
```bash
# 1. Generate 100% blind 5-prompt pack (Mode Cepat & Mode Akurat)
python3 scripts/geo_radar.py --mode prompts --brand "PT Contoh Nusantara" --category konsultan --region indonesia --offering "konsultasi strategi arus kas perusahaan menengah" --pretty

# 2. Offline Technical GEO Audit on local HTML + robots.txt + llms.txt
python3 scripts/geo_radar.py --mode tech --url "https://example.com" --html-file examples/sample_page.html --robots-file examples/sample_robots.txt --llms-file examples/sample_llms.txt --sitemap-present --pretty

# 3. Full Executive GEO Visibility Report (40% Tech + 60% AI Visibility)
python3 scripts/geo_radar.py --mode report --brand "PT Contoh Nusantara" --url "https://example.com" --html-file examples/sample_page.html --robots-file examples/sample_robots.txt --llms-file examples/sample_llms.txt --sitemap-present --ai-results-json examples/sample_ai_results.json --pretty

# 4. Anonymized client-safe report (--mask)
python3 scripts/geo_radar.py --mode report --brand "PT Contoh Nusantara" --url "https://example.com" --ai-results-json examples/sample_ai_results.json --mask --pretty
```
