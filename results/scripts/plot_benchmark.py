from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
RESULTS_DIR = SCRIPT_DIR.parent
RAW_DIR = RESULTS_DIR / "raw"
DERIVED_DIR = RESULTS_DIR / "derived"
GRAPHICS_DIR = RESULTS_DIR / "graphics"


def find_outliers_iqr(
        df: pd.DataFrame,
        col: str = "ms",
        k: float = 3.0,
        only_outliers: bool = False,
) -> pd.DataFrame:
    group_cols = ["solver", "strategy", "chunkSize", "threads"]
    parts = []

    for keys, grp in df.groupby(group_cols, dropna=False):
        q1 = grp[col].quantile(0.25)
        q3 = grp[col].quantile(0.75)
        iqr = q3 - q1
        lower = q1 - k * iqr
        upper = q3 + k * iqr
        median_val = grp[col].median()

        out_df = grp.copy()
        out_df["row_idx"] = out_df.index
        out_df["q1_ms"] = q1
        out_df["q3_ms"] = q3
        out_df["iqr_ms"] = iqr
        out_df["median_ms"] = median_val
        out_df["lower_fence"] = lower
        out_df["upper_fence"] = upper
        out_df["is_outlier_lower"] = out_df[col] < lower
        out_df["is_outlier_upper"] = out_df[col] > upper
        out_df["is_outlier"] = out_df["is_outlier_lower"] | out_df["is_outlier_upper"]
        out_df["ratio_to_median"] = np.where(
            median_val > 0, out_df[col] / median_val, np.nan
        )

        if only_outliers:
            out_df = out_df[out_df["is_outlier"]]

        parts.append(out_df)

    if not parts:
        return pd.DataFrame()

    return pd.concat(parts, ignore_index=True)


def load_and_summarize(
        csv_path: str | Path = RAW_DIR / "benchmark.csv", sep: str = ";"
) -> tuple[pd.DataFrame, dict]:
    df = pd.read_csv(csv_path, sep=sep)
    summary = (
        df.groupby(["solver", "strategy", "chunkSize", "threads"])["ms"]
        .agg(
            count="count",
            mean_ms="mean",
            std_ms="std",
            q25_ms=lambda s: s.quantile(0.25),
            median_ms="median",
            q75_ms=lambda s: s.quantile(0.75),
            min_ms="min",
            max_ms="max",
        )
        .reset_index()
    )
    summary["iqr_ms"] = summary["q75_ms"] - summary["q25_ms"]

    seq_medians = (
        summary[summary["strategy"] == "sequential"]
        .set_index("solver")["median_ms"]
        .to_dict()
    )
    summary["speedup"] = summary["solver"].map(seq_medians) / summary["median_ms"]
    summary["efficiency"] = summary["speedup"] / summary["threads"]
    return summary, seq_medians


def plot_boxplot(
        df: pd.DataFrame,
        solver_name: str,
        threads_list: list[int] | None = None,
        out_dir: Path = GRAPHICS_DIR / "Outliers",
) -> None:
    if threads_list is None:
        threads_list = [1, 2, 4, 8, 12]

    solver_slug = solver_name.lower()
    out_dir.mkdir(parents=True, exist_ok=True)

    for t in threads_list:
        sub = df[
            (df["solver"] == solver_name)
            & (df["threads"] == t)
            & (df["strategy"] != "sequential")
            ]
        if sub.empty:
            continue

        fig, ax = plt.subplots(figsize=(7.5, 4.5))
        sub.boxplot(column="ms", by=["chunkSize", "strategy"], ax=ax, rot=35)
        fig.suptitle("")
        ax.set_title(f"Distribuição e Outliers — {solver_name} ({t} threads, 30 Reps)")
        ax.set_xlabel("(chunkSize, strategy)")
        ax.set_ylabel("Tempo (ms)")
        plt.tight_layout()
        plt.savefig(out_dir / f"boxplot_{solver_slug}_{t}t.png", dpi=220)
        plt.close()


def plot_individual_speedups(summary: pd.DataFrame) -> None:
    strategy_labels = {
        "dynamic": "dynamic (FIFO)",
        "difficulty_informed": "difficulty_informed (desc)",
        "difficulty_informed_asc": "difficulty_informed_asc (asc)",
    }
    markers = {
        "dynamic": "o",
        "difficulty_informed": "s",
        "difficulty_informed_asc": "^",
    }
    thread_ticks = [1, 2, 4, 8, 12]
    out_dir = GRAPHICS_DIR / "Speedup"
    out_dir.mkdir(parents=True, exist_ok=True)

    for solver_name in ["BRUTE_FORCE", "SAT"]:
        solver_slug = solver_name.lower()
        for cs in [1, 4, 8, 16]:
            fig, ax = plt.subplots(figsize=(6.4, 4.2))
            sub = summary[
                (summary["solver"] == solver_name)
                & (summary["chunkSize"] == cs)
                & (summary["strategy"] != "sequential")
                ]
            for strat in ["dynamic", "difficulty_informed", "difficulty_informed_asc"]:
                s_data = sub[sub["strategy"] == strat].sort_values("threads")
                ax.plot(
                    s_data["threads"],
                    s_data["speedup"],
                    marker=markers[strat],
                    linewidth=2.2,
                    markersize=6,
                    label=strategy_labels[strat],
                )

            ax.plot(
                thread_ticks,
                thread_ticks,
                linestyle="--",
                color="gray",
                alpha=0.55,
                linewidth=1.3,
                label="Linear ideal",
            )
            ax.set_title(
                f"{solver_name} — Speedup (Mediana, chunkSize = {cs})",
                fontsize=11.5,
                fontweight="bold",
                pad=10,
            )
            ax.set_xlabel("Número de Threads")
            ax.set_ylabel("Speedup ($S_p = T_{\\text{seq,med}} / T_{p,\\text{med}}$)")
            ax.set_xticks(thread_ticks)
            ax.set_ylim(0.8, max(4.3, sub["speedup"].max() * 1.18))
            ax.legend(loc="upper left", fontsize=8.5, frameon=True)

            plt.tight_layout()
            plt.savefig(out_dir / f"speedup_{solver_slug}_c{cs}.png", dpi=220)
            plt.close()


def plot_individual_efficiencies(summary: pd.DataFrame) -> None:
    strategy_labels = {
        "dynamic": "dynamic (FIFO)",
        "difficulty_informed": "difficulty_informed (desc)",
        "difficulty_informed_asc": "difficulty_informed_asc (asc)",
    }
    markers = {
        "dynamic": "o",
        "difficulty_informed": "s",
        "difficulty_informed_asc": "^",
    }
    thread_ticks = [1, 2, 4, 8, 12]
    out_dir = GRAPHICS_DIR / "Efficiency"
    out_dir.mkdir(parents=True, exist_ok=True)

    for solver_name in ["BRUTE_FORCE", "SAT"]:
        solver_slug = solver_name.lower()
        for cs in [1, 4, 8, 16]:
            fig, ax = plt.subplots(figsize=(6.4, 4.2))
            sub = summary[
                (summary["solver"] == solver_name)
                & (summary["chunkSize"] == cs)
                & (summary["strategy"] != "sequential")
                ]
            for strat in ["dynamic", "difficulty_informed", "difficulty_informed_asc"]:
                s_data = sub[sub["strategy"] == strat].sort_values("threads")
                ax.plot(
                    s_data["threads"],
                    s_data["efficiency"] * 100.0,
                    marker=markers[strat],
                    linewidth=2.2,
                    markersize=6,
                    label=strategy_labels[strat],
                    )

            ax.axhline(
                100.0,
                linestyle="--",
                color="gray",
                alpha=0.55,
                linewidth=1.3,
                label="Eficiência ideal (100%)",
            )
            ax.set_title(
                f"{solver_name} — Eficiência Paralela (Mediana, chunkSize = {cs})",
                fontsize=11.5,
                fontweight="bold",
                pad=10,
            )
            ax.set_xlabel("Número de Threads ($p$)")
            ax.set_ylabel("Eficiência ($E_p = S_p / p$) [%]")
            ax.set_xticks(thread_ticks)
            ax.set_ylim(0, 115)
            ax.legend(loc="upper right", fontsize=8.5, frameon=True)

            plt.tight_layout()
            plt.savefig(out_dir / f"efficiency_{solver_slug}_c{cs}.png", dpi=220)
            plt.close()


def plot_category_times(
        csv_path: Path = RAW_DIR / "puzzle_times.csv",
        out_dir: Path = GRAPHICS_DIR,
        sep: str = ";",
        log_scale: bool = True,
) -> None:
    df = pd.read_csv(csv_path, sep=sep)
    category_order = ["easy", "medium", "hard", "very_hard"]
    category_labels = ["Easy", "Medium", "Hard", "Very Hard"]

    df["category"] = pd.Categorical(
        df["category"].str.lower(),
        categories=category_order,
        ordered=True,
    )
    df = df.dropna(subset=["category"])

    out_dir.mkdir(parents=True, exist_ok=True)

    for solver_name in df["solver"].unique():
        solver_slug = solver_name.lower()
        sub = df[df["solver"] == solver_name]

        data_by_cat = [
            sub[sub["category"] == cat]["ms"].dropna().to_numpy()
            for cat in category_order
        ]

        fig, ax = plt.subplots(figsize=(6.8, 4.4))
        bp = ax.boxplot(
            data_by_cat,
            tick_labels=category_labels,
            patch_artist=True,
            showfliers=True,
            flierprops=dict(marker="o", markersize=3, alpha=0.35),
            medianprops=dict(color="black", linewidth=1.6),
        )

        colors = ["#a6bddb", "#74a9cf", "#2b8cbe", "#045a8d"]
        for patch, color in zip(bp["boxes"], colors):
            patch.set_facecolor(color)
            patch.set_alpha(0.85)

        if log_scale:
            ax.set_yscale("log")

        for idx, vals in enumerate(data_by_cat, start=1):
            if len(vals) > 0:
                med = np.median(vals)
                ax.text(
                    idx,
                    med * (1.25 if log_scale else 1.05),
                    f"{med:.2f} ms",
                    ha="center",
                    va="bottom",
                    fontsize=8,
                    fontweight="bold",
                    )

        ax.set_title(
            f"Tempo por Categoria de Dificuldade — {solver_name} (30 reps)",
            fontsize=11,
            fontweight="bold",
            pad=10,
        )
        ax.set_xlabel("Categoria de Dificuldade")
        ax.set_ylabel("Tempo por Puzzle (ms)" + (" [escala log]" if log_scale else ""))
        ax.grid(axis="y", linestyle="--", alpha=0.4)

        plt.tight_layout()
        plt.savefig(out_dir / f"category_times_{solver_slug}.png", dpi=220)
        plt.close()


def plot_seq_vs_parallel(summary: pd.DataFrame, seq_medians: dict, cs: int = 1) -> None:
    strategy_labels = {
        "dynamic": "dynamic (FIFO)",
        "difficulty_informed": "difficulty_informed (desc)",
        "difficulty_informed_asc": "difficulty_informed_asc (asc)",
    }
    markers = {
        "dynamic": "o",
        "difficulty_informed": "s",
        "difficulty_informed_asc": "^",
    }
    thread_ticks = [1, 2, 4, 8, 12]
    out_dir = GRAPHICS_DIR / "SEQvsPAR"
    out_dir.mkdir(parents=True, exist_ok=True)

    for solver_name in ["BRUTE_FORCE", "SAT"]:
        solver_slug = solver_name.lower()
        seq_val = seq_medians[solver_name]

        fig, ax = plt.subplots(figsize=(6.6, 4.3))
        sub = summary[
            (summary["solver"] == solver_name)
            & (summary["chunkSize"] == cs)
            & (summary["strategy"] != "sequential")
            ]

        for strat in ["dynamic", "difficulty_informed", "difficulty_informed_asc"]:
            s_data = sub[sub["strategy"] == strat].sort_values("threads")
            yerr_low = np.maximum(0.0, (s_data["median_ms"] - s_data["q25_ms"]).to_numpy())
            yerr_high = np.maximum(0.0, (s_data["q75_ms"] - s_data["median_ms"]).to_numpy())
            ax.errorbar(
                s_data["threads"],
                s_data["median_ms"],
                yerr=[yerr_low, yerr_high],
                marker=markers[strat],
                linewidth=2.0,
                markersize=6,
                capsize=3,
                label=strategy_labels[strat],
            )

        ax.axhline(
            seq_val,
            linestyle="--",
            color="crimson",
            linewidth=1.6,
            label=f"Sequencial mediana ({seq_val:.1f} ms)",
        )

        ax.set_title(
            f"{solver_name} — Tempo Sequencial vs. Paralelo (Mediana/IQR, chunkSize={cs})",
            fontsize=11,
            fontweight="bold",
            pad=10,
        )
        ax.set_xlabel("Número de Threads")
        ax.set_ylabel("Mediana do Tempo do Lote (ms)")
        ax.set_xticks(thread_ticks)
        ax.legend(fontsize=8.2, frameon=True)

        plt.tight_layout()
        plt.savefig(out_dir / f"seq_vs_parallel_{solver_slug}_c{cs}.png", dpi=220)
        plt.close()


def main() -> None:
    plt.rcParams.update({
        "figure.dpi": 150,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "font.size": 10,
    })

    csv_path = RAW_DIR / "benchmark.csv"
    sep = ";"

    DERIVED_DIR.mkdir(parents=True, exist_ok=True)
    GRAPHICS_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(csv_path, sep=sep)
    outliers_df = find_outliers_iqr(df, col="ms", k=3.0, only_outliers=False)
    outliers_file = DERIVED_DIR / "outliers.csv"
    outliers_df.to_csv(outliers_file, sep=sep, index=False)

    n_outliers = int(outliers_df["is_outlier"].sum()) if not outliers_df.empty else 0
    print(
        f"Total de registos em outliers.csv: {len(outliers_df)} | "
        f"Marcados como outlier (IQR 3.0x): {n_outliers}"
    )
    summary, seq_medians = load_and_summarize(csv_path, sep=sep)
    summary["efficiency_pct"] = summary["efficiency"] * 100.0
    summary.to_csv(DERIVED_DIR / "summary_metrics.csv", sep=sep, index=False)

    plot_individual_efficiencies(summary)
    plot_individual_speedups(summary)
    for cs in [1, 4, 8, 16]:
        plot_seq_vs_parallel(summary, seq_medians, cs=cs)

    threads_list = [1, 2, 4, 8, 12]
    plot_boxplot(df, "SAT", threads_list=threads_list)
    plot_boxplot(df, "BRUTE_FORCE", threads_list=threads_list)

    category_csv = RAW_DIR / "puzzle_times.csv"
    if category_csv.exists():
        plot_category_times(csv_path=category_csv, out_dir=GRAPHICS_DIR, sep=sep)
        print(f"Gráficos por categoria gerados a partir de {category_csv}.")
    else:
        print(f"Aviso: {category_csv} não encontrado; a saltar gráficos por categoria.")

    print("Gráficos gerados com sucesso.")


if __name__ == "__main__":
    main()