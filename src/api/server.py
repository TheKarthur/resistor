"""
Servidor FastAPI que expõe o pipeline de reconhecimento de resistores (INF01046)
para a interface web em React.js.

Endpoints:
  - GET  /api/datasets               : Lista imagens comercial/sintético e catálogo IEC 60062
  - GET  /api/metrics                : Retorna métricas consolidadas das avaliações
  - POST /api/recognize-dataset      : Reconhece uma imagem dos datasets internos
  - POST /api/recognize-upload       : Reconhece uma imagem enviada pelo usuário
  - POST /api/generate-and-recognize : Gera um resistor personalizado e executa o pipeline ao vivo
"""

import base64
import io
import json
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageDraw
from pydantic import BaseModel, Field
import numpy as np

from src.dataset.generator import render_resistor_image
from src.resistor.iec60062 import COLOR_SPECS, format_resistance, format_tolerance
from src.resistor.pipeline import ResistorResult, load_image_rgb, recognize_resistor
from src.resistor.visualize import save_pipeline_figure


app = FastAPI(
    title="INF01046 — API de Reconhecimento de Resistores",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ILLUM_PRESETS: dict[str, tuple[float, float, float]] = {
    "neutral": (1.0, 1.0, 1.0),
    "warm": (1.16, 1.03, 0.82),
    "cool": (0.86, 0.99, 1.15),
}


def _arr_to_data_uri(arr: np.ndarray) -> str:
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _build_segmentation_overlay(result: ResistorResult) -> np.ndarray:
    if result.original_rgb is None:
        return np.zeros((10, 10, 3), dtype=np.uint8)
    overlay = result.original_rgb.copy().astype(np.float64)
    if result.body_mask is not None:
        overlay[~result.body_mask] *= 0.25
    return np.clip(overlay, 0, 255).astype(np.uint8)


def _build_aligned_annotated(result: ResistorResult) -> np.ndarray:
    if result.cropped_body_rgb is None:
        return np.zeros((10, 10, 3), dtype=np.uint8)
    # Amplia levemente para visualização nítida na web
    base = Image.fromarray(result.cropped_body_rgb)
    scale = max(1, int(round(360 / max(base.width, 1))))
    scale = min(scale, 3)
    w_up, h_up = base.width * scale, base.height * scale
    img = base.resize((w_up, h_up), Image.Resampling.NEAREST)
    draw = ImageDraw.Draw(img)

    # Linhas horizontais da faixa central amostrada (22% e 78%)
    y_top = int(round(h_up * 0.22))
    y_bot = int(round(h_up * 0.78))
    draw.line([(0, y_top), (w_up, y_top)], fill=(0, 229, 255), width=1)
    draw.line([(0, y_bot), (w_up, y_bot)], fill=(0, 229, 255), width=1)

    ordered = list(reversed(result.bands)) if result.reversed_reading else result.bands
    for idx, b in enumerate(ordered):
        x0 = int(b.x_start * scale)
        x1 = int((b.x_end + 1) * scale) - 1
        draw.rectangle([x0, 1, x1, h_up - 2], outline=(0, 255, 102), width=2)
        cx = int(b.center * scale)
        draw.rectangle([cx - 10, 3, cx + 12, 16], fill=(0, 0, 0))
        draw.text((cx - 7, 4), f"F{idx + 1}", fill=(255, 240, 60))

    return np.array(img, dtype=np.uint8)


_LAST_STATE: dict = {"result": None, "label": None, "ground_truth": None}


def _serialize_result(
    result: ResistorResult,
    label: str,
    ground_truth: str | None = None,
) -> dict:
    _LAST_STATE["result"] = result
    _LAST_STATE["label"] = label
    _LAST_STATE["ground_truth"] = ground_truth

    pred_str = f"{result.resistance_str} {result.tolerance_str}"
    is_match = (pred_str == ground_truth) if ground_truth else None

    ordered_bands = list(reversed(result.bands)) if result.reversed_reading else result.bands
    band_entries = []
    for idx, b in enumerate(ordered_bands):
        cname = result.colors[idx] if idx < len(result.colors) else None
        spec = COLOR_SPECS[cname] if cname in COLOR_SPECS else None
        band_entries.append(
            {
                "index": idx + 1,
                "x_start": int(b.x_start),
                "x_end": int(b.x_end),
                "center": round(float(b.center), 1),
                "width": int(b.width),
                "peak_delta_e": round(float(b.peak_delta_e), 2),
                "color": cname,
                "color_pt": spec.pt_name if spec else "—",
                "hex_color": spec.hex_color if spec else "#888888",
            }
        )

    profile_vals = (
        [round(float(v), 2) for v in result.profile_delta_e]
        if result.profile_delta_e is not None
        else []
    )

    return {
        "label": label,
        "success": result.success,
        "num_bands": result.num_bands,
        "resistance_str": result.resistance_str,
        "tolerance_str": result.tolerance_str,
        "predicted_str": pred_str,
        "ground_truth": ground_truth,
        "is_match": is_match,
        "colors": result.colors,
        "colors_pt": result.colors_pt,
        "colors_hex": [COLOR_SPECS[c].hex_color for c in result.colors if c in COLOR_SPECS],
        "reversed_reading": result.reversed_reading,
        "angle_deg": round(float(result.angle_deg), 2),
        "confidence": round(float(result.confidence) * 100.0, 1),
        "elapsed_ms": round(float(result.elapsed_ms), 1),
        "error_message": result.error_message,
        "images": {
            "original": _arr_to_data_uri(result.original_rgb) if result.original_rgb is not None else "",
            "preprocessed": _arr_to_data_uri(result.preprocessed_rgb) if result.preprocessed_rgb is not None else "",
            "segmentation": _arr_to_data_uri(_build_segmentation_overlay(result)),
            "aligned": _arr_to_data_uri(_build_aligned_annotated(result)),
        },
        "profile": {
            "values": profile_vals,
            "threshold": round(float(result.profile_threshold), 2),
            "bands": band_entries,
        },
    }


def _load_dataset_items(kind: str) -> list[dict]:
    if kind == "commercial":
        meta_path = Path("data/commercial/metadata_commercial.json")
        if not meta_path.exists():
            return []
        records = json.loads(meta_path.read_text(encoding="utf-8"))
        return [
            {
                "filename": r["filename"],
                "path": r["path"],
                "gt_str": r["gt_str"],
                "num_bands": r["num_bands"],
                "condition": "commercial",
            }
            for r in records
        ]
    meta_path = Path("data/synthetic/metadata.json")
    if not meta_path.exists():
        return []
    records = json.loads(meta_path.read_text(encoding="utf-8"))
    return [
        {
            "filename": r["filename"],
            "path": r["path"],
            "gt_str": f"{r['resistance_str']} {r['tolerance_str']}",
            "num_bands": r["num_bands"],
            "condition": r["condition"],
        }
        for r in records
    ]


class DatasetRequest(BaseModel):
    dataset: Literal["commercial", "synthetic"] = "commercial"
    filename: str
    apply_white_balance: bool = True


class GenerateRequest(BaseModel):
    num_bands: Literal[4, 5] = 4
    colors: list[str] = Field(..., min_length=4, max_length=5)
    angle_deg: float = Field(0.0, ge=-45.0, le=45.0)
    flipped_180: bool = False
    illumination: Literal["neutral", "warm", "cool"] = "neutral"
    specular_strength: float = Field(0.25, ge=0.0, le=0.75)
    noise_sigma: float = Field(1.5, ge=0.0, le=12.0)
    apply_white_balance: bool = True


@app.get("/api/datasets")
def get_datasets() -> dict:
    colors_catalog = [
        {
            "key": k,
            "pt_name": s.pt_name,
            "digit": s.digit,
            "multiplier": s.multiplier,
            "tolerance": s.tolerance,
            "hex_color": s.hex_color,
        }
        for k, s in COLOR_SPECS.items()
    ]
    return {
        "commercial": _load_dataset_items("commercial"),
        "synthetic": _load_dataset_items("synthetic"),
        "colors": colors_catalog,
    }


@app.get("/api/metrics")
def get_metrics() -> dict:
    synth_path = Path("results/evaluation_summary.json")
    comm_path = Path("results/commercial_evaluation_summary.json")
    synth = json.loads(synth_path.read_text(encoding="utf-8")) if synth_path.exists() else {}
    comm = json.loads(comm_path.read_text(encoding="utf-8")) if comm_path.exists() else {}
    synth.pop("items", None)
    comm.pop("items", None)
    return {"synthetic": synth, "commercial": comm}


@app.post("/api/recognize-dataset")
def recognize_from_dataset(req: DatasetRequest) -> dict:
    items = _load_dataset_items(req.dataset)
    match = next((x for x in items if x["filename"] == req.filename), None)
    if match is None:
        raise HTTPException(status_code=404, detail=f"Arquivo não encontrado: {req.filename}")
    img = load_image_rgb(match["path"])
    res = recognize_resistor(img, apply_white_balance=req.apply_white_balance)
    return _serialize_result(res, label=match["filename"], ground_truth=match["gt_str"])


@app.post("/api/recognize-upload")
async def recognize_from_upload(
    file: UploadFile = File(...),
    apply_white_balance: bool = Form(True),
) -> dict:
    raw = await file.read()
    try:
        pil_img = Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Imagem inválida: {exc}") from exc

    w, h = pil_img.size
    if max(w, h) > 640:
        scale = 640.0 / float(max(w, h))
        pil_img = pil_img.resize((int(round(w * scale)), int(round(h * scale))), Image.Resampling.BILINEAR)

    arr = np.array(pil_img, dtype=np.uint8)
    res = recognize_resistor(arr, apply_white_balance=apply_white_balance)
    return _serialize_result(res, label=file.filename or "upload.png", ground_truth=None)


@app.post("/api/generate-and-recognize")
def generate_and_recognize(req: GenerateRequest) -> dict:
    if len(req.colors) != req.num_bands:
        raise HTTPException(status_code=400, detail="Número de cores deve coincidir com num_bands.")
    for c in req.colors:
        if c not in COLOR_SPECS:
            raise HTTPException(status_code=400, detail=f"Cor inválida: {c}")

    if req.num_bands == 4:
        d1 = COLOR_SPECS[req.colors[0]].digit
        d2 = COLOR_SPECS[req.colors[1]].digit
        mult = COLOR_SPECS[req.colors[2]].multiplier
        tol = COLOR_SPECS[req.colors[3]].tolerance
        if d1 is None or d2 is None or mult is None:
            raise HTTPException(status_code=400, detail="Combinação inválida para 4 faixas.")
        ohms = (10 * d1 + d2) * mult
        body_type = "beige"
    else:
        d1 = COLOR_SPECS[req.colors[0]].digit
        d2 = COLOR_SPECS[req.colors[1]].digit
        d3 = COLOR_SPECS[req.colors[2]].digit
        mult = COLOR_SPECS[req.colors[3]].multiplier
        tol = COLOR_SPECS[req.colors[4]].tolerance
        if d1 is None or d2 is None or d3 is None or mult is None:
            raise HTTPException(status_code=400, detail="Combinação inválida para 5 faixas.")
        ohms = (100 * d1 + 10 * d2 + d3) * mult
        body_type = "blue"

    gt_str = f"{format_resistance(ohms)} {format_tolerance(tol)}"
    img = render_resistor_image(
        band_colors=req.colors,
        body_type=body_type,
        angle_deg=req.angle_deg,
        flipped_180=req.flipped_180,
        bg_rgb=(246, 247, 248),
        illumination_gains=ILLUM_PRESETS[req.illumination],
        specular_strength=req.specular_strength,
        noise_sigma=req.noise_sigma,
        blur_sigma=0.45,
        rng=np.random.default_rng(),
    )
    res = recognize_resistor(img, apply_white_balance=req.apply_white_balance)
    return _serialize_result(res, label=f"Personalizado ({gt_str})", ground_truth=gt_str)


@app.get("/api/charts/{chart_name}")
def get_chart(chart_name: str):
    allowed = {
        "accuracy": Path("results/accuracy_by_condition.png"),
        "confusion": Path("results/confusion_matrix.png"),
    }
    p = allowed.get(chart_name)
    if p is None or not p.exists():
        raise HTTPException(status_code=404, detail="Gráfico não encontrado.")
    return FileResponse(str(p), media_type="image/png")


@app.get("/api/export-diagnostic")
def export_diagnostic():
    res = _LAST_STATE.get("result")
    if res is None:
        raise HTTPException(status_code=400, detail="Nenhum resultado processado para exportar.")
    tmp_path = Path("results/_last_diagnostic_export.png")
    save_pipeline_figure(
        res,
        tmp_path,
        title=_LAST_STATE.get("label") or "Resistor",
        ground_truth=_LAST_STATE.get("ground_truth"),
    )
    data = tmp_path.read_bytes()
    tmp_path.unlink(missing_ok=True)
    return Response(
        content=data,
        media_type="image/png",
        headers={"Content-Disposition": 'attachment; filename="diagnostico_resistor.png"'},
    )


# Serve o build de produção do React (frontend/dist) automaticamente quando existir
FRONTEND_DIST = Path("frontend/dist")
if FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="frontend")
