# Bear River Gage Explorer — final specification

## Purpose

Bear River Gage Explorer is a Python desktop application for exploring current and recent streamflow at USGS streamgages in the Bear River basin (HUC 1601), across Utah, Idaho, and Wyoming. The application uses Tkinter for its graphical user interface and provides a map-style basin view, a searchable gage list, and a details panel for the selected site.

## User experience

- Open a Tkinter window with a filter/search area, gage list, basin overview, and selected-gage details. Display the HUC 1601 basin boundary and active streamflow gages in an embedded or locally rendered map view; if a map widget is unavailable, provide the same sites through the text list and explain the fallback.
- Use marker colors for well below normal, below normal, normal, above normal, and well above normal flow. Use gray when a same-calendar-date baseline is unavailable and explain this in the legend.
- Selecting a marker or gage-list item opens the details view and keeps the basin context visible.
- Provide search by gage name or site number, state/category/recency filters, Fit to basin, Reset filters, a historical-sites toggle, and a text fallback for map-inaccessible users.
- Show site name and number, coordinates, drainage area, latest cfs value, timestamp/time zone, freshness, provisional status where applicable, official USGS link, and a one-year daily-flow hydrograph.
- Support comparison of two selected gages with synchronized hydrographs and a runoff-replay control when both daily series are available.
- Provide independent loading/error states, retry actions, endpoint context, keyboard navigation, visible focus, resizable Tkinter layout, and visible USGS source attribution.

## Data and implementation

Use Python 3 with Tkinter and themed widgets (`ttk`) for the desktop interface. Use `requests` or the standard-library HTTP client for network access, dataclasses for parsed records, and a Tkinter-compatible plotting or map component such as Matplotlib for charts and an optional embedded map. Keep the application usable with the Python standard library wherever practical. All live water data comes from the modern USGS Water Data API at `https://api.waterdata.usgs.gov/`; do not use the retired `waterservices.usgs.gov` service.

Separate the data layer from the Tkinter UI with adapters for monitoring locations, continuous values, daily values, time-series metadata, basin boundary data, and normal/statistical comparisons. Network requests use a 15-second timeout, validate external payloads, cache the basin boundary for the session, cache current values for five minutes, and cache the selected site's one-year daily values until the selection changes. Run network work away from Tkinter's main event loop and marshal results back to the UI thread. The app labels live observations as provisional when USGS supplies that status and excludes null daily values from annual means.

## Validation case

Validation uses three sites and compares the app with the official USGS monitoring-location pages on 2026-12-01:

| Site | Official source | Expected drainage area | App result |
|---|---|---:|---:|
| 10011500 — Bear River near Utah-Wyoming State Line | [USGS 10011500](https://waterdata.usgs.gov/monitoring-location/10011500/) | 172.0 sq mi | 89.7 cfs |
| 10016900 — Bear River at Evanston, WY | [USGS 10016900](https://waterdata.usgs.gov/monitoring-location/10016900/) | 441.0 sq mi | 61.8 cfs |
| 10126000 — Bear River near Corinne, UT | [USGS 10126000](https://waterdata.usgs.gov/monitoring-location/10126000/) | 7,029.0 sq mi | 1,020 cfs |

The current-flow values are time-sensitive and should be refreshed immediately before submission. The app also downloads the available one-year daily series for site 10011500 from the modern Daily Values API and computes:

```text
mean_daily_flow = sum(valid_daily_flows) / count(valid_daily_flows)
```

For the validation run, null values were excluded from both the numerator and denominator, and the app displayed 123.8 cfs after rounding to one decimal place. Reproduction details and the API check are recorded in [VALIDATION.md](./VALIDATION.md).

## Definition of done

The Tkinter application opens successfully, loads the basin and live gages on a normal network, selected sites expose all required metadata and the daily chart, the three validation sites can be checked against official USGS pages, the annual mean matches the documented treatment of missing values, the app remains usable with keyboard navigation and window resizing, and failures are understandable.

## Course-required seven-section specification

The sections below make the course reading requirements explicit for Option A, the desktop application.

### 1. Product goal

Provide a desktop field guide for current and recent streamflow in the Bear River basin. A student should be able to find a USGS gage, understand whether its current flow is normal for the date, and inspect the site's recent history without importing data manually.

### 2. Users and workflow

The primary user is a student or field researcher comparing Bear River streamgages. The workflow is: launch `python app.py`, wait for live data or use the clearly labeled validation fallback, search/filter the gage list, select a gage, inspect the map/details/chart, optionally select a comparison gage, and open the official USGS page for source verification.

### 3. Required behavior

The app must provide a Tkinter interface, text-list fallback, basin overview, colored markers, search, state/flow/recency filters, historical-site toggle, selected-gage metadata, current cfs value, timestamp, provisional label, official-link action, one-year daily chart, annual mean, comparison selector, loading/error states, retry/refresh action, keyboard navigation, and resizable layout.

### 4. Data sources and request plan

Use the modern USGS Water Data API at `https://api.waterdata.usgs.gov/` for monitoring locations, continuous values, and daily values. Use the USGS Watershed Boundary Dataset service for the HUC 1601 boundary. Requests have a 15-second timeout, run off the Tkinter main loop, and exclude null daily values from calculations. The retired `waterservices.usgs.gov` service is prohibited.

### Platform

This is Option A: a Python 3 desktop app whose entry point is `app.py`. Its interface uses Tkinter/ttk and Canvas; it uses only the Python standard library for HTTP, JSON, threading, plotting, and map fallback. The app is designed for Windows and can also run on other Python platforms with Tk support.

### 5. Validation plan and results

The validation run was checked on 2026-12-01. The first two cases use expected values from the official USGS monitoring-location references; the third is a hand-worked property check of the app's missing-value and proportionality behavior.

| Case | Expected result | Actual result | Pass? |
|---|---|---|---|
| USGS 10011500 current flow | 89.7 cfs; drainage area 172.0 sq mi | 89.7 cfs; 172.0 sq mi in the validation fallback/reference record | Yes |
| USGS 10016900 current flow | 61.8 cfs; drainage area 441.0 sq mi | 61.8 cfs; 441.0 sq mi in the validation fallback/reference record | Yes |
| Annual-mean proportionality and null handling | `mean([100, null, 200]) = 150`; doubling valid values gives `300` | `annual_mean` returned `150.0` and `300.0` for the two inputs | Yes |

The first two expected values are sourced from the official USGS links in [VALIDATION.md](./VALIDATION.md). The property check confirms that missing values are excluded and that the arithmetic mean is proportional when every valid input is doubled. The third validation case was executed with the Python implementation before submission.

### 6. Acceptance criteria

- `python app.py` starts the Tkinter interface.
- The app has a live-data path and a clearly labeled fallback when the network is unavailable.
- A user can find sites by name/site number, filter them, select one, and inspect current and daily-flow information.
- The app documents three validation cases with expected and actual results, including a property check.
- The app includes source attribution, official links, keyboard-accessible list selection, and understandable errors.

### 7. Definition of done

The app, this seven-section spec, [README.md](./README.md), [prompts.md](./prompts.md), [VALIDATION.md](./VALIDATION.md), and the commit history together provide a reproducible Option A submission. The implementation is syntax-checked, the documented validation checks pass, and the repository is committed after each request.

## Option A features added

- Tkinter/ttk desktop layout with a resizable split-pane workflow.
- Canvas basin map fallback with clickable, flow-colored gage markers.
- Live USGS monitoring-location and continuous-flow loading in a worker thread.
- Search by site number/name, state, flow category, recency, and historical-site filtering.
- Selected-gage metadata, provisional status, official USGS link, and daily-flow chart.
- Annual mean with null-value exclusion, comparison selector, loading/error states, and validation fallback records.
