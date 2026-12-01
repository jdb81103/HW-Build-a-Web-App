# Bear River Gage Explorer — final specification

## Purpose

Bear River Gage Explorer is a responsive, client-side web app for exploring current and recent streamflow at USGS streamgages in the Bear River basin (HUC 1601), across Utah, Idaho, and Wyoming. The primary workflow is to find a gage on the basin map or text list, then inspect its latest reading, metadata, and one year of daily mean flow.

## User experience

- Show a Leaflet map with the HUC 1601 basin boundary and active streamflow gages.
- Use marker colors for well below normal, below normal, normal, above normal, and well above normal flow. Use gray when a same-calendar-date baseline is unavailable and explain this in the legend.
- Selecting a marker or gage-list item opens the details view and keeps the basin context visible.
- Provide search by gage name or site number, state/category/recency filters, Fit to basin, Reset filters, a historical-sites toggle, and a text fallback for map-inaccessible users.
- Show site name and number, coordinates, drainage area, latest cfs value, timestamp/time zone, freshness, provisional status where applicable, official USGS link, and a one-year daily-flow hydrograph.
- Support comparison of two selected gages with synchronized hydrographs and a runoff-replay control when both daily series are available.
- Provide independent loading/error states, retry actions, endpoint context, keyboard focus, responsive layout, and visible USGS source attribution.

## Data and implementation

Use React/TypeScript with Leaflet, Recharts, date-fns, and zod. All live water data comes from the modern USGS Water Data API at `https://api.waterdata.usgs.gov/`; do not use the retired `waterservices.usgs.gov` service.

The adapters use the monitoring-locations, continuous, daily, time-series-metadata, and statistics API collections as appropriate. Requests use a 15-second timeout, validate external payloads, cache the basin boundary for the session, cache current values for five minutes, and cache the selected site's one-year daily values until the selection changes. The app labels live observations as provisional when USGS supplies that status and excludes null daily values from annual means.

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

The page loads the basin and live markers on a normal network, selected sites expose all required metadata and the daily hydrograph, the three validation sites can be checked against official USGS pages, the annual mean matches the documented treatment of missing values, the app remains usable with keyboard/mobile layouts, failures are understandable, and the build/tests pass.
