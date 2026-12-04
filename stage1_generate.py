"""Generate the raw synthetic emergency fire call log and reference tables."""

from pathlib import Path

import numpy as np
import pandas as pd


SEED = 251035042
CALL_COUNT = 7000
SEVERITY_MISSING_RATE = 0.08
DISPATCH_OUTLIER_RATE = 0.03
DUPLICATE_COUNT = 4
BAD_TIMESTAMP_COUNT = 5


def build_reference_tables():
    """Return approximate reference data for Dhaka and Narayanganj."""
    wards = pd.DataFrame(
        [
            ("Dhaka", "Gulshan", "High", 3.5, 23.7925, 90.4078),
            ("Dhaka", "Dhanmondi", "High", 5.1, 23.7465, 90.3760),
            ("Dhaka", "Mirpur", "Middle", 8.0, 23.8041, 90.3667),
            ("Dhaka", "Uttara", "Middle", 5.7, 23.8759, 90.3795),
            ("Dhaka", "Mohammadpur", "Middle", 6.6, 23.7664, 90.3581),
            ("Dhaka", "Lalbagh", "Low", 9.3, 23.7191, 90.3889),
            ("Dhaka", "Demra", "Low", 8.8, 23.7223, 90.4761),
            ("Dhaka", "Kamrangirchar", "Low", 10.0, 23.7184, 90.3659),
            ("Dhaka", "Korail", "Low", 10.0, 23.7840, 90.4055),
            ("Dhaka", "Badda", "Middle", 7.8, 23.7806, 90.4255),
            ("Narayanganj", "Narayanganj Sadar", "Middle", 6.5, 23.6238, 90.5005),
            ("Narayanganj", "Siddhirganj", "Low", 9.6, 23.7075, 90.5145),
            ("Narayanganj", "Fatullah", "Middle", 7.2, 23.6620, 90.4450),
        ],
        columns=[
            "city",
            "ward",
            "socio_class",
            "population_density",
            "lat",
            "lon",
        ],
    )
    stations = pd.DataFrame(
        [
            ("Dhaka", "Fulbaria", 23.7164, 90.4070, 8),
            ("Dhaka", "Mirpur", 23.8000, 90.3630, 7),
            ("Dhaka", "Tejgaon", 23.7600, 90.3960, 7),
            ("Dhaka", "Uttara", 23.8740, 90.3800, 6),
            ("Dhaka", "Demra", 23.7290, 90.4780, 5),
            ("Dhaka", "Postogola", 23.7000, 90.4300, 5),
            ("Narayanganj", "Narayanganj", 23.6230, 90.5010, 6),
            ("Narayanganj", "Siddhirganj", 23.7025, 90.5140, 5),
        ],
        columns=["city", "station", "lat", "lon", "fleet_size"],
    )
    return wards, stations


def haversine_km(lat1, lon1, lat2, lon2):
    """Calculate straight-line distances between latitude/longitude points."""
    lat1 = np.radians(np.asarray(lat1, dtype=float))
    lon1 = np.radians(np.asarray(lon1, dtype=float))
    lat2 = np.radians(np.asarray(lat2, dtype=float))
    lon2 = np.radians(np.asarray(lon2, dtype=float))
    lat_delta = lat2 - lat1
    lon_delta = lon2 - lon1
    arc = (
        np.sin(lat_delta / 2) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin(lon_delta / 2) ** 2
    )
    return 6371 * 2 * np.arcsin(np.sqrt(np.clip(arc, 0, 1)))


def sample_call_datetimes(rng, count):
    """Sample dates with seasonal and approximate Ramadan/Eid call-volume dips."""
    days = pd.date_range("2023-01-01", "2025-12-31", freq="D")
    weights = np.ones(len(days), dtype=float)
    weights[np.isin(days.month, [2, 3, 4])] *= 1.35
    weights[np.isin(days.month, [6, 7, 8, 9])] *= 0.72

    ramadan_eid_windows = [
        ("2023-03-23", "2023-04-22"),
        ("2024-03-11", "2024-04-10"),
        ("2025-03-01", "2025-03-30"),
    ]
    for start, end in ramadan_eid_windows:
        weights[(days >= start) & (days <= end)] *= 0.55

    day_indices = rng.choice(len(days), size=count, p=weights / weights.sum())
    seconds = rng.integers(0, 24 * 60 * 60, size=count)
    return days.take(day_indices) + pd.to_timedelta(seconds, unit="s")


def build_call_log(rng, wards, stations):
    """Generate calls and inject the requested raw-data problems."""
    ward_weights = wards["population_density"].to_numpy(dtype=float).copy()
    ward_weights *= np.where(wards["socio_class"].eq("Low"), 1.35, 1.0)
    ward_weights /= ward_weights.sum()
    ward_indices = rng.choice(len(wards), size=CALL_COUNT, p=ward_weights)

    city_names = wards["city"].to_numpy()[ward_indices]
    ward_names = wards["ward"].to_numpy()[ward_indices]
    socio_classes = wards["socio_class"].to_numpy()[ward_indices]
    density = wards["population_density"].to_numpy()[ward_indices]
    call_lat = wards["lat"].to_numpy()[ward_indices] + rng.normal(
        0, 0.0020, CALL_COUNT
    )
    call_lon = wards["lon"].to_numpy()[ward_indices] + rng.normal(
        0, 0.0020, CALL_COUNT
    )

    distance_matrix = haversine_km(
        call_lat[:, None],
        call_lon[:, None],
        stations["lat"].to_numpy()[None, :],
        stations["lon"].to_numpy()[None, :],
    )
    # A wider distance scale gives low-income wards less favorable coverage.
    distance_scales = np.where(socio_classes == "Low", 4.2, 2.5)
    station_weights = np.exp(-distance_matrix / distance_scales[:, None])
    nearest_station_indices = np.argmin(distance_matrix, axis=1)
    station_cities = stations["city"].to_numpy()
    for row_index, nearest_index in enumerate(nearest_station_indices):
        if station_cities[nearest_index] == city_names[row_index]:
            station_weights[row_index, station_cities != city_names[row_index]] = 0
        else:
            nonlocal_stations = station_cities != city_names[row_index]
            nonlocal_stations[nearest_index] = False
            station_weights[row_index, nonlocal_stations] = 0
    station_probabilities = station_weights / station_weights.sum(axis=1)[:, None]
    station_indices = np.array(
        [
            rng.choice(len(stations), p=probabilities)
            for probabilities in station_probabilities
        ]
    )
    assigned_stations = stations["station"].to_numpy()[station_indices]
    station_distance = distance_matrix[np.arange(CALL_COUNT), station_indices]

    incident_types = np.array(
        [
            "electrical short-circuit",
            "gas leak",
            "kitchen",
            "garment factory",
            "textile/dyeing factory",
            "chemical/warehouse",
            "slum/bosti",
            "vehicle",
            "other",
        ]
    )
    base_incident_probabilities = np.array(
        [0.20, 0.12, 0.19, 0.07, 0.025, 0.02, 0.13, 0.11, 0.135]
    )
    incident_probabilities = np.tile(base_incident_probabilities, (CALL_COUNT, 1))
    low_income = socio_classes == "Low"
    incident_probabilities[low_income, 6] += 0.10
    industrial_areas = np.isin(ward_names, ["Demra", "Mirpur"])
    incident_probabilities[industrial_areas, 3] += 0.08
    narayanganj_industrial_areas = np.isin(
        ward_names, ["Siddhirganj", "Fatullah"]
    )
    incident_probabilities[narayanganj_industrial_areas, 4] += 0.18
    incident_probabilities[narayanganj_industrial_areas, 5] += 0.12
    incident_probabilities[narayanganj_industrial_areas, 3] += 0.06
    incident_probabilities /= incident_probabilities.sum(axis=1)[:, None]
    incident_indices = np.array(
        [
            rng.choice(len(incident_types), p=probabilities)
            for probabilities in incident_probabilities
        ]
    )
    incident_labels = incident_types[incident_indices]

    severity_levels = np.array(["Low", "Medium", "High", "Critical"])
    ordinary_severity = np.array([0.30, 0.42, 0.20, 0.08])
    high_risk_severity = np.array([0.08, 0.22, 0.40, 0.30])
    industrial_severity = np.array([0.04, 0.14, 0.44, 0.38])
    manufacturing_incidents = np.isin(
        incident_labels,
        ["textile/dyeing factory", "chemical/warehouse"],
    )
    high_risk_incident = np.isin(
        incident_labels, ["garment factory", "slum/bosti"]
    )
    severity_indices = np.array(
        [
            rng.choice(
                len(severity_levels),
                p=(
                    industrial_severity
                    if manufacturing and industrial_ward
                    else high_risk_severity
                    if manufacturing or high_risk
                    else ordinary_severity
                ),
            )
            for manufacturing, high_risk, industrial_ward in zip(
                manufacturing_incidents,
                high_risk_incident,
                narayanganj_industrial_areas,
            )
        ]
    )
    severity = severity_levels[severity_indices].astype(object)

    call_datetimes = sample_call_datetimes(rng, CALL_COUNT)
    hours = call_datetimes.hour.to_numpy()
    months = call_datetimes.month.to_numpy()
    night_calls = (hours >= 23) | (hours < 6)
    rush_hour = ((hours >= 7) & (hours <= 9)) | (
        (hours >= 16) & (hours <= 19)
    )
    monsoon = np.isin(months, [6, 7, 8, 9])

    dispatch_delay = (
        6.5
        + 2.8 * night_calls
        + 0.20 * (density - 5)
        + 1.0 * low_income
        - 0.5 * (severity_indices >= 2)
        + rng.normal(0, 1.8, CALL_COUNT)
    )
    dispatch_delay = np.maximum(dispatch_delay, 1.0)

    travel_time = (
        4.0
        + 2.4 * station_distance
        + 2.0 * rush_hour
        + 3.0 * monsoon
        + 0.12 * (density - 5)
        + rng.normal(0, 6.8, CALL_COUNT)
    )
    travel_time = np.maximum(travel_time, 2.0)

    units_sent = np.empty(CALL_COUNT, dtype=int)
    for index, severity_index in enumerate(severity_indices):
        unit_ranges = [(1, 1), (1, 2), (2, 3), (3, 4)]
        low, high = unit_ranges[severity_index]
        units_sent[index] = rng.integers(low, high + 1)

    unit_types = np.array(["Fire engine", "Water tanker", "Rescue unit"])
    unit_type = np.array(
        [
            rng.choice(
                unit_types,
                p=(
                    [0.30, 0.15, 0.55]
                    if incident_labels[index] == "chemical/warehouse"
                    else [0.55, 0.30, 0.15]
                    if incident_labels[index] == "textile/dyeing factory"
                    else [0.35, 0.45, 0.20]
                    if incident_labels[index] == "slum/bosti"
                    else [0.65, 0.20, 0.15]
                ),
            )
            for index in range(CALL_COUNT)
        ]
    )
    personnel = rng.integers(units_sent * 3, units_sent * 6 + 1)
    water_tanks_used = rng.poisson(
        0.3 + 0.45 * units_sent + 0.35 * (severity_indices >= 2)
    )

    fleet_size = stations["fleet_size"].to_numpy()[station_indices]
    availability_probability = np.clip(
        0.43 + 0.03 * fleet_size - 0.03 * units_sent, 0.20, 0.85
    )
    unit_available = rng.random(CALL_COUNT) < availability_probability

    calls = pd.DataFrame(
        {
            "call_id": [
                "BD-FIRE-{0:06d}".format(number)
                for number in range(1, CALL_COUNT + 1)
            ],
            "call_datetime": call_datetimes.strftime("%Y-%m-%d %H:%M:%S"),
            "city": city_names,
            "ward": ward_names,
            "socio_class": socio_classes,
            "incident_type": incident_labels,
            "severity": severity,
            "lat": np.round(call_lat, 6),
            "lon": np.round(call_lon, 6),
            "assigned_station": assigned_stations,
            "station_distance_km": np.round(station_distance, 3),
            "dispatch_delay_min": np.round(dispatch_delay, 2),
            "travel_time_min": np.round(travel_time, 2),
            "response_time_min": np.round(
                np.round(dispatch_delay, 2) + np.round(travel_time, 2), 2
            ),
            "units_sent": units_sent,
            "unit_type": unit_type,
            "personnel": personnel,
            "water_tanks_used": water_tanks_used,
            "unit_available": unit_available,
        }
    )
    calls = calls.sort_values("call_datetime", kind="stable").reset_index(drop=True)

    missing_count = round(CALL_COUNT * SEVERITY_MISSING_RATE)
    missing_indices = rng.choice(calls.index, size=missing_count, replace=False)
    calls.loc[missing_indices, "severity"] = np.nan

    outlier_count = round(CALL_COUNT * DISPATCH_OUTLIER_RATE)
    outlier_indices = rng.choice(calls.index, size=outlier_count, replace=False)
    calls.loc[outlier_indices, "dispatch_delay_min"] = np.round(
        rng.uniform(45, 120, size=outlier_count), 2
    )
    calls.loc[outlier_indices, "response_time_min"] = np.round(
        calls.loc[outlier_indices, "dispatch_delay_min"]
        + calls.loc[outlier_indices, "travel_time_min"],
        2,
    )

    safe_for_duplicates = calls.index[
        calls["severity"].notna()
        & ~calls.index.isin(outlier_indices)
    ]
    duplicate_indices = rng.choice(
        safe_for_duplicates, size=DUPLICATE_COUNT, replace=False
    )

    safe_for_bad_timestamps = calls.index[
        ~calls.index.isin(duplicate_indices)
    ]
    bad_timestamp_indices = rng.choice(
        safe_for_bad_timestamps, size=BAD_TIMESTAMP_COUNT, replace=False
    )
    bad_timestamps = [
        "not-a-timestamp",
        "2024-02-30 25:61:00",
        "2025-13-01 09:30:00",
        "2023-04-31 18:15:00",
        "2025-11-31 07:45:00",
    ]
    calls.loc[bad_timestamp_indices, "call_datetime"] = bad_timestamps

    # The duplicate records remain exact copies and are easy to identify by call_id.
    calls = pd.concat(
        [calls, calls.loc[duplicate_indices].copy()], ignore_index=True
    )
    injection_counts = {
        "base_calls": CALL_COUNT,
        "missing_severity": int(calls["severity"].isna().sum()),
        "dispatch_delay_outliers": outlier_count,
        "duplicate_rows": int(calls.duplicated().sum()),
        "bad_timestamps": BAD_TIMESTAMP_COUNT,
        "final_rows": len(calls),
    }
    return calls, injection_counts


def main():
    """Write the raw CSVs and print the requested generation checks."""
    project_dir = Path(__file__).resolve().parent
    data_dir = project_dir / "data"
    logs_dir = project_dir / "logs"
    data_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(SEED)
    wards, stations = build_reference_tables()
    calls, injection_counts = build_call_log(rng, wards, stations)

    calls.to_csv(data_dir / "raw_calls.csv", index=False)
    wards.to_csv(data_dir / "wards.csv", index=False)
    stations.to_csv(data_dir / "stations.csv", index=False)

    log_lines = [
        "Stage 1 raw-data injection log",
        "Seed: {0}".format(SEED),
        "Base distinct calls: {0}".format(injection_counts["base_calls"]),
        "Final rows: {0}".format(injection_counts["final_rows"]),
        "Calls per city (final rows): {0}".format(
            calls["city"].value_counts().reindex(
                ["Dhaka", "Narayanganj"], fill_value=0
            ).to_dict()
        ),
        "Missing severity tags: {0} ({1:.1f}% of base calls)".format(
            injection_counts["missing_severity"],
            100 * injection_counts["missing_severity"] / CALL_COUNT,
        ),
        "Extreme dispatch-delay outliers (45-120 min): {0}".format(
            injection_counts["dispatch_delay_outliers"]
        ),
        "Exact duplicate rows appended: {0}".format(
            injection_counts["duplicate_rows"]
        ),
        "Intentionally invalid timestamp strings: {0}".format(
            injection_counts["bad_timestamps"]
        ),
        "No cleaning or plots were performed.",
    ]
    (logs_dir / "stage1_inject.log").write_text(
        "\n".join(log_lines) + "\n", encoding="utf-8"
    )

    raw = pd.read_csv(data_dir / "raw_calls.csv")
    print("Shape:")
    print(raw.shape)
    print("\nDtypes:")
    print(raw.dtypes)
    print("\nHead:")
    print(raw.head())
    print("\nMissing values:")
    print(raw.isna().sum())
    print("\nCalls per ward:")
    print(raw["ward"].value_counts().reindex(wards["ward"], fill_value=0))
    print("\nCalls per city:")
    print(raw["city"].value_counts().reindex(["Dhaka", "Narayanganj"], fill_value=0))


if __name__ == "__main__":
    main()
