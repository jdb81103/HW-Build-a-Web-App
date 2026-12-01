# Bear River Gage Explorer

Option A is a Python desktop application using Tkinter. It explores current and recent USGS streamflow in the Bear River basin (HUC 1601).

## Requirements

- Python 3.10 or newer with Tkinter available.
- Network access for live USGS monitoring-location, continuous-flow, daily-value, and watershed-boundary requests.

The app uses only the Python standard library. No `pip install` step is required.

## Run

From this project folder, run:

```powershell
python app.py
```

The app initially shows a small validation fallback while live data loads. If a live request fails, the status line explains the failure and the fallback remains available; use **Refresh live data** to retry.

## Use

Search by gage name or site number, choose state/flow/recency filters, select a gage from the list or map, and use **Open USGS page** to verify the source. Select **Show historical sites** to include sites without a recent continuous reading. The details panel loads one year of daily values and calculates the arithmetic mean after excluding null values.

## Validation and project records

- [SPEC.md](./SPEC.md) contains the seven required sections, Platform section, Option A feature list, and validation results.
- [VALIDATION.md](./VALIDATION.md) contains the three-gage reference check and annual-mean reproduction procedure.
- [prompts.md](./prompts.md) records each request, change, and result.
- [AGENTS.md](./AGENTS.md) defines the required prompt-log and commit workflow.

The older [index.html](./index.html) remains as the original web-app reference implementation.
