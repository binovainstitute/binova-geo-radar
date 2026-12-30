# Binova GEO Radar

**Open-Source GEO, AEO & AI Visibility Diagnostic Engine + Public AI Skill**
*By [Binova Institute](https://binovainstitute.com/) (PT Inovasi Berdampak Besar)*

[![License: Apache 2.0](https://img.shields.io/badge/Code_License-Apache_2.0-blue.svg)](LICENSE)
[![License: CC BY-SA 4.0](https://img.shields.io/badge/Framework_License-CC_BY--SA_4.0-lightgrey.svg)](LICENSE-CONTENT)
[![Live Web App](https://img.shields.io/badge/Live_App-binovainstitute.com%2Fgeo--radar-059669.svg)](https://binovainstitute.com/geo-radar/)

## English Overview

**Binova GEO Radar** is a zero-dependency deterministic diagnostic engine and Public AI Skill that measures whether **ChatGPT, Gemini, and Claude** recommend your brand compared to competitors:

1. **Step 1: 6-Factor Technical GEO Readiness Audit (0 to 100):** Evaluates AI crawler access (`robots.txt`), static HTML & Answer-First (BLUF) structure, Schema JSON-LD (`@graph`, `sameAs`), Entity & E-E-A-T signals, crawl hygiene (HTTPS, canonical, sitemap, `noindex`), and agentic files (`llms.txt`, `agent-card.json`). Runs offline on local files or via SSRF-protected `--live-scan`.
2. **Step 2: 100% Blind 5-Prompt Generator:** Produces unbiased buyer-intent prompts (stripped of brand names and audit trigger words) in **Mode Cepat** (3 chats total) and **Mode Akurat** (1-per-1 isolated checks).
3. **Step 3: Executive GEO Visibility Report:** Computes **Combined GEO Score** (`40% Tech + 60% AI Visibility`), **Share of Voice AI (%)**, **Top-3 AI Ratio (%)**, **Competitor Leaderboard**, and **3 Priority Remediation Steps**, with optional `--mask` anonymization.

## Ringkasan Bahasa Indonesia

**Binova GEO Radar** adalah mesin audit visibilitas AI dan kesiapan teknis GEO/AEO deterministik tanpa dependensi eksternal beserta Public AI Skill untuk bisnis B2B, B2C, maupun personal brand di Indonesia.

- Coba langsung di browser secara gratis tanpa login: **[binovainstitute.com/geo-radar/](https://binovainstitute.com/geo-radar/)**
- Seluruh skor gabungan memakai bobot transparan **40% Kesiapan Teknis Situs + 60% Visibilitas AI** (`Top 3 = 100`, `Disebut = 55`, `Tidak Ada = 0`). Bila situs dilindungi WAF/firewall, skor teknis dikosongkan secara jujur dan penilaian tetap berjalan murni dari 3 mesin AI.

## Quick Start (CLI)

```bash
# Generate 5 blind buyer-intent prompts
python3 scripts/geo_radar.py --mode prompts --brand "PT Contoh Nusantara" --category konsultan --region indonesia --offering "konsultasi arus kas perusahaan menengah" --pretty

# Run full offline Technical + AI Visibility Executive Report
python3 scripts/geo_radar.py --mode report --brand "PT Contoh Nusantara" --url "https://example.com" --html-file examples/sample_page.html --robots-file examples/sample_robots.txt --llms-file examples/sample_llms.txt --sitemap-present --ai-results-json examples/sample_ai_results.json --pretty
```

## Dual License

- **Code (`scripts/`, `tests/`):** Apache License 2.0 ([LICENSE](LICENSE))
- **Framework, Skill & Documentation (`SKILL.md`, `references/`, `README.md`):** Creative Commons Attribution-ShareAlike 4.0 International ([LICENSE-CONTENT](LICENSE-CONTENT))

## Binova Open-Source Ecosystem / Ekosistem Open-Source Binova

- [binova-cash-parser](https://github.com/binovainstitute/binova-cash-parser): Indonesian bank statement CSV/TSV parser & cashflow reconciler ([Web Tool](https://binovainstitute.com/cash-parser/))
- [binova-finance-calculator](https://github.com/binovainstitute/binova-finance-calculator): 6-module deterministic CFO finance calculator ([Web Tool](https://binovainstitute.com/finance-calculator/))
- [binova-geo-radar](https://github.com/binovainstitute/binova-geo-radar): 6-factor empirical GEO/AEO & blind AI visibility engine ([Web Tool](https://binovainstitute.com/geo-radar/))
- [financial-decision-canvas](https://github.com/binovainstitute/financial-decision-canvas): **Financial Decision Canvas** (5 Gates capital & business decision framework)
- [financial-review-canvas](https://github.com/binovainstitute/financial-review-canvas): **Financial Review Canvas** (trailing financial statement diagnostic)
- [business-simulator](https://github.com/binovainstitute/business-simulator): Monte Carlo & synthetic customer business simulator
- [Binova Boardroom Pack](https://binovainstitute.com/boardroom-pack/): Complete executive framework & tool suite
