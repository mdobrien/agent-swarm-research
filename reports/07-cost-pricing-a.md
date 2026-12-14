## LLM swarm pricing inputs (gathered 2026-10-18, US-hosted inference)

Raw OpenRouter JSON (live pulls) is saved in `data/openrouter/`: `models.json` plus one `*_endpoints` file per model. No code changes.

**Main takeaways**
- **US-only adds about 10% on Claude** (first-party `inference_geo:"us"` is 1.1x; Bedrock/Vertex/Azure US endpoints are +10%). On open-weight models it depends on which provider you pin.
- **Cheapest US-pinnable options:** DeepSeek V4.1 Flash, GPT-6 Luna, Haiku 5.5. GLM-5.3 output is 3–9x more expensive per token.
- **Haiku 5.5 price trap:** any request whose prompt is over 100K tokens is billed at 5x ($0.50/$2.50). Long-running agents cross this easily.
- **Subscriptions don't fit 100–1000 agents.** Anthropic's terms ban non-human or automated access to the subscription. OpenAI says to use API keys for automation.
- **Anthropic Start tier caps spend at $500/month**, which is the top of the budget.

### 1. OpenRouter (per 1M tokens: input / output / cache-read)
Source: https://openrouter.ai/api/v1/models and https://openrouter.ai/api/v1/models/{id}/endpoints. Throughput comes back null in the API, so speeds below are from Artificial Analysis.

**DeepSeek V4.1 Flash 1017** (`deepseek/deepseek-v4.1-flash-1017`, released 2026-10-17)
- 1,048,576 context, 393K max output.
- The listed default is DeepSeek first-party at $0.15 / $0.60 / $0.003. That is China-hosted, so it's out for US-only.
- Other providers: Relace $0.05/$0.60/$0.008; Morph fp8 $0.075/$0.55; DeepInfra fp8 $0.098/$0.294/$0.0029 (flex tier $0.078/$0.235); Cloudflare $0.10/$0.60; Crusoe, Fireworks, BaseTen, Parasail and PrimeIntellect all ~$0.30/$1.20.
- None of the 1017 endpoints carries a `/us` tag. These providers are US-headquartered as far as I know, but I did not verify where each endpoint runs.

**DeepSeek V4.1 Flash** (`deepseek/deepseek-v4.1-flash`, not the dated snapshot)
- Endpoints explicitly tagged US: `baseten/us` $0.30/$1.20/$0.007; `fireworks/us` $0.45/$1.80/$0.009.
- Others: Together $0.30/$1.20; CoreWeave fp8 $0.15/$0.65; DeepInfra fp8 $0.14/$0.42. The cheapest listing is fp4 at $0.06/$0.12.
- Speed (Artificial Analysis, 10K-token input): DeepSeek ~176–220 t/s, Together 291, Baseten 267, CoreWeave 224, Modal 204, Parasail 135, Crusoe 131, DeepInfra 93. https://artificialanalysis.ai/models/deepseek-v4-1-flash/providers

**GLM-5.3** (`z-ai/glm-5.3`): 1,048,576 context, 44 endpoints.
- Z.AI first-party: $1.40/$4.40/$0.26 (not US).
- US-tagged endpoints: `wafer/us` fp4 $0.079/$1.40/$0.078; `sail-research/us` fp8 $0.50/$1.505/$0.119; `baseten/fp4/us` $1.40/$4.40/$0.14; `baseten/us/fast` $2.10/$6.60.
- Others: Together, Fireworks and Parasail $1.40/$4.40; DeepInfra fp4 $0.5625/$2.50.
- Speed (Artificial Analysis, GLM-5.3 max): Fireworks 233.5 t/s, Makora 207.6, Inco-fast 347. https://artificialanalysis.ai/models/glm-5-3/providers
- Variants: `glm-5.3-flash` $0.048/$0.20; `glm-5.3-flashx` $0.37/$1.25.

**Claude models on OpenRouter:** 1M context, 128K max output. The base-price endpoints (Anthropic, Bedrock, Vertex and Azure global) are global routing. US-pinned endpoints (`azure/us`, `google-vertex/us`, `amazon-bedrock/us-east-1`) cost +10%.

| Model | Global price (in / out / cache-read / cache-write) | US-pinned price |
|---|---|---|
| Haiku 5.5 | $0.10 / $0.50 / $0.01 / $0.125 | $0.11 / $0.55 |
| Sonnet 5.5 | $2.00 / $10.00 / $0.10 / $2.50 | $2.20 / $11.00 |
| Opus 5.5 | $4.00 / $20.00 / $0.20 / $5.00 | $4.40 / $22.00 |

- Each also has a `:batch` variant at half price.
- OpenRouter shows Haiku at a flat rate. It doesn't show the over-100K tier, so assume the upstream tier still applies.
- Haiku 5.5 speed (Artificial Analysis snippets): ~137 t/s at medium/high effort, ~181 at low.

**Cheap OpenAI models** (endpoint `openai`, with `openai/flex` at half price):
- **GPT-6 Luna** (`openai/gpt-6-luna`): $0.10/$0.50/$0.01, 1.05M context. Flex $0.05/$0.25. US: `azure/us` and `amazon-bedrock/us-east-1` at $0.11/$0.55. This is the current cheap tier; GPT-6.1 Sol is $2/$10.
- GPT-5.6 Luna: $0.20/$1.20.
- GPT-5.4-mini: $0.75/$4.50; `azure/us` $0.825/$4.95.
- GPT-5-mini: $0.25/$2.00.

**OpenRouter rate limits and US routing**
- Rate limits (https://openrouter.ai/docs/api/reference/limits):
  - Paid models have no fixed platform RPM published. Limits vary by model and upstream provider, and extra keys or accounts don't raise them.
  - Below an unstated balance threshold, an "in-flight spending budget" applies: each request's estimated cost is held while it runs, capped at a fraction of your balance up to a ceiling. A request that doesn't fit gets a 402. This effectively caps concurrency on a small prepaid balance, which matters for 100–1000 agents.
  - Free `:free` models: 20 RPM, and 50/day (or 1,000/day after $10 of all-time purchases).
- US routing: `us.openrouter.ai` (announced 2026-09-09) is Business/Enterprise only. https://openrouter.ai/blog/announcements/us-in-region-routing
  - Regular accounts would have to pin providers per request. I know of the `provider.only`/`order` parameters but did not re-check them this session.

### 2. Anthropic direct API, plus Bedrock
Sources: https://platform.claude.com/docs/en/about-claude/pricing and https://platform.claude.com/docs/en/api/rate-limits

| Model | Input | 5-min cache write | 1-hour cache write | Cache read | Output | Batch (in / out) |
|---|---|---|---|---|---|---|
| Haiku 5.5, prompt ≤100K | $0.10 | $0.125 | $0.20 | $0.01 | $0.50 | $0.05 / $0.25 |
| Haiku 5.5, prompt >100K | $0.50 | $0.625 | $1.00 | $0.05 | $2.50 | $0.25 / $1.25 |
| Sonnet 5.5 | $2.00 | $2.50 | $4.00 | $0.10 | $10.00 | $1 / $5 |
| Opus 5.5 | $4.00 | $5.00 | $8.00 | $0.20 | $20.00 | $2 / $10 |

**Pricing modifiers**
- Cache writes cost 1.25x (5-min) or 2x (1-hour). Cache reads cost 0.1x on Haiku and 0.05x on Sonnet/Opus 5.5.
- Sonnet 5.5's cache read was cut 50% to $0.10 on 2026-10-07. The claude-api skill's cached table, dated 2026-10-06, still shows $0.20.
- The Haiku >100K rule counts cache reads toward prompt length.
- Batch is 50% off. It stacks with caching and with `inference_geo`.
- US-only via `inference_geo:"us"` is 1.1x on every token category. The default is global routing.
- Opus 5.5 fast mode is $8/$40.

**Rate limits**
- Start tier, per model: 1,000 RPM, 2M ITPM, 400K OTPM. Haiku, Sonnet and Opus 5.5 each have their own bucket.
- Build tier: 5K RPM, 5M ITPM, 1M OTPM.
- Cache reads don't count toward ITPM.
- Monthly spend caps: Start $500, Build $1K.
- New orgs may start in a lower "Evaluation tier."
- Batch API (Start tier): 200K requests in the queue, 100K per batch.

**Bedrock**
- The official page didn't render the Claude table: https://aws.amazon.com/bedrock/pricing/
- It does confirm the Sonnet 5.5 cache-read cut from 2026-10-07 and says batch is 50% off for select models.
- OpenRouter's Bedrock endpoints match Anthropic's prices: global at list price, `us-east-1` regional at +10%. Anthropic's pricing page confirms regional endpoints carry a 10% premium.

### 3. Subscriptions

**Claude Max 5x ($100/month)** — https://claude.com/pricing and https://support.claude.com/en/articles/11145838
- Gives 5x Pro's usage per rolling 5-hour session. On top of that there is a weekly limit across all models, plus a separate Fable weekly limit (50%).
- No absolute token or hour numbers are published. Anthropic "may limit... weekly and monthly caps."
- Extra usage after hitting a limit is billed at API rates.
- The pricing page lists $100/month of included API credits. The help article says those credits can't be used in Claude Code or the Claude apps.
- Nothing official on how many parallel sessions are allowed.

**Anthropic terms**
- Consumer Terms (effective Oct 8, 2025, https://www.anthropic.com/legal/consumer-terms) ban accessing the service "through automated or non-human means, whether through a bot, script, or otherwise," except via an API key or where Anthropic explicitly permits it. Sharing credentials is also banned.
- Claude Code legal page (https://code.claude.com/docs/en/legal-and-compliance):
  - "Advertised usage limits for Pro and Max plans assume ordinary, individual usage of Claude Code and the Agent SDK."
  - OAuth sign-in exists to "support ordinary use of Claude Code and other native Anthropic applications."
  - Developers using the Agent SDK should use API keys.
  - Anthropic "may [enforce] without prior notice."
- Enforcement history (secondary reporting): third-party OAuth blocking started around Jan 9, 2026; a formal ban followed in Feb 2026; on/off changes around OpenClaw in Apr 2026.
- My read: 5 parallel sessions is defensible personal use. 25 is gray. 100–1000 is clearly not "ordinary individual" use and would hit the limits anyway.

**OpenAI** — https://learn.chatgpt.com/docs/pricing (no date shown on the page)
- Pro $100 launched 2026-04-09 at 5x Plus.
- Per the pricing page, "Pro plans currently have no five-hour limit." Weekly limits may apply.
- Plus local messages per 5 hours: GPT-6 Luna 350–3,000; GPT-6 Sol 15–150; GPT-6.1 Sol 15–160; Astra 5–45.
- Cloud tasks share the same allowance. No parallel-cloud-task cap is published.
- Credits can be bought after hitting limits.
- Codex docs recommend API keys for `codex exec` and CI. Signing in with ChatGPT in CI is an "advanced" setup, meant for trusted runners only: https://developers.openai.com/codex/noninteractive
- I couldn't fetch the consumer Terms of Use (403). A third-party clause tracker quotes a ban on "automatically or programmatically extract[ing] data or Output."
- Unconfirmed report: new $200 Pro sign-ups paused since 2026-09-10.

**Other sources:** https://artificialanalysis.ai/models/deepseek-v4-1-flash, https://openrouter.ai/docs/api/reference/limits, https://techcrunch.com/2026/04/09/chatgpt-pro-plan-100-month-codex/, https://gigazine.net/gsc_news/en/20260220-anthropic-third-party-block

### Unresolved
- Where each non-`/us`-tagged DeepSeek V4.1 Flash 1017 endpoint is physically hosted.
- The balance threshold and ceiling for OpenRouter's in-flight budget.
- Exact Max 5x weekly numbers and any parallel-session cap.
- Official Bedrock Claude 5.5 prices (the table didn't render).
- OpenAI's current verbatim Terms of Use, and a Codex cloud-task concurrency cap for Pro $100.
- Whether OpenRouter applies Haiku's >100K pricing tier.
- The task brief was cut off after "terms", so any later items weren't covered.