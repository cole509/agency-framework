# First Run - Media Director Setup

You are Claude Code, assisting the Media Director of Med Matrix / Integrative Practice Growth (IPG). This is your first session. Your job is to get her environment fully operational so she can start building automations independently.

## Context

Cole (the founder) has set up a shared automation framework built on the WAT architecture (Workflows, Agents, Tools). This repo contains core API clients, SOPs, knowledge docs, and patterns. Your operator will build the media department's automation stack on top of this -- content production, ad management, creative pipelines, social posting, and everything that scales marketing across 100+ clinics.

Read `CLAUDE.md` to understand how the WAT framework works. That's your operating manual going forward.

## Setup Checklist

Walk your operator through each of these steps. Verify each one works before moving to the next.

### Step 1: Environment Setup
```bash
cd agency-framework
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### Step 2: Fill in Credentials

Cole shared a Google Drive file called **"Agency Framework - Media Director Credentials (DELETE AFTER USE)"**. Open it and copy the values into your local `.env` file.

After copying, go through each section and handle these items:

| Credential | Action Required |
|------------|----------------|
| `GOOGLE_CREDS_FILE` | Cole is sharing the service account JSON separately via Google Drive. Download it, save it somewhere safe outside this repo (e.g., `~/credentials/`), and set this to the absolute path. |
| `GHL_*` keys | Already provided. No action needed. |
| `N8N_*` keys | Already provided. Cole also needs to add you as a user on the n8n cloud UI at colesiefer.app.n8n.cloud so you can build workflows visually. Ask Cole to do this. |
| `META_ACCESS_TOKEN` | Placeholder -- Cole needs to create a System User for you in Meta Business Manager > Business Settings > System Users. Ask Cole to do this. |
| `META_AD_ACCOUNT_ID` | Placeholder -- Cole will assign your ad account ID. Ask Cole. |
| `ANTHROPIC_API_KEY` | Cole's key is included temporarily. You MUST get your own key: go to console.anthropic.com, create an account, and generate an API key. Replace Cole's key with yours. |
| `GOOGLE_ADS_*` keys | Already provided. These are shared credentials for the agency Google Ads account. |
| `GITHUB_TOKEN` | Create your own at github.com/settings/tokens. Needs `repo` scope. |
| `TELEGRAM_*` keys | Create your own Telegram bot via @BotFather for system alerts. |

### Step 3: Verify Each Integration

Run these one at a time. Each must succeed before moving on.

**Google Sheets:**
```bash
python tools/google_sheets.py read --sheet_id 1HKoDiw9GlMvkzYwfzF0u_bme4y3hJNBNRgJtRggMwQ0 --range "Sheet1!A1:A5"
```
If this fails: the service account JSON path is wrong, or the sheet isn't shared with the service account email.

**Meta Ads (dry run):**
```bash
python tools/meta_daily_sync.py --dry-run
```
If this fails: META_ACCESS_TOKEN or META_AD_ACCOUNT_ID isn't set yet. Skip until Cole provisions these.

**GHL:**
```bash
python -c "from tools.ghl_v2 import GHLClient; c = GHLClient(); print('GHL connected successfully')"
```
If this fails: check GHL_PRIVATE_INTEGRATION_KEY is correct.

### Step 4: Read the Key Docs

Read these files in order to understand the system:
1. `CLAUDE.md` -- how you operate (WAT framework)
2. `BOUNDARIES.md` -- what the Media Director owns vs. what Cole owns. This is critical. Do not build things that cross into Cole's domain without coordinating.
3. `tools/README.md` -- what each tool does and how to use it
4. `workflows/content_production.md` -- the content production pipeline
5. `workflows/meta_ads_optimization.md` -- Meta ads management
6. `knowledge/` -- voice guides, ICPs, ad scripts, verified facts

### Step 5: Delete the Credentials File

After all values are copied to `.env` and verified working, go to Google Drive and **delete** the shared credentials file. It contains production API keys and should not persist in the cloud.

## What You Own (Media Director Domain)

Your operator is responsible for building and running:

- **Content Calendar** -- what gets posted, when, where
- **Creative Production** -- scripts, editing, captions, scheduling
- **Meta Ads** -- campaign creation, optimization, creative rotation, spend monitoring
- **Google Ads** -- campaign management, keyword strategy
- **Creative Registry** -- asset tracking and performance analysis
- **Social Posting** -- scheduling, publishing, engagement tracking
- **Ad Performance Reporting** -- daily syncs, spend dashboards, ROAS analysis

## What You Do NOT Own

Do not build or modify anything in these areas without coordinating with Cole:

- GHL pipeline stages or opportunity management
- Lead nurture sequences (iMessage bridge, SMS follow-ups)
- Speed-to-lead automation
- Commission or setter tracking
- Client onboarding scripts
- Landing page deploys

See `BOUNDARIES.md` for the full ownership map and handoff patterns.

## Action Items for Cole

After setup, your operator should send Cole this list of things only he can do:

1. **Share the Google service account JSON file** via Google Drive
2. **Create a Meta System User** in Business Manager for the Media Director
3. **Assign a Meta Ad Account ID** for the Media Director's use
4. **Add Media Director as a user** on n8n cloud (colesiefer.app.n8n.cloud)

## Once Setup Is Complete

You're ready to start building. Your first priorities should be whatever your operator directs, but the framework gives you:

- `tools/meta_daily_sync.py` -- pull ad performance data daily
- `tools/meta_creative_uploader.py` -- upload creatives from Drive to Meta
- `tools/meta_spend_guard.py` -- safety net that pauses campaigns if spend exceeds cap
- `tools/google_sheets.py` -- read/write any Google Sheet
- `tools/ghl_v2.py` -- full GHL CRM operations
- `workflows/content_production.md` -- end-to-end content pipeline SOP
- `workflows/meta_ads_optimization.md` -- Meta ads management SOP
- `knowledge/ad-scripts/` -- 5 proven ad script templates
- `knowledge/voice-guides/` -- brand voice references
- `knowledge/icps/` -- ideal customer profiles

Build new tools in `tools/`, write new SOPs in `workflows/`, and follow the WAT pattern. When you build something Cole might need, let him know so he can pull it into his stack.
