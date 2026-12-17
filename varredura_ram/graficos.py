from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd

csv_path = Path("sweep_out") / "resultados.csv"
pasta_out = Path("figuras_relatorio")
pasta_out.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(csv_path)

cols_num = [
    "addr_w",
    "data_w",
    "palavras",
    "bits",
    "lut_total",
    "lut_como_mem",
    "ff",
    "ramb36",
    "ramb18",
    "bram_tiles",
    "wns_ns",
    "fmax_mhz",
    "pot_dinamica_w",
]
for c in cols_num:
  df[c] = pd.to_numeric(df[c], errors="coerce")

df = df[df["data_w"].isin([8, 16, 32])].copy()
if "bits" not in df.columns or df["bits"].isna().all():
  df["bits"] = df["palavras"] * df["data_w"]

df["energia_pj"] = np.where(
    df["fmax_mhz"] > 0, (df["pot_dinamica_w"] / (df["fmax_mhz"] * 1e6)) * 1e12, np.nan
)


def fmt_palavras(p):
  p = int(p)
  return f"{p//1024}k" if p >= 1024 else str(p)


def fmt_bits(b):
  b = int(b)
  return f"{b//1024} kb" if b >= 1024 else f"{b} b"


palavras_unicas = sorted(df["palavras"].dropna().unique())
log_palavras = np.log2(palavras_unicas)
labels_palavras = [fmt_palavras(p) for p in palavras_unicas]
larguras_unicas = sorted(df["data_w"].dropna().unique())

# 1. Mapa de Decisão 2D (Heatmap) do modo aut
aut = df[df["estilo"] == "aut"].copy()
aut["usa_bram"] = (aut["bram_tiles"] > 0).astype(int)
piv_aut = aut.pivot(index="data_w", columns="palavras", values="usa_bram")

fig, ax = plt.subplots(figsize=(9.5, 5.0))
ax.imshow(piv_aut.values, aspect="auto", cmap="coolwarm", origin="lower")

ax.set_xticks(range(len(piv_aut.columns)))
ax.set_xticklabels([fmt_palavras(p) for p in piv_aut.columns])
ax.set_yticks(range(len(piv_aut.index)))
ax.set_yticklabels(piv_aut.index)
ax.set_xlabel("Profundidade (palavras)")
ax.set_ylabel("Largura (bits)")
ax.set_title(
    "Mapa de Decisão do Modo aut (xc7a100tcsg324-1, clk 5 ns, OOC —"
    " Vectorless)"
)

for i, dw in enumerate(piv_aut.index):
  for j, pw in enumerate(piv_aut.columns):
    row = aut[(aut["data_w"] == dw) & (aut["palavras"] == pw)].iloc[0]
    cap_txt = fmt_bits(row["bits"])
    if row["usa_bram"] == 1:
      txt = f"BRAM ({row['bram_tiles']})\n[{cap_txt}]"
    else:
      txt = f"LUT ({int(row['lut_total'])})\n[{cap_txt}]"
    ax.text(
        j,
        i,
        txt,
        ha="center",
        va="center",
        color="white",
        fontsize=7.5,
        fontweight="bold",
    )

cmap = plt.get_cmap("coolwarm")
legenda_aut = [
    Patch(facecolor=cmap(0.08), label="Distribuída / LUTs (bram_tiles = 0)"),
    Patch(facecolor=cmap(0.92), label="Block RAM / BRAM tiles (bram_tiles > 0)"),
]
ax.legend(
    handles=legenda_aut,
    loc="upper center",
    bbox_to_anchor=(0.5, -0.15),
    ncol=2,
    frameon=False,
    fontsize=8.5,
)

plt.savefig(pasta_out / "1_mapa_decisao_aut.png", dpi=200, bbox_inches="tight")
plt.close(fig)

# 2. Superfície 3D de bram_tiles
fig = plt.figure(figsize=(8.5, 6))
ax = fig.add_subplot(111, projection="3d")
sub_blk = df[df["estilo"] == "blk"]
piv_bram = sub_blk.pivot(index="data_w", columns="palavras", values="bram_tiles")
X, Y = np.meshgrid(np.log2(piv_bram.columns.values), piv_bram.index.values)
ax.plot_surface(
    X, Y, piv_bram.values, alpha=0.75, color="tab:red", edgecolor="k", linewidth=0.35
)

for _, r in sub_blk.iterrows():
  if r["bram_tiles"] in [0.5, 1.0, 4.0, 16.0]:
    ax.scatter(
        np.log2(r["palavras"]),
        r["data_w"],
        r["bram_tiles"],
        color="black",
        s=25,
    )

ax.set_title(
    "Alocação Física Block RAM (bram_tiles) — Degraus na Grade",
    pad=12,
    fontweight="bold",
)
ax.set_xlabel("Profundidade (palavras)", labelpad=8)
ax.set_ylabel("Largura (bits)", labelpad=8)
ax.set_zlabel("BRAM Tiles", labelpad=8)
ax.set_xticks(log_palavras)
ax.set_xticklabels(labels_palavras)
ax.set_yticks(larguras_unicas)
ax.view_init(elev=25, azim=-125)
plt.savefig(
    pasta_out / "2_superficie_3d_bram_tiles.png", dpi=200, bbox_inches="tight"
)
plt.close(fig)

# 3. Gráfico 3D de Flip-Flops (ff)
fig = plt.figure(figsize=(8.5, 6))
ax = fig.add_subplot(111, projection="3d")
legenda_3d = [
    Patch(facecolor="tab:red", alpha=0.65, label="Block RAM (blk)"),
    Patch(facecolor="tab:blue", alpha=0.65, label="Distribuída (dst)"),
]
for est, cor in [("blk", "tab:red"), ("dst", "tab:blue")]:
  sub = df[df["estilo"] == est]
  piv = sub.pivot(index="data_w", columns="palavras", values="ff")
  X, Y = np.meshgrid(np.log2(piv.columns.values), piv.index.values)
  ax.plot_surface(
      X, Y, piv.values, alpha=0.65, color=cor, edgecolor="k", linewidth=0.3
  )

ax.set_title(
    "Flip-Flops Totais (ff) — Custo de Sincronismo", pad=12, fontweight="bold"
)
ax.set_xlabel("Profundidade (palavras)", labelpad=8)
ax.set_ylabel("Largura (bits)", labelpad=8)
ax.set_zlabel("Flip-Flops (FF)", labelpad=8)
ax.set_xticks(log_palavras)
ax.set_xticklabels(labels_palavras)
ax.set_yticks(larguras_unicas)
ax.legend(handles=legenda_3d, loc="upper left", fontsize=8)
ax.view_init(elev=25, azim=-125)
plt.savefig(
    pasta_out / "3_superficie_3d_ff.png", dpi=200, bbox_inches="tight"
)
plt.close(fig)

# 4. Razão / Speedup (fmax_blk / fmax_dst) com destaque para WNS < 0 em dst
piv_f_blk = df[df["estilo"] == "blk"].pivot(
    index="data_w", columns="palavras", values="fmax_mhz"
)
piv_f_dst = df[df["estilo"] == "dst"].pivot(
    index="data_w", columns="palavras", values="fmax_mhz"
)
piv_wns_dst = df[df["estilo"] == "dst"].pivot(
    index="data_w", columns="palavras", values="wns_ns"
)
speedup = piv_f_blk / piv_f_dst

fig, ax = plt.subplots(figsize=(9, 4.6))
im = ax.imshow(speedup.values, aspect="auto", cmap="YlGnBu", origin="lower")
ax.set_xticks(range(len(speedup.columns)))
ax.set_xticklabels([fmt_palavras(p) for p in speedup.columns])
ax.set_yticks(range(len(speedup.index)))
ax.set_yticklabels(speedup.index)
ax.set_xlabel("Profundidade (palavras)")
ax.set_ylabel("Largura (bits)")
ax.set_title("Razão de Frequência (fmax_blk / fmax_dst) — Destaque WNS < 0")
cbar = plt.colorbar(im, ax=ax)
cbar.set_label("Razão (x)")

for i in range(speedup.shape[0]):
  for j in range(speedup.shape[1]):
    val = speedup.values[i, j]
    wns_val = piv_wns_dst.values[i, j]
    viol = pd.notna(wns_val) and wns_val < 0
    txt = f"{val:.2f}x\n(WNS<0)" if viol else f"{val:.2f}x"
    cor_txt = "white" if val > 2.35 else "black"
    ax.text(
        j,
        i,
        txt,
        ha="center",
        va="center",
        color=cor_txt,
        fontsize=7.8,
        fontweight="bold",
    )

plt.savefig(
    pasta_out / "4_speedup_fmax_ratio.png", dpi=200, bbox_inches="tight"
)
plt.close(fig)

# 5. Energia por acesso (E ≈ P_din / fmax em pJ) — Escala log + anotações em 256x8 e 16384x32
fig, ax = plt.subplots(figsize=(9.5, 5.2))
for est, estilo_linha in [("blk", "-"), ("dst", "--")]:
  for dw in larguras_unicas:
    sub = df[(df["estilo"] == est) & (df["data_w"] == dw)].sort_values(
        "palavras"
    )
    ax.plot(
        np.log2(sub["palavras"]),
        sub["energia_pj"],
        marker="o",
        linestyle=estilo_linha,
        label=f"{est} ({dw}b)",
    )
    for _, r in sub.iterrows():
      if (int(r["palavras"]) == 256 and int(r["data_w"]) == 8) or (
          int(r["palavras"]) == 16384 and int(r["data_w"]) == 32
      ):
        ax.annotate(
            f"{r['energia_pj']:.1f} pJ",
            (np.log2(r["palavras"]), r["energia_pj"]),
            textcoords="offset points",
            xytext=(0, 6),
            ha="center",
            fontsize=7.5,
            fontweight="bold",
        )

ax.set_yscale("log")
ax.set_xticks(log_palavras)
ax.set_xticklabels(labels_palavras)
ax.set_xlabel("Profundidade (palavras)")
ax.set_ylabel("Energia estimada por acesso (pJ) [escala log]")
ax.set_title(
    "Energia Dinâmica Estimada por Acesso (E ≈ P_din / fmax) — Vectorless"
    " (Medium)"
)
ax.grid(True, which="both", linestyle=":", alpha=0.5)
ax.legend(ncol=2, fontsize=8)
plt.savefig(
    pasta_out / "5_energia_por_acesso_2d.png", dpi=200, bbox_inches="tight"
)
plt.close(fig)

# 6. Linhas 2D de corte (slice fixo em 32 bits)
dw_slice = 32
sub_32 = df[df["data_w"] == dw_slice]
fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))

for est, cor, rot in [
    ("blk", "tab:red", "BRAM (blk)"),
    ("dst", "tab:blue", "Distribuída (dst)"),
    ("aut", "tab:green", "Auto (aut)"),
]:
  s = sub_32[sub_32["estilo"] == est].sort_values("palavras")
  x = np.log2(s["palavras"])
  axes[0].plot(x, s["lut_total"], marker="o", color=cor, label=rot)
  axes[1].plot(x, s["fmax_mhz"], marker="o", color=cor, label=rot)
  axes[2].plot(x, s["pot_dinamica_w"], marker="o", color=cor, label=rot)

for ax_i, titulo, ylabel in zip(
    axes,
    [
        "LUTs Totais (32 bits)",
        "fmax Estimada (32 bits)",
        "Potência Dinâmica (32 bits)\n[Vectorless - Medium]",
    ],
    ["LUTs", "fmax (MHz)", "Potência (W)"],
):
  ax_i.set_xticks(log_palavras)
  ax_i.set_xticklabels(labels_palavras)
  ax_i.set_xlabel("Profundidade (palavras)")
  ax_i.set_ylabel(ylabel)
  ax_i.set_title(titulo)
  ax_i.grid(True, linestyle=":", alpha=0.6)
  ax_i.legend(fontsize=8)

plt.savefig(pasta_out / "6_corte_2d_32bits.png", dpi=200, bbox_inches="tight")
plt.close(fig)

# 7. Gráfico 2D adicional: Flip-Flops (ff) em 2D e comparativo de recursos (32 bits)
fig, axes = plt.subplots(1, 2, figsize=(13, 4.6))

for est, estilo_linha in [("blk", "-"), ("dst", "--")]:
  for dw in larguras_unicas:
    sub = df[(df["estilo"] == est) & (df["data_w"] == dw)].sort_values(
        "palavras"
    )
    axes[0].plot(
        np.log2(sub["palavras"]),
        sub["ff"],
        marker="o",
        linestyle=estilo_linha,
        label=f"{est} ({dw}b)",
    )

axes[0].set_xticks(log_palavras)
axes[0].set_xticklabels(labels_palavras)
axes[0].set_xlabel("Profundidade (palavras)")
axes[0].set_ylabel("Flip-Flops (FF)")
axes[0].set_title("Flip-Flops (ff) por Profundidade e Largura")
axes[0].grid(True, linestyle=":", alpha=0.6)
axes[0].legend(ncol=2, fontsize=8)

s_dst_32 = df[(df["estilo"] == "dst") & (df["data_w"] == 32)].sort_values(
    "palavras"
)
s_blk_32 = df[(df["estilo"] == "blk") & (df["data_w"] == 32)].sort_values(
    "palavras"
)
x32 = np.log2(s_dst_32["palavras"])
axes[1].plot(
    x32, s_dst_32["lut_total"], marker="o", color="tab:blue", label="dst LUTs"
)
axes[1].plot(
    x32, s_dst_32["ff"], marker="s", color="tab:orange", label="dst FFs"
)
axes[1].plot(
    x32,
    s_blk_32["bram_tiles"] * 100,
    marker="^",
    color="tab:red",
    label="blk BRAM tiles (×100)",
)

axes[1].set_xticks(log_palavras)
axes[1].set_xticklabels(labels_palavras)
axes[1].set_xlabel("Profundidade (palavras)")
axes[1].set_ylabel("Contagem / Escala")
axes[1].set_title("Resumo Comparativo de Recursos (32 bits)")
axes[1].grid(True, linestyle=":", alpha=0.6)
axes[1].legend(fontsize=8)

plt.savefig(
    pasta_out / "7_flipflops_e_recursos_2d.png", dpi=200, bbox_inches="tight"
)
plt.close(fig)

print(f"Gráficos salvos em: {pasta_out.resolve()}")

# Tabela de referência (256x8 e 16384x32) -> CSV + PNG
refs = df[
    ((df["palavras"] == 256) & (df["data_w"] == 8))
    | ((df["palavras"] == 16384) & (df["data_w"] == 32))
][
    [
        "palavras",
        "data_w",
        "estilo",
        "lut_total",
        "ff",
        "bram_tiles",
        "wns_ns",
        "fmax_mhz",
        "pot_dinamica_w",
        "energia_pj",
    ]
].sort_values(["palavras", "data_w", "estilo"])

refs.to_csv(pasta_out / "tabela_referencia.csv", index=False)

refs_fmt = refs.copy()
refs_fmt["palavras"] = refs_fmt["palavras"].astype(int)
refs_fmt["data_w"] = refs_fmt["data_w"].astype(int)
refs_fmt["lut_total"] = refs_fmt["lut_total"].astype(int)
refs_fmt["ff"] = refs_fmt["ff"].astype(int)
refs_fmt["bram_tiles"] = refs_fmt["bram_tiles"].map(lambda v: f"{v:.1f}")
refs_fmt["wns_ns"] = refs_fmt["wns_ns"].map(lambda v: f"{v:+.3f}")
refs_fmt["fmax_mhz"] = refs_fmt["fmax_mhz"].map(lambda v: f"{v:.1f}")
refs_fmt["pot_dinamica_w"] = refs_fmt["pot_dinamica_w"].map(
    lambda v: f"{v:.3f}"
)
refs_fmt["energia_pj"] = refs_fmt["energia_pj"].map(lambda v: f"{v:.2f}")

col_labels = [
    "Palavras",
    "Largura",
    "Estilo",
    "LUTs",
    "FFs",
    "BRAM Tiles",
    "WNS (ns)",
    "fmax (MHz)",
    "Pot. Din (W)",
    "Energia (pJ)",
]

fig_t, ax_t = plt.subplots(figsize=(12.5, 2.8))
ax_t.axis("off")
ax_t.set_title(
    "Pontos de Referência — xc7a100tcsg324-1, clk 5.0 ns, OOC (Potência"
    " Vectorless — Medium)",
    fontsize=10,
    fontweight="bold",
    pad=10,
)

tabela = ax_t.table(
    cellText=refs_fmt.values,
    colLabels=col_labels,
    loc="center",
    cellLoc="center",
)
tabela.auto_set_font_size(False)
tabela.set_fontsize(8.5)
tabela.scale(1.0, 1.45)

for (row_idx, col_idx), cell in tabela.get_celld().items():
  if row_idx == 0:
    cell.set_facecolor("#2b3a4a")
    cell.set_text_props(color="white", fontweight="bold")
  elif row_idx % 2 == 0:
    cell.set_facecolor("#f2f5f8")

plt.savefig(
    pasta_out / "tabela_referencia.png", dpi=200, bbox_inches="tight"
)
plt.close(fig_t)
print(
    f"Tabela PNG salva em: {(pasta_out / 'tabela_referencia.png').resolve()}"
)