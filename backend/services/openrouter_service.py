"""Service for retrieving live OpenRouter AI model token usage rankings."""

import html
import logging
import re
from datetime import datetime
import httpx

logger = logging.getLogger(__name__)

# Distinct accessible chart palette for top 10 OpenRouter bar visual
CHART_COLORS = [
    "#0284C7",  # 1 - Sky Blue
    "#0D9488",  # 2 - Teal
    "#2563EB",  # 3 - Royal Blue
    "#7C3AED",  # 4 - Violet
    "#D97706",  # 5 - Amber
    "#059669",  # 6 - Emerald
    "#E11D48",  # 7 - Rose
    "#EA580C",  # 8 - Orange
    "#4F46E5",  # 9 - Indigo
    "#475569",  # 10 - Slate
]

# Fallback OpenRouter weekly rankings if network fetch fails
DEFAULT_OPENROUTER_RANKINGS = [
    {"rank": 1, "name": "DeepSeek V4.1 Flash 1017", "provider": "deepseek", "tokens": "90.6T", "tokens_label": "90.6T tokens", "tokens_value": 90.6, "bar_pct": 100.0, "color": CHART_COLORS[0], "change": "+43%", "trend_positive": True},
    {"rank": 2, "name": "Hy4 flash", "provider": "tencent", "tokens": "30.8T", "tokens_label": "30.8T tokens", "tokens_value": 30.8, "bar_pct": 34.0, "color": CHART_COLORS[1], "change": "+167%", "trend_positive": True},
    {"rank": 3, "name": "DeepSeek V4.1 Flash", "provider": "deepseek", "tokens": "13.8T", "tokens_label": "13.8T tokens", "tokens_value": 13.8, "bar_pct": 15.2, "color": CHART_COLORS[2], "change": "-10%", "trend_positive": False},
    {"rank": 4, "name": "GLM 5.3 Flash", "provider": "z-ai", "tokens": "12.2T", "tokens_label": "12.2T tokens", "tokens_value": 12.2, "bar_pct": 13.5, "color": CHART_COLORS[3], "change": "+5%", "trend_positive": True},
    {"rank": 5, "name": "GPT-6 Luna", "provider": "openai", "tokens": "7.38T", "tokens_label": "7.38T tokens", "tokens_value": 7.38, "bar_pct": 8.1, "color": CHART_COLORS[4], "change": "-13%", "trend_positive": False},
    {"rank": 6, "name": "Claude Opus 5.5", "provider": "anthropic", "tokens": "6.45T", "tokens_label": "6.45T tokens", "tokens_value": 6.45, "bar_pct": 7.1, "color": CHART_COLORS[5], "change": "-9%", "trend_positive": False},
    {"rank": 7, "name": "MiniMax M3.1 Flash", "provider": "minimax", "tokens": "4.76T", "tokens_label": "4.76T tokens", "tokens_value": 4.76, "bar_pct": 5.3, "color": CHART_COLORS[6], "change": "+13%", "trend_positive": True},
    {"rank": 8, "name": "Kimi K3.1 Pro", "provider": "moonshotai", "tokens": "4.69T", "tokens_label": "4.69T tokens", "tokens_value": 4.69, "bar_pct": 5.2, "color": CHART_COLORS[7], "change": "+21%", "trend_positive": True},
    {"rank": 9, "name": "Nemotron 3 Ultra (free)", "provider": "nvidia", "tokens": "4.31T", "tokens_label": "4.31T tokens", "tokens_value": 4.31, "bar_pct": 4.8, "color": CHART_COLORS[8], "change": "+16%", "trend_positive": True},
    {"rank": 10, "name": "GLM 5.3", "provider": "z-ai", "tokens": "4.29T", "tokens_label": "4.29T tokens", "tokens_value": 4.29, "bar_pct": 4.7, "color": CHART_COLORS[9], "change": "+24%", "trend_positive": True},
]

DEFAULT_MARKET_SHARE = [
    {"author": "DeepSeek", "share": "25.4%", "share_val": 25.4, "change": "-7%", "color": CHART_COLORS[0]},
    {"author": "OpenAI", "share": "16.8%", "share_val": 16.8, "change": "+3%", "color": CHART_COLORS[1]},
    {"author": "Google", "share": "16.1%", "share_val": 16.1, "change": "+24%", "color": CHART_COLORS[2]},
    {"author": "Tencent", "share": "11.7%", "share_val": 11.7, "change": "+495%", "color": CHART_COLORS[3]},
    {"author": "Z.ai", "share": "7.3%", "share_val": 7.3, "change": "+21%", "color": CHART_COLORS[4]},
    {"author": "Qwen", "share": "7.1%", "share_val": 7.1, "change": "+32%", "color": CHART_COLORS[5]},
    {"author": "Anthropic", "share": "5.6%", "share_val": 5.6, "change": "+4%", "color": CHART_COLORS[6]},
    {"author": "Others", "share": "10.0%", "share_val": 10.0, "change": "", "color": CHART_COLORS[9]},
]


def _parse_token_to_trillions(tok_str: str) -> tuple[float, str]:
    """Convert '90.6T tokens', '805B', '70.5M' into float trillions and clean short label."""
    cleaned = tok_str.replace("tokens", "").strip()
    m = re.match(r"^([\d.]+)\s*([TBMK]?)", cleaned, re.IGNORECASE)
    if not m:
        return 0.0, cleaned
    val = float(m.group(1))
    unit = m.group(2).upper()
    if unit == "B":
        val_t = val / 1000.0
    elif unit == "M":
        val_t = val / 1_000_000.0
    elif unit == "K":
        val_t = val / 1_000_000_000.0
    else:
        val_t = val
    short_label = f"{m.group(1)}{unit}" if unit else m.group(1)
    return val_t, short_label


def _parse_openrouter_html(page_html: str) -> tuple[list[dict], list[dict], str | None]:
    """Parse live LLM Leaderboard & Author Market Share tables from openrouter.ai/rankings HTML."""
    models: list[dict] = []
    market_share: list[dict] = []

    date_match = re.search(r"Usage data through\s*<!--.*?-->\s*([A-Za-z]+\s+\d+,\s+\d{4})", page_html, re.S)
    if not date_match:
        date_match = re.search(r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d+,\s+\d{4})", page_html)
    as_of_date = date_match.group(1).strip() if date_match else None

    for tbl_match in re.finditer(r"<table[^>]*>(.*?)</table>", page_html, re.S):
        tbl_html = tbl_match.group(1)
        rows = re.findall(r"<tr[^>]*>(.*?)</tr>", tbl_html, re.S)
        if not rows:
            continue

        header_cells = [
            html.unescape(re.sub(r"<[^>]+>", "", c)).strip().lower()
            for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", rows[0], re.S)
        ]

        # 1. Weekly LLM Leaderboard table: ['rank', 'model', 'author', 'tokens processed', 'change']
        if not models and "tokens processed" in header_cells and "model" in header_cells:
            parsed_rows = []
            for idx, r_html in enumerate(rows[1:11], start=1):
                cells = [
                    html.unescape(re.sub(r"<[^>]+>", "", c)).strip()
                    for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r_html, re.S)
                ]
                if len(cells) < 5:
                    continue
                rank_num = int(cells[0]) if cells[0].isdigit() else idx
                name = cells[1].rstrip("*").strip()
                provider = cells[2].strip()
                tokens_val, short_tok = _parse_token_to_trillions(cells[3])
                change = cells[4].strip()
                trend_pos = not change.startswith("-")
                parsed_rows.append({
                    "rank": rank_num,
                    "name": name,
                    "provider": provider,
                    "tokens": short_tok,
                    "tokens_label": f"{short_tok} tokens",
                    "tokens_value": tokens_val,
                    "color": CHART_COLORS[(rank_num - 1) % len(CHART_COLORS)],
                    "change": change,
                    "trend_positive": trend_pos,
                })
            if parsed_rows:
                max_val = max(r["tokens_value"] for r in parsed_rows) or 1.0
                for r in parsed_rows:
                    r["bar_pct"] = round(max(4.0, (r["tokens_value"] / max_val) * 100.0), 1)
                models = parsed_rows

        # 2. Author Market Share table: ['rank', 'author', 'share of requests', 'change in requests']
        if not market_share and "share of requests" in header_cells and "author" in header_cells:
            for idx, r_html in enumerate(rows[1:11]):
                cells = [
                    html.unescape(re.sub(r"<[^>]+>", "", c)).strip()
                    for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r_html, re.S)
                ]
                if len(cells) < 4:
                    continue
                author = cells[1].strip()
                share_str = cells[2].strip()
                change_str = cells[3].strip()
                m_pct = re.match(r"([\d.]+)", share_str)
                share_val = float(m_pct.group(1)) if m_pct else 0.0
                market_share.append({
                    "author": author,
                    "share": share_str,
                    "share_val": share_val,
                    "change": change_str,
                    "color": CHART_COLORS[idx % len(CHART_COLORS)],
                })

    return models, market_share, as_of_date


class OpenRouterService:
    """Provides weekly token usage rankings and market share from OpenRouter.ai."""

    async def get_weekly_rankings(self) -> dict:
        """
        Retrieve live OpenRouter Top Models & LLM Leaderboard data.
        Scrapes https://openrouter.ai/rankings with resilient fallback.
        """
        models = DEFAULT_OPENROUTER_RANKINGS
        market_share = DEFAULT_MARKET_SHARE
        as_of_date = datetime.now().strftime("%b %d, %Y")
        source_status = "fallback"

        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (compatible; HALNewsletterBot/1.0)"
            }
            async with httpx.AsyncClient(timeout=10.0, follow_redirects=True, headers=headers) as client:
                resp = await client.get("https://openrouter.ai/rankings")
                if resp.status_code == 200 and len(resp.text) > 10000:
                    live_models, live_share, live_date = _parse_openrouter_html(resp.text)
                    if live_models:
                        models = live_models
                        source_status = "live"
                    if live_share:
                        market_share = live_share
                    if live_date:
                        as_of_date = live_date
                    logger.info(
                        "OpenRouter rankings fetched (%s): %d models, %d market-share entries (as of %s)",
                        source_status, len(models), len(market_share), as_of_date,
                    )
        except Exception as exc:
            logger.warning("OpenRouter live fetch failed (%s) — using cached weekly leaderboard", exc)

        return {
            "source_url": "https://openrouter.ai/rankings",
            "as_of_date": as_of_date,
            "period": "This Week",
            "source_status": source_status,
            "models": models,
            "market_share": market_share,
        }
