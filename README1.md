# Hit Detector

A free, no-API-key Python tool that determines whether a **keyword, product, or article** experienced a real "hit" in public interest after a specific event (TV airing, product launch, article publication, etc.).

It pulls signals from three free public sources, compares **before vs after** the event, and produces a verdict.

---

## Features

- **Exact-time analysis** — pass a precise `datetime` (down to the hour) for the event
- **Configurable baseline** — you decide how many days before/after the event to compare
- **Hourly resolution** when the total window is short (≤ 8 days), daily otherwise — automatic fallback
- **Multi-source aggregation** — Google Trends + Reddit + Hacker News
- **Transparent verdict** — Yes / No / Unclear, with a Low / Medium / High strength rating and per-source evidence
- **No API keys, no paid tiers, no scraping**

---

## Data Sources

| Source | Library / Endpoint | Auth | What it measures |
|---|---|---|---|
| Google Trends | `pytrends` | None | Relative search interest (0–100) — hourly or daily |
| Reddit | `https://www.reddit.com/search.json` | None (User-Agent only) | Post volume + scores |
| Hacker News | Algolia free API | None | Article/post volume + points |

> Twitter/X and TikTok were intentionally excluded — neither has reliable free access in 2026.

---

## Requirements

```
pytrends>=4.9.2
requests>=2.31.0
```

Install:

```bash
pip install -r requirements.txt
```

Python 3.9+ recommended.

---

## Quick Start

```python
from datetime import datetime
from hit_detector import detect_hit, print_report

report = detect_hit(
    keyword     = "ChatGPT",
    event_time  = datetime(2026, 4, 15, 20, 0),  # exact date + time
    before_days = 30,    # baseline window length
    after_days  = 7,     # measurement window length
    geo         = "",    # "" = worldwide, or "US", "TN", "FR", ...
    use_reddit  = True,
    use_hn      = True,
)

print_report(report)
```

Or just run the included example:

```bash
python hit_detector.py
```

---

## Inputs

| Parameter | Type | Default | Description |
|---|---|---|---|
| `keyword` | `str` | — | Product / article / word to track |
| `event_time` | `datetime` | — | Exact date & time of the event (UTC recommended) |
| `before_days` | `int` | `30` | Length of the baseline window before the event |
| `after_days` | `int` | `7` | Length of the measurement window after the event |
| `geo` | `str` | `""` | Country code for Google Trends (`""` = worldwide) |
| `use_reddit` | `bool` | `True` | Include Reddit signals |
| `use_hn` | `bool` | `True` | Include Hacker News signals |

> **Tip for hourly precision:** keep `before_days + after_days ≤ 8` so Google Trends returns hourly buckets. Beyond that, it auto-falls back to daily.

---

## Outputs

The function returns a `HitReport` object containing one `SourceResult` per source.

### Per-source fields

| Field | Meaning |
|---|---|
| `granularity` | `hourly`, `daily`, or `count` |
| `value_at_event` | Search interest at the event timestamp (Trends) or post count in the 1st hour after (Reddit / HN) |
| `peak_after` + `peak_after_time` | Peak value and when it occurred |
| `before_avg` / `after_avg` | Average activity before vs after the event |
| `spike_ratio` | `after_avg / before_avg` |
| `growth_pct` | `(after - before) / before * 100` |
| `trend_direction` | `rising` / `stable` / `declining` inside the after-window |
| `sample_size` | Number of data points considered |
| `raw_notes` | Errors or notes from the source |

### Final verdict

| Field | Possible values |
|---|---|
| `hit_detected` | `Yes` / `No` / `Unclear` |
| `strength` | `Low` / `Medium` / `High` |
| `evidence` | Human-readable list of per-source findings |

---

## Verdict Logic

| Condition | Result |
|---|---|
| Any source ≥ 5x spike, or ≥ 2 sources at ≥ 3x | **Yes — High** |
| 1 source ≥ 3x, or ≥ 2 sources at ≥ 2x | **Yes — Medium** |
| Any source between 1.2x and 2x | **Yes — Low** |
| All sources < 1.2x | **No — Low** |
| No usable data from any source | **Unclear** |

Thresholds live in `classify_hit()` — tweak them if your domain needs different sensitivity.

---

## Example Output

```
================================================================
HIT REPORT — 'ChatGPT'
Event time : 2026-04-15 20:00:00
Window     : 30d before  vs  7d after
================================================================

[Google Trends]  granularity = daily
  interest at event time          = 78.0
  peak after event                = 100.0  @ 2026-04-16 00:00:00
  before avg (per-sample)         = 42.13
  after  avg (per-sample)         = 89.71
  growth                          = +112.9%  (2.13x)
  direction                       = rising
  samples                         = 38

[Reddit]  granularity = count
  posts in 1st hour after event   = 4
  peak after event                = 1247.0  @ 2026-04-16 03:14:22
  before avg (per-day)            = 0.83
  after  avg (per-day)            = 6.43
  growth                          = +674.2%  (7.74x)
  direction                       = stable
  samples                         = 70

[HackerNews]  granularity = count
  posts in 1st hour after event   = 2
  peak after event                = 312.0  @ 2026-04-16T01:22:00Z
  before avg (per-day)            = 0.13
  after  avg (per-day)            = 1.71
  growth                          = +1183.3%  (12.83x)
  direction                       = rising
  samples                         = 16

----------------------------------------------------------------
Hit detected      : Yes
Strength of impact: High
Evidence:
  - Google Trends (daily): 2.13x growth (+112.9%), trend=rising
  - Reddit (count): 7.74x growth (+674.2%), trend=stable
  - HackerNews (count): 12.83x growth (+1183.3%), trend=rising
================================================================
```

---

## Caveats & Limitations

- **Google Trends values are relative**, not absolute view counts. The 0–100 scale is normalized over the requested window. Google doesn't expose raw search volume for free — no provider does.
- **Reddit's public search** caps at 100 results and supports only fixed time presets (`week` / `month` / `year`). For very wide windows the data thins out.
- **Hacker News** is a tech-leaning signal — useful for tech products and articles, less so for entertainment or general consumer products.
- **Rate limits**: pytrends will return HTTP 429 if hammered. The script makes one Trends call per run, so single runs are fine. For batch jobs, add `time.sleep(60)` between keywords.
- **Time zones**: `event_time` should ideally be UTC. Google Trends returns UTC; Reddit's `created_utc` is UTC by definition. Mixing local times will skew the before/after split.
- **Short keywords** (e.g. brand names that overlap with common words) will produce noisy results everywhere. Use specific phrases when possible.

---

## File Layout

```
.
├── hit_detector.py      # main module + CLI example
├── requirements.txt     # pip dependencies
└── README1.md           # this file
```

---

## License

Free to use, modify, and distribute. No warranty.
