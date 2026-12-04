"""Interactive Streamlit dashboard for the synthetic emergency fire call log."""

import logging
from datetime import timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


SEED = 251035042
SEVERITY_ORDER = ["Low", "Medium", "High", "Critical"]
SEVERITY_COLORS = {
    "Low": "#56B4E9",
    "Medium": "#E69F00",
    "High": "#D55E00",
    "Critical": "#CC79A7",
}
CITY_COLORS = {"Dhaka": "#0072B2", "Narayanganj": "#E69F00"}
OKABE_ITO = [
    "#E69F00",
    "#56B4E9",
    "#009E73",
    "#F0E442",
    "#0072B2",
    "#D55E00",
    "#CC79A7",
    "#000000",
]
MAP_CENTER = {"lat": 23.75, "lon": 90.43}
COMMON_HOVER_FIELDS = ["ward", "severity", "assigned_station", "response_time_min"]
PROJECT_DIR = Path(__file__).resolve().parent
LOG_DIR = PROJECT_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)
LOGGER = logging.getLogger("stage4_dashboard")
if not LOGGER.handlers:
    file_handler = logging.FileHandler(
        LOG_DIR / "stage4_dashboard.log",
        encoding="utf-8",
    )
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    )
    LOGGER.addHandler(file_handler)
    LOGGER.setLevel(logging.INFO)
    LOGGER.propagate = False


@st.cache_data(show_spinner=False)
def load_data():
    """Cache CSV reads so widget reruns do not reload the same files."""
    calls = pd.read_csv(
        PROJECT_DIR / "data" / "cleaned_calls.csv",
        parse_dates=["call_datetime"],
    )
    stations = pd.read_csv(PROJECT_DIR / "data" / "stations.csv")
    wards = pd.read_csv(PROJECT_DIR / "data" / "wards.csv")
    return calls, stations, wards


def pluralize(count, singular, plural=None):
    """Return a count with its singular or plural noun."""
    noun = singular if count == 1 else (plural or f"{singular}s")
    return f"{count:,} {noun}"


def build_map(calls, active_stations):
    """Show filtered calls and the active station markers on one token-free map."""
    map_calls = calls.copy()
    map_calls["call_datetime_hover"] = map_calls["call_datetime"].dt.strftime(
        "%Y-%m-%d %H:%M"
    )
    hover_fields = [
        "call_id",
        "call_datetime_hover",
        "ward",
        "severity",
        "assigned_station",
        "response_time_min",
    ]
    figure = px.scatter_map(
        map_calls,
        lat="lat",
        lon="lon",
        color="severity",
        category_orders={"severity": SEVERITY_ORDER},
        color_discrete_map=SEVERITY_COLORS,
        custom_data=hover_fields,
        zoom=9.5,
        center=MAP_CENTER,
        map_style="open-street-map",
        opacity=0.55,
        title="Filtered emergency fire calls and active stations",
    )
    for trace in figure.data:
        trace.marker.size = 6
        trace.hovertemplate = (
            "<b>Call %{customdata[0]}</b><br>"
            "Date/time: %{customdata[1]}<br>"
            "Ward: %{customdata[2]}<br>"
            "Severity: %{customdata[3]}<br>"
            "Station: %{customdata[4]}<br>"
            "Response time: %{customdata[5]:.1f} min"
            "<extra></extra>"
        )

    station_trace = go.Scattermap(
        lat=active_stations["lat"],
        lon=active_stations["lon"],
        mode="markers",
        name="Active fire stations",
        marker={"size": 20, "color": "#000000", "symbol": "star"},
        customdata=active_stations[["station", "city", "fleet_size"]].to_numpy(),
        hovertemplate=(
            "<b>Station: %{customdata[0]}</b><br>"
            "City: %{customdata[1]}<br>"
            "Fleet size: %{customdata[2]}"
            "<extra></extra>"
        ),
    )
    figure.add_trace(station_trace)
    figure.update_layout(
        template="plotly_white",
        legend_title_text="Severity / stations",
        margin={"l": 10, "r": 10, "t": 55, "b": 10},
        height=650,
    )
    return figure


def _monthly_summary(calls, month_starts):
    """Aggregate counts and representative hover fields for each month and city."""
    monthly_calls = calls.assign(
        month_start=calls["call_datetime"].dt.to_period("M").dt.to_timestamp()
    )
    summary = (
        monthly_calls.groupby(["month_start", "city"])
        .agg(
            calls=("call_id", "size"),
            ward=("ward", lambda values: values.mode().iloc[0]),
            severity=("severity", lambda values: values.mode().iloc[0]),
            station=("assigned_station", lambda values: values.mode().iloc[0]),
            mean_response=("response_time_min", "mean"),
        )
        .reset_index()
    )
    return summary, monthly_calls, month_starts


def build_monthly_figure(calls):
    """Plot filtered monthly counts with hover fields shared across call charts."""
    first_month = calls["call_datetime"].min().to_period("M").to_timestamp()
    last_month = calls["call_datetime"].max().to_period("M").to_timestamp()
    month_starts = pd.date_range(first_month, last_month, freq="MS")
    summary, monthly_calls, _ = _monthly_summary(calls, month_starts)
    figure = go.Figure()
    hover_template = (
        "%{x|%b %Y}<br>"
        "Calls: %{y}<br>"
        "Ward (most common): %{customdata[0]}<br>"
        "Severity (most common): %{customdata[1]}<br>"
        "Station (most common): %{customdata[2]}<br>"
        "Mean response: %{customdata[3]:.1f} min"
        "<extra>%{fullData.name}</extra>"
    )

    for city in sorted(monthly_calls["city"].unique()):
        city_summary = (
            summary.loc[summary["city"].eq(city)]
            .set_index("month_start")
            .reindex(month_starts)
        )
        city_summary["calls"] = city_summary["calls"].fillna(0)
        for field in ["ward", "severity", "station"]:
            city_summary[field] = city_summary[field].fillna("No calls")
        city_summary["mean_response"] = city_summary["mean_response"].fillna(0)
        figure.add_trace(
            go.Scatter(
                x=month_starts,
                y=city_summary["calls"],
                customdata=city_summary[
                    ["ward", "severity", "station", "mean_response"]
                ].to_numpy(),
                mode="lines+markers",
                name=city,
                line={"color": CITY_COLORS.get(city, "#009E73"), "width": 2},
                hovertemplate=hover_template,
            )
        )

    total_summary = (
        monthly_calls.groupby("month_start")
        .agg(
            calls=("call_id", "size"),
            ward=("ward", lambda values: values.mode().iloc[0]),
            severity=("severity", lambda values: values.mode().iloc[0]),
            station=("assigned_station", lambda values: values.mode().iloc[0]),
            mean_response=("response_time_min", "mean"),
        )
        .reindex(month_starts)
    )
    total_summary["calls"] = total_summary["calls"].fillna(0)
    for field in ["ward", "severity", "station"]:
        total_summary[field] = total_summary[field].fillna("No calls")
    total_summary["mean_response"] = total_summary["mean_response"].fillna(0)
    figure.add_trace(
        go.Scatter(
            x=month_starts,
            y=total_summary["calls"],
            customdata=total_summary[
                ["ward", "severity", "station", "mean_response"]
            ].to_numpy(),
            mode="lines+markers",
            name="Total",
            line={"color": "#000000", "width": 3},
            hovertemplate=hover_template,
        )
    )
    figure.update_layout(
        title="Monthly emergency fire call volume",
        xaxis_title="Month",
        yaxis_title="Emergency fire calls (count)",
        yaxis={"rangemode": "tozero"},
        hovermode="x unified",
        template="plotly_white",
        height=500,
    )
    return figure


def build_station_boxplot(calls):
    """Compare response-time distributions and expose consistent call hover fields."""
    station_order = (
        calls.groupby("assigned_station")["response_time_min"]
        .median()
        .sort_values()
        .index.tolist()
    )
    station_colors = {
        station: OKABE_ITO[index % len(OKABE_ITO)]
        for index, station in enumerate(station_order)
    }
    figure = px.box(
        calls,
        x="assigned_station",
        y="response_time_min",
        color="assigned_station",
        category_orders={"assigned_station": station_order},
        color_discrete_map=station_colors,
        custom_data=COMMON_HOVER_FIELDS,
        points="outliers",
        title="Response-time distribution by assigned station",
    )
    figure.update_traces(
        hovertemplate=(
            "Ward: %{customdata[0]}<br>"
            "Severity: %{customdata[1]}<br>"
            "Station: %{customdata[2]}<br>"
            "Response time: %{customdata[3]:.1f} min"
            "<extra></extra>"
        )
    )
    figure.update_layout(
        xaxis_title="Assigned fire station",
        yaxis_title="Response time (minutes)",
        yaxis={"rangemode": "tozero"},
        showlegend=False,
        template="plotly_white",
        height=500,
    )
    return figure


def gauge_figure(title, value, value_suffix, axis_range, steps, threshold=None):
    """Create one gauge with fixed bounds so values remain comparable."""
    gauge = {
        "axis": {"range": axis_range},
        "bar": {"color": "#0072B2"},
        "steps": steps,
    }
    if threshold is not None:
        gauge["threshold"] = {
            "line": {"color": "#000000", "width": 3},
            "thickness": 0.8,
            "value": threshold,
        }
    figure = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=value,
            number={"suffix": value_suffix, "valueformat": ".1f"},
            title={"text": title},
            gauge=gauge,
        )
    )
    figure.update_layout(
        template="plotly_white",
        height=260,
        margin={"l": 25, "r": 25, "t": 65, "b": 20},
    )
    return figure


@st.fragment(run_every=5)
def show_simulated_gauges(filtered_calls, response_target):
    """Refresh gauges from a reproducible sample; this is not a real-time feed."""
    tick = st.session_state.get("simulated_tick", 0) + 1
    st.session_state["simulated_tick"] = tick
    sample_size = min(200, len(filtered_calls))
    sample = filtered_calls.sample(
        n=sample_size,
        replace=False,
        random_state=SEED + tick,
    )
    average_response = float(sample["response_time_min"].mean())
    under_target = float(sample["response_time_min"].le(response_target).mean() * 100)
    available = float(sample["unit_available"].mean() * 100)
    LOGGER.info(
        "Simulated gauge tick=%d seed=%d sample=%d/%d target=%.1f "
        "mean_response=%.2f under_target_pct=%.2f unit_available_pct=%.2f",
        tick,
        SEED + tick,
        len(sample),
        len(filtered_calls),
        response_target,
        average_response,
        under_target,
        available,
    )
    st.caption(
        f"Simulated live feed | sample of {pluralize(len(sample), 'call')} from "
        f"{pluralize(len(filtered_calls), 'filtered call')} | refresh tick {tick}"
    )
    gauge_columns = st.columns(3)
    with gauge_columns[0]:
        st.plotly_chart(
            gauge_figure(
                "Average response time",
                average_response,
                " min",
                [0, 75],
                [
                    {"range": [0, response_target], "color": "#56B4E9"},
                    {"range": [response_target, 75], "color": "#E69F00"},
                ],
                threshold=response_target,
            ),
            width="stretch",
            key="gauge_average_response",
        )
    percent_steps = [
        {"range": [0, 50], "color": "#CC79A7"},
        {"range": [50, 80], "color": "#E69F00"},
        {"range": [80, 100], "color": "#009E73"},
    ]
    with gauge_columns[1]:
        st.plotly_chart(
            gauge_figure(
                "Calls under target",
                under_target,
                "%",
                [0, 100],
                percent_steps,
            ),
            width="stretch",
            key="gauge_under_target",
        )
    with gauge_columns[2]:
        st.plotly_chart(
            gauge_figure(
                "Calls with unit available",
                available,
                "%",
                [0, 100],
                percent_steps,
            ),
            width="stretch",
            key="gauge_unit_available",
        )
    st.write(
        f"On this sample, average response was {average_response:.1f} minutes; "
        f"{under_target:.1f}% were at or under the target, and "
        f"{available:.1f}% had `unit_available=True`."
    )


st.set_page_config(
    page_title="Emergency Fire Dispatch Dashboard",
    layout="wide",
)
calls, stations, wards = load_data()
if not st.session_state.get("dashboard_session_logged", False):
    LOGGER.info(
        "Dashboard session started with Streamlit %s; response-target default is 23 min",
        st.__version__,
    )
    st.session_state["dashboard_session_logged"] = True
st.title("Urban Fire Emergency Dispatch Visualizer")
st.caption(
    "Synthetic emergency fire call log for Dhaka and Narayanganj | "
    "all coordinates and availability values are illustrative."
)

with st.sidebar:
    st.header("Filter the dispatch view")
    # All-value defaults show the full dataset; Streamlit reruns after widget changes.
    selected_severities = st.multiselect(
        "Severity",
        options=SEVERITY_ORDER,
        default=SEVERITY_ORDER,
        key="severity_filter",
    )
    city_options = ["All cities"] + sorted(wards["city"].unique().tolist())
    selected_city = st.selectbox(
        "City",
        options=city_options,
        key="city_filter",
    )
    available_wards = wards
    if selected_city != "All cities":
        available_wards = wards.loc[wards["city"].eq(selected_city)]
    ward_options = ["All wards"] + sorted(available_wards["ward"].tolist())
    selected_ward = st.selectbox(
        "Ward",
        options=ward_options,
        key="ward_filter",
    )
    min_date = calls["call_datetime"].min().date()
    max_date = calls["call_datetime"].max().date()
    selected_dates = st.slider(
        "Call date range",
        min_value=min_date,
        max_value=max_date,
        value=(min_date, max_date),
        step=timedelta(days=1),
        format="YYYY-MM-DD",
        key="date_filter",
    )
    st.subheader("Station unit availability")
    station_enabled = {}
    # OFF removes the station's calls and marker from the view.
    for index, station_row in stations.iterrows():
        station_enabled[station_row["station"]] = st.toggle(
            f"{station_row['station']} ({station_row['city']})",
            value=True,
            key=f"station_active_{index}",
        )
    active_stations = stations.loc[
        stations["station"].map(station_enabled)
    ].copy()
    active_fleet_size = int(active_stations["fleet_size"].sum())
    st.metric("Active fleet size", f"{active_fleet_size} units")
    st.caption("Turning a station OFF excludes its calls and markers.")

    # The default rounds the observed median; it is not an official target.
    response_target = st.slider(
        "Response-time target (minutes) - project assumption, not an official standard",
        min_value=1,
        max_value=70,
        value=23,
        step=1,
        key="response_target",
    )

# The date end is exclusive internally so the selected final day is included.
filtered_calls = calls.loc[
    calls["severity"].isin(selected_severities)
    & calls["call_datetime"].ge(pd.Timestamp(selected_dates[0]))
    & calls["call_datetime"].lt(
        pd.Timestamp(selected_dates[1]) + pd.Timedelta(days=1)
    )
    & calls["assigned_station"].isin(
        [station for station, enabled in station_enabled.items() if enabled]
    )
].copy()
if selected_city != "All cities":
    filtered_calls = filtered_calls.loc[
        filtered_calls["city"].eq(selected_city)
    ]
if selected_ward != "All wards":
    filtered_calls = filtered_calls.loc[filtered_calls["ward"].eq(selected_ward)]

st.subheader("Dispatch snapshot")
if filtered_calls.empty:
    # Empty filters are a normal user state, not an application error.
    st.info(
        "No calls match these filters. Adjust severity, location, dates, or stations."
    )
else:
    high_critical_pct = float(
        filtered_calls["severity"].isin(["High", "Critical"]).mean() * 100
    )
    average_response = float(filtered_calls["response_time_min"].mean())
    median_response = float(filtered_calls["response_time_min"].median())
    kpi_columns = st.columns(4)
    kpi_columns[0].metric("Calls", f"{len(filtered_calls):,}")
    kpi_columns[1].metric("Mean response", f"{average_response:.1f} min")
    kpi_columns[2].metric("Median response", f"{median_response:.1f} min")
    kpi_columns[3].metric("High / critical", f"{high_critical_pct:.1f}%")
    st.write(
        f"The selected view contains {pluralize(len(filtered_calls), 'call')}; mean and "
        f"median response times are {average_response:.1f} and "
        f"{median_response:.1f} minutes, with {high_critical_pct:.1f}% "
        "classified High or Critical."
    )

    st.subheader("Incident locations")
    visible_cities = filtered_calls["city"].unique().tolist()
    visible_stations = active_stations
    if selected_city != "All cities":
        visible_stations = active_stations.loc[
            active_stations["city"].eq(selected_city)
        ]
    st.write(
        f"The map shows {pluralize(len(filtered_calls), 'call')} across "
        f"{pluralize(len(visible_cities), 'city', 'cities')}; "
        f"{pluralize(len(visible_stations), 'station')} active."
    )
    st.plotly_chart(
        build_map(filtered_calls, visible_stations),
        width="stretch",
        key="incident_map",
    )

    st.subheader("Monthly call volume")
    month_totals = (
        filtered_calls.assign(
            month=filtered_calls["call_datetime"].dt.to_period("M").astype(str)
        )
        .groupby("month")
        .size()
    )
    busiest_month = str(month_totals.idxmax())
    st.write(
        f"Across {pluralize(len(month_totals), 'represented month')}, "
        f"{busiest_month} has the highest filtered volume at "
        f"{pluralize(int(month_totals.max()), 'call')}."
    )
    st.plotly_chart(
        build_monthly_figure(filtered_calls),
        width="stretch",
        key="monthly_calls",
    )

    st.subheader("Response time by station")
    station_medians = filtered_calls.groupby("assigned_station")[
        "response_time_min"
    ].median()
    fastest_station = station_medians.idxmin()
    slowest_station = station_medians.idxmax()
    st.write(
        f"Among stations represented in these filters, {fastest_station} has "
        f"the lowest median ({station_medians.min():.1f} minutes) and "
        f"{slowest_station} the highest ({station_medians.max():.1f} minutes)."
    )
    st.plotly_chart(
        build_station_boxplot(filtered_calls),
        width="stretch",
        key="station_response_boxplot",
    )

    st.subheader("Simulated response gauges")
    st.write(
        f"The gauges summarize a reproducible sample of up to 200 calls from "
        f"the {pluralize(len(filtered_calls), 'call')} currently in the filtered view."
    )
    show_simulated_gauges(filtered_calls, response_target)

st.caption(
    "Hover details are shown within each chart; Streamlit does not link hover "
    "selection across separate charts."
)
