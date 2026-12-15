"""
Geração e avaliação de um conjunto de 12 imagens de resistores em estilo
comercial/catálogo de estúdio (fundo branco puro, iluminação difusa de estúdio,
4 faixas filme de carbono e 5 faixas filme metálico de precisão).
"""

import json
from pathlib import Path
import numpy as np
from PIL import Image

from src.dataset.generator import render_resistor_image
from src.resistor.iec60062 import format_resistance, format_tolerance
from src.resistor.pipeline import load_image_rgb, recognize_resistor
from src.resistor.visualize import save_pipeline_figure


COMMERCIAL_CATALOG = [
    ("cat_01_100R_4b.png", ["brown", "black", "brown", "gold"], 100.0, 5.0, "beige", 0.0, False),
    ("cat_02_220R_4b.png", ["red", "red", "brown", "gold"], 220.0, 5.0, "beige", -3.5, False),
    ("cat_03_330R_4b.png", ["orange", "orange", "brown", "gold"], 330.0, 5.0, "beige", 2.0, True),
    ("cat_04_470R_4b.png", ["yellow", "violet", "brown", "gold"], 470.0, 5.0, "beige", 0.0, False),
    ("cat_05_1K_4b.png", ["brown", "black", "red", "gold"], 1000.0, 5.0, "beige", 4.0, False),
    ("cat_06_2K2_4b.png", ["red", "red", "red", "gold"], 2200.0, 5.0, "beige", -2.5, True),
    ("cat_07_4K7_4b.png", ["yellow", "violet", "red", "gold"], 4700.0, 5.0, "beige", 1.5, False),
    ("cat_08_10K_4b.png", ["brown", "black", "orange", "gold"], 10000.0, 5.0, "beige", 0.0, False),
    ("cat_09_68K_4b.png", ["blue", "gray", "orange", "gold"], 68000.0, 5.0, "beige", -5.0, False),
    ("cat_10_100K_4b.png", ["brown", "black", "yellow", "silver"], 100000.0, 10.0, "beige", 3.0, True),
    ("cat_11_1K24_5b.png", ["brown", "red", "yellow", "brown", "brown"], 1240.0, 1.0, "blue", 0.0, False),
    ("cat_12_4K75_5b.png", ["yellow", "violet", "green", "brown", "brown"], 4750.0, 1.0, "blue", -2.0, True),
]


def generate_and_evaluate_commercial(
    output_dir: str | Path = "data/commercial",
    results_dir: str | Path = "results",
) -> dict:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    examples_dir = Path(results_dir) / "examples"
    examples_dir.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(777)
    items = []

    for idx, (fname, colors, ohms, tol, body_type, angle, flipped) in enumerate(COMMERCIAL_CATALOG, start=1):
        img = render_resistor_image(
            band_colors=colors,
            body_type=body_type,
            angle_deg=angle,
            flipped_180=flipped,
            bg_rgb=(252, 252, 252),
            illumination_gains=(1.0, 1.0, 1.0),
            specular_strength=0.22,
            noise_sigma=0.8,
            blur_sigma=0.35,
            rng=rng,
            width=520,
            height=300,
        )
        fpath = out / fname
        Image.fromarray(img).save(fpath)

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
                "body_type": body_type,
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

        if fname == "cat_07_4K7_4b.png":
            save_pipeline_figure(
                res,
                examples_dir / "ex_commercial_4band.png",
                title="Catálogo Comercial (4 Faixas) — 4,7 kΩ ±5%",
                ground_truth="4.7 kΩ ±5%",
            )
        elif fname == "cat_12_4K75_5b.png":
            save_pipeline_figure(
                res,
                examples_dir / "ex_commercial_5band.png",
                title="Catálogo Comercial (5 Faixas) — 4,75 kΩ ±1%",
                ground_truth="4.75 kΩ ±1%",
            )

    n = len(items)
    summary = {
        "total_images": n,
        "resistance_acc": round(100.0 * sum(x["resistance_ok"] for x in items) / n, 1),
        "tolerance_acc": round(100.0 * sum(x["tolerance_ok"] for x in items) / n, 1),
        "full_acc": round(100.0 * sum(x["full_ok"] for x in items) / n, 1),
        "avg_ms": round(float(np.mean([x["elapsed_ms"] for x in items])), 1),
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
