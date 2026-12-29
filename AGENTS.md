# AGENTS.md

Instructions for AI coding agents and autonomous assistants working with **Binova GEO / AI Visibility Radar Indonesia**.

## Project Overview
- **Owner:** Binova Institute (PT Inovasi Berdampak Besar)
- **Web Page:** https://binovainstitute.com/geo-radar/
- **Skill Entrypoint:** `SKILL.md`
- **Design Standard:** Zero external dependencies (Python 3 stdlib only), honest technical GEO/AEO scoring, 3-AI visibility audit workflow.

## Verification Rules
1. Never introduce third-party pip or npm dependencies into `scripts/`.
2. Run the automated test suite in `tests/` after any scoring or scanner change.
3. Preserve `LICENSE` (Apache-2.0), `LICENSE-DOCS` (CC BY-SA 4.0), and `NOTICE` attribution to Binova Institute.
