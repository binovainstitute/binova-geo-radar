# GEO Scoring Rubric & 2026 Empirical Weights (Binova GEO Radar)

## 1. Technical GEO Readiness Factors (100 Points Total)
| Factor Key | Weight | What Is Checked |
| --- | :---: | --- |
| `crawlerAccess` | 25 | `robots.txt` access for `OAI-SearchBot`, `GPTBot`, `ClaudeBot`, `PerplexityBot`, `Googlebot`, `Google-Extended`; penalizes `noindex`. |
| `staticHtmlBluf` | 20 | Server-rendered word count, `<h1>`, multiple `<h2>`, and Answer-First (BLUF) paragraphs of 35 to 75 words. |
| `schemaJsonLd` | 20 | Valid `<script type="application/ld+json">`, `@graph`, high-value `@type` (`Organization`, `FAQPage`, `Article`, etc.), and `sameAs`. |
| `entityTrust` | 15 | `<title>`, meta description (50 to 180 chars), `og:title`, external authority links, and concrete numeric evidence. |
| `crawlHygiene` | 12 | HTTPS, `<link rel="canonical">`, absence of `noindex`, and `sitemap.xml` presence. |
| `agenticFiles` | 8 | Supplementary `llms.txt` (5 pts) and `/.well-known/agent-card.json` (3 pts) for autonomous AI agents. |

## 2. Step 2 AI Visibility Scoring (ChatGPT, Gemini, Claude)
- `top3` = **100** points (brand listed in top 3 recommendations)
- `mentioned` = **55** points (brand mentioned outside top 3)
- `absent` = **0** points (brand not mentioned)

## 3. Combined GEO Score Formula
- When technical scan is available: `Combined = 0.40 * technicalScore + 0.60 * aiVisibilityScore`
- When technical scan is unavailable / WAF-blocked: `Combined = aiVisibilityScore` (`100% AI`)
- Status bands: `sehat` (`>= 75`), `waspada` (`45` to `74.9`), `kritis` (`< 45`).
