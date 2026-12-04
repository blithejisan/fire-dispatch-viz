"""Create the six requested static figures from cleaned calls only."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


SEED = 251035042
SEVERITY_ORDER = ["Low", "Medium", "High", "Critical"]
SOCIO_ORDER = ["High", "Middle", "Low"]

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
SEVERITY_COLORS = {
    "Low": "#56B4E9",
    "Medium": "#E69F00",
    "High": "#D55E00",
    "Critical": "#CC79A7",
}
SOCIO_COLORS = {
    "High": "#0072B2",
    "Middle": "#E69F00",
    "Low": "#009E73",
}
CORRELATION_COLUMNS = [
    "station_distance_km",
    "dispatch_delay_min",
    "travel_time_min",
    "response_time_min",
    "units_sent",
    "personnel",
    "water_tanks_used",
]
PAIR_COLUMNS = [
    "station_distance_km",
    "dispatch_delay_min",
    "travel_time_min",
    "response_time_min",
    "units_sent",
]
PAIR_LABELS = {
    "station_distance_km": "Station distance (km)",
    "dispatch_delay_min": "Dispatch delay (min)",
    "travel_time_min": "Travel time (min)",
    "response_time_min": "Response time (min)",
    "units_sent": "Units sent (count)",
}
FIGURE_NAMES = [
    "stage2_01_ward_month_heatmap",
    "stage2_02_response_time_by_station",
    "stage2_03_distance_response_scatter",
    "stage2_04_numeric_correlation_heatmap",
    "stage2_05_response_time_by_severity_violin",
    "stage2_06_numeric_pairplot",
]


def save_figure(figure, figure_dir, figure_name):
    """Write the same figure as a high-resolution PNG and a vector SVG."""
    png_path = figure_dir / "{0}.png".format(figure_name)
    svg_path = figure_dir / "{0}.svg".format(figure_name)
    figure.savefig(png_path, dpi=300, bbox_inches="tight")
    figure.savefig(svg_path, format="svg", dpi=300, bbox_inches="tight")
    plt.close(figure)
    return [png_path, svg_path]


def make_ward_month_heatmap(calls, figure_dir):
    """Show 36-month incident totals for each city-grouped ward and month."""
    ward_rows = (
        calls[["city", "ward"]]
        .drop_duplicates()
        .sort_values(["city", "ward"])
        .reset_index(drop=True)
    )
    ward_index = pd.MultiIndex.from_frame(ward_rows)
    monthly_counts = (
        calls.groupby(["city", "ward", "month"])
        .size()
        .unstack("month", fill_value=0)
        .reindex(index=ward_index, columns=range(1, 13), fill_value=0)
    )
    row_labels = [
        "{0} | {1}".format(city, ward) for city, ward in monthly_counts.index
    ]
    month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    fig, ax = plt.subplots(figsize=(14, 9))
    sns.heatmap(
        monthly_counts,
        annot=True,
        fmt="d",
        cmap="viridis",
        vmin=0,
        vmax=max(1, int(monthly_counts.to_numpy().max())),
        linewidths=0.35,
        linecolor="white",
        xticklabels=month_labels,
        yticklabels=row_labels,
        cbar_kws={"label": "Incident count (Jan 2023-Dec 2025)"},
        ax=ax,
    )
    dhaka_rows = int(ward_rows["city"].eq("Dhaka").sum())
    if 0 < dhaka_rows < len(ward_rows):
        ax.axhline(dhaka_rows, color="white", linewidth=2.2)
    ax.set_title("Fire incidents by ward and calendar month (2023-2025)")
    ax.set_xlabel("Calendar month (totals pooled across all three years)")
    ax.set_ylabel("City | ward")
    ax.tick_params(axis="x", labelrotation=0, labelsize=9)
    ax.tick_params(axis="y", labelsize=8)
    fig.tight_layout()
    return save_figure(fig, figure_dir, FIGURE_NAMES[0])


def make_station_boxplot(calls, figure_dir):
    """Compare station response-time distributions in median order."""
    station_order = (
        calls.groupby("assigned_station")["response_time_min"]
        .median()
        .sort_values()
        .index.tolist()
    )
    station_palette = {
        station: OKABE_ITO[index]
        for index, station in enumerate(station_order)
    }
    fig, ax = plt.subplots(figsize=(13, 7))
    sns.boxplot(
        data=calls,
        x="assigned_station",
        y="response_time_min",
        order=station_order,
        hue="assigned_station",
        hue_order=station_order,
        palette=station_palette,
        dodge=False,
        legend=False,
        showfliers=True,
        fliersize=2,
        ax=ax,
    )
    ax.set_title("Response time by assigned station")
    ax.set_xlabel("Assigned fire station (ordered by median response time)")
    ax.set_ylabel("Response time (minutes)")
    ax.set_ylim(bottom=0)
    ax.tick_params(axis="x", labelrotation=20)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    return save_figure(fig, figure_dir, FIGURE_NAMES[1]), station_order


def make_distance_response_scatter(calls, figure_dir):
    """Show response time, distance, severity, and units sent together."""
    fig, ax = plt.subplots(figsize=(11, 8))
    sns.scatterplot(
        data=calls,
        x="station_distance_km",
        y="response_time_min",
        hue="severity",
        hue_order=SEVERITY_ORDER,
        palette=SEVERITY_COLORS,
        size="units_sent",
        size_order=sorted(calls["units_sent"].unique()),
        sizes=(35, 180),
        alpha=0.55,
        legend="full",
        ax=ax,
    )
    ax.set_title("Response time versus distance to assigned station")
    ax.set_xlabel("Straight-line station distance (km)")
    ax.set_ylabel("Response time (minutes)")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    ax.grid(alpha=0.2)
    ax.legend(title="Severity / units sent", bbox_to_anchor=(1.02, 1), loc="upper left")
    fig.tight_layout()
    return save_figure(fig, figure_dir, FIGURE_NAMES[2])


def make_correlation_heatmap(calls, figure_dir):
    """Display pairwise correlations for the specified numeric measures."""
    labels = {
        "station_distance_km": "Station distance (km)",
        "dispatch_delay_min": "Dispatch delay (min)",
        "travel_time_min": "Travel time (min)",
        "response_time_min": "Response time (min)",
        "units_sent": "Units sent (count)",
        "personnel": "Personnel (count)",
        "water_tanks_used": "Water tanks (count)",
    }
    correlations = calls[CORRELATION_COLUMNS].corr().rename(
        index=labels, columns=labels
    )
    fig, ax = plt.subplots(figsize=(10, 8))
    sns.heatmap(
        correlations,
        annot=True,
        fmt=".2f",
        cmap="PuOr",
        center=0,
        vmin=-1,
        vmax=1,
        square=True,
        linewidths=0.5,
        linecolor="white",
        cbar_kws={"label": "Pearson correlation coefficient"},
        ax=ax,
    )
    ax.set_title("Correlation heatmap of response and resource measures")
    ax.set_xlabel("Numeric measure")
    ax.set_ylabel("Numeric measure")
    ax.tick_params(axis="x", labelrotation=35)
    ax.tick_params(axis="y", labelrotation=0)
    fig.tight_layout()
    return save_figure(fig, figure_dir, FIGURE_NAMES[3])


def make_severity_violin(calls, figure_dir):
    """Compare response-time distributions in the fixed severity order."""
    fig, ax = plt.subplots(figsize=(10, 7))
    sns.violinplot(
        data=calls,
        x="severity",
        y="response_time_min",
        order=SEVERITY_ORDER,
        hue="severity",
        hue_order=SEVERITY_ORDER,
        palette=SEVERITY_COLORS,
        dodge=False,
        legend=False,
        inner="quart",
        cut=0,
        ax=ax,
    )
    ax.set_title("Response-time distribution by incident severity")
    ax.set_xlabel("Incident severity (Low to Critical)")
    ax.set_ylabel("Response time (minutes)")
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    return save_figure(fig, figure_dir, FIGURE_NAMES[4])


def make_numeric_pairplot(calls, figure_dir):
    """Create a seeded, size-limited pair plot for key numeric variables."""
    sample_count = min(1500, len(calls))
    sample = calls[PAIR_COLUMNS + ["socio_class"]].sample(
        n=sample_count, random_state=SEED
    )
    sample = sample.rename(columns=PAIR_LABELS)
    pair_variables = [PAIR_LABELS[column] for column in PAIR_COLUMNS]
    grid = sns.pairplot(
        data=sample,
        vars=pair_variables,
        hue="socio_class",
        hue_order=SOCIO_ORDER,
        palette=SOCIO_COLORS,
        corner=False,
        diag_kind="hist",
        plot_kws={"alpha": 0.45, "s": 18, "linewidth": 0},
        diag_kws={"element": "step", "fill": False, "linewidth": 1.1},
        height=2.35,
    )
    grid.fig.suptitle(
        "Pair plot of dispatch, distance, response, and units "
        "(seeded sample: {0} calls)".format(sample_count),
        y=1.01,
    )
    for row in grid.axes:
        for ax in row:
            if ax is not None:
                ax.set_xlim(left=0)
                ax.set_ylim(bottom=0)
                ax.tick_params(labelsize=8)
    grid.fig.subplots_adjust(top=0.96)
    saved_paths = save_figure(grid.fig, figure_dir, FIGURE_NAMES[5])
    return saved_paths, sample_count


def main():
    """Read only cleaned calls, save six figures, and verify all exports."""
    project_dir = Path(__file__).resolve().parent
    cleaned_path = project_dir / "data" / "cleaned_calls.csv"
    figure_dir = project_dir / "figures"
    logs_dir = project_dir / "logs"
    figure_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)

    sns.set_theme(style="whitegrid", context="notebook", font_scale=1.05)
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.titlesize": 14,
            "axes.labelsize": 11,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "legend.fontsize": 9,
            "svg.fonttype": "none",
        }
    )

    calls = pd.read_csv(cleaned_path, parse_dates=["call_datetime"])
    ward_count = calls[["city", "ward"]].drop_duplicates().shape[0]
    station_count = calls["assigned_station"].nunique()
    assert ward_count == 13
    assert station_count == 8
    assert calls["severity"].isin(SEVERITY_ORDER).all()

    saved_paths = []
    saved_paths.extend(make_ward_month_heatmap(calls, figure_dir))
    station_paths, station_order = make_station_boxplot(calls, figure_dir)
    saved_paths.extend(station_paths)
    saved_paths.extend(make_distance_response_scatter(calls, figure_dir))
    saved_paths.extend(make_correlation_heatmap(calls, figure_dir))
    saved_paths.extend(make_severity_violin(calls, figure_dir))
    pair_paths, pair_sample_count = make_numeric_pairplot(calls, figure_dir)
    saved_paths.extend(pair_paths)

    expected_paths = [
        figure_dir / "{0}.{1}".format(name, extension)
        for name in FIGURE_NAMES
        for extension in ["png", "svg"]
    ]
    assert len(expected_paths) == 12
    assert len(saved_paths) == 12
    assert all(path.is_file() and path.stat().st_size > 0 for path in expected_paths)

    log_lines = [
        "Stage 2 static figures",
        "Input read only: data/cleaned_calls.csv",
        "Input rows: {0}".format(len(calls)),
        "Wards: {0}; stations: {1}".format(ward_count, station_count),
        "Severity order: {0}".format(" < ".join(SEVERITY_ORDER)),
        "Station box plot order (median response time): {0}".format(
            ", ".join(station_order)
        ),
        "Pair plot sample: {0} of {1} rows; seed={2}; columns={3}".format(
            pair_sample_count, len(calls), SEED, ", ".join(PAIR_COLUMNS)
        ),
        "Exports: six figures, each saved as 300 dpi PNG and SVG.",
    ]
    log_lines.extend(str(path.relative_to(project_dir)) for path in expected_paths)
    (logs_dir / "stage2_static.log").write_text(
        "\n".join(log_lines) + "\n", encoding="utf-8"
    )
    print("Created and verified 12 figure files.")
    print("Pair plot sample:", pair_sample_count, "rows; seed:", SEED)
    print("Figures:", figure_dir)


if __name__ == "__main__":
    main()
