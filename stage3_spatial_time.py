"""Create the Stage 3 spatial and time-series visualizations."""

from pathlib import Path

import pandas as pd
import plotly
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from statsmodels.tsa.seasonal import seasonal_decompose


SEVERITY_ORDER = ["Low", "Medium", "High", "Critical"]
SEVERITY_COLORS = {
    "Low": "#56B4E9",
    "Medium": "#E69F00",
    "High": "#D55E00",
    "Critical": "#CC79A7",
}
CITY_COLORS = {"Dhaka": "#0072B2", "Narayanganj": "#E69F00"}
MONTHS = list(range(1, 13))
MONTH_LABELS = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]
WEEKDAYS = [
    "Monday", "Tuesday", "Wednesday", "Thursday",
    "Friday", "Saturday", "Sunday",
]
MAP_CENTER = {"lat": 23.75, "lon": 90.43}
MAP_ZOOM = 10.5
FIGURE_NAMES = [
    "stage3_map",
    "stage3_monthly_calls",
    "stage3_monthly_seasonality",
    "stage3_year_month_heatmap",
    "stage3_weekday_hour_heatmap",
    "stage3_seasonal_decompose",
]


def save_plotly_figure(figure, figure_dir, figure_name, png_failures):
    """Always save a self-contained HTML and record any PNG export error."""
    html_path = figure_dir / "{0}.html".format(figure_name)
    png_path = figure_dir / "{0}.png".format(figure_name)
    figure.write_html(
        html_path,
        full_html=True,
        include_plotlyjs=True,
        auto_open=False,
    )
    try:
        figure.write_image(
            png_path,
            format="png",
            width=1400,
            height=900,
            scale=2,
        )
    except Exception as error:
        png_failures.append(
            "{0}: {1}: {2}".format(
                png_path.name, type(error).__name__, str(error)
            )
        )
        if png_path.exists():
            png_path.unlink()
    return html_path, png_path


def make_map(calls, stations, map_function_name):
    """Layer severity-colored incidents and distinct station markers."""
    map_calls = calls.copy()
    map_calls["call_datetime_hover"] = map_calls["call_datetime"].dt.strftime(
        "%Y-%m-%d %H:%M"
    )
    hover_fields = [
        "call_id",
        "call_datetime_hover",
        "ward",
        "incident_type",
        "severity",
        "response_time_min",
        "assigned_station",
    ]
    map_function = px.scatter_map if map_function_name == "px.scatter_map" else px.scatter_mapbox
    map_arguments = {
        "data_frame": map_calls,
        "lat": "lat",
        "lon": "lon",
        "color": "severity",
        "category_orders": {"severity": SEVERITY_ORDER},
        "color_discrete_map": SEVERITY_COLORS,
        "custom_data": hover_fields,
        "zoom": MAP_ZOOM,
        "center": MAP_CENTER,
        "opacity": 0.55,
        "size_max": 6,
        "title": "Emergency fire calls and stations: Dhaka + Narayanganj",
    }
    if map_function_name == "px.scatter_map":
        map_arguments["map_style"] = "open-street-map"
    else:
        map_arguments["mapbox_style"] = "open-street-map"
    figure = map_function(**map_arguments)
    hover_template = (
        "<b>Call %{customdata[0]}</b><br>"
        "Date/time: %{customdata[1]}<br>"
        "Ward: %{customdata[2]}<br>"
        "Incident: %{customdata[3]}<br>"
        "Severity: %{customdata[4]}<br>"
        "Response time: %{customdata[5]:.1f} min<br>"
        "Assigned station: %{customdata[6]}"
        "<extra></extra>"
    )
    for trace in figure.data:
        trace.marker.size = 6
        trace.hovertemplate = hover_template

    station_trace_type = (
        go.Scattermap if map_function_name == "px.scatter_map"
        else go.Scattermapbox
    )
    station_trace = station_trace_type(
        lat=stations["lat"],
        lon=stations["lon"],
        mode="markers",
        name="Fire stations",
        marker={"size": 20, "color": "#000000", "symbol": "star"},
        customdata=stations[["station", "city", "fleet_size"]].to_numpy(),
        hovertemplate=(
            "<b>Station: %{customdata[0]}</b><br>"
            "City: %{customdata[1]}<br>"
            "Fleet size: %{customdata[2]}"
            "<extra></extra>"
        ),
    )
    figure.add_trace(station_trace)
    figure.update_layout(
        legend_title_text="Incident severity / stations",
        legend={"x": 1.01, "y": 1, "xanchor": "left"},
        margin={"l": 10, "r": 180, "t": 70, "b": 10},
        height=850,
    )
    return figure


def build_monthly_tables(calls):
    """Return complete 36-month city totals and 12-month averages."""
    month_starts = pd.date_range("2023-01-01", "2025-12-01", freq="MS")
    call_month = calls["call_datetime"].dt.to_period("M").dt.to_timestamp()
    city_monthly = (
        calls.assign(month_start=call_month)
        .groupby(["month_start", "city"])
        .size()
        .unstack("city", fill_value=0)
        .reindex(index=month_starts, fill_value=0)
        .reindex(columns=["Dhaka", "Narayanganj"], fill_value=0)
    )
    city_monthly.index.name = "month_start"
    total_monthly = city_monthly.sum(axis=1).astype(int)
    average_by_month = (
        total_monthly.groupby(total_monthly.index.month)
        .mean()
        .reindex(MONTHS)
    )
    assert len(total_monthly) == 36
    assert int(total_monthly.sum()) == len(calls)
    return month_starts, city_monthly, total_monthly, average_by_month


def make_monthly_calls_figure(month_starts, city_monthly, total_monthly):
    """Plot city totals and the combined monthly call volume."""
    figure = go.Figure()
    for city in ["Dhaka", "Narayanganj"]:
        figure.add_trace(
            go.Scatter(
                x=month_starts,
                y=city_monthly[city],
                mode="lines+markers",
                name=city,
                line={"color": CITY_COLORS[city], "width": 2},
                hovertemplate="%{x|%b %Y}<br>" + city + ": %{y} calls<extra></extra>",
            )
        )
    figure.add_trace(
        go.Scatter(
            x=month_starts,
            y=total_monthly,
            mode="lines+markers",
            name="Total",
            line={"color": "#000000", "width": 3},
            hovertemplate="%{x|%b %Y}<br>Total: %{y} calls<extra></extra>",
        )
    )
    figure.update_layout(
        title="Monthly emergency fire call volume (Jan 2023-Dec 2025)",
        xaxis_title="Month",
        yaxis_title="Emergency fire calls (count)",
        yaxis={"rangemode": "tozero"},
        legend_title_text="Series",
        template="plotly_white",
        height=650,
    )
    return figure


def make_seasonality_figure(average_by_month):
    """Show the average call count for each calendar month across three years."""
    figure = go.Figure(
        go.Scatter(
            x=MONTH_LABELS,
            y=average_by_month,
            mode="lines+markers",
            name="Average calls",
            line={"color": "#26828E", "width": 3},
            marker={"size": 9},
            hovertemplate="%{x}<br>Average: %{y:.1f} calls<extra></extra>",
        )
    )
    figure.update_layout(
        title="Average emergency fire calls by calendar month (2023-2025)",
        xaxis_title="Calendar month",
        yaxis_title="Average monthly calls (count)",
        yaxis={"rangemode": "tozero"},
        template="plotly_white",
        height=600,
        showlegend=False,
    )
    return figure


def make_year_month_heatmap(total_monthly):
    """Show monthly totals in a year-by-month calendar grid."""
    counts = total_monthly.to_frame("calls")
    counts["year"] = counts.index.year
    counts["month"] = counts.index.month
    matrix = counts.pivot(index="year", columns="month", values="calls")
    matrix = matrix.reindex(index=[2023, 2024, 2025], columns=MONTHS)
    year_labels = [str(year) for year in matrix.index]
    figure = go.Figure(
        go.Heatmap(
            z=matrix.to_numpy(),
            x=MONTH_LABELS,
            y=year_labels,
            text=matrix.to_numpy().astype(str),
            texttemplate="%{text}",
            colorscale="Viridis",
            zmin=0,
            colorbar={"title": "Calls"},
            hovertemplate="%{y} %{x}: %{z} calls<extra></extra>",
        )
    )
    figure.update_layout(
        title="Emergency fire calls by year and calendar month",
        xaxis_title="Calendar month",
        yaxis_title="Year",
        yaxis={"type": "category", "autorange": "reversed"},
        template="plotly_white",
        height=520,
    )
    return figure


def make_weekday_hour_heatmap(calls):
    """Show the optional call-count heatmap for weekday and hour."""
    matrix = (
        calls.groupby(["weekday", "hour"])
        .size()
        .unstack("hour", fill_value=0)
        .reindex(index=WEEKDAYS, columns=range(24), fill_value=0)
    )
    figure = go.Figure(
        go.Heatmap(
            z=matrix.to_numpy(),
            x=list(range(24)),
            y=WEEKDAYS,
            colorscale="Viridis",
            zmin=0,
            colorbar={"title": "Calls"},
            hovertemplate="%{y}, %{x}:00: %{z} calls<extra></extra>",
        )
    )
    figure.update_layout(
        title="Emergency fire calls by weekday and hour",
        xaxis_title="Hour of day (24-hour clock)",
        yaxis_title="Weekday",
        yaxis={"type": "category", "autorange": "reversed"},
        template="plotly_white",
        height=550,
    )
    return figure


def make_decomposition_figure(total_monthly):
    """Plot observed, trend, seasonal, and residual monthly components."""
    monthly_series = pd.Series(
        total_monthly.to_numpy(dtype=float),
        index=total_monthly.index,
        name="monthly_calls",
    )
    components = seasonal_decompose(
        monthly_series,
        model="additive",
        period=12,
        extrapolate_trend="period",
    )
    component_values = [
        ("Observed", components.observed, "#000000"),
        ("Trend", components.trend, "#0072B2"),
        ("Seasonal", components.seasonal, "#E69F00"),
        ("Residual", components.resid, "#009E73"),
    ]
    figure = make_subplots(
        rows=4,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.06,
        subplot_titles=[name for name, _, _ in component_values],
    )
    for row_number, (name, values, color) in enumerate(component_values, start=1):
        figure.add_trace(
            go.Scatter(
                x=monthly_series.index,
                y=values,
                mode="lines",
                name=name,
                line={"color": color, "width": 2},
                hovertemplate="%{x|%b %Y}<br>%{y:.1f} calls<extra></extra>",
            ),
            row=row_number,
            col=1,
        )
        figure.update_yaxes(
            title_text="Calls (count)" if name in ["Observed", "Trend"] else "Component (calls)",
            rangemode="tozero" if name in ["Observed", "Trend"] else "normal",
            row=row_number,
            col=1,
        )
    figure.update_xaxes(title_text="Month", row=4, col=1)
    figure.update_layout(
        title={
            "text": (
                "Additive seasonal decomposition of monthly calls<br>"
                "<sup>36 points = 3 cycles; indicative, not strong evidence</sup>"
            ),
            "x": 0.05,
            "xanchor": "left",
        },
        template="plotly_white",
        height=1050,
        margin={"t": 135, "l": 80, "r": 30, "b": 60},
        showlegend=False,
    )
    return figure


def main():
    """Read the three assigned data files and export Stage 3 figures."""
    project_dir = Path(__file__).resolve().parent
    data_dir = project_dir / "data"
    figure_dir = project_dir / "figures"
    logs_dir = project_dir / "logs"
    figure_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)

    calls = pd.read_csv(
        data_dir / "cleaned_calls.csv",
        parse_dates=["call_datetime"],
    )
    stations = pd.read_csv(data_dir / "stations.csv")
    wards = pd.read_csv(data_dir / "wards.csv")
    assert calls["severity"].isin(SEVERITY_ORDER).all()
    assert set(calls["assigned_station"]).issubset(set(stations["station"]))
    assert set(calls["ward"]).issubset(set(wards["ward"]))

    map_function_name = (
        "px.scatter_map" if hasattr(px, "scatter_map") else "px.scatter_mapbox"
    )
    map_figure = make_map(calls, stations, map_function_name)
    month_starts, city_monthly, total_monthly, average_by_month = (
        build_monthly_tables(calls)
    )
    figures = [
        (FIGURE_NAMES[0], map_figure),
        (
            FIGURE_NAMES[1],
            make_monthly_calls_figure(month_starts, city_monthly, total_monthly),
        ),
        (FIGURE_NAMES[2], make_seasonality_figure(average_by_month)),
        (FIGURE_NAMES[3], make_year_month_heatmap(total_monthly)),
        (FIGURE_NAMES[4], make_weekday_hour_heatmap(calls)),
        (FIGURE_NAMES[5], make_decomposition_figure(total_monthly)),
    ]

    png_failures = []
    html_paths = []
    png_paths = []
    for figure_name, figure in figures:
        html_path, png_path = save_plotly_figure(
            figure, figure_dir, figure_name, png_failures
        )
        html_paths.append(html_path)
        png_paths.append(png_path)

    assert len(html_paths) == 6
    assert all(path.is_file() and path.stat().st_size > 0 for path in html_paths)
    successful_png_paths = [
        path for path in png_paths if path.is_file() and path.stat().st_size > 0
    ]
    assert len(successful_png_paths) + len(png_failures) == 6
    map_html_size = (figure_dir / "stage3_map.html").stat().st_size
    assert 0 < map_html_size <= 30 * 1024 * 1024
    monthly_total_sum = int(total_monthly.sum())
    assert monthly_total_sum == len(calls)

    monthly_totals = total_monthly.sort_values()
    busiest_month = monthly_totals.index[-1]
    quietest_month = monthly_totals.index[0]
    log_lines = [
        "Stage 3 spatial and time visualizations",
        "Input files read: data/cleaned_calls.csv, data/stations.csv, data/wards.csv",
        "Plotly version: {0}".format(plotly.__version__),
        "Map function: {0}; selected because it is available in this Plotly version and is the MapLibre successor to the manual's Mapbox API.".format(
            map_function_name
        ),
        "Map style: open-street-map (token-free); center={0}; zoom={1}".format(
            MAP_CENTER, MAP_ZOOM
        ),
        "Map HTML size: {0} bytes".format(map_html_size),
        "Monthly series points: {0}; totals sum to cleaned row count {1}.".format(
            len(total_monthly), monthly_total_sum
        ),
        "Busiest month: {0} ({1} calls).".format(
            busiest_month.strftime("%Y-%m"), int(monthly_totals.iloc[-1])
        ),
        "Quietest month: {0} ({1} calls).".format(
            quietest_month.strftime("%Y-%m"), int(monthly_totals.iloc[0])
        ),
        "Seasonal decomposition: additive, period=12, trend edge extrapolation=period.",
        "Caution: 36 monthly points are only 3 seasonal cycles; decomposition is indicative, not strong evidence.",
        "PNG exports: {0} of 6 succeeded.".format(len(successful_png_paths)),
    ]
    log_lines.extend(str(path.relative_to(project_dir)) for path in html_paths)
    log_lines.extend(str(path.relative_to(project_dir)) for path in successful_png_paths)
    if png_failures:
        log_lines.append("PNG export failures:")
        log_lines.extend(png_failures)
    (logs_dir / "stage3_spatial_time.log").write_text(
        "\n".join(log_lines) + "\n", encoding="utf-8"
    )
    print("Monthly totals sum:", monthly_total_sum, "of", len(calls), "cleaned calls")
    print(
        "Busiest:",
        busiest_month.strftime("%Y-%m"),
        int(monthly_totals.iloc[-1]),
        "| quietest:",
        quietest_month.strftime("%Y-%m"),
        int(monthly_totals.iloc[0]),
    )
    print("Map function:", map_function_name, "| HTML bytes:", map_html_size)
    print(
        "HTML files:",
        len(html_paths),
        "| PNG exports:",
        len(successful_png_paths),
        "of 6",
    )


if __name__ == "__main__":
    main()
