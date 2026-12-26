"""Which print setting changes compressive strength most? Main effects and ANOVA for nine test prints."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from scipy.stats import f

data = pd.read_csv("measurements.csv")
factors = {"layer_height_mm": "Layer height (mm)", "infill_percent": "Infill (%)", "print_speed_mm_s": "Print speed (mm/s)"}
strength = data["compressive_strength"]
total = ((strength - strength.mean()) ** 2).sum()
means = {k: data.groupby(k)["compressive_strength"].mean() for k in factors}
squares = {k: 3 * ((m - strength.mean()) ** 2).sum() for k, m in means.items()}  # three prints per level
error = total - sum(squares.values())
error_df = len(data) - 1 - 2 * len(factors)

table = pd.DataFrame([{"setting": label, "share_of_variation": squares[k] / total,
                       "f": (squares[k] / 2) / (error / error_df),
                       "p": f.sf((squares[k] / 2) / (error / error_df), 2, error_df)} for k, label in factors.items()])
table.loc[len(table)] = ["Unexplained", error / total, None, None]
table.round(4).to_csv("results.csv", index=False)
print(table.round(4).to_string(index=False))

fig, axes = plt.subplots(1, 3, figsize=(10, 4.2), sharey=True, layout="constrained")
for ax, (key, label) in zip(axes, factors.items()):
    ax.scatter(data[key], strength, color="#9fb3c4", s=34, label="One print")
    ax.plot(means[key].index, means[key].values, color="#0b7d8c", lw=2.5, marker="o", ms=8, label="Average")
    ax.set_xticks(means[key].index)
    ax.set_xlabel(label, fontsize=12)
    ax.spines[["top", "right"]].set_visible(False)
axes[0].set_ylabel("Compressive strength", fontsize=12)
axes[0].legend(frameon=False)
fig.savefig("main-effects.png", dpi=160)
