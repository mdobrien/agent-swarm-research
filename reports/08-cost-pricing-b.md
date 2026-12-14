## Swarm cost inputs, seen 2026-10-18

Your request was cut off after item 1 ("…any comparable cheap strong ag[entic models]"). I covered item 1 and added what napkin math will need: the subscription credits and limits, AWS/Bedrock prices, and rate limits. Prices are USD per 1M tokens (in / out / cached read).

**Where the numbers come from:**
- **OpenRouter APIs:** `https://openrouter.ai/api/v1/models`, `.../models/{slug}/endpoints` and `.../providers`. The providers list gives each provider's headquarters and datacenter country.
- **Throughput:** Artificial Analysis provider pages, medians over the last 72h. OpenRouter's public API returns null for throughput.

### 1. Main models, US providers only (HQ=US per OpenRouter)

**DeepSeek V4.1-Flash-1017** (`deepseek/deepseek-v4.1-flash-1017`, released 2026-10-17, 1M context, 552B MoE)
- **Headline price:** $0.15 / $0.60 / $0.003, which is DeepSeek's own API (China).
- **US providers:**
  - DeepInfra fp8: $0.098 / $0.294 / $0.003. Its flex tier is $0.078 / $0.235 / $0.002 and priority is $0.147 / $0.441. Max output 131k.
  - Morph fp8: $0.075 / $0.55 / $0.007. US datacenter.
  - InferenceNet fp8: $0.08 / $0.50 / $0.008, but only 262k context.
  - Cloudflare: $0.10 / $0.60.
  - Crusoe, Fireworks, BaseTen and Parasail: $0.29–0.30 / $1.20 / ~$0.006.
  - Wafer mxfp4: $0.50 / $2.00.
- **Not US:** Relace (location unknown) at $0.05 / $0.60, and PrimeIntellect (unknown).
- **No 1017-specific speed data yet.** Artificial Analysis figures for V4.1 Flash (0910), in tokens/s: Together 291, Baseten 267 (700 on its FAST variant), CoreWeave 224, Modal 204, Parasail 135, Wafer 132, Crusoe 131, DeepInfra 93, DigitalOcean 67, DeepSeek 176.
- **Intelligence Index:** 39 at max reasoning, 25 non-reasoning.

**DeepSeek V4.1-Flash (0910)**, for reference. US options: CoreWeave $0.15 / $0.65 / $0.002 (US datacenter), DeepInfra $0.14 / $0.42 / $0.004, OpenInference fp4 $0.06 / $0.12 / $0.002 (uptime 99.7%).

**GLM-5.3** (`z-ai/glm-5.3`, 2026-08-18, 1M context, reasoning always on, default effort "max")
- **Headline "from" price:** $0.079 / $1.40, but that is Wafer's fp4 endpoint.
- **List price:** $1.40 / $4.40 / $0.26 (Z.ai, Singapore). Together, Fireworks, Parasail, Modal, Crusoe, BaseTen, Cloudflare and AtlasCloud all match it.
- **Cheaper US providers:**
  - Wafer fp4: $0.079 / $1.40 / $0.078.
  - InferenceNet fp4: $0.08 / $4.38.
  - Morph: $0.085 / $6.00.
  - Sail Research fp8: $0.50 / $1.505 / $0.119.
  - DeepInfra fp4: $0.562 / $2.50 / $0.125.
  - Novita fp8: $0.70 / $2.20.
- **Speed (Artificial Analysis), tokens/s:** Parasail 152, Wafer 155, Crusoe fp4 191, Fireworks ~233, DeepInfra 112, Together 111, Modal 108, Baseten 96 (293 FAST), Z.ai 77.
- **Intelligence Index:** 45 at max, 34 at low.

### 2. Comparable cheap agentic models

| Model | Cheapest US price (in / out / cached) | Intelligence Index | Speed (tok/s) |
|---|---|---|---|
| GLM-5.3-Flash | DeepInfra $0.075 / $0.25 / $0.015; most US providers $0.15 / $0.50 / $0.03 | 42 | 77 |
| Claude Haiku 5.5 | $0.10 / $0.50 / $0.01 (prompts up to 100k; 5x price above 100k) | 43 max, 38 high | ~190–235 |
| GPT-6 Luna | $0.10 / $0.50 / $0.01; flex $0.05 / $0.25 | 38 max, 33 high | ~123 |
| MiMo-V2.6-Pro | DeepInfra (US) $0.43 / $0.87 / $0.004 | 46 | 48 (slow) |
| MiMo-V2.6-Flash | DeepInfra $0.133 / $0.266 / $0.003 | 38 | 49 |
| MiniMax-M3 | CoreWeave $0.23 / $0.96; DeepInfra $0.28 / $1.10 | 29 | 123 |
| gpt-oss-120b | CoreWeave $0.03 / $0.17; Groq $0.15 / $0.60 | 12 (weak) | 229 |
| Kimi K3 | Wafer / InferenceNet ~$0.25–0.36 / $12–16 | 44 | 43 (output price kills it) |
| Sonnet 5.5, for comparison | $2 / $10 / $0.10 | 56 max, 47 high | ~110 |

Sources for the table: Artificial Analysis leaderboard (index version not shown) and OpenRouter endpoints.

### 3. Napkin math per agent turn

Assumed turn: 30k-token context with 90% cache hit, plus 1k output tokens.

| Model and provider | $ per 1k turns |
|---|---|
| V4.1-Flash-1017 on DeepInfra | ~$0.67 |
| GLM-5.3-Flash on DeepInfra | ~$0.88 |
| Haiku 5.5 or GPT-6 Luna | ~$1.07 |
| GLM-5.3 on Wafer fp4 | ~$3.7 |
| GLM-5.3 on DeepInfra | ~$7.6 |
| GLM-5.3 at list price | ~$15.6 |
| Sonnet 5.5 | ~$18.7 |

- **Reasoning output dominates.** GLM-5.3's default max effort can make output 3–10x larger, so set effort low.
- **Budget scale:** $400 buys about 400k turns at ~$1 per 1k turns (400 turns each for 1,000 agents), but only about 26k turns at GLM-5.3 list price.

### 4. Subscriptions

**Anthropic Max 5x ($100)** ([source](https://platform.claude.com/docs/en/about-claude/api-credits-for-subscribers))
- **API credits:** $100/month of Claude API credit (announced 2026-10-07). It covers the API, Agent SDK and Managed Agents, but not Claude Code, and not Bedrock or Claude Platform on AWS. It expires each billing cycle with no rollover.
- **Tier:** linking a Console org moves it to at least the Start tier.
- **What $100 buys:** about 93k Haiku 5.5 turns per month under the assumption above.

**Anthropic Start tier rate limits** ([source](https://platform.claude.com/docs/en/api/rate-limits))
- **Spend cap:** $500/month.
- **Per model:** 1,000 requests/min, 2M input tokens/min, 400k output tokens/min. Cached reads don't count toward the input limit.
- **Build tier:** 5k requests/min, 5M input, 1M output per minute.
- **Swarm ceiling:** 400k output tokens/min means about 400 turns/min at 1k output each. 1,000 agents each calling every ~10s would need about 6k requests/min and 6M output tokens/min, which is far over Start tier.

**Other Anthropic notes**
- **US-only pricing:** `inference_geo:"us"` costs 1.1x.
- **Claude Code on Max:** has 5-hour and weekly limits, with no numbers published ([source](https://support.claude.com/en/articles/11145838)).
- **Subscription login in other tools:** the Agent SDK docs say third-party developers may not offer claude.ai login for their products and should use API keys ([source](https://code.claude.com/docs/en/agent-sdk/overview)).

**OpenAI Pro ($100)**
- No API credits.
- Codex on Pro has no 5-hour limit, but unspecified weekly limits apply ([source](https://learn.chatgpt.com/docs/pricing)).
- `codex exec` and the SDK exist, but the docs recommend an API key for automation.
- It is not a viable swarm backend. API prices are separate ([source](https://developers.openai.com/api/docs/pricing)).

### 5. AWS (us-east-1) and OpenRouter platform notes

- **Bedrock is pricier for open models** ([source](https://aws.amazon.com/bedrock/pricing/)):
  - GLM 5.3 via US cross-region: $1.848 / $5.808 / $0.343.
  - Kimi 3 via US cross-region: $3.30 / $16.50.
  - No DeepSeek V4 models are listed; US East has only DeepSeek v3.2 at $0.62 / $1.85.
  - Claude on Bedrock costs the same as list, and the Max credits can't be used there.
  - Flex and batch are 50% off; priority is +75%.
- **OpenRouter fees:** 5.5% on card top-ups ($0.80 minimum), 5% for crypto ([source](https://openrouter.ai/docs/faq)).
- **OpenRouter limits:** no platform request cap for paid models, but providers can return 429s. Low balances get an "in-flight spending budget" that returns 402 even when the balance is positive, with no threshold published ([source](https://openrouter.ai/docs/api-reference/limits)). This matters at 100–1,000 concurrent agents, so keep a healthy balance.
- **US-only routing:** OpenRouter has no country filter ([source](https://openrouter.ai/docs/guides/routing/provider-selection)). You have to allowlist providers with `provider.only` and set `allow_fallbacks:false`; `us.openrouter.ai` is Business/Enterprise only.
- **"US" means US headquarters, not a guaranteed US datacenter.** Providers with an explicit US datacenter: CoreWeave, Morph, GMICloud, Decart, Ionstream, Mara, ModelRun, Venice, Tenstorrent, Nvidia, plus SiliconFlow and MiniMax (Singapore HQ). DeepInfra, Together, Fireworks, Parasail, BaseTen and Crusoe list US HQ but no datacenter.

Raw data (catalog, endpoints, providers) is in `data/openrouter/`.

### Unresolved questions
- What were items 2+ of your request? The text was cut off.
- Does the 1017 snapshot score above 0910? It is too new; DeepSeek only claims it beats V4 Pro.
- What are the actual weekly caps for Max 5x Claude Code and OpenAI Pro Codex? Neither is published.
- What is the balance threshold for OpenRouter's in-flight spending budget?
- Should the US-only rule mean US datacenter, or is US headquarters enough?