# Project 17 Requirements Summary (ADS 0613-216)

Source: Official Course Project Assignment Manual, Fall 2026. Instructor: Md. Maruful Islam Maruf.
Roll 251035042 = Sl. 17 = Project 17. Weight: 30 marks (CO1 15, CO2 5, CO3 10).
Tags: [OFFICIAL] from the manual, [REC] recommendation, [ASK] ambiguous.

## Project-specific (Section 4.17)
| Stage | Requirement |
|---|---|
| 1 Data Prep | Clean 911 emergency fire call logs; handle missing incident severity tags; normalize response dispatch times |
| 2 Static Vis | Incident heatmaps by ward; response time box plots by station; multi-dimensional emergency resource scatter plots |
| 3 Spatial and Time | Map station locations and incident points using Plotly Mapbox; monthly emergency call volume time series |
| 4 Interactive Dashboard | Severity filters, unit availability toggles, live response gauges |
| 5 Ethics and Analytics | Audit response time visual equity across socioeconomic wards; linear regression of response time vs station distance |

## General pipeline (Section 1, applies to every project)
1. Preprocessing: raw data, clean missing, remove outliers, scale/normalize, preliminary EDA.
2. Static: correlation heatmaps, violin/box plots, parallel coordinates or pair plots.
3. Spatial and time: maps (Folium, GeoPandas, Plotly Express) with trend, seasonality, calendar views.
4. Interactive: Dash/Streamlit/Panel with filters, sliders, synchronized hover tooltips, cohesive narrative.
5. Ethics and analytics: visual bias audit (axis scaling, color contrast, misleading charts) plus correlation tests, ANOVA, regression overlays.

## Required in the report and demo (Sections 2 and 5.2)
- Data cleaning tables; static plots; geospatial maps; dashboard screenshots (saved states); bias audit findings
- High-resolution exported vector/PNG figures
- Live dashboard demonstration with real-time filter operations

## Deliverables (Section 5.2)
1. Dashboard source (.py/.ipynb, Stages 1-5)  2. Cleaned dataset (.csv)  3. LaTeX report PDF (GUB template)  4. 8-slide presentation + live viva

## Evaluation
- CO1 (15): data cleaning, plot selection, visual encoding, multi-dimensional representations
- CO2 (5): clean Python using Matplotlib, Seaborn, Folium, Plotly/Dash/Streamlit with interactive controls
- CO3 (10): live demo, code defense, critical analysis of visual bias and statistical insights
- Viva (10 marks). Generic datasets or standard templates = zero.

## Ambiguities (all logged in DECISIONS.md)
1. No dataset, variables or coordinates are given for Project 17 although the manual says each student gets unique ones.
2. Raw data required vs generic datasets score zero - decide source and justify.
3. Plotly Mapbox (project) vs Folium/GeoPandas/Plotly Express (general).
4. Seasonality, calendar, decomposition: general says yes, project says monthly volume only.
5. Static plots: project names three; general adds correlation heatmap, violin, parallel/pair plots.
6. Second axis of the ward heatmap is unspecified.
7. "Live" gauges: no streaming source given.
8. Unit availability data source is unspecified.
9. Socioeconomic ward classification is unspecified.
10. Station distance definition (nearest vs responding station, straight-line vs road) is unspecified.
11. Extra statistics (ANOVA, correlation tests) not required by the project line.
12. GUB LaTeX template, deadlines, submission channel are not in the manual.
