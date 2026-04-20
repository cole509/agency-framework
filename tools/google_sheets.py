"""
Tool: google_sheets.py
Purpose: Read from and write to Google Sheets via service account credentials.

Usage:
    python tools/google_sheets.py read --sheet_id SHEET_ID --range "Sheet1!A1:D10"
    python tools/google_sheets.py write --sheet_id SHEET_ID --range "Sheet1!A1" --data "[[val1, val2]]"

Env:
    GOOGLE_CREDS_FILE  - path to service account JSON
"""

import os
import json
import argparse
from dotenv import load_dotenv
from google.oauth2 import service_account
from googleapiclient.discovery import build

load_dotenv()

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def get_service():
    creds_file = os.getenv("GOOGLE_CREDS_FILE")
    if not creds_file:
        raise ValueError("GOOGLE_CREDS_FILE not set in .env")
    creds = service_account.Credentials.from_service_account_file(creds_file, scopes=SCOPES)
    return build("sheets", "v4", credentials=creds).spreadsheets()


def read_range(sheet_id, range_name):
    service = get_service()
    result = service.values().get(spreadsheetId=sheet_id, range=range_name).execute()
    return result.get("values", [])


def append_rows(sheet_id, sheet_name, rows):
    """Append rows to the end of a sheet (after last row with data)."""
    service = get_service()
    body = {"values": rows}
    result = service.values().append(
        spreadsheetId=sheet_id,
        range=f"{sheet_name}!A1",
        valueInputOption="USER_ENTERED",
        insertDataOption="INSERT_ROWS",
        body=body
    ).execute()
    return result


def write_range(sheet_id, range_name, data, value_input_option="USER_ENTERED"):
    service = get_service()
    body = {"values": data}
    result = service.values().update(
        spreadsheetId=sheet_id,
        range=range_name,
        valueInputOption=value_input_option,
        body=body
    ).execute()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Google Sheets tool")
    parser.add_argument("action", choices=["read", "write"])
    parser.add_argument("--sheet_id", required=True)
    parser.add_argument("--range", required=True)
    parser.add_argument("--data", help="JSON array for write action")
    args = parser.parse_args()

    if args.action == "read":
        rows = read_range(args.sheet_id, args.range)
        print(json.dumps(rows, indent=2))

    elif args.action == "write":
        if not args.data:
            raise ValueError("--data required for write action")
        data = json.loads(args.data)
        result = write_range(args.sheet_id, args.range, data)
        print(json.dumps(result, indent=2))
