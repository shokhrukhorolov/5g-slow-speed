"""Draw median download speed per signal band: all data vs 5G while driving."""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

df = pd.read_csv("data/downloads_clean.csv")
labels = ["under -110", "-110 to -100", "-100 to -90", "-90 to -80", "over -80"]
df["band"] = pd.cut(df["rsrp"], [-250, -110, -100, -90, -80, 0], labels=labels, right=False)

everything = df.groupby("band", observed=False)["dl_mbit"].median()
driving = df[(df["mobility"] == "Driving") & (df["is_5g"] == 1)]
driving_5g = driving.groupby("band", observed=False)["dl_mbit"].median()

fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
panels = [("All downloads together", everything), ("Only 5G in a moving car", driving_5g)]
for ax, (title, values) in zip(axes, panels):
    bars = ax.bar(labels, values, color="#2a78d6", width=0.6)
    ax.bar_label(bars, fmt="%.1f", padding=3)
    ax.set_title(title, loc="left")
    ax.set_xlabel("Signal strength (dBm), stronger to the right")
    ax.tick_params(axis="x", labelsize=8)
    ax.spines[["top", "right"]].set_visible(False)
axes[0].set_ylabel("Median download speed (Mbit/s)")

fig.tight_layout()
Path("images").mkdir(exist_ok=True)
fig.savefig("images/signal_vs_speed.png", dpi=150)
print("Saved images/signal_vs_speed.png")