# Onboarding Guide

Welcome to the agency automation framework. This guide gets you from zero to running your first tool in under 30 minutes.

## Prerequisites

- **Python 3.11+** -- check with `python3 --version`
- **Git** -- check with `git --version`
- **Claude Code** -- install from https://claude.ai/claude-code (this is your AI copilot for building automations)
- **A password manager** -- 1Password or Bitwarden for receiving shared credentials

## Step 1: Clone and Set Up

```bash
# Clone your copy of the repo
git clone https://github.com/cole509/agency-framework.git
cd agency-framework

# Create a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create your .env from the template
cp .env.example .env
```

## Step 2: Fill In Credentials

Open `.env` in your editor and fill in the values. You'll get these from:

| Credential | Where to Get It |
|------------|----------------|
| `GOOGLE_CREDS_FILE` | Cole will share the service account JSON via 1Password. Save it somewhere safe (NOT in the repo). Set this to the absolute path. |
| `GHL_PRIVATE_INTEGRATION_KEY` | GHL > Settings > Integrations > Private Integrations. Cole will assign your sub-accounts. |
| `GHL_LOCATION_ID` | GHL > Settings > Business Info > Location ID for your assigned sub-account. |
| `META_ACCESS_TOKEN` | Business Manager > Business Settings > System Users. Cole will create a system user for you. |
| `META_AD_ACCOUNT_ID` | Business Manager > Ad Accounts. Format: `act_XXXXXXXXXX` |
| `ANTHROPIC_API_KEY` | console.anthropic.com > API Keys. You'll need your own Anthropic account. |
| `GOOGLE_CREDS_FILE` (sheets) | Same service account JSON. Share any Google Sheets with the service account email address. |

**Important:** Never commit `.env` or credential files. The `.gitignore` already blocks them.

## Step 3: Verify Your Setup

Run these one at a time to verify each integration works:

```bash
# Test Google Sheets (replace with a sheet ID you have access to)
python tools/google_sheets.py read --sheet_id YOUR_SHEET_ID --range "Sheet1!A1:A5"

# Test Meta Ads (dry run -- fetches data but doesn't write anywhere)
python tools/meta_daily_sync.py --dry-run

# Test GHL (requires a real contact ID)
python -c "from tools.ghl_v2 import GHLClient; c = GHLClient(); print('GHL connected')"
```

If any of these fail, check:
1. Is the env var set correctly in `.env`?
2. Is the service account/token valid?
3. Does the account have the right permissions?

## Step 4: Understand the Framework

Read these in order:
1. `CLAUDE.md` -- how the WAT framework works (this is what Claude reads)
2. `BOUNDARIES.md` -- which systems you own vs. which Cole owns
3. `tools/README.md` -- what each tool does
4. `workflows/` -- SOPs for each process
5. `knowledge/` -- reference docs, voice guides, ICPs

## Step 5: Start Building

The typical flow for building a new automation:

1. **Write a workflow** in `workflows/your_workflow.md` describing what you want to happen
2. **Check existing tools** in `tools/` -- odds are the API client you need already exists
3. **Build your tool** if nothing exists -- follow the pattern in `tools/README.md`
4. **Test with `--dry-run`** flags before running anything against production APIs
5. **If it's a service** (runs on a schedule), create a `service.yaml` in its directory

## Using Claude Code

Claude Code reads `CLAUDE.md` automatically and understands the WAT framework. You can:

```
# Ask Claude to build a new tool
"Build a tool that pulls Instagram engagement data and writes it to a Google Sheet"

# Ask Claude to run an existing workflow
"Run the content production workflow for this week's content calendar"

# Ask Claude to debug
"The meta_daily_sync is failing with a 400 error, help me fix it"
```

Claude will read the relevant workflow, use the right tools, and handle errors. That's the whole point of the framework.

## Getting Help

- **Technical questions:** Ask your Claude Code instance -- it has the full context of the framework
- **Credential issues:** Ask Cole via Slack
- **Domain questions (who owns what):** Check `BOUNDARIES.md`
- **System registry (what's running where):** Check the `#system-registry` Slack channel
