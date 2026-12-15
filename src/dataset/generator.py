"""
Gerador sintético fisicamente plausível de imagens de resistores axiais (4 e 5 faixas)
para avaliação controlada e reprodutível do pipeline de processamento de imagens.

Modela:
- Geometria axial realista (corpo cilíndrico com extremidades levemente alargadas + terminais metálicos)
- Cores de corpo cerâmico (bege/filme de carbono para 4 faixas, azul/filme metálico para 5 faixas)
- Sombreamento cilíndrico Lambertiano e brilho especular longitudinal
- Rotações arbitrárias (incluindo inversão 180° para teste de detecção de orientação)
- Variações de iluminação (neutra, quente/incandescente, fria/fluorescente), sombra no fundo e ruído Gaussiano
"""

import json
from pathlib import Path
import numpy as np
from PIL import Image

from src.ip_core.filters import gaussian_blur
from src.ip_core.geometry import rotate_image_bilinear
from src.resistor.iec60062 import COLOR_SPECS, format_resistance, format_tolerance


# Catálogo diversificado cobrindo todas as 12 cores IEC 60062 (4 e 5 faixas)
STANDARD_RESISTORS_4BAND = [
    (["brown", "black", "brown", "gold"], 100.0, 5.0),
    (["red", "red", "brown", "gold"], 220.0, 5.0),
    (["orange", "orange", "brown", "gold"], 330.0, 5.0),
    (["yellow", "violet", "brown", "gold"], 470.0, 5.0),
    (["brown", "black", "red", "gold"], 1000.0, 5.0),
    (["red", "red", "red", "gold"], 2200.0, 5.0),
    (["yellow", "violet", "red", "gold"], 4700.0, 5.0),
    (["brown", "black", "orange", "gold"], 10000.0, 5.0),
    (["green", "blue", "orange", "silver"], 56000.0, 10.0),
    (["blue", "gray", "orange", "gold"], 68000.0, 5.0),
    (["brown", "black", "yellow", "silver"], 100000.0, 10.0),
    (["brown", "black", "green", "gold"], 1000000.0, 5.0),
    (["gray", "red", "brown", "red"], 820.0, 2.0),
    (["white", "brown", "red", "brown"], 9100.0, 1.0),
    (["violet", "green", "brown", "gold"], 750.0, 5.0),
]

STANDARD_RESISTORS_5BAND = [
    (["brown", "black", "black", "black", "brown"], 100.0, 1.0),
    (["brown", "red", "yellow", "brown", "brown"], 1240.0, 1.0),
    (["yellow", "violet", "green", "brown", "brown"], 4750.0, 1.0),
    (["brown", "black", "black", "red", "green"], 10000.0, 0.5),
    (["orange", "orange", "red", "red", "brown"], 33200.0, 1.0),
    (["yellow", "white", "white", "red", "blue"], 49900.0, 0.25),
    (["green", "blue", "black", "orange", "violet"], 560000.0, 0.1),
    (["red", "violet", "black", "brown", "red"], 2700.0, 2.0),
    (["gray", "red", "green", "black", "brown"], 825.0, 1.0),
    (["blue", "gray", "black", "red", "brown"], 68000.0, 1.0),
]


def render_resistor_image(
    band_colors: list[str],
    body_type: str = "beige",
    angle_deg: float = 0.0,
    flipped_180: bool = False,
    bg_rgb: tuple[int, int, int] = (238, 240, 242),
    illumination_gains: tuple[float, float, float] = (1.0, 1.0, 1.0),
    specular_strength: float = 0.35,
    noise_sigma: float = 2.0,
    blur_sigma: float = 0.6,
    rng: np.random.Generator | None = None,
    width: int = 480,
    height: int = 300,
) -> np.ndarray:
    """Renderiza uma imagem RGB sintética realista de um resistor axial."""
    if rng is None:
        rng = np.random.default_rng(42)

    # Fundo com gradiente suave de iluminação ambiente
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float64)
    grad = 1.0 + 0.05 * ((xx / width) - 0.5) - 0.04 * ((yy / height) - 0.5)
    canvas = np.zeros((height, width, 3), dtype=np.float64)
    for c in range(3):
        canvas[..., c] = bg_rgb[c] * grad

    cx, cy = width / 2.0, height / 2.0
    body_len = 230.0
    body_half_l = body_len / 2.0
    x0 = cx - body_half_l
    x1 = cx + body_half_l

    # Terminais metálicos horizontais (cinza claro com sombreamento cilíndrico)
    lead_half_h = 4.5
    lead_mask = (np.abs(yy - cy) <= lead_half_h) & (
        ((xx >= cx - 210) & (xx <= x0 + 5)) | ((xx >= x1 - 5) & (xx <= cx + 210))
    )
    lead_shade = 0.72 + 0.35 * np.cos((yy - cy) / lead_half_h * np.pi * 0.5)
    for c, val in enumerate((175, 178, 184)):
        canvas[..., c] = np.where(lead_mask, val * lead_shade, canvas[..., c])

    # Perfil do corpo cilíndrico (formato "amendoim": extremidades levemente mais largas)
    u = (xx - x0) / body_len  # [0, 1] ao longo do corpo
    in_x = (u >= 0.0) & (u <= 1.0)
    # Raio vertical varia suavemente: maior nas calotas (u~0.1 e u~0.9), menor no meio
    end_bulge = 1.0 + 0.14 * (np.exp(-((u - 0.10) / 0.11) ** 2) + np.exp(-((u - 0.90) / 0.11) ** 2))
    # Arredondamento suave nas extremidades u < 0.05 ou u > 0.95
    cap_left = np.where(u < 0.05, np.sqrt(np.clip(1.0 - ((0.05 - u) / 0.05) ** 2, 0.0, 1.0)), 1.0)
    cap_right = np.where(u > 0.95, np.sqrt(np.clip(1.0 - ((u - 0.95) / 0.05) ** 2, 0.0, 1.0)), 1.0)
    radius_y = 35.0 * end_bulge * cap_left * cap_right

    dy = yy - cy
    body_mask = in_x & (np.abs(dy) <= radius_y) & (radius_y > 1.0)

    # Sombra projetada suave no fundo abaixo do resistor
    shadow_mask = in_x & (np.abs(dy - 14.0) <= radius_y * 0.92) & (~body_mask)
    canvas[shadow_mask] *= 0.86

    # Cor base do corpo cerâmico
    if body_type == "blue":
        base_body_rgb = np.array([106.0, 168.0, 212.0])
    else:
        base_body_rgb = np.array([216.0, 184.0, 138.0])

    # Pintura do corpo + faixas de cor
    paint = np.zeros((height, width, 3), dtype=np.float64)
    paint[...] = base_body_rgb

    colors_to_draw = list(reversed(band_colors)) if flipped_180 else list(band_colors)
    n_bands = len(colors_to_draw)

    # Posições normalizadas (u em [0, 1]) respeitando espaçamento maior antes da faixa de tolerância
    if n_bands == 4:
        if not flipped_180:
            centers_u = [0.20, 0.36, 0.52, 0.79]
        else:
            centers_u = [0.21, 0.48, 0.64, 0.80]
        half_w_u = 0.036
    else:
        if not flipped_180:
            centers_u = [0.16, 0.30, 0.44, 0.58, 0.81]
        else:
            centers_u = [0.19, 0.42, 0.56, 0.70, 0.84]
        half_w_u = 0.030

    for cname, cu in zip(colors_to_draw, centers_u):
        spec_rgb = np.array(COLOR_SPECS[cname].rgb, dtype=np.float64)
        # Pequena variação natural de pigmento
        jitter = rng.normal(0.0, 4.0, size=3)
        band_rgb = np.clip(spec_rgb + jitter, 5.0, 250.0)
        band_mask = body_mask & (np.abs(u - cu) <= half_w_u)
        paint[band_mask] = band_rgb

    # Sombreamento cilíndrico Lambertiano + brilho especular longitudinal
    ny = np.clip(dy / np.maximum(radius_y, 1.0), -1.0, 1.0)
    nz = np.sqrt(np.clip(1.0 - ny ** 2, 0.0, 1.0))
    # Luz vinda levemente de cima
    lambert = 0.52 + 0.54 * np.clip(0.88 * nz - 0.35 * ny, 0.0, 1.0)
    # Faixa especular na parte superior do cilindro (ny ~ -0.35)
    spec_band = np.exp(-((ny + 0.34) / 0.14) ** 2) * specular_strength * 255.0

    shaded = paint * lambert[..., None] + spec_band[..., None]
    canvas = np.where(body_mask[..., None], shaded, canvas)

    # Aplica rotação arbitrária usando nossa rotação bilinear implementada do zero
    if abs(angle_deg) > 1e-3:
        bg_fill = float(np.mean(bg_rgb))
        rotated = rotate_image_bilinear(canvas, angle_deg, center=(cx, cy), fill_value=-1.0)
        # Preenche bordas vazias da rotação com cor do fundo
        empty = rotated[..., 0] < 0
        for c in range(3):
            rotated[..., c] = np.where(empty, bg_rgb[c], rotated[..., c])
        canvas = rotated

    # Aplica desvio de temperatura de cor (iluminação quente/fria)
    for c in range(3):
        canvas[..., c] *= illumination_gains[c]

    # Leve desfoque óptico (lente) + ruído Gaussiano do sensor
    if blur_sigma > 0.1:
        canvas = gaussian_blur(canvas, sigma=blur_sigma, size=3)
    if noise_sigma > 0.0:
        canvas += rng.normal(0.0, noise_sigma, size=canvas.shape)

    return np.clip(canvas, 0.0, 255.0).astype(np.uint8)


def generate_benchmark_dataset(output_dir: str | Path = "data/synthetic", seed: int = 2026) -> list[dict]:
    """
    Gera um conjunto de teste balanceado com 60 imagens em 6 cenários experimentais
    (10 imagens por cenário, combinando resistores de 4 e 5 faixas).
    """
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)

    conditions = [
        ("clean", "Iluminação neutra controlada"),
        ("rotated", "Rotação acentuada e leitura invertida"),
        ("warm_light", "Iluminação quente (amarelada)"),
        ("cool_light", "Iluminação fria (azulada)"),
        ("specular_noisy", "Reflexo especular intenso e ruído"),
        ("hard", "Cenário adverso combinado (limite)"),
    ]

    records: list[dict] = []
    idx = 0

    for cond_key, cond_desc in conditions:
        for i in range(10):
            idx += 1
            is_5band = (i % 3 == 2)  # ~33% de 5 faixas (corpo azul), ~67% de 4 faixas (corpo bege)
            if is_5band:
                colors, ohms, tol = STANDARD_RESISTORS_5BAND[(idx + i) % len(STANDARD_RESISTORS_5BAND)]
                body_type = "blue"
            else:
                colors, ohms, tol = STANDARD_RESISTORS_4BAND[(idx + i) % len(STANDARD_RESISTORS_4BAND)]
                body_type = "beige"

            # Parâmetros por cenário experimental
            angle = float(rng.uniform(-6.0, 6.0))
            flipped = False
            bg_rgb = (238, 240, 242)
            gains = (1.0, 1.0, 1.0)
            spec = 0.28
            noise = 2.0
            blur = 0.5

            if cond_key == "rotated":
                angle = float(rng.choice([-1, 1]) * rng.uniform(18.0, 42.0))
                flipped = bool(i % 2 == 1)
                bg_rgb = (232, 234, 236)
            elif cond_key == "warm_light":
                angle = float(rng.uniform(-15.0, 15.0))
                flipped = bool(i % 3 == 0)
                gains = (1.16, 1.03, 0.82)
                bg_rgb = (235, 228, 214)
            elif cond_key == "cool_light":
                angle = float(rng.uniform(-15.0, 15.0))
                flipped = bool(i % 2 == 0)
                gains = (0.86, 0.99, 1.15)
                bg_rgb = (224, 232, 242)
            elif cond_key == "specular_noisy":
                angle = float(rng.uniform(-22.0, 22.0))
                flipped = bool(i % 2 == 1)
                spec = 0.62
                noise = 7.5
                blur = 0.8
                bg_rgb = (220, 222, 226)
            elif cond_key == "hard":
                angle = float(rng.choice([-1, 1]) * rng.uniform(25.0, 48.0))
                flipped = bool(i % 2 == 1)
                gains = (1.22, 1.02, 0.74) if i % 2 == 0 else (0.80, 0.96, 1.18)
                spec = 0.78
                noise = 13.5
                blur = 1.25
                bg_rgb = (210, 206, 198)

            img = render_resistor_image(
                band_colors=colors,
                body_type=body_type,
                angle_deg=angle,
                flipped_180=flipped,
                bg_rgb=bg_rgb,
                illumination_gains=gains,
                specular_strength=spec,
                noise_sigma=noise,
                blur_sigma=blur,
                rng=rng,
            )

            fname = f"res_{idx:02d}_{cond_key}_{len(colors)}b.png"
            fpath = out / fname
            Image.fromarray(img).save(fpath)

            records.append(
                {
                    "id": idx,
                    "filename": fname,
                    "path": str(fpath.as_posix()),
                    "condition": cond_key,
                    "condition_desc": cond_desc,
                    "body_type": body_type,
                    "num_bands": len(colors),
                    "colors": colors,
                    "ohms": ohms,
                    "resistance_str": format_resistance(ohms),
                    "tolerance": tol,
                    "tolerance_str": format_tolerance(tol),
                    "angle_deg": round(angle, 2),
                    "flipped_180": flipped,
                }
            )

    meta_path = out / "metadata.json"
    meta_path.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    return records
