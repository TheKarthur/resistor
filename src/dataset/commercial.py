"""
Avaliação do conjunto de 12 fotografias comerciais reais de resistores
(imagens de lojas/catálogos em `data/commercial/`, abrangendo de 10 Ω a 10 MΩ).
"""

import json
from pathlib import Path
import numpy as np

from src.resistor.iec60062 import format_resistance, format_tolerance
from src.resistor.pipeline import load_image_rgb, recognize_resistor
from src.resistor.visualize import save_pipeline_figure


# Metadados ground-truth das 12 imagens comerciais reais em data/commercial/
COMMERCIAL_CATALOG = [
    ("10R_5pct.jpg", ["brown", "black", "black", "gold"], 10.0, 5.0),
    ("100R_5pct_horiz.jpg", ["brown", "black", "brown", "gold"], 100.0, 5.0),
    ("100R_5pct_5b.jpg", ["brown", "black", "brown", "gold", "black"], 100.0, 5.0),
    ("560R_5pct.jpg", ["green", "blue", "brown", "gold"], 560.0, 5.0),
    ("910R_5pct.webp", ["white", "brown", "brown", "gold"], 910.0, 5.0),
    ("1k_5pct_texto100.jpg", ["brown", "black", "red", "gold"], 1000.0, 5.0),
    ("1.5k_5pct.jpg", ["brown", "green", "red", "gold"], 1500.0, 5.0),
    ("3.9k_5pct.jpg", ["orange", "white", "red", "gold"], 3900.0, 5.0),
    ("27k_5pct.jpg", ["red", "violet", "orange", "gold"], 27000.0, 5.0),
    ("56k_5pct.jpg", ["green", "blue", "orange", "gold"], 56000.0, 5.0),
    ("3.3M_5pct.jpg", ["orange", "orange", "green", "gold"], 3300000.0, 5.0),
    ("10M_5pct.jpg", ["brown", "black", "blue", "gold"], 10000000.0, 5.0),
]


def generate_and_evaluate_commercial(
    output_dir: str | Path = "data/commercial",
    results_dir: str | Path = "results",
) -> dict:
    """Avalia as 12 fotografias comerciais reais armazenadas em `data/commercial/`."""
    out = Path(output_dir)
    examples_dir = Path(results_dir) / "examples"
    examples_dir.mkdir(parents=True, exist_ok=True)

    items = []
    for idx, (fname, colors, ohms, tol) in enumerate(COMMERCIAL_CATALOG, start=1):
        fpath = out / fname
        if not fpath.exists():
            continue

        res = recognize_resistor(load_image_rgb(str(fpath)), apply_white_balance=True)
        res_ok = (
            res.success
            and res.ohms is not None
            and abs(res.ohms - ohms) / max(ohms, 1e-6) < 1e-3
        )
        tol_ok = (
            res.success
            and res.tolerance is not None
            and abs(res.tolerance - tol) < 1e-6
        )
        full_ok = res_ok and tol_ok

        items.append(
            {
                "id": idx,
                "filename": fname,
                "path": str(fpath.as_posix()),
                "num_bands": len(colors),
                "gt_str": f"{format_resistance(ohms)} {format_tolerance(tol)}",
                "pred_str": f"{res.resistance_str} {res.tolerance_str}",
                "colors_gt": colors,
                "colors_pred": res.colors,
                "resistance_ok": res_ok,
                "tolerance_ok": tol_ok,
                "full_ok": full_ok,
                "elapsed_ms": round(res.elapsed_ms, 1),
            }
        )

        if fname == "3.9k_5pct.jpg":
            save_pipeline_figure(
                res,
                examples_dir / "ex_commercial_4band.png",
                title="Foto Comercial Real — 3,9 kΩ ±5% (3.9k_5pct.jpg)",
                ground_truth="3.9 kΩ ±5%",
            )
        elif fname == "3.3M_5pct.jpg":
            save_pipeline_figure(
                res,
                examples_dir / "ex_commercial_5band.png",
                title="Foto Comercial Real — 3,3 MΩ ±5% (3.3M_5pct.jpg)",
                ground_truth="3.3 MΩ ±5%",
            )

    n = max(len(items), 1)
    summary = {
        "total_images": len(items),
        "resistance_acc": round(100.0 * sum(x["resistance_ok"] for x in items) / n, 1),
        "tolerance_acc": round(100.0 * sum(x["tolerance_ok"] for x in items) / n, 1),
        "full_acc": round(100.0 * sum(x["full_ok"] for x in items) / n, 1),
        "avg_ms": round(float(np.mean([x["elapsed_ms"] for x in items])), 1) if items else 0.0,
        "items": items,
    }
    (out / "metadata_commercial.json").write_text(
        json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (Path(results_dir) / "commercial_evaluation_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return summary


if __name__ == "__main__":
    s = generate_and_evaluate_commercial()
    print(json.dumps({k: v for k, v in s.items() if k != "items"}, indent=2, ensure_ascii=False))
