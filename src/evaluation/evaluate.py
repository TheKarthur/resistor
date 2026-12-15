"""
Avaliação experimental completa do pipeline sobre o dataset de resistores.
Gera:
- Métricas globais e por condição experimental (acurácia de faixas, resistência, tolerância, completa)
- Matriz de confusão das 12 cores IEC 60062
- Gráficos de desempenho para o relatório e slides
- Figuras passo a passo de casos representativos (acertos e limitações)
"""

import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.dataset.generator import generate_benchmark_dataset
from src.resistor.iec60062 import COLOR_ORDER, COLOR_SPECS
from src.resistor.pipeline import load_image_rgb, recognize_resistor
from src.resistor.visualize import save_pipeline_figure


def run_full_evaluation(
    dataset_dir: str | Path = "data/synthetic",
    results_dir: str | Path = "results",
    regenerate: bool = False,
) -> dict:
    ds_path = Path(dataset_dir)
    res_path = Path(results_dir)
    res_path.mkdir(parents=True, exist_ok=True)
    examples_dir = res_path / "examples"
    examples_dir.mkdir(parents=True, exist_ok=True)

    meta_file = ds_path / "metadata.json"
    if regenerate or not meta_file.exists():
        records = generate_benchmark_dataset(ds_path)
    else:
        records = json.loads(meta_file.read_text(encoding="utf-8"))

    color_to_idx = {c: i for i, c in enumerate(COLOR_ORDER)}
    conf_mat = np.zeros((len(COLOR_ORDER), len(COLOR_ORDER)), dtype=np.int32)

    per_item = []
    by_cond: dict[str, list[dict]] = {}
    by_bands: dict[int, list[dict]] = {4: [], 5: []}

    saved_examples: dict[str, str] = {}
    failure_saved = False

    for rec in records:
        img = load_image_rgb(rec["path"])
        res = recognize_resistor(img, apply_white_balance=True)

        band_count_ok = res.num_bands == rec["num_bands"]
        res_ok = (
            res.success
            and res.ohms is not None
            and abs(res.ohms - rec["ohms"]) / max(rec["ohms"], 1e-6) < 1e-3
        )
        tol_ok = (
            res.success
            and res.tolerance is not None
            and abs(res.tolerance - rec["tolerance"]) < 1e-6
        )
        full_ok = res_ok and tol_ok

        # Atualiza matriz de confusão de cores quando a contagem de faixas coincide
        band_color_hits = 0
        if band_count_ok and len(res.colors) == len(rec["colors"]):
            for gt_c, pred_c in zip(rec["colors"], res.colors):
                conf_mat[color_to_idx[gt_c], color_to_idx[pred_c]] += 1
                if gt_c == pred_c:
                    band_color_hits += 1

        entry = {
            "id": rec["id"],
            "filename": rec["filename"],
            "condition": rec["condition"],
            "num_bands_gt": rec["num_bands"],
            "num_bands_pred": res.num_bands,
            "gt_str": f"{rec['resistance_str']} {rec['tolerance_str']}",
            "pred_str": f"{res.resistance_str} {res.tolerance_str}",
            "colors_gt": rec["colors"],
            "colors_pred": res.colors,
            "band_count_ok": band_count_ok,
            "resistance_ok": res_ok,
            "tolerance_ok": tol_ok,
            "full_ok": full_ok,
            "band_color_hits": band_color_hits,
            "elapsed_ms": round(res.elapsed_ms, 1),
            "angle_gt": rec["angle_deg"],
            "angle_pred": round(res.angle_deg, 1),
        }
        per_item.append(entry)
        by_cond.setdefault(rec["condition"], []).append(entry)
        by_bands[rec["num_bands"]].append(entry)

        # Salva figuras diagnósticas representativas para relatório e slides
        cond = rec["condition"]
        if cond == "clean" and rec["num_bands"] == 4 and "clean_4b" not in saved_examples and full_ok:
            p = save_pipeline_figure(
                res,
                examples_dir / "ex_clean_4band.png",
                title=f"Caso 1: Resistor 4 Faixas (Bege) — {rec['filename']}",
                ground_truth=entry["gt_str"],
            )
            saved_examples["clean_4b"] = str(p.as_posix())
        elif cond == "clean" and rec["num_bands"] == 5 and "clean_5b" not in saved_examples and full_ok:
            p = save_pipeline_figure(
                res,
                examples_dir / "ex_clean_5band.png",
                title=f"Caso 2: Resistor 5 Faixas (Azul) — {rec['filename']}",
                ground_truth=entry["gt_str"],
            )
            saved_examples["clean_5b"] = str(p.as_posix())
        elif cond == "rotated" and rec["flipped_180"] and "rotated_inv" not in saved_examples and full_ok:
            p = save_pipeline_figure(
                res,
                examples_dir / "ex_rotated_inverted.png",
                title=f"Caso 3: Rotacionado ({rec['angle_deg']}°) e Invertido — {rec['filename']}",
                ground_truth=entry["gt_str"],
            )
            saved_examples["rotated_inv"] = str(p.as_posix())
        elif cond == "specular_noisy" and "specular" not in saved_examples and full_ok:
            p = save_pipeline_figure(
                res,
                examples_dir / "ex_specular_noisy.png",
                title=f"Caso 4: Reflexo Especular e Ruído — {rec['filename']}",
                ground_truth=entry["gt_str"],
            )
            saved_examples["specular"] = str(p.as_posix())
        elif not full_ok and not failure_saved:
            p = save_pipeline_figure(
                res,
                examples_dir / "ex_failure_case.png",
                title=f"Caso de Limitação ({cond}) — {rec['filename']}",
                ground_truth=entry["gt_str"],
            )
            saved_examples["failure"] = str(p.as_posix())
            failure_saved = True

    total = len(per_item)
    total_bands_eval = int(np.sum(conf_mat))
    correct_bands_eval = int(np.trace(conf_mat))

    def _agg(items: list[dict]) -> dict:
        n = max(len(items), 1)
        return {
            "count": len(items),
            "band_count_acc": round(100.0 * sum(x["band_count_ok"] for x in items) / n, 1),
            "resistance_acc": round(100.0 * sum(x["resistance_ok"] for x in items) / n, 1),
            "tolerance_acc": round(100.0 * sum(x["tolerance_ok"] for x in items) / n, 1),
            "full_acc": round(100.0 * sum(x["full_ok"] for x in items) / n, 1),
            "avg_ms": round(float(np.mean([x["elapsed_ms"] for x in items])), 1),
        }

    summary = {
        "total_images": total,
        "overall": _agg(per_item),
        "band_color_acc": round(100.0 * correct_bands_eval / max(total_bands_eval, 1), 1),
        "total_bands_evaluated": total_bands_eval,
        "by_condition": {k: _agg(v) for k, v in by_cond.items()},
        "by_num_bands": {str(k): _agg(v) for k, v in by_bands.items()},
        "examples": saved_examples,
        "items": per_item,
    }

    (res_path / "evaluation_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    _plot_accuracy_by_condition(summary["by_condition"], res_path / "accuracy_by_condition.png")
    _plot_confusion_matrix(conf_mat, res_path / "confusion_matrix.png")

    return summary


def _plot_accuracy_by_condition(by_cond: dict[str, dict], out_path: Path) -> None:
    labels_map = {
        "clean": "Neutra\nControlada",
        "rotated": "Rotação +\nInvertido",
        "warm_light": "Luz\nQuente",
        "cool_light": "Luz\nFria",
        "specular_noisy": "Especular\n+ Ruído",
        "hard": "Adverso\nCombinado",
    }
    keys = [k for k in labels_map if k in by_cond]
    x = np.arange(len(keys))
    w = 0.25

    res_acc = [by_cond[k]["resistance_acc"] for k in keys]
    tol_acc = [by_cond[k]["tolerance_acc"] for k in keys]
    full_acc = [by_cond[k]["full_acc"] for k in keys]

    fig, ax = plt.subplots(figsize=(10.5, 5.2), dpi=150)
    b1 = ax.bar(x - w, res_acc, width=w, label="Resistência (Ω)", color="#2E86C1")
    b2 = ax.bar(x, tol_acc, width=w, label="Tolerância (%)", color="#28B463")
    b3 = ax.bar(x + w, full_acc, width=w, label="Acerto Completo", color="#1B4F72")

    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                h + 1.5,
                f"{h:.0f}%",
                ha="center",
                va="bottom",
                fontsize=8,
                fontweight="bold",
            )

    ax.set_xticks(x)
    ax.set_xticklabels([labels_map[k] for k in keys], fontsize=9.5)
    ax.set_ylim(0, 114)
    ax.set_ylabel("Acurácia (%)", fontsize=10, fontweight="bold")
    ax.set_title("Desempenho do Pipeline por Cenário Experimental (n = 60)", fontsize=12, fontweight="bold")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(loc="lower left", fontsize=9.5)
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def _plot_confusion_matrix(conf_mat: np.ndarray, out_path: Path) -> None:
    pt_names = [COLOR_SPECS[c].pt_name for c in COLOR_ORDER]
    fig, ax = plt.subplots(figsize=(9.5, 8.0), dpi=150)
    im = ax.imshow(conf_mat, cmap="Blues")

    ax.set_xticks(np.arange(len(pt_names)))
    ax.set_yticks(np.arange(len(pt_names)))
    ax.set_xticklabels(pt_names, rotation=45, ha="right", fontsize=9)
    ax.set_yticklabels(pt_names, fontsize=9)
    ax.set_xlabel("Cor Predita", fontsize=10.5, fontweight="bold")
    ax.set_ylabel("Cor Real (Ground Truth)", fontsize=10.5, fontweight="bold")
    ax.set_title("Matriz de Confusão — Classificação de Cores das Faixas (IEC 60062)", fontsize=11.5, fontweight="bold")

    thresh = conf_mat.max() / 2.0 if conf_mat.max() > 0 else 1.0
    for i in range(conf_mat.shape[0]):
        for j in range(conf_mat.shape[1]):
            val = conf_mat[i, j]
            if val > 0:
                ax.text(
                    j,
                    i,
                    str(val),
                    ha="center",
                    va="center",
                    color="white" if val > thresh else "#1C2833",
                    fontsize=8.5,
                    fontweight="bold",
                )

    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
