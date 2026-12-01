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
