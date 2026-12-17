from pathlib import Path
import numpy as np
import pandas as pd

csv_path = Path("sweep_out") / "resultados.csv"
df = pd.read_csv(csv_path)

# Energia dinâmica estimada por acesso: E ≈ P_dinamica / fmax
df["energia_pj"] = np.where(
    df["fmax_mhz"] > 0, (df["pot_dinamica_w"] / (df["fmax_mhz"] * 1e6)) * 1e12, np.nan
)

print("=== Resumo por estilo (54 execuções: 18 por estilo) ===")
for est, g in df.groupby("estilo"):
  print(f"\n--- Estilo: {est} ---")
  print(
      g[[
          "lut_total",
          "ff",
          "bram_tiles",
          "wns_ns",
          "fmax_mhz",
          "pot_dinamica_w",
          "energia_pj",
      ]]
      .agg(["min", "median", "mean", "max"])
      .round(4)
  )

print("\n=== Pontos com WNS negativo ===")
neg = df[df["wns_ns"] < 0]
print(
    neg[[
        "estilo",
        "addr_w",
        "data_w",
        "palavras",
        "bits",
        "lut_total",
        "wns_ns",
        "fmax_mhz",
        "pot_dinamica_w",
    ]].to_string(index=False)
)

print("\n=== Transição do modo 'aut' (LUTs vs BRAM tiles) ===")
aut = df[df["estilo"] == "aut"]
print(
    aut[[
        "addr_w",
        "data_w",
        "palavras",
        "bits",
        "lut_total",
        "bram_tiles",
        "fmax_mhz",
        "pot_dinamica_w",
    ]].to_string(index=False)
)