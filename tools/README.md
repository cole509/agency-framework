# Tools

Deterministic Python scripts for API operations. Each tool is self-contained and can be run from the CLI or imported into other scripts.

## Core API Clients

| Tool | Purpose | Key Env Vars |
|------|---------|-------------|
| `ghl_v2.py` | GoHighLevel CRM operations (contacts, appointments, tags, conversations) | `GHL_PRIVATE_INTEGRATION_KEY`, `GHL_LOCATION_ID` |
| `google_sheets.py` | Read/write Google Sheets via service account | `GOOGLE_CREDS_FILE` |
| `meta_creative_uploader.py` | Upload images/videos from Google Drive to Meta Ads | `META_ACCESS_TOKEN`, `META_AD_ACCOUNT_ID` |
| `meta_daily_sync.py` | Pull daily Meta Ads performance into Google Sheets | `META_ACCESS_TOKEN`, `META_AD_ACCOUNT_ID`, `AD_PERFORMANCE_SHEET_ID` |
| `meta_spend_guard.py` | Safety net -- pauses all campaigns if daily spend exceeds cap | `META_ACCESS_TOKEN`, `META_AD_ACCOUNT_ID`, `META_DAILY_SPEND_CAP` |
| `event_logger.py` | Append-only JSONL event logging for agent activity | None (writes to `data/events/`) |
| `db.py` | SQLite conversation state for bot services | None (writes to `.tmp/bridge.db`) |

## Usage Pattern

```python
# Import and use in other scripts
from tools.ghl_v2 import GHLClient

client = GHLClient()
contact = client.get_contact("abc123")
client.add_tags("abc123", ["new-lead", "meta-ad"])
```

```bash
# Or run from CLI
python tools/google_sheets.py read --sheet_id SHEET_ID --range "Sheet1!A1:D10"
python tools/meta_creative_uploader.py --url "https://drive.google.com/..." --type image --name "hero-v1"
python tools/meta_daily_sync.py --date 2026-04-17
python tools/meta_spend_guard.py --dry-run
```

## Adding New Tools

1. Create a new `.py` file in this directory
2. Include a docstring at the top with: Purpose, Usage examples, Required env vars
3. Use `python-dotenv` to load credentials from `.env`
4. Make it runnable from CLI with `argparse` if applicable
5. Update the relevant workflow in `workflows/` to reference your new tool
