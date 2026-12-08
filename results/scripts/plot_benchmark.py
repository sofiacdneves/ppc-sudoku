from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def find_outliers_iqr(df: pd.DataFrame, col: str = "ms", k: float = 1.5) -> pd.DataFrame:
    group_cols = ["solver", "strategy", "chunkSize", "threads"]
    rows = []

    for keys, grp in df.groupby(group_cols):
        q1 = grp[col].quantile(0.25)
        q3 = grp[col].quantile(0.75)
        iqr = q3 - q1
        lower = q1 - k * iqr
        upper = q3 + k * iqr

        mask = (grp[col] < lower) | (grp[col] > upper)
        for idx, r in grp[mask].iterrows():
            rows.append({
                "row_idx": idx,
                "solver": keys[0],
                "strategy": keys[1],
                "chunkSize": keys[2],
                "threads": keys[3],
                "ms": r[col],
                "median_ms": grp[col].median(),
                "upper_fence": upper,
                "ratio_to_median": r[col] / grp[col].median() if grp[col].median() > 0 else np.nan,
            })

    return pd.DataFrame(rows)


def plot_12t_boxplot(df: pd.DataFrame, solver_name: str, out_path: str) -> None:
    sub = df[
        (df["solver"] == solver_name)
        & (df["threads"] == 12)
        & (df["strategy"] != "sequential")
        ]
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    sub.boxplot(column="ms", by=["chunkSize", "strategy"], ax=ax, rot=35)
    fig.suptitle("")
    ax.set_title(f"Distribuição e Outliers — {solver_name} a 12 Threads (30 Reps)")
    ax.set_xlabel("(chunkSize, strategy)")
    ax.set_ylabel("Tempo (ms)")
    plt.tight_layout()
    plt.savefig(out_path, dpi=220)
    plt.close()


def load_and_summarize(csv_path: str = "benchmark.csv", sep: str = ";") -> tuple[pd.DataFrame, dict]:
    df = pd.read_csv(csv_path, sep=sep)
    summary = (
        df.groupby(["solver", "strategy", "chunkSize", "threads"])["ms"]
        .agg(
            count="count",
            mean_ms="mean",
            std_ms="std",
            median_ms="median",
            min_ms="min",
            max_ms="max",
        )
        .reset_index()
    )

    seq_means = (
        summary[summary["strategy"] == "sequential"]
        .set_index("solver")["mean_ms"]
        .to_dict()
    )
    summary["speedup"] = summary["solver"].map(seq_means) / summary["mean_ms"]
    summary["efficiency"] = summary["speedup"] / summary["threads"]
    return summary, seq_means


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
                f"{solver_name} — Speedup ($chunkSize = {cs}$)",
                fontsize=11.5,
                fontweight="bold",
                pad=10,
            )
            ax.set_xlabel("Número de Threads")
            ax.set_ylabel("Speedup ($S_p = T_{seq} / T_p$)")
            ax.set_xticks(thread_ticks)
            ax.set_ylim(0.8, max(4.3, sub["speedup"].max() * 1.18))
            ax.legend(loc="upper left", fontsize=8.5, frameon=True)

            plt.tight_layout()
            plt.savefig(f"graphics/Speedup/speedup_{solver_slug}_c{cs}.png", dpi=220)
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
                f"{solver_name} — Eficiência Paralela ($chunkSize = {cs}$)",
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
            plt.savefig(f"graphics/Efficiency/efficiency_{solver_slug}_c{cs}.png", dpi=220)
            plt.close()


def plot_category_times(
        csv_path: str = "puzzle_times.csv",
        out_dir: str = ".",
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

    Path(out_dir).mkdir(parents=True, exist_ok=True)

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
        out_path = Path(out_dir) / f"graphics/category_times_{solver_slug}.png"
        plt.savefig(out_path, dpi=220)
        plt.close()

def plot_seq_vs_parallel(summary: pd.DataFrame, seq_means: dict, cs: int = 1) -> None:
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

    for solver_name in ["BRUTE_FORCE", "SAT"]:
        solver_slug = solver_name.lower()
        seq_val = seq_means[solver_name]

        fig, ax = plt.subplots(figsize=(6.6, 4.3))
        sub = summary[
            (summary["solver"] == solver_name)
            & (summary["chunkSize"] == cs)
            & (summary["strategy"] != "sequential")
            ]

        for strat in ["dynamic", "difficulty_informed", "difficulty_informed_asc"]:
            s_data = sub[sub["strategy"] == strat].sort_values("threads")
            ax.errorbar(
                s_data["threads"],
                s_data["mean_ms"],
                yerr=s_data["std_ms"],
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
            label=f"Sequencial ({seq_val:.1f} ms)",
        )

        ax.set_title(
            f"{solver_name} — Tempo Sequencial vs. Paralelo (chunkSize={cs})",
            fontsize=11,
            fontweight="bold",
            pad=10,
        )
        ax.set_xlabel("Número de Threads")
        ax.set_ylabel("Tempo Médio do Lote (ms)")
        ax.set_xticks(thread_ticks)
        ax.legend(fontsize=8.2, frameon=True)

        plt.tight_layout()
        plt.savefig(f"graphics/SEQvsPAR/seq_vs_parallel_{solver_slug}_c{cs}.png", dpi=220)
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

    csv_path = "../raw/benchmark.csv"
    sep = ";"

    df = pd.read_csv(csv_path, sep=sep)
    outliers_df = find_outliers_iqr(df, col="ms", k=3)
    print(f"Total de registos: {len(df)} | Outliers (IQR 3.0x): {len(outliers_df)}")
    if not outliers_df.empty:
        outliers_df.to_csv("outliers_iqr.csv", sep=sep, index=False)
        print("Outliers guardados em outliers_iqr.csv")
        print(
            outliers_df[["solver", "strategy", "chunkSize", "threads", "ms", "median_ms", "ratio_to_median"]]
            .sort_values("ratio_to_median", ascending=False)
            .head(10)
            .to_string(index=False)
        )

    summary, seq_means = load_and_summarize(csv_path, sep=sep)
    summary["efficiency_pct"] = summary["efficiency"] * 100.0
    summary.to_csv("summary_metrics.csv", sep=sep, index=False)

    plot_individual_efficiencies(summary)
    plot_individual_speedups(summary)
    for cs in [1, 4, 8, 16]:
        plot_seq_vs_parallel(summary, seq_means, cs=cs)
    plot_12t_boxplot(df, "SAT", out_path="../graphics/boxplot_sat_12t.png")
    plot_12t_boxplot(df, "BRUTE_FORCE", out_path="../graphics/boxplot_brute_force_12t.png")

    category_csv = Path("results/puzzle_times.csv")
    if not category_csv.exists() and Path("puzzle_times.csv").exists():
        category_csv = Path("puzzle_times.csv")

    if category_csv.exists():
        plot_category_times(csv_path=str(category_csv), out_dir="..", sep=sep)
        print(f"Gráficos por categoria gerados a partir de {category_csv}.")
    else:
        print(f"Aviso: {category_csv} não encontrado; a saltar gráficos por categoria.")

    print("Gráficos gerados com sucesso.")


if __name__ == "__main__":
    main()