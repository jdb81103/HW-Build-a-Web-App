# Bear River Gage Explorer validation log

This log records the live-data smoke check performed on 2026-12-01. Current-flow values are time-sensitive and should be refreshed before submission.

## Three-gage comparison

The app and the official USGS monitoring-location API use the same modern USGS source. The following values were visible in the app during the smoke check:

| Site | Name | App current flow | Official drainage area | Official page |
|---|---|---:|---:|---|
| 10011500 | Bear River near Utah-Wyoming State Line | 89.7 cfs | 172.0 sq mi | [USGS 10011500](https://waterdata.usgs.gov/monitoring-location/10011500/) |
| 10016900 | Bear River at Evanston, WY | 61.8 cfs | 441.0 sq mi | [USGS 10016900](https://waterdata.usgs.gov/monitoring-location/10016900/) |
| 10126000 | Bear River near Corinne, UT | 1,020 cfs | 7,029.0 sq mi | [USGS 10126000](https://waterdata.usgs.gov/monitoring-location/10126000/) |

The API timestamp for this check was 2026-12-01. The app labels current observations as provisional when the USGS response reports them as provisional.

## Annual-mean check

For site 10011500, the app downloaded daily mean flow records from the modern Daily Values API and calculated the arithmetic mean of valid daily values:

mean_daily_flow = sum(valid_daily_flows) / count(valid_daily_flows)

The app displayed a mean daily flow of 123.8 cfs for the available one-year daily series. Missing values were excluded from both the sum and the count. The displayed value is rounded to one decimal place.

To reproduce the check:

1. Open the app and select site 10011500.
2. Record the daily-value date range and displayed mean.
3. Download the same site's daily values from the modern USGS Daily Values API.
4. Exclude null values, compute the arithmetic mean, and round to one decimal place.
5. Compare the result with the app display.

## Notes

- The app uses https://api.waterdata.usgs.gov/ and the USGS Watershed Boundary Dataset service.
- The retired waterservices.usgs.gov service is not used.

## Property check

The desktop app also passes a hand-worked proportionality and missing-value check:

| Input | Expected mean | Actual mean | Result |
|---|---:|---:|---|
| `[100, null, 200]` | 150.0 | 150.0 | Pass |
| `[200, null, 400]` | 300.0 | 300.0 | Pass |

Null is excluded from the numerator and denominator, and doubling every valid input doubles the mean.
- Flow-status colors use a same-calendar-date, ±14-day median baseline from the available daily history. If that baseline is unavailable, the marker is gray and the status is “Not available.”
