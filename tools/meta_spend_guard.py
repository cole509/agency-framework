#!/usr/bin/env python3
"""
Tool: Meta Spend Guard
Purpose: Monitor daily Meta ad spend and pause all campaigns if the daily cap is exceeded.
         Safety net designed to run every 30 minutes via n8n cron.

Usage:
  python tools/meta_spend_guard.py              # Run check, pause if over cap
  python tools/meta_spend_guard.py --dry-run    # Check spend but don't pause anything

Env:
  META_ACCESS_TOKEN     - Meta System User token
  META_AD_ACCOUNT_ID    - Ad account ID (e.g. act_XXXXXXXXXX)
  META_DAILY_SPEND_CAP  - Daily ceiling in dollars (e.g. "100")
  TELEGRAM_BOT_TOKEN    - Telegram bot token for alerts
  TELEGRAM_CHAT_ID      - Telegram chat ID for alerts
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone

import httpx
from dotenv import load_dotenv

load_dotenv()

GRAPH_API = "https://graph.facebook.com/v24.0"
TELEGRAM_API = "https://api.telegram.org"


def _env(key: str) -> str:
    """Get a required env var or exit."""
    val = os.getenv(key, "")
    if not val:
        print(f"ERROR: Missing required env var: {key}")
        sys.exit(1)
    return val


def get_today_spend(client: httpx.Client, account_id: str, token: str) -> float:
    """Fetch today's account-level spend from Meta Marketing API."""
    url = f"{GRAPH_API}/{account_id}/insights"
    params = {
        "fields": "spend",
        "date_preset": "today",
        "level": "account",
        "access_token": token,
    }
    resp = client.get(url, params=params)
    resp.raise_for_status()
    data = resp.json().get("data", [])
    if not data:
        return 0.0
    return float(data[0].get("spend", "0"))


def get_active_campaigns(
    client: httpx.Client, account_id: str, token: str
) -> list[dict]:
    """Fetch all active campaigns for the ad account."""
    url = f"{GRAPH_API}/{account_id}/campaigns"
    filtering = json.dumps(
        [{"field": "status", "operator": "EQUAL", "value": "ACTIVE"}]
    )
    params = {
        "fields": "id,name,status",
        "filtering": filtering,
        "access_token": token,
    }
    resp = client.get(url, params=params)
    resp.raise_for_status()
    return resp.json().get("data", [])


def pause_campaign(
    client: httpx.Client, campaign_id: str, token: str
) -> dict:
    """Pause a single campaign."""
    url = f"{GRAPH_API}/{campaign_id}"
    resp = client.post(url, data={"status": "PAUSED", "access_token": token})
    resp.raise_for_status()
    return resp.json()


def send_telegram_alert(
    client: httpx.Client, bot_token: str, chat_id: str, message: str
):
    """Send an alert message via Telegram bot."""
    url = f"{TELEGRAM_API}/bot{bot_token}/sendMessage"
    resp = client.post(url, json={"chat_id": chat_id, "text": message, "parse_mode": "HTML"})
    resp.raise_for_status()
    return resp.json()


def run(dry_run: bool = False):
    """Main check: fetch spend, compare to cap, pause if over."""
    token = _env("META_ACCESS_TOKEN")
    account_id = _env("META_AD_ACCOUNT_ID")
    cap = float(_env("META_DAILY_SPEND_CAP"))
    telegram_token = _env("TELEGRAM_BOT_TOKEN")
    telegram_chat = _env("TELEGRAM_CHAT_ID")

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    with httpx.Client(timeout=30) as client:
        # 1. Get today's spend
        spend = get_today_spend(client, account_id, token)
        pct = (spend / cap * 100) if cap > 0 else 0
        print(f"[{now}] Today's spend: ${spend:.2f} / ${cap:.2f} cap ({pct:.1f}%)")

        # 2. Check if over cap
        if spend <= cap:
            print("Spend is within budget. No action needed.")
            return

        # 3. Over cap -- get active campaigns
        print(f"OVER CAP by ${spend - cap:.2f}. Fetching active campaigns...")
        campaigns = get_active_campaigns(client, account_id, token)

        if not campaigns:
            print("No active campaigns found to pause.")
        else:
            print(f"Found {len(campaigns)} active campaign(s).")

        # 4. Pause each campaign
        paused_names = []
        for campaign in campaigns:
            cid = campaign["id"]
            cname = campaign.get("name", cid)
            if dry_run:
                print(f"  [DRY RUN] Would pause: {cname} ({cid})")
                paused_names.append(cname)
            else:
                pause_campaign(client, cid, token)
                print(f"  PAUSED: {cname} ({cid})")
                paused_names.append(cname)

        # 5. Send Telegram alert
        mode = "[DRY RUN] " if dry_run else ""
        campaign_list = "\n".join(f"  - {n}" for n in paused_names) if paused_names else "  (none active)"
        alert = (
            f"<b>{mode}Meta Spend Guard Alert</b>\n\n"
            f"Daily spend <b>${spend:.2f}</b> exceeded cap of <b>${cap:.2f}</b>\n"
            f"Overage: ${spend - cap:.2f}\n\n"
            f"Campaigns paused:\n{campaign_list}\n\n"
            f"Manual review required to unpause.\n"
            f"Time: {now}"
        )

        if dry_run:
            print(f"\n[DRY RUN] Would send Telegram alert:\n{alert}")
        else:
            send_telegram_alert(client, telegram_token, telegram_chat, alert)
            print("Telegram alert sent.")


def main():
    parser = argparse.ArgumentParser(
        description="Monitor Meta ad spend and pause campaigns if daily cap is exceeded."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Check spend but don't pause anything or send alerts.",
    )
    args = parser.parse_args()

    try:
        run(dry_run=args.dry_run)
    except httpx.HTTPStatusError as e:
        print(f"HTTP error: {e.response.status_code} - {e.response.text}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
