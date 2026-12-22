"""Recreate publication figures from the aggregate score tables."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import MaxNLocator

INK = "#162d42"
TEAL = "#00766D"
RED = "#ad4b34"
GRAY = "#617388"
GOLD = "#d18c13"
LIGHT = "#e3e9ee"


def save(fig, path):
    fig.savefig(path, facecolor="white", dpi=240)
    plt.close(fig)


def create(out, folder):
    folder.mkdir(exist_ok=True, parents=True)
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                         "axes.spines.left": False, "axes.edgecolor": LIGHT,
                         "font.size": 9, "text.color": INK, "axes.labelcolor": INK,
                         "xtick.color": GRAY, "ytick.color": GRAY, "axes.axisbelow": True,
                         "xtick.major.size": 0, "ytick.major.size": 0})
    d = pd.read_csv(out/"by_day.csv").pivot(index="date", columns="model", values="MAE")
    fig, ax = plt.subplots(figsize=(8, 2.8))
    fig.subplots_adjust(left=.06, bottom=.17, top=.81, right=.97)
    ax.grid(axis="y", color=LIGHT, lw=.8)
    for k, label, c in [("Seasonal", "Weekly mean", GRAY), ("Ridge", "Ridge", TEAL),
                        ("LastHour", "Previous hour", GOLD)]:
        ax.plot(np.arange(1, 32), d[k], marker="o", markersize=3.3, label=label,
                lw=2.3 if k=="Ridge" else 1.55, color=c)
    ax.set(xticks=[1, 5, 10, 15, 20, 25, 31], xlim=(.5, 31.5), yticks=range(0, 13, 3), ylim=(0, 12.7))
    ax.text(0, 1.12, "MAE  /  pickups", transform=ax.transAxes, weight="bold", size=9)
    ax.text(1, -.19, "December day", transform=ax.transAxes, ha="right", size=8)
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1.015), ncol=3, frameon=False, handlelength=2)
    ax.annotate("25 Dec", (25, d.Seasonal.iloc[24]), (21.5, 10.8), color=GRAY,
                arrowprops=dict(arrowstyle="-", color=GRAY, lw=.8))
    save(fig, folder/"daily_mae.png")

    v = pd.read_csv(out/"paired_intervals.csv")
    v = v[(v.block_days == 3) & (v.model == "Ridge")].set_index("reference")
    fig, ax = plt.subplots(figsize=(8, 2.4))
    fig.subplots_adjust(left=.214, right=.94, top=.96, bottom=.24)
    ax.axvline(0, lw=1.2, color=INK)
    labels = {"Seasonal":"Weekly mean", "LastHour":"Previous hour", "SlowRidge":"Ridge control",
              "FullTree":"Full boosting"}
    for i, key in enumerate(labels):
        r = v.loc[key]
        color = TEAL if r.upper < 0 else RED
        ax.plot([r.lower, r.upper], [i, i], color=color, lw=2.3, solid_capstyle="round")
        ax.scatter(r.delta_MAE, i, color=color, s=45, zorder=3, edgecolor="#fff")
    ax.grid(axis="x", color=LIGHT)
    ax.set(xlim=(-3, .32), ylim=(3.55, -.55), yticks=range(4), yticklabels=list(labels.values()),
           xlabel="Ridge MAE minus reference MAE  /  pickups per zone-hour")
    save(fig, folder/"paired_intervals.png")

    v = pd.read_csv(out/"by_hour.csv").pivot(index="hour", columns="model", values="MAE")
    fig, ax = plt.subplots(figsize=(8, 2.45))
    fig.subplots_adjust(left=.065, bottom=.21, top=.80, right=.975)
    ax.grid(axis="y", color=LIGHT)
    for key, label, c, marker in [("Seasonal","Weekly mean",GRAY,"o"),("Ridge","Ridge",TEAL,"o"),
                                  ("FullTree","Full boosting",RED,"s")]:
        ax.plot(v.index, v[key], label=label, lw=1.7, color=c, marker=marker,
                markersize=3.4, linestyle="--" if key=="FullTree" else "-")
    ax.text(0,1.14,"MAE  /  pickups",transform=ax.transAxes, weight="bold")
    ax.set(xlim=(-.2, 23.2), ylim=(0,None), xticks=[0,3,6,9,12,15,18,21,23])
    ax.set_xticklabels([f"{h:02}:00" for h in ax.get_xticks()])
    ax.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=5))
    ax.legend(loc="lower right", bbox_to_anchor=(1,1.01), ncol=3, frameon=False)
    save(fig, folder/"hourly_mae.png")

    v = pd.read_csv(out/"error_types.csv")
    fig, ax = plt.subplots(figsize=(8, 1.61))
    fig.subplots_adjust(left=.19, bottom=.03, top=.96, right=.98)
    for i, (var, label) in enumerate([("share_cells", "Zone-hours"), ("share_abs_error","Absolute error"),
                                       ("share_squared_error","Squared error")]):
        large = 1-v[var].iloc[-1]
        ax.barh(i, 1, height=.60, color=LIGHT)
        ax.barh(i, large, height=.60, color=RED)
        ax.text(large+.017, i, f"{100*large:.1f}%", va="center", color=RED, weight="bold")
        ax.text(-.025,i,label, ha="right", va="center")
    ax.set(xlim=(0,1), ylim=(2.5,-.5))
    ax.axis("off")
    save(fig, folder/"tail_concentration.png")
