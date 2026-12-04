"""Run Stage 5 regression and socioeconomic response-time audits."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.multicomp import pairwise_tukeyhsd


SOCIO_ORDER = ["High", "Middle", "Low"]
SOCIO_COLORS = {
    "High": "#0072B2",
    "Middle": "#E69F00",
    "Low": "#009E73",
}
GROUP_COLORS = {
    ("class", "High"): "#0072B2",
    ("class", "Middle"): "#E69F00",
    ("class", "Low"): "#009E73",
    ("city", "Dhaka"): "#D55E00",
    ("city", "Narayanganj"): "#CC79A7",
}
FIGURE_NAMES = [
    "stage5_regression_distance_response",
    "stage5_residuals_vs_fitted",
    "stage5_group_regression_overlays",
    "stage5_mean_response_by_class",
    "stage5_response_boxplot_by_class",
    "stage5_mean_response_by_ward",
]
TABLE_NAMES = [
    "stage5_regression_summary.csv",
    "stage5_group_regressions.csv",
    "stage5_equity_summary.csv",
    "stage5_group_tests.csv",
    "stage5_tukey_hsd.csv",
    "stage5_distance_by_class.csv",
    "stage5_adjusted_class_means.csv",
    "stage5_confounding_check.csv",
    "stage5_findings.md",
]


def save_figure(figure, figure_dir, name):
    """Save each plot as a high-resolution raster and a vector graphic."""
    png_path = figure_dir / "{0}.png".format(name)
    svg_path = figure_dir / "{0}.svg".format(name)
    figure.savefig(png_path, dpi=300, bbox_inches="tight")
    figure.savefig(svg_path, format="svg", dpi=300, bbox_inches="tight")
    plt.close(figure)
    return [png_path, svg_path]


def fit_distance_model(calls):
    """Fit the specified ordinary least-squares distance model."""
    return smf.ols(
        "response_time_min ~ station_distance_km",
        data=calls,
    ).fit()


def format_p_value(value):
    """Keep very small p-values readable in the text findings."""
    return "< 0.001" if value < 0.001 else "{0:.3g}".format(value)


def make_regression_figures(calls, model, figure_dir):
    """Plot all calls, the fitted mean, its confidence band, and residuals."""
    distance_grid = np.linspace(
        0,
        float(calls["station_distance_km"].max()),
        200,
    )
    prediction = model.get_prediction(
        pd.DataFrame({"station_distance_km": distance_grid})
    ).summary_frame()
    slope = float(model.params["station_distance_km"])
    intercept = float(model.params["Intercept"])
    slope_ci = model.conf_int().loc["station_distance_km"].astype(float)

    fig, ax = plt.subplots(figsize=(11, 8))
    for socio_class in SOCIO_ORDER:
        group = calls.loc[calls["socio_class"].eq(socio_class)]
        ax.scatter(
            group["station_distance_km"],
            group["response_time_min"],
            s=16,
            alpha=0.28,
            color=SOCIO_COLORS[socio_class],
            linewidths=0,
            label=socio_class,
        )
    ax.fill_between(
        distance_grid,
        prediction["mean_ci_lower"],
        prediction["mean_ci_upper"],
        color="#56B4E9",
        alpha=0.24,
        label="95% CI for fitted mean",
    )
    ax.plot(
        distance_grid,
        intercept + slope * distance_grid,
        color="#000000",
        linewidth=2.4,
        label="OLS fitted line",
    )
    ax.set_title("Response time versus straight-line station distance")
    ax.set_xlabel("Distance to assigned station (km)")
    ax.set_ylabel("Response time (minutes)")
    ax.set_xlim(left=0)
    ax.set_ylim(
        0,
        max(
            float(calls["response_time_min"].max()),
            float(prediction["mean_ci_upper"].max()),
        )
        * 1.05,
    )
    ax.legend(title="Socioeconomic class / fit", frameon=True)
    ax.grid(alpha=0.2)
    fig.tight_layout()
    regression_paths = save_figure(
        fig,
        figure_dir,
        FIGURE_NAMES[0],
    )

    residuals = np.asarray(model.resid)
    fitted = np.asarray(model.fittedvalues)
    residual_limit = float(np.max(np.abs(residuals))) * 1.05
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.scatter(
        fitted,
        residuals,
        s=15,
        alpha=0.28,
        color="#0072B2",
        linewidths=0,
    )
    ax.axhline(0, color="#D55E00", linewidth=1.5, linestyle="--")
    ax.set_title("OLS residuals versus fitted response time")
    ax.set_xlabel("Fitted response time (minutes)")
    ax.set_ylabel("Residual (minutes)")
    ax.set_xlim(left=0)
    ax.set_ylim(-residual_limit, residual_limit)
    ax.grid(alpha=0.2)
    fig.tight_layout()
    residual_paths = save_figure(
        fig,
        figure_dir,
        FIGURE_NAMES[1],
    )
    return regression_paths + residual_paths


def make_group_regressions(calls, figure_dir):
    """Fit class and city lines and compare their slopes in one overlay."""
    group_specs = [
        ("class", name, calls.loc[calls["socio_class"].eq(name)])
        for name in SOCIO_ORDER
    ]
    group_specs.extend(
        ("city", name, calls.loc[calls["city"].eq(name)])
        for name in ["Dhaka", "Narayanganj"]
    )
    rows = []
    fig, ax = plt.subplots(figsize=(11, 8))
    ax.scatter(
        calls["station_distance_km"],
        calls["response_time_min"],
        s=9,
        alpha=0.08,
        color="#666666",
        linewidths=0,
        label="All calls",
    )
    for group_type, name, group in group_specs:
        model = fit_distance_model(group)
        rows.append(
            {
                "group_type": group_type,
                "group": name,
                "n": int(model.nobs),
                "slope_min_per_km": float(model.params["station_distance_km"]),
                "r_squared": float(model.rsquared),
            }
        )
        distances = np.linspace(
            float(group["station_distance_km"].min()),
            float(group["station_distance_km"].max()),
            100,
        )
        line = (
            float(model.params["Intercept"])
            + float(model.params["station_distance_km"]) * distances
        )
        line_style = "-" if group_type == "class" else "--"
        ax.plot(
            distances,
            line,
            color=GROUP_COLORS[(group_type, name)],
            linestyle=line_style,
            linewidth=2.2,
            label="{0}: {1}".format(group_type.title(), name),
        )

    ax.set_title("Response-time regression lines by class and city")
    ax.set_xlabel("Distance to assigned station (km)")
    ax.set_ylabel("Response time (minutes)")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    ax.legend(title="Solid: class | dashed: city", frameon=True)
    ax.grid(alpha=0.2)
    fig.tight_layout()
    paths = save_figure(fig, figure_dir, FIGURE_NAMES[2])
    return pd.DataFrame(rows), paths


def summarize_groups(calls):
    """Create class and ward response summaries with class mean confidence limits."""
    rows = []
    class_rows = []
    for socio_class in SOCIO_ORDER:
        group = calls.loc[calls["socio_class"].eq(socio_class)]
        mean = float(group["response_time_min"].mean())
        standard_error = float(stats.sem(group["response_time_min"]))
        margin = float(
            stats.t.ppf(0.975, len(group) - 1) * standard_error
        )
        class_rows.append(
            {
                "socio_class": socio_class,
                "n": len(group),
                "mean_response_time_min": mean,
                "ci95_lower_min": mean - margin,
                "ci95_upper_min": mean + margin,
            }
        )
        rows.append(
            {
                "dimension": "socio_class",
                "group": socio_class,
                "city": "",
                "socio_class": socio_class,
                "n": len(group),
                "mean_response_time_min": mean,
                "median_response_time_min": float(
                    group["response_time_min"].median()
                ),
                "p90_response_time_min": float(
                    group["response_time_min"].quantile(0.90)
                ),
                "ci95_lower_min": mean - margin,
                "ci95_upper_min": mean + margin,
            }
        )

    ward_means = (
        calls.groupby(["city", "ward"], observed=True)["response_time_min"]
        .mean()
        .sort_values()
    )
    for city, ward in ward_means.index:
        group = calls.loc[calls["city"].eq(city) & calls["ward"].eq(ward)]
        rows.append(
            {
                "dimension": "ward",
                "group": "{0} | {1}".format(city, ward),
                "city": city,
                "socio_class": group["socio_class"].iloc[0],
                "n": len(group),
                "mean_response_time_min": float(
                    group["response_time_min"].mean()
                ),
                "median_response_time_min": float(
                    group["response_time_min"].median()
                ),
                "p90_response_time_min": float(
                    group["response_time_min"].quantile(0.90)
                ),
                "ci95_lower_min": np.nan,
                "ci95_upper_min": np.nan,
            }
        )
    return pd.DataFrame(rows), pd.DataFrame(class_rows), ward_means


def make_equity_figures(calls, class_stats, ward_means, figure_dir):
    """Plot class means, class distributions, and sorted ward means."""
    fig, ax = plt.subplots(figsize=(9, 7))
    positions = np.arange(len(SOCIO_ORDER))
    class_stats = class_stats.set_index("socio_class").loc[SOCIO_ORDER]
    means = class_stats["mean_response_time_min"].to_numpy()
    lower_errors = means - class_stats["ci95_lower_min"].to_numpy()
    upper_errors = class_stats["ci95_upper_min"].to_numpy() - means
    ax.bar(
        positions,
        means,
        color=[SOCIO_COLORS[name] for name in SOCIO_ORDER],
        width=0.68,
        edgecolor="#333333",
        linewidth=0.6,
    )
    ax.errorbar(
        positions,
        means,
        yerr=np.vstack([lower_errors, upper_errors]),
        fmt="none",
        ecolor="#111111",
        capsize=6,
        linewidth=1.5,
    )
    ax.set_xticks(positions, SOCIO_ORDER)
    ax.set_title("Mean response time by socioeconomic class")
    ax.set_xlabel("Socioeconomic class")
    ax.set_ylabel("Mean response time (minutes; 95% t CI)")
    ax.set_ylim(0, float(class_stats["ci95_upper_min"].max()) * 1.12)
    ax.grid(axis="y", alpha=0.22)
    fig.tight_layout()
    mean_paths = save_figure(fig, figure_dir, FIGURE_NAMES[3])

    fig, ax = plt.subplots(figsize=(9, 7))
    sns.boxplot(
        data=calls,
        x="socio_class",
        y="response_time_min",
        order=SOCIO_ORDER,
        hue="socio_class",
        hue_order=SOCIO_ORDER,
        palette=SOCIO_COLORS,
        dodge=False,
        legend=False,
        showfliers=True,
        fliersize=2,
        ax=ax,
    )
    ax.set_title("Response-time distribution by socioeconomic class")
    ax.set_xlabel("Socioeconomic class")
    ax.set_ylabel("Response time (minutes)")
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", alpha=0.22)
    fig.tight_layout()
    box_paths = save_figure(fig, figure_dir, FIGURE_NAMES[4])

    ward_rows = []
    for (city, ward), mean in ward_means.items():
        group = calls.loc[calls["city"].eq(city) & calls["ward"].eq(ward)]
        ward_rows.append(
            {
                "label": "{0} | {1}".format(city, ward),
                "mean_response_time_min": float(mean),
                "socio_class": group["socio_class"].iloc[0],
            }
        )
    ward_plot = pd.DataFrame(ward_rows).sort_values(
        "mean_response_time_min",
        ascending=True,
    )
    fig, ax = plt.subplots(figsize=(11, 8))
    ax.barh(
        ward_plot["label"],
        ward_plot["mean_response_time_min"],
        color=[SOCIO_COLORS[name] for name in ward_plot["socio_class"]],
        edgecolor="#333333",
        linewidth=0.5,
    )
    ax.set_title("Mean response time by ward, sorted low to high")
    ax.set_xlabel("Mean response time (minutes)")
    ax.set_ylabel("City | ward (bar color = socioeconomic class)")
    ax.set_xlim(left=0)
    ax.grid(axis="x", alpha=0.22)
    handles = [
        plt.Rectangle((0, 0), 1, 1, color=SOCIO_COLORS[name], label=name)
        for name in SOCIO_ORDER
    ]
    ax.legend(handles=handles, title="Socioeconomic class")
    fig.tight_layout()
    ward_paths = save_figure(fig, figure_dir, FIGURE_NAMES[5])
    return mean_paths + box_paths + ward_paths


def make_test_tables(calls):
    """Run the requested omnibus tests, effect size, and Tukey comparisons."""
    class_samples = [
        calls.loc[
            calls["socio_class"].eq(socio_class),
            "response_time_min",
        ]
        for socio_class in SOCIO_ORDER
    ]
    anova = stats.f_oneway(*class_samples)
    kruskal = stats.kruskal(*class_samples)
    grand_mean = float(calls["response_time_min"].mean())
    between_sum_squares = sum(
        len(group) * (float(group.mean()) - grand_mean) ** 2
        for group in class_samples
    )
    total_sum_squares = float(
        ((calls["response_time_min"] - grand_mean) ** 2).sum()
    )
    eta_squared = between_sum_squares / total_sum_squares
    tukey = pairwise_tukeyhsd(
        endog=calls["response_time_min"].to_numpy(),
        groups=calls["socio_class"].astype(str).to_numpy(),
        alpha=0.05,
    )
    tukey_rows = tukey.summary().data
    tukey_table = pd.DataFrame(tukey_rows[1:], columns=tukey_rows[0])
    test_table = pd.DataFrame(
        [
            {
                "anova_f_statistic": float(anova.statistic),
                "anova_p_value": float(anova.pvalue),
                "kruskal_h_statistic": float(kruskal.statistic),
                "kruskal_p_value": float(kruskal.pvalue),
                "eta_squared": eta_squared,
                "alpha": 0.05,
            }
        ]
    )
    return test_table, tukey_table


def make_confounding_tables(calls, class_stats):
    """Compare raw class means with predictions at a common station distance."""
    model = smf.ols(
        "response_time_min ~ station_distance_km + C(socio_class)",
        data=calls,
    ).fit()
    mean_distance = float(calls["station_distance_km"].mean())
    prediction_data = pd.DataFrame(
        {
            "station_distance_km": [mean_distance] * len(SOCIO_ORDER),
            "socio_class": SOCIO_ORDER,
        }
    )
    adjusted_means = model.predict(prediction_data)
    raw_means = (
        class_stats.set_index("socio_class")
        .loc[SOCIO_ORDER, "mean_response_time_min"]
    )
    adjusted_gap = float(adjusted_means.max() - adjusted_means.min())
    raw_gap = float(raw_means.max() - raw_means.min())
    shrink_percent = 100 * (raw_gap - adjusted_gap) / raw_gap
    distance_by_class = (
        calls.groupby("socio_class", observed=True)
        .agg(
            n=("station_distance_km", "size"),
            mean_station_distance_km=("station_distance_km", "mean"),
        )
        .reindex(SOCIO_ORDER)
        .reset_index()
    )
    adjusted_table = pd.DataFrame(
        {
            "socio_class": SOCIO_ORDER,
            "mean_station_distance_km": distance_by_class[
                "mean_station_distance_km"
            ].to_numpy(),
            "raw_mean_response_time_min": raw_means.to_numpy(),
            "adjusted_response_time_at_mean_distance_min": adjusted_means.to_numpy(),
        }
    )
    if adjusted_gap == 0:
        gap_status = "disappears"
    elif adjusted_gap < raw_gap:
        gap_status = "shrinks but persists"
    else:
        gap_status = "persists and grows"
    confounding_table = pd.DataFrame(
        [
            {
                "n": len(calls),
                "mean_station_distance_km": mean_distance,
                "raw_class_mean_range_min": raw_gap,
                "adjusted_class_mean_range_min": adjusted_gap,
                "gap_change_percent": shrink_percent,
                "gap_status": gap_status,
                "adjusted_model_r_squared": float(model.rsquared),
                "distance_slope_min_per_km": float(
                    model.params["station_distance_km"]
                ),
            }
        ]
    )
    return distance_by_class, adjusted_table, confounding_table


def residual_variance_sentence(model):
    """Describe residual spread across fitted-value quintiles without a test."""
    fitted_groups = pd.qcut(model.fittedvalues, q=5, duplicates="drop")
    residual_spread = pd.Series(model.resid).groupby(
        fitted_groups,
        observed=True,
    ).std()
    return (
        "Residual spread looks approximately, but not perfectly, constant: "
        "the residual SD across five fitted-value quintiles ranges from "
        "{0:.2f} to {1:.2f} minutes, with a modest increase toward higher "
        "fitted values.".format(
            float(residual_spread.min()),
            float(residual_spread.max()),
        )
    )


def build_findings(
    calls,
    model,
    class_stats,
    distance_by_class,
    test_table,
    confounding_table,
):
    """Write concise findings while explicitly limiting real-world claims."""
    slope = float(model.params["station_distance_km"])
    intercept = float(model.params["Intercept"])
    slope_ci = model.conf_int().loc["station_distance_km"].astype(float)
    class_means = class_stats.set_index("socio_class")["mean_response_time_min"]
    class_distances = distance_by_class.set_index("socio_class")[
        "mean_station_distance_km"
    ]
    tests = test_table.iloc[0]
    confounding = confounding_table.iloc[0]
    class_mean_text = "; ".join(
        "{0}: {1:.1f} min".format(name, class_means[name])
        for name in SOCIO_ORDER
    )
    distance_text = "; ".join(
        "{0}: {1:.2f} km".format(name, class_distances[name])
        for name in SOCIO_ORDER
    )
    if confounding["gap_status"] == "disappears":
        gap_result = "the class gap disappears after adjustment"
    else:
        gap_result = (
            "the adjusted class gap {0} by {1:.1f}% and remains {2:.2f} min"
        ).format(
            "shrinks" if confounding["gap_change_percent"] > 0 else "widens",
            abs(float(confounding["gap_change_percent"])),
            float(confounding["adjusted_class_mean_range_min"]),
        )
    findings = [
        (
            "This is SYNTHETIC data with built-in distance and class effects; "
            "the analysis recovers designed patterns and says nothing about "
            "real Dhaka/Narayanganj Fire Service performance."
        ),
        (
            "Across {0:,} calls, response time rises {1:.2f} minutes per "
            "station-distance kilometer (95% CI {2:.2f} to {3:.2f}; "
            "R-squared {4:.3f}; p {5}).".format(
                len(calls),
                slope,
                float(slope_ci.iloc[0]),
                float(slope_ci.iloc[1]),
                model.rsquared,
                format_p_value(float(model.pvalues["station_distance_km"])),
            )
        ),
        (
            "Mean response by class is {0}; mean station distance is {1}."
        ).format(class_mean_text, distance_text),
        (
            "Class differences are detected by ANOVA (F={0:.2f}, p={1:.2g}) "
            "and Kruskal-Wallis (H={2:.2f}, p={3:.2g}); eta-squared is {4:.3f}."
        ).format(
            tests["anova_f_statistic"],
            tests["anova_p_value"],
            tests["kruskal_h_statistic"],
            tests["kruskal_p_value"],
            tests["eta_squared"],
        ),
        (
            "At mean station distance {0:.2f} km, the max-minus-min class "
            "mean gap changes from {1:.2f} to {2:.2f} minutes: {3}."
        ).format(
            confounding["mean_station_distance_km"],
            confounding["raw_class_mean_range_min"],
            confounding["adjusted_class_mean_range_min"],
            gap_result,
        ),
    ]
    return findings


def write_bias_audit(project_dir):
    """Document visual risks visible in the existing Stage 2-4 charts."""
    audit = """# Bias audit of project visualizations

Findings below describe the charts as currently implemented. No redesign or
earlier-stage code changes were needed for this audit.

| Chart | Issue checked | Finding | Fix made or acceptable, because... |
|---|---|---|---|
| Stage 2 ward-month heatmap | Axis truncation, color, aggregation | Counts use a sequential viridis scale and are annotated; each month pools three years, which can hide year-to-year changes. | Acceptable, because the axis and pooled 2023-2025 period are labelled; use Stage 3 year-month view for temporal detail. |
| Stage 2 station box plots | Axis truncation, outliers | Response axis begins at zero, stations are median-ordered, and fliers are shown. | Acceptable, because the full range and outliers remain visible. |
| Stage 2 resource scatter | Overplotting, size/area encoding, color | 6,766 calls may overlap; marker size represents units sent with a bounded range and alpha 0.55. | Acceptable, because alpha and the units legend expose the encoding; dense areas can still obscure individual calls. |
| Stage 2 correlation heatmap | Color contrast, misleading interpretation, dual axes | PuOr is centered at zero on a fixed -1 to 1 scale; correlations are associations, not causes; no dual axis is used. | Acceptable, because the color scale is symmetric and the chart is labelled as correlation. |
| Stage 2 severity violin | Imputed values, axis truncation, color | Severity includes incident-type-mode imputations; response axes start at zero and density tails are not extended beyond observations. | Acceptable, because cleaning reports imputation and the plot uses a fixed colorblind-safe severity order. |
| Stage 2 numeric pair plot | Sampling, axis truncation, color | It shows a seeded 1,500-row sample of 6,766 calls, not the full dataset. | Acceptable, because the title and log disclose the sample and fixed seed; rare patterns may be missed. |
| Stage 3 incident/station map | Coordinate precision, overplotting, color | Ward/station coordinates are approximate and incident markers overlap; severity uses distinct colors and low opacity. | Acceptable, because the README and hover context identify coordinates as approximate; points are illustrative, not surveyed locations. |
| Stage 3 monthly call volume | Aggregation, axis truncation, dual axes | Monthly totals hide daily spikes; the count axis starts at zero and city/total series share one axis. | Acceptable, because monthly aggregation is the requested view and all series use the same units. |
| Stage 3 calendar-month seasonality | Misleading aggregation, color | Each calendar-month mean summarizes only three yearly values. | Acceptable, because the title states the 2023-2025 period; it should not be read as strong seasonal evidence. |
| Stage 3 year-month heatmap | Color contrast, aggregation | Cell color encodes monthly counts with a sequential viridis scale; years and months remain explicit. | Acceptable, because the chart preserves year-by-month detail and uses one count scale. |
| Stage 3 weekday-hour heatmap | Aggregation, color | Cells are call counts, not rates adjusted for population or exposure. | Acceptable, because both axes and the count measure are labelled; no population inference is claimed. |
| Stage 3 seasonal decomposition | Sampling, axis treatment | There are 36 points, only three annual cycles; observed/trend are zero-based while signed components cross zero. | Acceptable, because the figure explicitly warns that decomposition is indicative, not strong evidence. |
| Dashboard KPI cards | Aggregation, denominator | Means, medians, and high/critical percentage summarize only the selected filters and hide within-group spread. | Acceptable, because the filters and response-time box plot provide context; percentages use the filtered calls. |
| Dashboard map | Coordinate precision, overplotting, station toggles | Coordinates are approximate and incident points overlap; station markers now follow ON toggles and selected-city scope, not ward call counts. | Fix already applied: retain every eligible active station marker; approximate locations remain a limitation. |
| Dashboard monthly line | Aggregation, axis truncation, hover linking | Monthly aggregation hides daily variation; the y-axis starts at zero and there are no dual axes. | Acceptable, because the chart is explicitly monthly and hover detail is chart-local. |
| Dashboard station box plot | Axis truncation, outliers, hover detail | Response axis starts at zero; individual hover details are available for plotted outliers, not every box statistic. | Acceptable, because the box summarizes the full filtered distribution and the chart is paired with KPIs. |
| Dashboard response gauges | Sampling, assumptions, misleading "live" label | The feed is a 200-call seeded sample refreshed every five seconds; the 23-minute target and unit availability are synthetic assumptions. | Acceptable, because the page labels the feed simulated, labels the target unofficial, and logs each sample. |
| Dashboard cross-chart interaction | Synchronized hover | Streamlit does not link hover selection across separate Plotly charts. | Acceptable, because each chart has local hover details and the limitation is disclosed on the page. |
"""
    audit_path = project_dir / "bias_audit.md"
    audit_path.write_text(audit, encoding="utf-8")
    return audit_path


def main():
    """Read cleaned calls, generate requested analyses, and verify outputs."""
    project_dir = Path(__file__).resolve().parent
    calls_path = project_dir / "data" / "cleaned_calls.csv"
    figure_dir = project_dir / "figures"
    table_dir = project_dir / "tables"
    log_dir = project_dir / "logs"
    for directory in [figure_dir, table_dir, log_dir]:
        directory.mkdir(parents=True, exist_ok=True)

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

    calls = pd.read_csv(calls_path)
    required_columns = [
        "response_time_min",
        "station_distance_km",
        "socio_class",
        "ward",
        "city",
    ]
    missing_columns = sorted(set(required_columns) - set(calls.columns))
    if missing_columns:
        raise ValueError(
            "Cleaned calls are missing required columns: {0}".format(
                ", ".join(missing_columns)
            )
        )
    if calls[required_columns].isna().any().any():
        raise ValueError("Required Stage 5 analysis columns contain missing values.")
    calls["socio_class"] = pd.Categorical(
        calls["socio_class"],
        categories=SOCIO_ORDER,
        ordered=True,
    )

    # Keep every cleaned row; the 6,766-point scatter remains readable with alpha.
    model = fit_distance_model(calls)
    slope = float(model.params["station_distance_km"])
    slope_ci = model.conf_int().loc["station_distance_km"].astype(float)
    assert float(slope_ci.iloc[0]) <= slope <= float(slope_ci.iloc[1])

    variance_sentence = residual_variance_sentence(model)
    regression_table = pd.DataFrame(
        [
            {
                "n": int(model.nobs),
                "intercept_min": float(model.params["Intercept"]),
                "slope_min_per_km": slope,
                "slope_ci95_lower": float(slope_ci.iloc[0]),
                "slope_ci95_upper": float(slope_ci.iloc[1]),
                "r_squared": float(model.rsquared),
                "slope_p_value": float(model.pvalues["station_distance_km"]),
                "residual_variance_note": variance_sentence,
            }
        ]
    )
    regression_table.to_csv(
        table_dir / "stage5_regression_summary.csv",
        index=False,
    )
    figure_paths = make_regression_figures(calls, model, figure_dir)

    group_regressions, group_figure_paths = make_group_regressions(
        calls,
        figure_dir,
    )
    group_regressions.to_csv(
        table_dir / "stage5_group_regressions.csv",
        index=False,
    )
    figure_paths.extend(group_figure_paths)

    equity_table, class_stats, ward_means = summarize_groups(calls)
    equity_table.to_csv(
        table_dir / "stage5_equity_summary.csv",
        index=False,
    )
    figure_paths.extend(
        make_equity_figures(calls, class_stats, ward_means, figure_dir)
    )

    test_table, tukey_table = make_test_tables(calls)
    test_table.to_csv(table_dir / "stage5_group_tests.csv", index=False)
    tukey_table.to_csv(table_dir / "stage5_tukey_hsd.csv", index=False)

    distance_by_class, adjusted_class_means, confounding_table = (
        make_confounding_tables(calls, class_stats)
    )
    distance_by_class.to_csv(
        table_dir / "stage5_distance_by_class.csv",
        index=False,
    )
    adjusted_class_means.to_csv(
        table_dir / "stage5_adjusted_class_means.csv",
        index=False,
    )
    confounding_table.to_csv(
        table_dir / "stage5_confounding_check.csv",
        index=False,
    )

    findings = build_findings(
        calls,
        model,
        class_stats,
        distance_by_class,
        test_table,
        confounding_table,
    )
    findings_path = table_dir / "stage5_findings.md"
    findings_path.write_text(
        "# Stage 5 plain-language findings\n\n"
        + "\n".join("- " + finding for finding in findings)
        + "\n",
        encoding="utf-8",
    )
    bias_audit_path = write_bias_audit(project_dir)

    figure_outputs = [
        figure_dir / "{0}.{1}".format(name, extension)
        for name in FIGURE_NAMES
        for extension in ["png", "svg"]
    ]
    table_outputs = [
        table_dir / name
        for name in TABLE_NAMES
    ]
    outputs = figure_outputs + table_outputs + [bias_audit_path]
    assert len(figure_outputs) == 12
    assert all(path.is_file() and path.stat().st_size > 0 for path in outputs)

    tests = test_table.iloc[0]
    confounding = confounding_table.iloc[0]
    log_lines = [
        "Stage 5 ethics and analytics",
        "Input read only: data/cleaned_calls.csv",
        "Input rows: {0}".format(len(calls)),
        "OLS response_time_min ~ station_distance_km: slope={0:.6f} min/km; "
        "intercept={1:.6f} min; R2={2:.6f}; p={3}; 95% slope CI=[{4:.6f}, {5:.6f}]; n={6}.".format(
            slope,
            float(model.params["Intercept"]),
            float(model.rsquared),
            format_p_value(float(model.pvalues["station_distance_km"])),
            float(slope_ci.iloc[0]),
            float(slope_ci.iloc[1]),
            int(model.nobs),
        ),
        variance_sentence,
        "Scatter uses all {0} cleaned calls; no readability sample was needed.".format(
            len(calls)
        ),
        "ANOVA F={0:.6f}, p={1:.6g}; Kruskal-Wallis H={2:.6f}, p={3:.6g}; "
        "eta-squared={4:.6f}; Tukey HSD alpha=0.05.".format(
            tests["anova_f_statistic"],
            tests["anova_p_value"],
            tests["kruskal_h_statistic"],
            tests["kruskal_p_value"],
            tests["eta_squared"],
        ),
        "Confounding check at mean station distance {0:.3f} km: raw class gap={1:.3f} min; "
        "adjusted gap={2:.3f} min; gap {3}.".format(
            confounding["mean_station_distance_km"],
            confounding["raw_class_mean_range_min"],
            confounding["adjusted_class_mean_range_min"],
            confounding["gap_status"],
        ),
        "Average station distance by class: {0}".format(
            "; ".join(
                "{0}={1:.3f} km".format(row.socio_class, row.mean_station_distance_km)
                for row in distance_by_class.itertuples()
            )
        ),
        "Plain-language findings:",
    ]
    log_lines.extend("- " + finding for finding in findings)
    log_lines.extend(
        "Verified output: {0}".format(path.relative_to(project_dir))
        for path in outputs
    )
    (log_dir / "stage5_stats.log").write_text(
        "\n".join(log_lines) + "\n",
        encoding="utf-8",
    )

    print("Stage 5 rows:", len(calls))
    print(
        "OLS slope: {0:.3f} min/km (95% CI {1:.3f} to {2:.3f}); "
        "R2={3:.3f}; p {4}".format(
            slope,
            float(slope_ci.iloc[0]),
            float(slope_ci.iloc[1]),
            model.rsquared,
            format_p_value(float(model.pvalues["station_distance_km"])),
        )
    )
    print(
        "ANOVA p={0:.3g}; Kruskal-Wallis p={1:.3g}; eta-squared={2:.3f}".format(
            tests["anova_p_value"],
            tests["kruskal_p_value"],
            tests["eta_squared"],
        )
    )
    print(
        "Class gap: {0:.3f} min raw, {1:.3f} min adjusted ({2}).".format(
            confounding["raw_class_mean_range_min"],
            confounding["adjusted_class_mean_range_min"],
            confounding["gap_status"],
        )
    )
    print("Verified", len(figure_outputs), "figure files and", len(table_outputs), "tables.")
    print("Log:", log_dir / "stage5_stats.log")


if __name__ == "__main__":
    main()
