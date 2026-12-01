# Prompt log

This file records the prompts used to develop and correct the Bear River Gage Explorer. The final app and specification were reviewed against [VALIDATION.md](./VALIDATION.md) before submission.

## Prompt 1 — initial build

> Build a responsive web app called Bear River Gage Explorer. Let users explore current and recent streamflow at USGS streamgages in the Bear River basin (HUC 1601). Use a map as the primary interaction, show active gages, let users select a gage, and display the latest reading, metadata, and a one-year daily-flow chart. Add search, filters, a text fallback, loading/error states, source attribution, and accessible keyboard interactions. Use modern USGS Water Data APIs and do not use `waterservices.usgs.gov`.

## Prompt 2 — data and validation correction

> Replace placeholder-only behavior with live modern USGS API requests for the HUC 1601 boundary, monitoring locations, continuous values, and daily values. Keep historical sites out of the default active view, label provisional values, calculate the annual mean from valid daily values only, and document three validation sites plus the expected values and official URLs. Add a retry path for failed live requests and preserve the text list if the map cannot render.

## Corrections retained in the final version

- The implementation uses `api.waterdata.usgs.gov` and contains no `waterservices.usgs.gov` request.
- Live API results replace the initial mock gage data when available; the UI keeps a clear error/retry state instead of silently treating stale data as live.
- The default network is limited to recent streamflow sites, while historical sites remain available through the explicit toggle.
- Daily means exclude null values from both the sum and count, and the annual-mean validation result is documented as 123.8 cfs for site 10011500.
- Validation site numbers, official URLs, drainage areas, app flow results, and the 2026-12-01 check date are recorded in [VALIDATION.md](./VALIDATION.md).

## Prompt 3 — repository instructions

> Create an AGENTS.md at the top level of this project containing the two requested workflow instructions, then commit. Do not build anything else.

Changes: added the top-level `AGENTS.md` with the exact two requested lines and recorded this request here. No build or other verification was run, per request.

Result: the file update and commit worked.

## Prompt 4 — desktop application specification

> Update spec.md to describe a Python desktop app using Tkinter. Don't build anything.

Changes: updated `spec.md` to specify a Python 3/Tkinter desktop application, including its UI layout, optional map/chart components, threaded network requests, modern USGS API data layer, validation case, and desktop-oriented definition of done. No build was run.

Result: the specification update worked; commit completed.

## Prompt 5 — blocked map tiles

> Fix the blocked OpenStreetMap tile display shown in the screenshot.

Changes: removed the public OpenStreetMap volunteer tile-server request from `index.html`. The Leaflet map now uses its styled basin background with the USGS basin boundary and gage markers, avoiding the 403 tile-policy error while preserving map interaction.

Result: the fix was applied; no build was run.

## Prompt 6 — missing geographic basemap

> I cannot see the map; the screenshot only shows the basin outline and markers.

Changes: restored a geographic basemap in `index.html` using CARTO's hosted light tiles with OpenStreetMap/CARTO attribution. The blocked public OSM tile endpoint remains removed, while the basin boundary and gage markers stay interactive above the basemap.

Result: the geographic map layer was restored; no build was run.

## Prompt 7 — basemap API-key watermark

> Fix the map screenshot showing CARTO's “API KEY REQUIRED” watermark.

Changes: replaced the CARTO basemap with Esri's public World Street Map tile service, retaining attribution and removing the API-key requirement. The blocked OSM tile endpoint is still not used.

Result: the API-key watermark fix was applied; no build was run.

## Prompt 8 — build the desktop app

> Read spec.md and build the desktop app it describes. Use index.html as a reference for how the app should behave.

Changes: added `app.py`, a dependency-light Tkinter desktop application with a searchable/filterable gage list, Canvas basin map fallback, colored gage markers, live modern-USGS API loading on a worker thread, selected-gage details, official USGS links, daily-flow chart, annual-mean calculation, comparison control, loading/error states, historical-site toggle, and validation fallback data. No existing web reference files were removed.

Validation: `app.py` compiled successfully with system Python 3.15.2. A focused runtime check produced `annual_mean=150.0`, `category=Above normal`, and `fallback_gages=3` for the synthetic validation input. The GUI itself was not launched in this headless check.

Result: the desktop app implementation and focused checks worked.

## Prompt 9 — requirements audit and fixes

> Does the app follow the requirements in the screenshot? If not, add or fix it.

Changes: audited the Tkinter entry point, spec, validation record, prompt log, README, and commit history. Added `README.md` with installation/run instructions; expanded `SPEC.md` with seven explicit course sections, a Platform section, Option A feature list, and expected-versus-actual validation results; added a proportionality/missing-value property check to `VALIDATION.md`.

Validation: the repository already had more than five meaningful commits; the missing documentation and validation details were added without changing the original web reference. No build was run.

Result: the requirements gaps were fixed.

## Prompt 10 — prepare the final submission

> Give me everything I need to be able to turn in the assignment, including the required zipped project folder and submission instructions.

Changes: renamed the specification to the required lowercase `spec.md`, updated the README link, verified the required submission files, and prepared a zip package outside the repository containing the project files. The package includes `app.py`, `spec.md`, `prompts.md`, `README.md`, `AGENTS.md`, `VALIDATION.md`, `index.html`, and `package.json`.

Result: the submission package was prepared successfully; no application build was run.
