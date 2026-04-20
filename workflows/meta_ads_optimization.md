# Meta Ads Optimization -- Med Matrix Agency

## Objective
Autonomously manage Meta (Facebook/Instagram) ad campaigns for the Med Matrix agency. Target practice owners and doctors to book strategy calls. Full autonomy within a daily spend cap.

---

## Required Inputs
- Meta System User token (`META_ACCESS_TOKEN`)
- Ad account ID (`META_AD_ACCOUNT_ID`)
- Daily spend ceiling (`META_DAILY_SPEND_CAP`)
- Target CPL (set per campaign, tracked in Ad Performance sheet)
- Creative assets from Cole (uploaded to Google Drive)

## Tools
- **MCP:** `meta-ads` (ScaleForge, 32 tools for campaign CRUD, insights, uploads)
- `tools/meta_spend_guard.py` -- automated spend ceiling enforcement (n8n, every 30 min)
- `tools/meta_daily_sync.py` -- yesterday's performance data to Ad Performance sheet
- `tools/meta_creative_uploader.py` -- Google Drive to Meta creative upload
- `tools/google_sheets.py` -- Ad Performance and Creative Registry sheet access

---

## Account Structure

Two campaigns only. Do not create additional campaigns without changing this SOP.

```
Testing Campaign (ABO, 10-20% of budget)
  Ad Set per creative concept -- 1 creative per ad set
  Same targeting across all test ad sets
  Purpose: controlled testing of new creatives

Scaling/Winners Campaign (CBO or Advantage+, 80-90% of budget)
  Ad Set 1: Proven winners -- broad targeting
  Ad Set 2: Retargeting -- website visitors, video viewers
  Purpose: scale what works
```

---

## Daily Optimization Loop

Run this sequence every day:

### 1. Morning: Data Sync + Briefing

```bash
python tools/meta_daily_sync.py
```

- Pulls yesterday's campaign/ad-level data from Meta Insights API
- Writes to Ad Performance sheet (Daily tab, Campaign Summary, Creative Summary)
- Generate Telegram briefing with dual attribution (Meta + Hyros numbers)

### 2. Midday: Spend Guard (Automated)

`meta_spend_guard.py` runs via n8n every 30 min during business hours. No manual action.

If spend exceeds `META_DAILY_SPEND_CAP`:
- All active campaigns paused automatically
- Telegram alert sent to Cole
- Campaigns stay paused until Cole manually unpauses or adjusts the cap

### 3. Afternoon: Optimize

**Pause losers:**
- Any ad set with CPL > 2-3x target CPL: pause it
- Any ad set with frequency > 3.0: rotate creative (pause ad, launch replacement)

**Scale winners:**
- Any ad set with CPL < target for 3+ consecutive days: increase budget by 20%
- Never increase more than 20% per change to avoid resetting learning phase
- Maximum 4 budget changes per ad set per hour (Meta hard limit)

**Graduate winners:**
- Move proven creatives from Testing campaign to Scaling/Winners campaign
- Use original Post ID to retain social proof

---

## Weekly Creative Testing

One day per week (recommend Monday), batch-launch new test creatives.

### Process

1. Check Google Drive for new assets from Cole
2. Upload via `meta_creative_uploader.py --register`
3. Create 1-3 new ad sets in Testing campaign:
   - 1 creative per ad set
   - Same targeting, same placement settings
   - ABO with equal daily budget per ad set
   - Isolate ONE variable per test (hook OR image OR CTA)
4. Set campaigns to PAUSED, then activate after verifying setup
5. Let run for 7-14 days before making decisions
6. Document test hypothesis in Creative Registry sheet

### What Counts as a Winner

- CPL at or below target for 3+ consecutive days
- Minimum 50 impressions and statistically meaningful data
- Frequency below 3.0

### What to Kill

- CPL > 2-3x target CPA after 7 days
- Less than 1 conversion per day after learning phase
- Frequency > 3.0 with no sign of improvement

---

## Creative Pipeline

```
Cole drops asset in Google Drive
  └─ Claude detects via Drive MCP
       └─ meta_creative_uploader.py --register
            ├─ Uploads to Meta (image or video)
            ├─ Returns Meta asset hash/ID
            └─ Logs to Creative Registry sheet

Claude creates ad creative
  └─ MCP: create_ad_creative with uploaded asset + copy variations
       └─ Multiple hook/CTA combinations per asset

Claude launches in Testing campaign
  └─ MCP: create_ad_set (ABO, 1 creative)
       └─ create_ad (link creative to ad set)
            └─ Set to PAUSED, then activate
```

---

## Tracking & Attribution

### Dual-Pixel Setup (Agency Landing Pages)
- Meta Pixel: `PageView`, `Lead`, `Schedule` events
- Hyros Pixel: same events, fires to Hyros

### Server-Side Conversion Tracking (N8N)
- GHL pipeline stage change triggers n8n workflow
- N8N fires parallel requests:
  1. Meta Conversions API (CAPI) with hashed lead data + fbclid
  2. Hyros API with same conversion event

### Reporting
- Daily: Ad Performance sheet updated with both Meta and Hyros attribution numbers
- Telegram briefing: reports both, flags discrepancies > 20%
- Weekly: creative performance summary, testing results, scaling recommendations

---

## Guardrails Summary

| Rule | Threshold | Action |
|------|-----------|--------|
| Daily spend ceiling | `META_DAILY_SPEND_CAP` | Auto-pause all, alert Cole |
| CPL for pause | 2-3x target | Auto-pause ad set |
| Frequency ceiling | 3.0 | Rotate creative |
| Budget scaling max | +20% per change | Enforced by agent |
| Budget change rate | 4/hr per ad set | Respect Meta API limit |
| Account budget changes | 10/day | Respect Meta API limit |

---

## Audience Targeting Reference

**Cold (Testing campaign):**
- Job titles: Practice Owner, Medical Director, Physician, DO, MD, NP, PA
- Interests: Functional medicine, integrative medicine, naturopathic medicine, anti-aging
- Behaviors: Small business owners, healthcare professionals
- Location: United States

**Retargeting (Scaling campaign, Phase 2):**
- Agency website visitors (exclude clinic pages)
- Video viewers (25%, 50%, 75%, 95% thresholds)
- Strategy call no-shows

**Lookalike (Phase 3, 10+ clients):**
- Closed client list seed audience
- Strategy call bookers seed audience

---

## Error Handling

- **Meta rate limit hit:** Exponential backoff (handled by MCP). Do not retry manually.
- **Ad rejected by Meta review:** Check copy against ad policies. Do not resubmit same creative. Create a variation that addresses the rejection reason.
- **Spend guard triggers:** All campaigns paused. Do not unpause automatically. Wait for Cole.
- **No data returned from Insights API:** Campaign may be in learning phase. Wait 24 hours before checking again.
- **Creative upload fails:** Check Drive file permissions (must be "anyone with link"). Check file size limits (image < 30MB, video < 4GB).

---

## Lessons Learned

_Update this section as you discover constraints, rate limits, or unexpected behavior._
