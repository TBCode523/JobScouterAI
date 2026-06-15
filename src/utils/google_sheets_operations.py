import gspread
from gspread.utils import rowcol_to_a1, ValueInputOption
import pandas as pd
from google.oauth2.service_account import Credentials

from ..config import GOOGLE_SHEETS_CREDENTIALS_PATH, GOOGLE_SHEETS_SPREADSHEET_ID

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def sheets_configured() -> bool:
    return bool(GOOGLE_SHEETS_CREDENTIALS_PATH and GOOGLE_SHEETS_SPREADSHEET_ID)


def safe_str(val) -> str:
    if val is None:
        return ""
    try:
        if pd.isna(val):
            return ""
    except (TypeError, ValueError):
        pass
    return str(val)


def get_sheet_client() -> gspread.Spreadsheet:
    creds = Credentials.from_service_account_file(GOOGLE_SHEETS_CREDENTIALS_PATH, scopes=SCOPES)
    client = gspread.authorize(creds)
    return client.open_by_key(GOOGLE_SHEETS_SPREADSHEET_ID)


def get_or_create_worksheet(spreadsheet: gspread.Spreadsheet, name: str) -> gspread.Worksheet:
    try:
        return spreadsheet.worksheet(name)
    except gspread.exceptions.WorksheetNotFound:
        return spreadsheet.add_worksheet(title=name, rows=1000, cols=26)


MATCH_COLORS = {
    "High Match":   {"red": 0.718, "green": 0.882, "blue": 0.804},
    "Medium Match": {"red": 1.0,   "green": 0.898, "blue": 0.600},
    "Low Match":    {"red": 0.918, "green": 0.600, "blue": 0.600},
}


def apply_match_coloring(
    spreadsheet: gspread.Spreadsheet,
    worksheet: gspread.Worksheet,
    col_idx: int,
) -> None:
    requests = [
        {
            "addConditionalFormatRule": {
                "rule": {
                    "ranges": [{
                        "sheetId": worksheet.id,
                        "startRowIndex": 1,
                        "startColumnIndex": col_idx,
                        "endColumnIndex": col_idx + 1,
                    }],
                    "booleanRule": {
                        "condition": {
                            "type": "TEXT_EQ",
                            "values": [{"userEnteredValue": label}],
                        },
                        "format": {"backgroundColor": color},
                    },
                },
                "index": i,
            }
        }
        for i, (label, color) in enumerate(MATCH_COLORS.items())
    ]
    spreadsheet.batch_update({"requests": requests})
    print("[Sheets] Match Status colours applied.")


def write_to_sheet(df: pd.DataFrame, worksheet_name: str) -> None:
    if df.empty:
        print("[Sheets] No jobs to write.")
        return
    
    spreadsheet = get_sheet_client()
    sheet = get_or_create_worksheet(spreadsheet, worksheet_name)
    cols = list(df.columns)
    if sheet.get('A1') == [[]]:
        sheet.update([cols] + df.values.tolist())
        end_cell = rowcol_to_a1(1, len(cols))
        sheet.format(f"A1:{end_cell}", {
            "backgroundColor": {"red": 0.216, "green": 0.337, "blue": 0.137},
            "textFormat": {
                "bold": True,
                "foregroundColor": {"red": 1.0, "green": 1.0, "blue": 1.0},
            },
        })
        print("[Sheets] Header row written and bolded.")
    else:
        data_rows = [
            [
                str(row.get(c) or "").split("?")[0] if c == "URL" else safe_str(row.get(c))
                for c in cols
            ]
            for _, row in df.iterrows()
        ]
        sheet.append_rows(data_rows, value_input_option=ValueInputOption.user_entered)

    if "Match Status" in cols:
        apply_match_coloring(spreadsheet, sheet, cols.index("Match Status"))
    print(f"[Sheets] {len(df.values.tolist())} job(s) written to '{worksheet_name}'.")
