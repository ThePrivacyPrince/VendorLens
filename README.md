# VendorLens

**AI-augmented SaaS vendor risk assessment engine — methodology in code form for fintech 2LoD GRC.**

VendorLens transforms vendor risk assessment from a 4-8 hour manual workflow into a 2-minute, audit-defensible synthesis. Built for senior GRC analysts and 2LoD teams who need to scale assessment throughput without compromising the evidence chain that audits depend on.

## Why this exists

SaaS vendor risk assessment at fintech scale is broken. Volume is going up, headcount is flat, and regulators (SEC, NYDFS Part 500, GLBA, FFIEC) demand more documented evidence per vendor every year. The scaling math doesn't work with manual assessment. AI augmentation is the only architecture that fits — but most AI tools sacrifice audit defensibility for speed. **VendorLens proves you can have both.**

## Architecture (V1)

VendorLens is structured as a multi-stage pipeline with deterministic risk scoring and AI-powered synthesis:

- **Intake layer** — trust center scraping, compliance signal detection, attestation currency, logical access evaluation
- **Analysis layer** — Claude-powered category classification, risk register generation, DDQ synthesis
- **Scoring layer** — deterministic multi-dimensional tier rubric (5 inherent factors + 4 residual modifiers)
- **Operational layer** — issue tracker, vulnerability ingestion, analyst sign-off, audit trail
- **Reporting layer** — multi-audience PDF reporter, portfolio-level KRI export

### Backend-agnostic LLM dispatcher

All AI calls route through `src/analysis/llm.py`, which dispatches to the configured backend via the `VENDORLENS_LLM_BACKEND` environment variable. V1 ships with Anthropic Claude. V2 will add Ollama for on-prem deployment without refactoring — important for fintech environments where some assessment workloads cannot egress to cloud LLM providers.

## Status

V1 in active development. See `LICENSE` for license terms.

## Author

Built by [Irvens Eristil](https://www.linkedin.com/in/irvensjeffreyeristil) — GRC Analyst transitioning to GRC Engineering. Companion project to [CloudGuard CCM](https://github.com/ThePrivacyPrince/cloudguard-ccm).
