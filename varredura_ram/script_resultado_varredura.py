from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

csv_path = Path("sweep_out") / "resultados.csv"
df = pd.read_csv(csv_path)
df["energia_pj"] = (df["pot_dinamica_w"] / (df["fmax_mhz"] * 1e6)) * 1e12

# 1. Resumo numérico por estilo
for est, g in df.groupby("estilo"):
  print(f"\n=== {est} ===")
  print(
      g[[
          "lut_total",
          "ff",
          "bram_tiles",
          "wns_ns",
          "fmax_mhz",
          "pot_dinamica_w",
          "energia_pj",
      ]].agg(["min", "median", "max"])
  )

# 2. Exemplo de gráfico 3D: fmax (MHz) vs Profundidade e Largura (blk vs dst)
fig = plt.figure(figsize=(10, 6))
ax = fig.add_subplot(111, projection="3d")

for est, cor, rotulo in [
    ("blk", "tab:red", "Block RAM (blk)"),
    ("dst", "tab:blue", "Distribuída (dst)"),
]:
  sub = df[df["estilo"] == est]
  piv = sub.pivot(index="data_w", columns="palavras", values="fmax_mhz")
  X, Y = np.meshgrid(np.log2(piv.columns.values), piv.index.values)
  ax.plot_surface(X, Y, piv.values, alpha=0.65, color=cor, label=rotulo)

ax.set_xlabel("log2(Profundidade / Palavras)")
ax.set_ylabel("Largura (bits)")
ax.set_zlabel("fmax (MHz)")
ax.set_title("fmax (MHz) por Profundidade e Largura — Vectorless (Medium)")
plt.tight_layout()
plt.savefig("fmax_3d.png", dpi=200)
plt.show()