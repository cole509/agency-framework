#!/usr/bin/env python3
"""
Tool: meta_daily_sync.py
Purpose: Pull daily Meta Ads performance data and write to the Ad Performance Google Sheet.

Usage:
    python tools/meta_daily_sync.py                      # Sync yesterday's data
    python tools/meta_daily_sync.py --date 2026-04-17    # Sync specific date
    python tools/meta_daily_sync.py --dry-run             # Fetch and display, don't write

Env:
    META_ACCESS_TOKEN      - Meta System User token
    META_AD_ACCOUNT_ID     - e.g. act_XXXXXXXXXX
    AD_PERFORMANCE_SHEET_ID - Google Sheet ID for Ad Performance
    GOOGLE_CREDS_FILE      - path to service account JSON
"""

import argparse
import json
import os
import sys
from datetime import datetime, timedelta
from typing import Optional

import httpx
from dotenv import load_dotenv

load_dotenv()

from google_sheets import append_rows, read_range, write_range, get_service

META_API_VERSION = "v24.0"
META_BASE_URL = f"https://graph.facebook.com/{META_API_VERSION}"


# ---------------------------------------------------------------------------
# Meta API helpers
# ---------------------------------------------------------------------------

def _meta_get(endpoint: str, params: dict) -> dict:
    """Make a GET request to the Meta Graph API."""
    token = os.getenv("META_ACCESS_TOKEN")
    if not token:
        raise ValueError("META_ACCESS_TOKEN not set in .env")
    params["access_token"] = token
    url = f"{META_BASE_URL}/{endpoint}"
    resp = httpx.get(url, params=params, timeout=60)
    resp.raise_for_status()
    return resp.json()


def _extract_action_value(actions: list, action_type: str) -> int:
    """Extract a specific action count from Meta's actions array."""
    if not actions:
        return 0
    for action in actions:
        if action.get("action_type") == action_type:
            return int(action.get("value", 0))
    return 0


def _extract_cost_per_action(cost_per_action_type: list, action_type: str) -> Optional[float]:
    """Extract cost per action for a specific type."""
    if not cost_per_action_type:
        return None
    for entry in cost_per_action_type:
        if entry.get("action_type") == action_type:
            return float(entry.get("value", 0))
    return None


# ---------------------------------------------------------------------------
# Fetch campaign-level insights
# ---------------------------------------------------------------------------

def fetch_campaign_insights(ad_account_id: str, date_str: str) -> list[dict]:
    """Pull campaign-level performance for a single day."""
    params = {
        "fields": ",".join([
            "campaign_name", "campaign_id",
            "spend", "impressions", "reach", "clicks",
            "ctr", "cpc",
            "actions", "cost_per_action_type",
            "frequency",
        ]),
        "level": "campaign",
        "time_range": json.dumps({"since": date_str, "until": date_str}),
        "filtering": json.dumps([{
            "field": "spend",
            "operator": "GREATER_THAN",
            "value": "0",
        }]),
    }
    data = _meta_get(f"{ad_account_id}/insights", params)
    return data.get("data", [])


# ---------------------------------------------------------------------------
# Fetch ad-level insights
# ---------------------------------------------------------------------------

def fetch_ad_insights(ad_account_id: str, date_str: str) -> list[dict]:
    """Pull ad-level performance for a single day."""
    params = {
        "fields": ",".join([
            "ad_name", "ad_id", "adset_name",
            "spend", "impressions", "clicks",
            "ctr",
            "actions", "cost_per_action_type",
        ]),
        "level": "ad",
        "time_range": json.dumps({"since": date_str, "until": date_str}),
        "filtering": json.dumps([{
            "field": "spend",
            "operator": "GREATER_THAN",
            "value": "0",
        }]),
    }
    data = _meta_get(f"{ad_account_id}/insights", params)
    return data.get("data", [])


# ---------------------------------------------------------------------------
# Build sheet rows
# ---------------------------------------------------------------------------

def build_daily_rows(date_str: str, campaigns: list[dict]) -> list[list]:
    """Build rows for the Daily tab from campaign insights."""
    rows = []
    for c in campaigns:
        spend = float(c.get("spend", 0))
        leads = _extract_action_value(c.get("actions"), "lead")
        cpl = round(spend / leads, 2) if leads > 0 else "N/A"
        conversions = _extract_action_value(c.get("actions"), "offsite_conversion.fb_pixel_purchase")
        # ROAS: purchase value / spend (if available)
        purchase_value = _extract_action_value(c.get("actions"), "omni_purchase")
        roas = round(purchase_value / spend, 2) if spend > 0 and purchase_value > 0 else "N/A"

        rows.append([
            date_str,
            c.get("campaign_name", ""),
            round(spend, 2),
            int(c.get("impressions", 0)),
            int(c.get("reach", 0)),
            int(c.get("clicks", 0)),
            c.get("ctr", "0"),
            c.get("cpc", "0"),
            leads,
            cpl,
            conversions,
            roas,
            c.get("frequency", "0"),
        ])
    return rows


def build_creative_rows(date_str: str, ads: list[dict]) -> list[list]:
    """Build rows for the Creative Summary tab from ad insights."""
    rows = []
    for ad in ads:
        spend = float(ad.get("spend", 0))
        leads = _extract_action_value(ad.get("actions"), "lead")
        cpl = round(spend / leads, 2) if leads > 0 else "N/A"

        rows.append([
            date_str,
            ad.get("ad_name", ""),
            ad.get("adset_name", ""),
            round(spend, 2),
            int(ad.get("impressions", 0)),
            int(ad.get("clicks", 0)),
            ad.get("ctr", "0"),
            leads,
            cpl,
        ])
    return rows


# ---------------------------------------------------------------------------
# Sheet tab management
# ---------------------------------------------------------------------------

def _ensure_tab_exists(sheet_id: str, tab_name: str):
    """Create a tab if it doesn't already exist."""
    service = get_service()
    meta = service.get(spreadsheetId=sheet_id).execute()
    existing = [s["properties"]["title"] for s in meta.get("sheets", [])]
    if tab_name not in existing:
        body = {
            "requests": [{
                "addSheet": {
                    "properties": {"title": tab_name}
                }
            }]
        }
        service.batchUpdate(spreadsheetId=sheet_id, body=body).execute()
        print(f"  Created tab: {tab_name}")


def _write_headers_if_empty(sheet_id: str, tab_name: str, headers: list[str]):
    """Write header row if the tab is empty."""
    existing = read_range(sheet_id, f"{tab_name}!A1:A2")
    if not existing:
        write_range(sheet_id, f"{tab_name}!A1", [headers])


# ---------------------------------------------------------------------------
# Sync logic
# ---------------------------------------------------------------------------

DAILY_HEADERS = [
    "Date", "Campaign", "Spend", "Impressions", "Reach", "Clicks",
    "CTR", "CPC", "Leads", "CPL", "Conversions", "ROAS", "Frequency",
]

CREATIVE_HEADERS = [
    "Date", "Ad Name", "Ad Set", "Spend", "Impressions", "Clicks",
    "CTR", "Leads", "CPL",
]

SUMMARY_HEADERS = [
    "Campaign", "Total Spend", "Total Impressions", "Total Reach",
    "Total Clicks", "Avg CTR", "Avg CPC", "Total Leads", "Avg CPL",
]


def sync(date_str: str, dry_run: bool = False) -> dict:
    """
    Main sync entry point.
    Returns a summary dict for use by other tools (daily briefing agent).
    """
    ad_account_id = os.getenv("META_AD_ACCOUNT_ID")
    sheet_id = os.getenv("AD_PERFORMANCE_SHEET_ID")

    if not ad_account_id:
        raise ValueError("META_AD_ACCOUNT_ID not set in .env")
    if not sheet_id and not dry_run:
        raise ValueError("AD_PERFORMANCE_SHEET_ID not set in .env")

    print(f"Fetching Meta Ads data for {date_str}...")

    # 1. Campaign-level insights
    campaigns = fetch_campaign_insights(ad_account_id, date_str)
    daily_rows = build_daily_rows(date_str, campaigns)
    print(f"  Campaigns: {len(campaigns)}")

    # 2. Ad-level insights
    ads = fetch_ad_insights(ad_account_id, date_str)
    creative_rows = build_creative_rows(date_str, ads)
    print(f"  Ads: {len(ads)}")

    # Build summary
    total_spend = sum(float(c.get("spend", 0)) for c in campaigns)
    total_leads = sum(_extract_action_value(c.get("actions"), "lead") for c in campaigns)
    total_clicks = sum(int(c.get("clicks", 0)) for c in campaigns)
    total_impressions = sum(int(c.get("impressions", 0)) for c in campaigns)
    avg_cpl = round(total_spend / total_leads, 2) if total_leads > 0 else None

    summary = {
        "date": date_str,
        "campaigns": len(campaigns),
        "ads": len(ads),
        "total_spend": round(total_spend, 2),
        "total_impressions": total_impressions,
        "total_clicks": total_clicks,
        "total_leads": total_leads,
        "avg_cpl": avg_cpl,
    }

    # Print summary
    print(f"\n--- Meta Ads Summary ({date_str}) ---")
    print(f"  Spend:       ${total_spend:,.2f}")
    print(f"  Impressions: {total_impressions:,}")
    print(f"  Clicks:      {total_clicks:,}")
    print(f"  Leads:       {total_leads}")
    print(f"  CPL:         {'${:,.2f}'.format(avg_cpl) if avg_cpl else 'N/A'}")

    if dry_run:
        print("\n[DRY RUN] Skipping sheet writes.")
        if daily_rows:
            print("\nDaily rows:")
            for row in daily_rows:
                print(f"  {row}")
        if creative_rows:
            print("\nCreative rows:")
            for row in creative_rows:
                print(f"  {row}")
        return summary

    # 3. Write to Daily tab
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    daily_tab = f"Daily {dt.strftime('%Y-%m')}"
    _ensure_tab_exists(sheet_id, daily_tab)
    _write_headers_if_empty(sheet_id, daily_tab, DAILY_HEADERS)
    if daily_rows:
        append_rows(sheet_id, daily_tab, daily_rows)
        print(f"  Wrote {len(daily_rows)} rows to '{daily_tab}'")

    # 4. Update Campaign Summary tab
    _ensure_tab_exists(sheet_id, "Campaign Summary")
    _write_headers_if_empty(sheet_id, "Campaign Summary", SUMMARY_HEADERS)
    _update_campaign_summary(sheet_id, campaigns)
    print(f"  Updated 'Campaign Summary'")

    # 5. Update Creative Summary tab
    _ensure_tab_exists(sheet_id, "Creative Summary")
    _write_headers_if_empty(sheet_id, "Creative Summary", CREATIVE_HEADERS)
    if creative_rows:
        append_rows(sheet_id, "Creative Summary", creative_rows)
        print(f"  Wrote {len(creative_rows)} rows to 'Creative Summary'")

    print("\nSync complete.")
    return summary


def _update_campaign_summary(sheet_id: str, campaigns: list[dict]):
    """
    Rebuild Campaign Summary tab with cumulative data.
    Reads existing rows, merges with today's data, and overwrites.
    """
    existing = read_range(sheet_id, "Campaign Summary!A2:I1000")
    # Build lookup of existing cumulative data by campaign name
    cumulative = {}
    for row in existing:
        if len(row) < 9:
            row.extend(["0"] * (9 - len(row)))
        name = row[0]
        cumulative[name] = {
            "spend": float(row[1] or 0),
            "impressions": int(row[2] or 0),
            "reach": int(row[3] or 0),
            "clicks": int(row[4] or 0),
            "ctr_sum": float(row[5] or 0),
            "cpc_sum": float(row[6] or 0),
            "leads": int(row[7] or 0),
            "days": 1,  # Will be recalculated
        }

    # Add today's data
    for c in campaigns:
        name = c.get("campaign_name", "")
        spend = float(c.get("spend", 0))
        impressions = int(c.get("impressions", 0))
        reach = int(c.get("reach", 0))
        clicks = int(c.get("clicks", 0))
        ctr = float(c.get("ctr", 0))
        cpc = float(c.get("cpc", 0))
        leads = _extract_action_value(c.get("actions"), "lead")

        if name in cumulative:
            cum = cumulative[name]
            cum["spend"] += spend
            cum["impressions"] += impressions
            cum["reach"] += reach
            cum["clicks"] += clicks
            cum["leads"] += leads
            cum["days"] += 1
        else:
            cumulative[name] = {
                "spend": spend,
                "impressions": impressions,
                "reach": reach,
                "clicks": clicks,
                "ctr_sum": ctr,
                "cpc_sum": cpc,
                "leads": leads,
                "days": 1,
            }

    # Build output rows
    summary_rows = []
    for name, d in sorted(cumulative.items()):
        avg_ctr = round(d["clicks"] / d["impressions"] * 100, 2) if d["impressions"] > 0 else 0
        avg_cpc = round(d["spend"] / d["clicks"], 2) if d["clicks"] > 0 else 0
        avg_cpl = round(d["spend"] / d["leads"], 2) if d["leads"] > 0 else "N/A"
        summary_rows.append([
            name,
            round(d["spend"], 2),
            d["impressions"],
            d["reach"],
            d["clicks"],
            avg_ctr,
            avg_cpc,
            d["leads"],
            avg_cpl,
        ])

    if summary_rows:
        write_range(sheet_id, "Campaign Summary!A2", summary_rows)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _resolve_date(date_str: Optional[str]) -> str:
    """Resolve date argument to YYYY-MM-DD string. Defaults to yesterday."""
    if not date_str:
        return (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    if date_str == "yesterday":
        return (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    if date_str == "today":
        return datetime.now().strftime("%Y-%m-%d")
    return date_str


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Meta Ads daily sync to Google Sheets")
    parser.add_argument("--date", default=None, help="Date to sync (YYYY-MM-DD, 'yesterday', 'today'). Default: yesterday")
    parser.add_argument("--dry-run", action="store_true", help="Fetch and display data without writing to sheet")
    args = parser.parse_args()

    date = _resolve_date(args.date)
    result = sync(date, dry_run=args.dry_run)
    print(f"\nReturn value: {json.dumps(result, indent=2)}")
