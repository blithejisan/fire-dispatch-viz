# Urban Fire Emergency Dispatch Visualizer

A five-stage data-visualization project built around a reproducible synthetic
emergency fire-call dataset for Dhaka and Narayanganj. It demonstrates data
preparation, static and spatial analysis, an interactive dashboard, and
statistical/equity analysis.

> **Data limitation:** The calls, station availability, socioeconomic classes,
> and population-density indices are synthetic. Coordinates are approximate
> reference points. The project is not connected to Fire Service systems and
> its findings do not describe real emergency-service performance.

## Features

- **Stage 1 — Data preparation:** Generate repeatable raw records, clean
  duplicates and invalid timestamps, impute missing severity, document
  station-specific outlier filtering, normalize dispatch delay, and produce
  cleaning/EDA tables.
- **Stage 2 — Static visualization:** Create ward-by-month incident heatmaps,
  station response-time box plots, a multi-variable resource scatter plot,
  correlation and severity plots, and a sampled pair plot.
- **Stage 3 — Spatial and time analysis:** Map incident and station locations,
  chart monthly call volume, and export calendar/seasonality views. Plotly's
  token-free OpenStreetMap style is used; map tiles require an internet
  connection.
- **Stage 4 — Interactive dashboard:** Filter by severity, city, ward, date,
  and station; inspect response-time and call-volume views. Gauges refresh
  from simulated samples, not a live operational feed.
- **Stage 5 — Ethics and analytics:** Compare synthetic ward/class outcomes,
  fit response-time-versus-distance regressions, and document statistical and
  visualization limitations.

## Technologies

Python, NumPy, pandas, Matplotlib, Seaborn, Plotly, Streamlit, SciPy, and
statsmodels. Runtime and analysis dependencies are listed in
[`requirements.txt`](./requirements.txt).

## Dataset

The generator uses seed `251035042`. It creates 7,000 distinct calls and four
duplicate rows (7,004 raw rows), with 13 wards and eight stations across the
two cities. Cleaning produces 6,766 rows. All records and modeled patterns are
synthetic; severity imputation and outlier removal are documented in the
tables and logs.

The project intentionally uses neutral “emergency fire call” wording: the
assignment manual refers to 911, while Bangladesh emergency numbers and this
synthetic dataset do not represent real 911 call records.

## Setup (Windows PowerShell)

Run from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Rebuild analysis outputs

Run the pipeline in order:

```powershell
python stage1_generate.py
python stage1_clean.py
python stage2_static.py
python stage3_spatial_time.py
python stage5_stats.py
python -m unittest discover -s tests -v
```

The scripts write datasets under `data/`, visualizations under `figures/`,
summary tables under `tables/`, and run records under `logs/`. Stage 4 is the
dashboard and reads the cleaned dataset; it is not a data-generation step.

## Run the dashboard

```powershell
streamlit run app.py
```

Open the local address printed by Streamlit (normally
`http://localhost:8501`). Dashboard controls filter the displayed data. The
five-second response gauges use simulated samples, and the 23-minute target is
a project assumption—not an official service standard.

## Report, presentation, and saved visuals

The repository includes the LaTeX source and PDF in [`report/`](./report/), an
eight-slide presentation and its builder in [`slides/`](./slides/), saved
dashboard states in [`screenshots/`](./screenshots/), and exported PNG/SVG/HTML
figures in [`figures/`](./figures/).

To rebuild the presentation, install its optional builder dependencies and
run:

```powershell
python -m pip install Pillow python-pptx
python slides/make_slides.py
```

To rebuild the report, use a LaTeX installation with `pdflatex`:

```powershell
Push-Location report
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
Pop-Location
```

The course manual PDF is not intended for redistribution; consult
[`docs/REQUIREMENTS.md`](./docs/REQUIREMENTS.md) for the project requirements
summary.

## Repository map

| Path | Purpose |
|---|---|
| `app.py` | Streamlit dashboard |
| `stage1_generate.py`, `stage1_clean.py` | Synthetic data generation and preparation |
| `stage2_static.py`, `stage3_spatial_time.py`, `stage5_stats.py` | Analysis and visualization stages |
| `data/` | Raw/cleaned call logs and station/ward reference data |
| `figures/`, `tables/`, `logs/` | Generated visual, tabular, and run outputs |
| `report/`, `slides/`, `screenshots/` | Submission materials and dashboard captures |
| `tests/` | Headless dashboard tests |
| `DECISIONS.md`, `COVERAGE.md`, `bias_audit.md` | Decisions, requirement traceability, and bias/limitations audit |

## Limitations

Synthetic data can illustrate analysis methods but cannot support claims about
real communities or fire-service performance. Approximate coordinates,
synthetic socioeconomic labels and unit availability, the short time series,
and imputed severity all constrain interpretation. Dashboard gauges are
simulated, and the response-time target is assumed.
