# DECISIONS.md - Data Visualization Project 17

Instructor reply: none. Rule: the manual is official; anything it does not specify is my own
decision, logged here with the reason. Read this file before the viva.

| # | Decision | Options considered | Chosen | Why | Date |
|---|---|---|---|---|---|
| 1 | Random seed (if data is generated) | | | | |
| 2 | Data source (synthetic fixed-seed, adapted open data, other) | | | | |
| 3 | Columns of the call log | | | | |
| 4 | Number of wards and stations; city and coordinates | | | | |
| 5 | Socioeconomic classification of wards | | | | |
| 6 | Missing severity method | | | | |
| 7 | Outlier method | | | | |
| 8 | Normalization method for dispatch times | | | | |
| 9 | Ward heatmap: second axis | | | | |
| 10 | Emergency resource variables for scatter plots | | | | |
| 11 | Map function and style (Mapbox vs MapLibre naming, no-token style) | | | | |
| 12 | Seasonality / calendar / decomposition included? | | | | |
| 13 | Extra static plots: correlation heatmap, violin, parallel/pair | | | | |
| 14 | Dashboard framework (Dash, Streamlit or Panel) | | | | |
| 15 | Unit availability data source | | | | |
| 16 | Meaning of "live" gauges | | | | |
| 17 | Station distance definition | | | | |
| 18 | ANOVA / correlation tests included? | | | | |
| 19 | Dashboard as .py and analysis as .ipynb? | | | | |

## Part 1: raw synthetic data defaults (2026-11-29)

- Use synthetic emergency fire call data with NumPy seed `251035042` so the source is repeatable and contains no real incident records.
- Initial Part 1 volume: 6,000 distinct calls plus four exact duplicates; **superseded by Part 1b**, which sets 7,000 distinct calls plus four duplicates (7,004 raw rows) for the expanded two-city dataset.
- Initial Part 1 geography: ten Dhaka wards and six stations; **superseded by Part 1b**, which adds three Narayanganj wards and two stations, for 13 wards and eight stations total.
- Assign Gulshan and Dhanmondi High; Mirpur, Uttara, Mohammadpur, and Badda Middle; and Lalbagh, Demra, Kamrangirchar, and Korail Low, keeping the four requested low-income areas together.
- Use a relative synthetic population-density index from 3.5 to 10.0 rather than claiming unsupported official people-per-square-kilometer measurements.
- Allocate more calls to denser and Low-class areas using density and class weights to make the requested synthetic call-volume disparity observable.
- Weight February-April call dates by 1.35 and June-September by 0.72; reduce approximate 2023-2025 Ramadan/Eid-window weights by 0.55 to encode the requested seasonal patterns.
- Assign stations probabilistically by straight-line distance, with a broader assignment distance scale for Low-class wards, so the synthetic data can demonstrate coverage disparities without claiming real dispatch routing.
- Include `station_distance_km` as a derived straight-line incident-to-assigned-station distance because the later required response-time regression needs a distance field.
- Model travel time as 4 minutes plus 2.4 minutes per kilometer, with rush-hour, monsoon, density, and 6.8-minute-standard-deviation noise to keep the simulated distance relationship moderate; model night dispatch with a 2.8-minute delay increment.
- Make garment factory and slum/bosti calls more likely to have High/Critical severity; derive units, personnel, water tanks, and unit type from synthetic incident/severity rules for illustrative resource analysis.
- Simulate `unit_available` as a Boolean call-time value from station fleet size and units sent because no live availability feed is provided.
- Initial Part 1 injection counts: 480 missing severities and 180 extreme dispatch delays; **superseded by Part 1b**, which scales these to 560 and 210 for 7,000 base calls while retaining four duplicates and five invalid timestamps.
- Keep Stage 1 outputs raw: do not clean, normalize, or generate plots during this data-generation part.

## Part 1b: Narayanganj expansion defaults (2026-11-29)

- Keep seed `251035042` so the extended generator remains deterministic and aligned with Part 1.
- Label incidents, wards, and stations with `city` values `Dhaka` or `Narayanganj` so neighboring-city records remain distinguishable.
- Use approximate representative coordinates for Narayanganj Sadar, Siddhirganj, Fatullah, Narayanganj station, and Siddhirganj station because no official boundary or station dataset was supplied.
- Set Narayanganj ward density indices to 6.5 for Narayanganj Sadar, 9.6 for dense low-income industrial Siddhirganj, and 7.2 for Fatullah to match the existing relative synthetic scale.
- Give Narayanganj station a fleet size of 6 and Siddhirganj station a fleet size of 5 as illustrative values because official fleet sizes were not provided.
- Generate 7,000 distinct calls and retain four exact duplicate rows, producing 7,004 total rows while remaining near the requested volume.
- Add textile/dyeing factory and chemical/warehouse incidents, boosting their sampling weights in Siddhirganj and Fatullah so the industrial wards have visible representation.
- Assign those two incident types in Siddhirganj and Fatullah severity probabilities of 4% Low, 14% Medium, 44% High, and 38% Critical to represent the requested higher-severity industrial risk.
- Apply the existing distance-weighted station assignment across cities, allowing an out-of-city station only when it is the nearest station; this keeps most incidents local and permits nearer Postogola/Demra coverage at the boundary.
- Use neutral `BD-FIRE-` call IDs instead of `DHK-FIRE-` so Narayanganj records are not mislabeled as Dhaka calls.
- Retain the existing seasonal, rush-hour, monsoon, night-dispatch, density, and distance coefficients so the requested Part 1 patterns remain comparable.
- Scale injected missing severities and dispatch outliers to 560 (8%) and 210 (3%) of 7,000 base calls, and retain four duplicates and five invalid timestamps for known, comparable cleaning cases.

## Part 2: Stage 1 cleaning and EDA defaults (2026-11-29)

- Parse timestamps with pandas `errors="coerce"` and drop resulting `NaT` rows before deriving calendar fields so malformed date strings cannot silently enter time-based summaries.
- Store `weekday` as the full English weekday name because it is directly interpretable in EDA tables.
- Impute from the incident-type mode; if tied, use pandas' first sorted mode, and if an incident type has no observed severity, use the overall mode so no severity remains missing.
- Compare severity counts and proportions immediately before and after imputation on the deduplicated, timestamp-valid rows so the table isolates the imputation effect.
- Compute station-specific IQR fences from the rows reaching step 4 using pandas' linear quartiles; remove values strictly outside the fences and retain values exactly on a fence for a reproducible inclusive boundary.
- Identify the 210 known injected dispatch outliers by their generator-recorded 45-120 minute range so IQR removals can be separated from additional genuine rows removed.
- Min-max normalize dispatch delay using the post-IQR minimum and maximum; if all retained values are identical, set the normalized values to zero to avoid division by zero.
- Compare stored station distances against the existing Haversine helper with the requested 0.01 km tolerance and never reassign stations, preserving the generator's routing.
- Report the ten most frequent incident types (or all types if fewer) to keep the text EDA concise while including all requested summary categories.
- Count missing values from the raw input and final cleaned output; report malformed timestamps separately because they are invalid strings, not missing CSV values.

## Part 3: Stage 2 static visualization defaults (2026-11-29)

- Aggregate the ward heatmap by calendar month across all three years, because its twelve columns represent Jan-Dec rather than separate month-year combinations.
- Sort heatmap rows by city and then ward, label each row with both, and separate the city groups visually so all 13 wards remain identifiable.
- Order station box plots by ascending median response time to make station comparisons easier to scan; retain a zero-based minute axis and display fliers.
- Use viridis for the sequential incident-count heatmap, Okabe-Ito colors for categorical series, and colorblind-safe PuOr centered at zero for the diverging correlation matrix.
- Keep severity hues in Low, Medium, High, Critical order and use the same severity colors in both severity-based figures so the encoding stays consistent.
- Size scatter points by units sent using a bounded marker-size range and partial transparency to expose overlapping calls without implying marker area is a calibrated measure.
- Use all seven requested numeric measures in the correlation heatmap with a fixed -1 to 1 scale so positive and negative correlations remain comparable.
- Truncate violin density tails at the observed response-time range (`cut=0`) and start response-time axes at zero to avoid showing impossible values or cropped baselines.
- Use a full pair-plot matrix for station distance, dispatch delay, travel time, response time, and units sent so every pairwise view is visible in both orientations and the figure canvas is fully used.
- Sample at most 1,500 pair-plot rows with seed `251035042` so the dense matrix renders legibly and can be reproduced.
- Save each of the six figures as a 300-dpi PNG and an SVG so report-ready raster and vector versions are both available.
- Use full data-derived upper axis limits and zero-based axes for nonnegative measures; no observations are clipped and no nonzero baseline is introduced.

## Part 4: Stage 3 spatial and time defaults (2026-11-29)

- Use `px.scatter_map` with Plotly 7.2.0 because the installed version supports the MapLibre successor while the manual names the legacy Mapbox API; keep `px.scatter_mapbox` as a compatibility fallback.
- Use the token-free `open-street-map` style with center (23.75, 90.43) and zoom 10.5 so both city clusters are visible without map credentials.
- Draw incident points small and semi-transparent in the existing Okabe-Ito severity colors; use larger black star markers for stations so the two layers remain distinguishable.
- Sum calls by calendar month across the complete Jan 2023-Dec 2025 range and fill absent month-city combinations with zero so the line chart always has 36 points.
- Include city-specific monthly lines as well as a total line, with a zero-based count axis to show both local and combined volume.
- Plot calendar-month seasonality as the average of each month's three yearly totals because the input covers exactly three complete years.
- Include both the requested year-by-month calendar heatmap and a weekday-by-hour heatmap; show years top-to-bottom and weekdays Monday-to-Sunday from top-to-bottom for a consistent calendar reading.
- Use additive `seasonal_decompose` with period 12 and period-based trend extrapolation at the edges so all 36 observed months have a visible trend component.
- State that the decomposition is indicative because 36 monthly observations provide only three seasonal cycles, which is too little for strong seasonal evidence.
- Save Plotly HTML with the JavaScript embedded so it opens standalone; attempt PNG export for every figure and log any export failures while retaining the HTML output.
- Keep monthly counts and observed/trend decomposition panels zero-based; allow seasonal and residual components to cross zero because they contain signed deviations.

## Part 5: Stage 4 dashboard defaults (2026-11-29)

- Use Streamlit 1.67.0 as the single dashboard framework because it was requested and provides a compact, explainable live-demo workflow; require 1.51+ for the current `width="stretch"` chart API.
- Default severity, city, ward, date range, and station toggles to all available values so the first dashboard view represents the full cleaned dataset.
- Treat a station toggle set to OFF as unavailable: exclude calls assigned to that station, omit its map marker, and remove its fleet from the active fleet total.
- Use the existing synthetic per-call `unit_available` Boolean as the availability-gauge measure because no real dispatch availability feed exists.
- Default the response-time target to 23 minutes, the full cleaned-data median of 22.65 rounded to the nearest minute; label it as a project assumption, not an official standard.
- Implement simulated live gauges with `st.fragment(run_every=5)` because the installed Streamlit version supports fragments; sample up to 200 filtered calls per refresh using seed `251035042 + tick`.
- Show representative most-common ward, severity, and station plus mean response in monthly aggregate hover details so the four common call fields remain comparable across chart types.
- Keep hover details local to each chart because Streamlit Plotly charts do not provide cross-chart hover linking.
- Use fixed gauge bounds of 0-75 minutes and 0-100 percent, matching the response-time distribution while keeping percentage gauges directly comparable.
- Allow response targets from 1 to 70 minutes so the slider spans the observed response-time range while avoiding a zero-minute threshold.
- Use map zoom 9.5 rather than the Stage 3 figure's 10.5 because the dashboard map is shorter; the wider view keeps both cities and their outer stations inside its frame.

## Part 5b: Stage 4 dashboard refinements (2026-11-29)

- Verify a fresh unmodified load shows all 6,766 calls with all severities, cities, wards, dates, and stations selected; leave the already-correct defaults unchanged.
- Use a small count pluralizer in dashboard narratives so singular call, city, month, and station counts use correct grammar.
- Show all toggled-on station markers unless a city is selected, in which case show every toggled-on station in that city regardless of the ward-filtered call assignments.

## Part 6: Stage 5 ethics and analytics defaults (2026-11-29)

- Use all 6,766 cleaned calls for regression and equity summaries because the dataset is small enough to plot without a readability sample.
- Use two-sided 95% confidence intervals for the distance slope and class means; display the mean-fit interval band rather than a prediction interval to describe uncertainty in the fitted relationship.
- Order socioeconomic classes High, Middle, Low and use colorblind-safe Okabe-Ito colors so class ordering and colors remain consistent with earlier figures.
- Use one-way ANOVA, Kruskal-Wallis, eta-squared, and Tukey HSD at alpha 0.05 because the task explicitly requests these class comparisons.
- Compare the raw max-minus-min class mean range with adjusted class predictions at the overall mean station distance so the distance-controlled class gap has a common reference point.
- Describe residual spread using its standard deviations across five fitted-value quintiles as a descriptive visual check, not an additional hypothesis test.
- Sort the ward response-time bar chart from lowest to highest mean and keep nonnegative axes at zero to avoid hiding between-ward differences or exaggerating them through truncation.

## Part 7: final verification and documentation defaults (2026-11-29)

- Clear only generated data CSVs (`raw_calls.csv`, `cleaned_calls.csv`, `wards.csv`, and `stations.csv`), `figures/stage*`, `tables/*`, and `logs/*` before the clean run; preserve source code and dashboard screenshots so the pipeline is reproducible without deleting demo evidence.
- Pin directly used runtime packages to the versions installed in the project virtual environment; keep Playwright commented as optional because it is only needed for browser-driven screenshot automation.
- Treat the supplied PDF and `docs/REQUIREMENTS.md` as the requirement sources; because neither has a Section 6 items 1–17 list, number the 17 traceability rows in `COVERAGE.md` locally from the requirements actually present and explicitly record this source gap rather than inventing official numbering.
- Use concise Bangla explanations with English technical terms in the viva sheet because the student will explain the implementation orally and needs to retain the course vocabulary.

## R1 report defaults (2026-11-29)

- Keep the submission date as `DD/MM/2026` in the R1 report so no unconfirmed date is presented, and use only verified values from project logs and tables.
