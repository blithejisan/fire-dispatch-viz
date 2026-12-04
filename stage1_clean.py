"""Clean the raw emergency fire call log and save text-only EDA summaries."""

from pathlib import Path

import numpy as np
import pandas as pd

from stage1_generate import haversine_km


INJECTED_OUTLIER_MIN = 45
INJECTED_OUTLIER_MAX = 120
EXPECTED_INJECTED_OUTLIERS = 210
SEVERITY_ORDER = ["Low", "Medium", "High", "Critical", "Missing"]


def record_step(
    summary_rows,
    log_lines,
    step_number,
    step_name,
    rows_before,
    rows_after,
    details,
    dispatch_min=None,
    dispatch_max=None,
):
    """Keep the same before/after row counts in the CSV summary and log."""
    rows_removed = rows_before - rows_after
    summary_rows.append(
        {
            "step": step_number,
            "step_name": step_name,
            "rows_before": rows_before,
            "rows_after": rows_after,
            "rows_removed": rows_removed,
            "details": details,
            "dispatch_min_used": dispatch_min,
            "dispatch_max_used": dispatch_max,
        }
    )
    log_lines.append(
        "Step {0}: {1} | rows_before={2} | rows_after={3} | "
        "rows_removed={4} | {5}".format(
            step_number,
            step_name,
            rows_before,
            rows_after,
            rows_removed,
            details,
        )
    )


def format_text_table(frame):
    """Render a pandas table as plain text without extra packages."""
    with pd.option_context("display.max_columns", None, "display.width", 220):
        return "```text\n{0}\n```".format(frame.to_string(index=False))


def build_eda_summary(calls, wards, stations):
    """Create the requested descriptive summary without charts or tests."""
    dtype_table = pd.DataFrame(
        {
            "column": calls.columns,
            "dtype": [str(dtype) for dtype in calls.dtypes],
        }
    )
    numeric_summary = calls.select_dtypes(include=[np.number]).describe().T
    numeric_summary.index.name = "column"
    numeric_summary = numeric_summary.reset_index().round(3)

    calls_by_city = (
        calls["city"]
        .value_counts()
        .reindex(["Dhaka", "Narayanganj"], fill_value=0)
        .rename_axis("city")
        .reset_index(name="calls")
    )
    calls_by_ward = (
        calls["ward"]
        .value_counts()
        .reindex(wards["ward"], fill_value=0)
        .rename_axis("ward")
        .reset_index(name="calls")
    )
    calls_by_station = (
        calls["assigned_station"]
        .value_counts()
        .reindex(stations["station"], fill_value=0)
        .rename_axis("station")
        .reset_index(name="calls")
    )
    severity_counts = (
        calls["severity"]
        .value_counts()
        .reindex(SEVERITY_ORDER[:-1], fill_value=0)
        .rename_axis("severity")
        .reset_index(name="calls")
    )
    response_by_socio = (
        calls.groupby("socio_class")["response_time_min"]
        .agg(["mean", "median"])
        .round(2)
        .reset_index()
    )
    response_by_city = (
        calls.groupby("city")["response_time_min"]
        .agg(["mean", "median"])
        .round(2)
        .reset_index()
    )
    top_incidents = (
        calls["incident_type"]
        .value_counts()
        .head(10)
        .rename_axis("incident_type")
        .reset_index(name="calls")
    )

    sections = [
        "# Stage 1 EDA summary",
        "",
        "Descriptive tables for the cleaned calls; no plots or statistical tests.",
        "",
        "## Shape",
        "",
        "{0} rows x {1} columns".format(*calls.shape),
        "",
        "## Dtypes",
        "",
        format_text_table(dtype_table),
        "",
        "## Numeric columns: describe()",
        "",
        format_text_table(numeric_summary),
        "",
        "## Calls per city",
        "",
        format_text_table(calls_by_city),
        "",
        "## Calls per ward",
        "",
        format_text_table(calls_by_ward),
        "",
        "## Calls per station",
        "",
        format_text_table(calls_by_station),
        "",
        "## Severity counts",
        "",
        format_text_table(severity_counts),
        "",
        "## Response time by socioeconomic class (minutes)",
        "",
        format_text_table(response_by_socio),
        "",
        "## Response time by city (minutes)",
        "",
        format_text_table(response_by_city),
        "",
        "## Top incident types",
        "",
        format_text_table(top_incidents),
        "",
    ]
    return "\n".join(sections)


def main():
    """Run the seven cleaning steps in the requested order."""
    project_dir = Path(__file__).resolve().parent
    data_dir = project_dir / "data"
    tables_dir = project_dir / "tables"
    logs_dir = project_dir / "logs"
    tables_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)

    raw_path = data_dir / "raw_calls.csv"
    wards = pd.read_csv(data_dir / "wards.csv")
    stations = pd.read_csv(data_dir / "stations.csv")
    raw = pd.read_csv(raw_path)
    raw_row_count = len(raw)
    raw_injected_outliers = int(
        raw["dispatch_delay_min"]
        .between(INJECTED_OUTLIER_MIN, INJECTED_OUTLIER_MAX)
        .sum()
    )
    assert raw_injected_outliers == EXPECTED_INJECTED_OUTLIERS

    calls = raw.copy()
    summary_rows = []
    log_lines = [
        "Stage 1 cleaning log",
        "Input: data/raw_calls.csv (read only)",
        "Rows at input: {0}".format(raw_row_count),
        "Known injected dispatch outliers (45-120 min): {0}".format(
            raw_injected_outliers
        ),
    ]

    # Step 1: remove only byte-for-byte-equivalent parsed rows.
    rows_before = len(calls)
    calls = calls.drop_duplicates().reset_index(drop=True)
    record_step(
        summary_rows,
        log_lines,
        1,
        "Drop exact duplicate rows",
        rows_before,
        len(calls),
        "Exact duplicate rows dropped: {0}".format(rows_before - len(calls)),
    )

    # Step 2: invalid timestamps cannot support reliable time-based analysis.
    rows_before = len(calls)
    parsed_datetimes = pd.to_datetime(calls["call_datetime"], errors="coerce")
    valid_datetime = parsed_datetimes.notna()
    invalid_datetime_rows = calls.loc[~valid_datetime].copy()
    invalid_datetime_count = int((~valid_datetime).sum())
    calls = calls.loc[valid_datetime].copy()
    calls["call_datetime"] = parsed_datetimes.loc[valid_datetime].to_numpy()
    calls["year"] = calls["call_datetime"].dt.year
    calls["month"] = calls["call_datetime"].dt.month
    calls["hour"] = calls["call_datetime"].dt.hour
    calls["weekday"] = calls["call_datetime"].dt.day_name()
    calls = calls.reset_index(drop=True)
    timestamp_injected_dropped = int(
        invalid_datetime_rows["dispatch_delay_min"]
        .between(INJECTED_OUTLIER_MIN, INJECTED_OUTLIER_MAX)
        .sum()
    )
    record_step(
        summary_rows,
        log_lines,
        2,
        "Drop invalid timestamps and add calendar fields",
        rows_before,
        len(calls),
        "Unparseable timestamps dropped: {0}; injected outliers among them: {1}".format(
            invalid_datetime_count, timestamp_injected_dropped
        ),
    )

    # Step 3: mode imputation preserves severity categories within incident type.
    rows_before = len(calls)
    severity_counts_before = calls["severity"].value_counts(dropna=False)
    missing_severity = calls["severity"].isna()
    modes_by_incident = {}
    for incident_type, values in calls.groupby("incident_type")["severity"]:
        modes = values.dropna().mode()
        if not modes.empty:
            modes_by_incident[incident_type] = modes.iloc[0]

    available_modes = calls["severity"].dropna().mode()
    if available_modes.empty:
        raise ValueError("Cannot impute severity: no non-missing severity exists.")
    global_mode = available_modes.iloc[0]
    fallback_count = 0
    for row_index in calls.index[missing_severity]:
        incident_type = calls.at[row_index, "incident_type"]
        if incident_type in modes_by_incident:
            calls.at[row_index, "severity"] = modes_by_incident[incident_type]
        else:
            calls.at[row_index, "severity"] = global_mode
            fallback_count += 1
    calls["severity_imputed"] = missing_severity
    severity_counts_after = calls["severity"].value_counts(dropna=False)

    severity_distribution = []
    for severity in SEVERITY_ORDER:
        if severity == "Missing":
            before_count = int(missing_severity.sum())
            after_count = int(calls["severity"].isna().sum())
        else:
            before_count = int(severity_counts_before.get(severity, 0))
            after_count = int(severity_counts_after.get(severity, 0))
        severity_distribution.append(
            {
                "severity": severity,
                "count_before": before_count,
                "proportion_before": before_count / rows_before,
                "count_after": after_count,
                "proportion_after": after_count / rows_before,
            }
        )
    record_step(
        summary_rows,
        log_lines,
        3,
        "Impute missing severity by incident-type mode",
        rows_before,
        len(calls),
        "Severity values imputed: {0}; global-mode fallbacks: {1}".format(
            int(missing_severity.sum()), fallback_count
        ),
    )

    # Step 4: station-specific fences account for different dispatch baselines.
    rows_before = len(calls)
    outlier_mask = pd.Series(False, index=calls.index)
    station_fences = []
    for station, station_calls in calls.groupby("assigned_station", sort=True):
        delays = station_calls["dispatch_delay_min"]
        q1 = float(delays.quantile(0.25))
        q3 = float(delays.quantile(0.75))
        iqr = q3 - q1
        lower_fence = q1 - 1.5 * iqr
        upper_fence = q3 + 1.5 * iqr
        station_outliers = (delays < lower_fence) | (delays > upper_fence)
        outlier_mask.loc[station_calls.index] = station_outliers.to_numpy()
        station_fences.append(
            {
                "assigned_station": station,
                "q1": q1,
                "q3": q3,
                "iqr": iqr,
                "lower_fence": lower_fence,
                "upper_fence": upper_fence,
                "rows_before": len(station_calls),
                "removed_outliers": int(station_outliers.sum()),
            }
        )

    removed_outliers = calls.loc[outlier_mask].copy()
    known_injected_removed = int(
        removed_outliers["dispatch_delay_min"]
        .between(INJECTED_OUTLIER_MIN, INJECTED_OUTLIER_MAX)
        .sum()
    )
    extra_genuine_removed = len(removed_outliers) - known_injected_removed
    known_injected_before_iqr = int(
        calls["dispatch_delay_min"]
        .between(INJECTED_OUTLIER_MIN, INJECTED_OUTLIER_MAX)
        .sum()
    )
    known_injected_retained = known_injected_before_iqr - known_injected_removed
    calls = calls.loc[~outlier_mask].copy().reset_index(drop=True)

    for station_row in station_fences:
        station_row["known_injected_removed"] = int(
            removed_outliers.loc[
                removed_outliers["assigned_station"]
                .eq(station_row["assigned_station"]),
                "dispatch_delay_min",
            ]
            .between(INJECTED_OUTLIER_MIN, INJECTED_OUTLIER_MAX)
            .sum()
        )
        station_row["extra_rows_removed"] = (
            station_row["removed_outliers"] - station_row["known_injected_removed"]
        )
        station_row["rows_after"] = station_row["rows_before"] - station_row[
            "removed_outliers"
        ]

    record_step(
        summary_rows,
        log_lines,
        4,
        "Remove station-specific IQR outliers",
        rows_before,
        len(calls),
        (
            "Removed: {0}; injected outliers removed: {1}; "
            "extra genuine rows removed: {2}; injected outliers retained: {3}; "
            "injected outliers already dropped with invalid timestamps: {4}"
        ).format(
            len(removed_outliers),
            known_injected_removed,
            extra_genuine_removed,
            known_injected_retained,
            timestamp_injected_dropped,
        ),
    )

    # Step 5: keep the response-time field consistent with its two components.
    rows_before = len(calls)
    calls["response_time_min"] = (
        calls["dispatch_delay_min"] + calls["travel_time_min"]
    )
    response_time_matches = np.allclose(
        calls["response_time_min"],
        calls["dispatch_delay_min"] + calls["travel_time_min"],
    )
    assert response_time_matches
    record_step(
        summary_rows,
        log_lines,
        5,
        "Recompute response time",
        rows_before,
        len(calls),
        "response_time_min equals dispatch_delay_min + travel_time_min",
    )

    # Step 6: min-max scaling uses the retained raw dispatch-delay range.
    rows_before = len(calls)
    dispatch_min = float(calls["dispatch_delay_min"].min())
    dispatch_max = float(calls["dispatch_delay_min"].max())
    if dispatch_max == dispatch_min:
        calls["dispatch_delay_norm"] = 0.0
    else:
        calls["dispatch_delay_norm"] = (
            calls["dispatch_delay_min"] - dispatch_min
        ) / (dispatch_max - dispatch_min)
    record_step(
        summary_rows,
        log_lines,
        6,
        "Min-max normalize dispatch delay",
        rows_before,
        len(calls),
        "dispatch_delay_norm range: 0-1; source min={0:.4f}, max={1:.4f}".format(
            dispatch_min, dispatch_max
        ),
        dispatch_min=dispatch_min,
        dispatch_max=dispatch_max,
    )

    # Step 7: verify the stored distance without changing station assignments.
    rows_before = len(calls)
    station_latitudes = calls["assigned_station"].map(
        stations.set_index("station")["lat"]
    )
    station_longitudes = calls["assigned_station"].map(
        stations.set_index("station")["lon"]
    )
    calculated_distance = haversine_km(
        calls["lat"].to_numpy(),
        calls["lon"].to_numpy(),
        station_latitudes.to_numpy(),
        station_longitudes.to_numpy(),
    )
    distance_error = np.abs(
        calls["station_distance_km"].to_numpy() - calculated_distance
    )
    max_distance_error = float(distance_error.max())
    assert max_distance_error <= 0.01
    record_step(
        summary_rows,
        log_lines,
        7,
        "Validate station distance",
        rows_before,
        len(calls),
        "Haversine max absolute difference: {0:.6f} km (tolerance 0.01 km)".format(
            max_distance_error
        ),
    )

    # Final checks protect the saved cleaned file as well as the in-memory data.
    assert calls["severity"].notna().all()
    assert not calls.duplicated().any()
    assert calls["call_datetime"].notna().all()
    assert calls["dispatch_delay_norm"].between(0, 1).all()
    assert np.allclose(
        calls["response_time_min"],
        calls["dispatch_delay_min"] + calls["travel_time_min"],
    )

    clean_path = data_dir / "cleaned_calls.csv"
    calls.to_csv(clean_path, index=False)
    saved_calls = pd.read_csv(clean_path, parse_dates=["call_datetime"])
    assert saved_calls["severity"].notna().all()
    assert not saved_calls.duplicated().any()
    assert saved_calls["call_datetime"].notna().all()
    assert np.allclose(
        saved_calls["response_time_min"],
        saved_calls["dispatch_delay_min"] + saved_calls["travel_time_min"],
    )

    missing_rows = []
    all_columns = list(dict.fromkeys(list(raw.columns) + list(saved_calls.columns)))
    for column in all_columns:
        missing_rows.append(
            {
                "column": column,
                "missing_before": int(raw[column].isna().sum())
                if column in raw.columns
                else 0,
                "missing_after": int(saved_calls[column].isna().sum())
                if column in saved_calls.columns
                else 0,
            }
        )
    pd.DataFrame(missing_rows).to_csv(
        tables_dir / "missing_before_after.csv", index=False
    )
    pd.DataFrame(station_fences).to_csv(
        tables_dir / "outliers_by_station.csv", index=False
    )
    pd.DataFrame(severity_distribution).to_csv(
        tables_dir / "severity_before_after.csv", index=False
    )
    pd.DataFrame(summary_rows).to_csv(
        tables_dir / "cleaning_summary.csv", index=False
    )
    (tables_dir / "eda_summary.md").write_text(
        build_eda_summary(saved_calls, wards, stations), encoding="utf-8"
    )

    log_lines.extend(
        [
            "Final cleaned rows: {0}".format(len(saved_calls)),
            "Injected outliers in input: {0}".format(raw_injected_outliers),
            "Injected outliers removed by IQR: {0}".format(known_injected_removed),
            "Extra genuine rows removed by IQR: {0}".format(extra_genuine_removed),
            "Injected outliers retained: {0}".format(known_injected_retained),
            "Maximum station-distance difference: {0:.6f} km".format(
                max_distance_error
            ),
        ]
    )
    (logs_dir / "stage1_clean.log").write_text(
        "\n".join(log_lines) + "\n", encoding="utf-8"
    )

    print("Final shape:", saved_calls.shape)
    print("Rows removed by step:")
    print(pd.DataFrame(summary_rows)[["step", "step_name", "rows_removed"]])
    print("Severity counts before/after:")
    print(pd.DataFrame(severity_distribution))
    print("Extra genuine rows removed by IQR:", extra_genuine_removed)
    print("EDA summary:", tables_dir / "eda_summary.md")


if __name__ == "__main__":
    main()
