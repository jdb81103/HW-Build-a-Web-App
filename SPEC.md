# Bear River Gage Explorer — implementation specification

## 1. Product goal

Build a client-side web app that lets a user explore current and recent streamflow at USGS streamgages inside the Bear River basin (HUC 1601), which spans portions of Utah, Idaho, and Wyoming. The primary interaction is a map: the basin is visible, active gages are plotted, and selecting a gage opens a details panel with the latest reading and a one-year daily-flow hydrograph.

The visual direction should be restrained and data-first: white background, dark blue-gray typography, USGS red accents, generous spacing, clear map controls, and accessible contrast. The app should be responsive but optimized for a laptop/desktop map-and-details workflow.

## 2. Required behavior

### Map

- Render a Leaflet map centered on the Bear River basin.
- Load the HUC 1601 basin boundary as GeoJSON from the USGS Watershed Boundary Dataset or an equivalent USGS-hosted boundary service.
- On initial load, query the modern USGS Water Data APIs for monitoring locations in HUC 1601 and keep only stream/river sites with recent continuous streamflow observations.
- Plot each qualifying site as a marker. Do not plot the historical-only sites by default; provide a “Show historical sites” toggle for the larger archive if the API response makes that practical.
- Marker color represents today’s flow versus the normal/median flow for the same calendar date: well below normal, below normal, normal, above normal, and well above normal. If statistics are unavailable, use a neutral gray and explain why in the legend.
- Clicking a marker selects that gage, opens its details panel, and zooms/pans without losing the basin context.
- Support marker keyboard focus, visible focus rings, map zoom controls, and a text list fallback for users who cannot use the map.

### Gage details

Show the selected gage’s:

- site name and USGS site number;
- latitude/longitude and drainage area;
- most recent streamflow in cubic feet per second (cfs), with timestamp and timezone;
- status/freshness label (for example, “updated 8 minutes ago”);
- link to the official USGS monitoring-location page;
- one-year daily mean-flow hydrograph with date, value, units, and a no-data state.

When two gages are selected, show a comparison mode with two synchronized hydrographs. The optional “runoff replay” slider advances both series through a selected spring runoff window and makes the downstream flood-wave relationship easy to see.

### Search and filters

- Search by gage name or site number.
- Filter by state, current-flow category, and “updated within” recency.
- Provide “Fit to basin” and “Reset filters” actions.
- Keep the current selection in the URL query string when practical so a gage can be shared.

### Loading/error states

- Show a compact loading state for boundary, sites, current values, statistics, and hydrograph independently.
- Show a retry action and the affected endpoint when a request fails.
- Never silently substitute stale data for a failed live request; label cached data clearly.

## 3. Data sources and request plan

Use only the modern USGS Water Data APIs at `https://api.waterdata.usgs.gov/`. Do **not** use `waterservices.usgs.gov`; the assignment states that service is being retired during the 2026–27 school year.

Primary sources:

1. Monitoring locations: `https://api.waterdata.usgs.gov/ogcapi/v1/collections/monitoring-locations/items`
2. Continuous values: `https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items`
3. Daily values: `https://api.waterdata.usgs.gov/ogcapi/v1/collections/daily/items`
4. Time-series metadata: `https://api.waterdata.usgs.gov/ogcapi/v1/collections/time-series-metadata/items`
5. Historical normal/statistical comparison, where available: `https://api.waterdata.usgs.gov/statistics/v0/docs`
6. API documentation and schemas: `https://api.waterdata.usgs.gov/ogcapi/v1/openapi?f=html`

The exact query parameters and response property names must be confirmed from the live OpenAPI/queryables documents during implementation. The data layer should isolate those names behind typed adapters so a USGS schema change affects one module instead of the UI.

Suggested adapter functions:

```ts
getBearRiverBoundary(): Promise<GeoJSON.FeatureCollection>
getCandidateGages(): Promise<GageSummary[]>
getLatestFlow(siteNumbers: string[]): Promise<CurrentFlow[]>
getDailyFlow(siteNumber: string, start: string, end: string): Promise<DailyFlow[]>
getNormalForDate(siteNumber: string, date: string): Promise<NormalFlow | null>
```

Request safeguards:

- Use `AbortController` with a 15-second timeout.
- Batch or limit site requests to avoid one request per marker.
- Cache the basin boundary for the session and cache current site results for 5 minutes.
- Cache one-year daily values per site until the user changes the selected site.
- Respect API rate limits and include a small “Data source” attribution footer.

## 4. Recommended stack

- Vite + React + TypeScript
- Leaflet + React-Leaflet for mapping
- Recharts for responsive hydrographs
- `date-fns` for date windows and calendar-day comparisons
- `zod` for runtime validation of external API payloads
- Vitest + Testing Library for data adapters and UI behavior
- Playwright for one end-to-end smoke test

Install with:

```bash
npm install
npm run dev
```

## 5. Suggested project structure

```text
src/
  app/
    App.tsx
    routes.ts
  components/
    BasinMap.tsx
    GageDetails.tsx
    GageList.tsx
    Hydrograph.tsx
    FilterBar.tsx
    StatusMessage.tsx
  data/
    usgsApi.ts
    usgsSchemas.ts
    basinBoundary.ts
    normalFlow.ts
  types/
    water.ts
  styles/
    theme.css
  main.tsx
```

## 6. Acceptance criteria

- On a normal network, the page loads the HUC 1601 boundary and live gage markers without a manual data import.
- Only gages with recent streamflow are visible by default, and the UI states the recency rule.
- Selecting a gage shows all required metadata, a current cfs value, timestamp, official link, and a one-year daily hydrograph.
- Three validation gages can be compared against their official USGS pages for latest flow and drainage area.
- A downloaded year of daily flow for one validation gage produces a mean annual flow that matches the app’s computed mean within documented rounding/treatment of missing values.
- The app works at mobile widths, supports keyboard access to the gage list/details, and provides useful text when map rendering is unavailable.
- No request or import references `waterservices.usgs.gov`.

## 7. Validation checklist

Record three validation sites in `VALIDATION.md` with site number, official URL, app value, official value, drainage area, and date/time checked. For one site, download a full year of daily values from the modern Daily Values API, compute the arithmetic mean after documenting missing-value handling, and compare it with the app’s displayed mean.

## 8. Definition of done

The app is considered complete when the acceptance criteria pass, source attribution is visible, API failures are understandable, the build and tests pass, and `VALIDATION.md` contains evidence for three gages plus the annual-mean comparison.

## Reference links

- USGS Water Data home: https://waterdata.usgs.gov/
- USGS Water Data APIs: https://api.waterdata.usgs.gov/
- Continuous API collection: https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous
- Daily API collection: https://api.waterdata.usgs.gov/ogcapi/v1/collections/daily
- Monitoring Locations API collection: https://api.waterdata.usgs.gov/ogcapi/v1/collections/monitoring-locations
- OpenAPI documentation: https://api.waterdata.usgs.gov/ogcapi/v1/openapi?f=html
