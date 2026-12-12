# Grok API Trading Setup Guide (2026 xAI Stack)

Everything you need to connect **Grok 4.7**, **Grok 4.20 Multi-Agent**, and **Grok 4.3** to live trading bots — while keeping your API + `x_search` bill under **$3/day**.

---

## 1. Choose the Right Grok Model per Trading Role

| Role | Recommended Model ID | Input / Cached / Output (per 1M) | Context | Why Use It Here |
|---|---|---|---|---|
| **24/7 High-Frequency Scanner** (News, Funding, Narratives) | `grok-4.3` | `$1.25 / $0.20 / $2.50` | 1M | Fast, cheap, massive prompt-caching discount for repeating system rubrics |
| **Multi-Agent Trade Committee** (Bull vs Bear Debate) | `grok-4.20-multi-agent` | `$1.25 / — / $2.50` | 2M | Native 4-agent collaboration (Captain, Harper, Benjamin, Lucas) out of the box |
| **Deep Research, Polymarket Bayes, Chart Vision & Code** | `grok-4.7` | `$2.00 / $0.50 / $6.00` | 500K | Flagship self-verifying reasoning, vision, and long-horizon quant code |
| **Ultra-Budget Classifier / Filter** | `grok-build-0.1` | `$1.00 / $0.20 / $2.00` | — | Cheap binary spam/rumor pre-filtering |

> **Long-Context Note:** Keep single requests below **200,000 tokens** to stay on standard pricing (requests above 200K incur xAI's 2x long-context surcharge).

---

## 2. Two Ways to Call xAI Server-Side Tools (`x_search`, `web_search`, `code_execution`)

xAI replaced legacy `search_parameters` with native **server-side agentic tools** on the `/v1/responses` API (and official `xai-sdk`).

### Option A: Zero-Dependency Built-In Client (Already in `core/grok_client.py`)
Just export `XAI_API_KEY` — no extra packages required:
```bash
export XAI_API_KEY="xai-..."
python bots/x_alpha_desk.py --ticker BTC --dry-run
```

### Option B: Official `xai-sdk` (Streaming & Verbose Tool Telemetry)
```bash
pip install xai-sdk
```
```python
import os
from xai_sdk import Client
from xai_sdk.chat import user
from xai_sdk.tools import code_execution, web_search, x_search

client = Client(api_key=os.getenv("XAI_API_KEY"))

chat = client.chat.create(
    model="grok-4.7",
    tools=[
        x_search(
            allowed_x_handles=["DeItaone", "lookonchain", "ArkhamIntel"],
            from_date="2026-12-11",
            enable_image_understanding=True,
        ),
        web_search(),
        code_execution(),
    ],
)
chat.append(user("Check breaking BTC whale flows and compute risk/reward."))
response = chat.sample()
print(response.content)
print("Citations:", response.citations)
print("Tool Usage:", response.server_side_tool_usage)
```

### Option C: OpenAI SDK Pointed at `https://api.x.ai/v1`
```python
import os
from openai import OpenAI

client = OpenAI(api_key=os.getenv("XAI_API_KEY"), base_url="https://api.x.ai/v1")
resp = client.responses.create(
    model="grok-4.7",
    input="Measure live X sentiment & whale inflows for $SOL over the last 12h.",
    tools=[{"type": "x_search"}, {"type": "web_search"}],
)
print(resp.output_text)
```

---

## 3. Running 24/7 for Under $3/Day (Cost Engineering)

Server-side `x_search` is billed granularly (~`$5 / 1,000` fetched posts + tokens). Naive polling of broad keywords every minute will burn your budget fast. Use this **2-Tier Cascade**:

1. **Tier 0 (Free Python Pre-Filter — $0.00):** Poll Binance/Hyperliquid/Polymarket public APIs every 60s. Only wake Grok when a hard quantitative trigger fires (e.g., funding hits extreme, price moves >1.5 ATR, or scheduled 15-min macro check).
2. **Tier 1 (`grok-4.3` Scoped Scanner — ~$0.015/call):** Pass `allowed_x_handles` (<=10 curated handles from `prompts/watchlists.json`) and a tight `from_date` window. Keep the static system prompt identical across calls to maximize `$0.20/M` cached input hits.
3. **Tier 2 (`grok-4.20-multi-agent` or `grok-4.7` Committee — ~$0.04/call):** Only invoke when Tier 1 returns a candidate trade with `confidence >= 0.65` and `priced_in_score < 0.60`.

Result: ~60 Tier-1 scans/day + ~8 Tier-2 committee reviews/day = **~$1.20–$2.50/day** for an institutional-grade 24/7 X-alpha desk.
