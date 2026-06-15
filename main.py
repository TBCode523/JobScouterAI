from dotenv import load_dotenv
load_dotenv()  # must run before src.config is imported — config reads env vars at import time

from src.config import GOOGLE_SHEETS_SPREADSHEET_ID, OUTPUT_PATH, USE_AI_MATCHING
from src.workflows import AIWorkflow, NoMatchingWorkflow


def run_workflow():
    if len(GOOGLE_SHEETS_SPREADSHEET_ID) == 0:
        print('Google Sheets is not connected. Check the output folder for results.')
    if USE_AI_MATCHING:
        AIWorkflow().start()
    else:
        NoMatchingWorkflow().start()


if __name__ == "__main__":
    OUTPUT_PATH.mkdir(parents=True, exist_ok=True)
    run_workflow()
