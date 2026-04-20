# Workflow: Example — Read and Summarize a Google Sheet

## Objective
Read data from a Google Sheet and produce a summary.

## Required Inputs
- `SPREADSHEET_ID` — the target sheet ID (from the URL)
- `RANGE` — e.g. `Sheet1!A1:D100`

## Steps

1. **Read the sheet data**
   ```
   python tools/google_sheets.py read --sheet_id $SPREADSHEET_ID --range "$RANGE"
   ```

2. **Analyze the output**
   - Inspect columns and row count
   - Identify any missing or malformed values

3. **Summarize findings**
   - Report back to the user with key stats or next steps

## Expected Output
A plain-language summary of the sheet contents, or a transformed dataset written back to the sheet.

## Edge Cases
- If the sheet is empty, report that and ask the user for next steps
- If credentials fail, check that `GOOGLE_CREDS_FILE` in `.env` points to a valid service account JSON with editor access to the sheet
