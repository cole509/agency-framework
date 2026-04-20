# Google Ads Daily Operations

## Objective
Autonomous daily optimization of Google Ads campaigns with guardrail enforcement, reporting, and Clarity-informed CRO.

## Schedule
- **Daily (7 AM ET):** Performance pull, guardrail check, search term review, email briefing
- **Monday:** Weekly review (device/schedule/location adjustments, impression share)
- **1st of month:** Monthly rollup, bid strategy evaluation, budget reallocation
- **3x/week (Mon/Wed/Fri):** Clarity behavioral data pull

## Prerequisites
- Google Ads API credentials configured in `.env`
- Clarity API credentials configured in `.env`
- Ad Performance sheet created (`tools/setup_ad_performance.py`)
- Knowledge base read: `knowledge/google-ads-brain.md`

## Daily Loop

### Step 1: Pull & Log Performance
```bash
cd ~/Projects/med-matrix-agency
python tools/google_ads_reporting.py pull_daily --date yesterday --log-sheet
```
- Logs campaign-level data to Ad Performance sheet (Daily tab, Platform = "Google")
- Output: spend, impressions, clicks, CTR, avg CPC, conversions, CPL per campaign

### Step 2: Search Term Review
```bash
python tools/google_ads.py search_terms_report --campaign_id <ID> --days 7
```
- **Add as negative if:** cost > $50 AND 0 conversions in last 30 days
- **Flag for keyword addition if:** 3+ conversions AND cost/conv <= target CPA
- Add negatives:
```bash
python tools/google_ads.py add_negative_keywords --campaign_id <ID> --keywords "term1,term2"
```

### Step 3: Quality Score Check
```bash
python tools/google_ads_reporting.py pull_keywords --date yesterday
```
- QS <= 3: pause or restructure (auto-pause if no improvement after 14 days)
- QS < 5: needs optimization (check ad relevance > expected CTR > landing page experience)
- QS >= 7: healthy, no action needed

### Step 4: Guardrail Evaluation
For each active campaign, check against thresholds from client YAML:
- **3x Kill Rule:** Spend > 3x target CPA with 0 conversions -> pause immediately
- **CPA > 2x target for 3 days:** pause keyword/ad group
- **CPA < 0.7x target for 3 days:** flag for budget increase (requires approval)
- **Budget ceiling:** enforce via `tools/google_ads.py update_budget` (auto-blocked without `--approved`)

### Step 5: Generate Email Briefing
```bash
python tools/google_ads_reporting.py daily_summary
```
- Output feeds into `services/email_briefing/briefing.py`
- Include: spend, clicks, CPA, top campaign, actions taken, recommendations

### Step 6: Clarity Review (Mon/Wed/Fri only)
```bash
python tools/clarity.py summary
```
- Compare scroll depth, rage clicks, dead clicks across landing pages
- If any signal crosses threshold (see brain.md Section 12), flag for CRO

## Weekly Review (Mondays)

### Device Adjustments
- Compare desktop vs mobile CPA over 7 days
- Desktop CPA 50%+ better than mobile: set mobile -20% to -40%
- Mobile CPA better: set mobile +20% to +40%

### Schedule Adjustments
- Review hourly performance
- Time slots with CPA 20%+ better than average: +20% bid modifier
- Poor-performing slots: -30% bid modifier

### Impression Share
- If lost to budget > 20%: flag for budget increase
- If lost to rank > 20%: investigate QS and bid strategy

## Monthly Review (1st of each month)

### Data Archival
- Archive last month's Daily tab to Monthly Archive tab in Ad Performance sheet

### Bid Strategy Evaluation
- Check monthly conversion volume
- < 15 conv/month: stay on Maximize Clicks
- 15-29: eligible for Maximize Conversions
- 30-49: eligible for Target CPA
- 50+: eligible for Target ROAS
- See brain.md Section 1 for full progression rules

### Budget Reallocation
- Apply 70/20/10 rule:
  - 70% to proven performers (stable CPA below target)
  - 20% to promising growth (improving trends)
  - 10% to experiments

## Campaign Launch

Never launch a campaign without QA:
```bash
python tools/google_ads_qa.py --campaign_id <ID> --budget-ceiling <ceiling>
```
All 11 checks must PASS. Campaign stays PAUSED until then.

## Error Handling
- Google Ads API errors: log to `.tmp/google_ads_audit.log`, retry once, alert if persistent
- Rate limits: Google Ads API allows 15,000 operations/day -- unlikely to hit
- Clarity API limit: 10 requests/project/day -- batch calls, pull 3x/week max
- Sheet write failures: log error, continue with remaining operations, retry next cycle

## Tools Reference
| Tool | Purpose |
|------|---------|
| `tools/google_ads.py` | Campaign CRUD, keywords, negatives, budget |
| `tools/google_ads_reporting.py` | GAQL queries, sheet logging, daily summary |
| `tools/clarity.py` | Scroll depth, rage clicks, dead clicks, engagement |
| `tools/google_ads_qa.py` | Pre-launch QA checklist |
| `tools/google_sheets.py` | Sheet read/write (used by reporting tool) |
