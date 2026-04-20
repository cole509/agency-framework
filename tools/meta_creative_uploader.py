#!/usr/bin/env python3
"""
Tool: meta_creative_uploader.py
Purpose: Bridges Google Drive to Meta Ads -- takes a creative asset from a
         Google Drive share URL and uploads it to the Meta Ad Account as an
         ad image or ad video. Optionally logs the asset to the Creative
         Registry Google Sheet for tracking.

Usage:
  python tools/meta_creative_uploader.py --url "https://drive.google.com/file/d/ABC123/view" --type image --name "doctor-hero-v1"
  python tools/meta_creative_uploader.py --file-id ABC123 --type video --name "cole-talking-head-01"
  python tools/meta_creative_uploader.py --url "..." --type image --name "my-asset" --register

Env:
  META_ACCESS_TOKEN         - System User token for Meta Marketing API
  META_AD_ACCOUNT_ID        - e.g. act_XXXXXXXXXX
  CREATIVE_REGISTRY_SHEET_ID - Optional, Google Sheet ID for asset tracking
  GOOGLE_CREDS_FILE         - Service account JSON path (for Sheet writes)
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import httpx
from dotenv import load_dotenv

load_dotenv()

META_API_VERSION = "v24.0"
META_BASE_URL = f"https://graph.facebook.com/{META_API_VERSION}"

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".wmv", ".webm"}


def extract_file_id(url_or_id: str) -> str:
    """Extract Google Drive file ID from a URL or pass through a raw ID."""
    # Pattern: https://drive.google.com/file/d/{FILE_ID}/...
    match = re.search(r"/file/d/([a-zA-Z0-9_-]+)", url_or_id)
    if match:
        return match.group(1)
    # Pattern: https://drive.google.com/open?id={FILE_ID}
    match = re.search(r"[?&]id=([a-zA-Z0-9_-]+)", url_or_id)
    if match:
        return match.group(1)
    # Assume it's already a raw file ID
    return url_or_id.strip()


def make_download_url(file_id: str) -> str:
    """Convert a Google Drive file ID to a direct download URL."""
    return f"https://drive.google.com/uc?export=download&id={file_id}"


def detect_asset_type(name: str) -> Optional[str]:
    """Auto-detect image vs video from filename/extension."""
    ext = Path(name).suffix.lower()
    if ext in IMAGE_EXTENSIONS:
        return "image"
    if ext in VIDEO_EXTENSIONS:
        return "video"
    return None


class MetaCreativeUploader:
    """Uploads creative assets from Google Drive to Meta Ads."""

    def __init__(
        self,
        access_token: str = None,
        ad_account_id: str = None,
    ):
        self.access_token = access_token or os.getenv("META_ACCESS_TOKEN", "")
        self.ad_account_id = ad_account_id or os.getenv("META_AD_ACCOUNT_ID", "")
        if not self.access_token:
            raise ValueError(
                "Missing Meta credentials. Set in .env:\n"
                "  META_ACCESS_TOKEN"
            )
        if not self.ad_account_id:
            raise ValueError(
                "Missing Meta ad account. Set in .env:\n"
                "  META_AD_ACCOUNT_ID"
            )
        # Ensure prefix
        if not self.ad_account_id.startswith("act_"):
            self.ad_account_id = f"act_{self.ad_account_id}"
        self.http = httpx.Client(timeout=120)

    def upload_image(self, download_url: str, name: str) -> dict:
        """Upload an image to Meta Ad Account via URL.

        Returns dict with image hash and metadata.
        """
        url = f"{META_BASE_URL}/{self.ad_account_id}/adimages"
        resp = self.http.post(
            url,
            data={
                "access_token": self.access_token,
                "url": download_url,
                "name": name,
            },
        )
        resp.raise_for_status()
        data = resp.json()

        if "images" in data:
            # Response shape: {"images": {"name": {"hash": "...", ...}}}
            img_data = next(iter(data["images"].values()))
            return {
                "type": "image",
                "hash": img_data.get("hash"),
                "url": img_data.get("url", ""),
                "name": name,
            }
        raise RuntimeError(f"Unexpected Meta API response: {json.dumps(data, indent=2)}")

    def upload_video(self, download_url: str, name: str) -> dict:
        """Upload a video to Meta Ad Account via file_url.

        Returns dict with video ID and metadata.
        """
        url = f"{META_BASE_URL}/{self.ad_account_id}/advideos"
        resp = self.http.post(
            url,
            data={
                "access_token": self.access_token,
                "file_url": download_url,
                "title": name,
            },
        )
        resp.raise_for_status()
        data = resp.json()

        if "id" in data:
            return {
                "type": "video",
                "id": data["id"],
                "name": name,
            }
        raise RuntimeError(f"Unexpected Meta API response: {json.dumps(data, indent=2)}")

    def upload(self, download_url: str, asset_type: str, name: str) -> dict:
        """Upload an asset (image or video) to Meta."""
        if asset_type == "image":
            return self.upload_image(download_url, name)
        elif asset_type == "video":
            return self.upload_video(download_url, name)
        else:
            raise ValueError(f"Unknown asset type: {asset_type}. Use 'image' or 'video'.")


def register_asset(
    asset_name: str,
    asset_type: str,
    meta_asset_id: str,
    drive_url: str,
    sheet_id: str = None,
):
    """Append asset record to the Creative Registry Google Sheet."""
    sheet_id = sheet_id or os.getenv("CREATIVE_REGISTRY_SHEET_ID", "")
    creds_file = os.getenv("GOOGLE_CREDS_FILE", "")

    if not sheet_id:
        print("Warning: CREATIVE_REGISTRY_SHEET_ID not set. Skipping registration.")
        return
    if not creds_file:
        print("Warning: GOOGLE_CREDS_FILE not set. Skipping registration.")
        return

    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
    except ImportError:
        print("Warning: google-api-python-client not installed. Skipping registration.")
        return

    scopes = ["https://www.googleapis.com/auth/spreadsheets"]
    creds = service_account.Credentials.from_service_account_file(creds_file, scopes=scopes)
    service = build("sheets", "v4", credentials=creds).spreadsheets()

    upload_date = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    row = [asset_name, asset_type, meta_asset_id, drive_url, upload_date, "active"]

    service.values().append(
        spreadsheetId=sheet_id,
        range="Active Creatives!A:F",
        valueInputOption="USER_ENTERED",
        insertDataOption="INSERT_ROWS",
        body={"values": [row]},
    ).execute()

    print(f"Registered in Creative Registry: {asset_name}")


def main():
    parser = argparse.ArgumentParser(
        description="Upload Google Drive creative assets to Meta Ads"
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--url", help="Google Drive file URL")
    group.add_argument("--file-id", help="Google Drive file ID")
    parser.add_argument("--type", choices=["image", "video"],
                        help="Asset type (auto-detected from name if omitted)")
    parser.add_argument("--name", required=True,
                        help="Asset name for Meta and registry (e.g. doctor-hero-v1)")
    parser.add_argument("--register", action="store_true",
                        help="Also log the asset to the Creative Registry Google Sheet")
    args = parser.parse_args()

    # Resolve file ID and download URL
    if args.url:
        file_id = extract_file_id(args.url)
        drive_url = args.url
    else:
        file_id = args.file_id
        drive_url = f"https://drive.google.com/file/d/{file_id}/view"

    download_url = make_download_url(file_id)

    # Determine asset type
    asset_type = args.type
    if not asset_type:
        asset_type = detect_asset_type(args.name)
    if not asset_type:
        print("Error: Could not detect asset type from name. Provide --type image or --type video.")
        sys.exit(1)

    print(f"File ID:      {file_id}")
    print(f"Download URL: {download_url}")
    print(f"Asset type:   {asset_type}")
    print(f"Asset name:   {args.name}")
    print()

    # Upload to Meta
    uploader = MetaCreativeUploader()
    try:
        result = uploader.upload(download_url, asset_type, args.name)
    except httpx.HTTPStatusError as e:
        print(f"Meta API error ({e.response.status_code}):")
        try:
            print(json.dumps(e.response.json(), indent=2))
        except Exception:
            print(e.response.text)
        sys.exit(1)

    # Print result
    print("Upload successful!")
    if asset_type == "image":
        meta_id = result["hash"]
        print(f"  Image Hash: {meta_id}")
        if result.get("url"):
            print(f"  CDN URL:    {result['url']}")
    else:
        meta_id = result["id"]
        print(f"  Video ID:   {meta_id}")

    # Register in Creative Registry if requested
    if args.register:
        register_asset(
            asset_name=args.name,
            asset_type=asset_type,
            meta_asset_id=meta_id,
            drive_url=drive_url,
        )

    print(f"\nMeta Asset ID: {meta_id}")


if __name__ == "__main__":
    main()
