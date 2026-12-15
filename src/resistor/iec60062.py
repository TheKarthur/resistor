"""
Tabela padrão IEC 60062 para código de cores de resistores (4 e 5 faixas),
paleta cromática de referência em RGB/Lab/HSV e decodificação com resolução
automática de orientação (esquerda->direita vs direita->esquerda).

Referência:
- IEC 60062:2016 - Marking codes for resistors and capacitors.
"""

from dataclasses import dataclass
import numpy as np

from src.ip_core.color import rgb_to_hsv, rgb_to_lab


@dataclass(frozen=True)
class ColorSpec:
    name: str
    pt_name: str
    digit: int | None
    multiplier: float | None
    tolerance: float | None
    rgb: tuple[int, int, int]
    hex_color: str


# Tabela IEC 60062 completa com cores representativas calibradas para fotografia de resistores
COLOR_SPECS: dict[str, ColorSpec] = {
    "black": ColorSpec("black", "Preto", 0, 1e0, None, (22, 22, 24), "#161618"),
    "brown": ColorSpec("brown", "Marrom", 1, 1e1, 1.0, (112, 56, 28), "#70381C"),
    "red": ColorSpec("red", "Vermelho", 2, 1e2, 2.0, (200, 32, 32), "#C82020"),
    "orange": ColorSpec("orange", "Laranja", 3, 1e3, None, (235, 118, 22), "#EB7616"),
    "yellow": ColorSpec("yellow", "Amarelo", 4, 1e4, None, (240, 212, 28), "#F0D41C"),
    "green": ColorSpec("green", "Verde", 5, 1e5, 0.5, (34, 142, 58), "#228E3A"),
    "blue": ColorSpec("blue", "Azul", 6, 1e6, 0.25, (34, 86, 196), "#2256C4"),
    "violet": ColorSpec("violet", "Violeta", 7, 1e7, 0.1, (132, 56, 168), "#8438A8"),
    "gray": ColorSpec("gray", "Cinza", 8, 1e8, 0.05, (128, 130, 134), "#808286"),
    "white": ColorSpec("white", "Branco", 9, 1e9, None, (242, 242, 240), "#F2F2F0"),
    "gold": ColorSpec("gold", "Ouro", None, 1e-1, 5.0, (196, 158, 52), "#C49E34"),
    "silver": ColorSpec("silver", "Prata", None, 1e-2, 10.0, (186, 192, 200), "#BAC0C8"),
}

COLOR_ORDER = list(COLOR_SPECS.keys())

# Série comercial padrão E24 (99% dos resistores de 4 faixas produzidos comercialmente)
E24_SIGNIFICANT = {
    10, 11, 12, 13, 15, 16, 18, 20, 22, 24, 27, 30,
    33, 36, 39, 43, 47, 51, 56, 62, 68, 75, 82, 91,
}

# Múltiplos protótipos por cor em RGB para acomodar variações de iluminação e pigmento
COLOR_PROTOTYPES_RGB: dict[str, list[tuple[int, int, int]]] = {
    "black": [(15, 15, 18), (32, 30, 32), (46, 46, 48)],
    "brown": [(96, 48, 24), (120, 62, 32), (138, 76, 42), (82, 42, 20)],
    "red": [(185, 25, 25), (210, 38, 36), (165, 22, 28), (225, 52, 44), (144, 34, 18)],
    "orange": [(230, 110, 18), (242, 132, 30), (242, 82, 8), (245, 148, 42)],
    "yellow": [(238, 212, 24), (246, 226, 45), (220, 196, 22)],
    "green": [(28, 130, 50), (44, 156, 68), (24, 105, 42), (56, 170, 82), (34, 66, 48)],
    "blue": [(26, 76, 185), (42, 102, 210), (24, 58, 155), (56, 118, 222)],
    "violet": [(120, 48, 158), (146, 68, 182), (98, 42, 132)],
    "gray": [(116, 118, 122), (138, 140, 144), (100, 102, 108)],
    "white": [(235, 235, 234), (248, 248, 246), (222, 224, 224)],
    "gold": [(192, 154, 48), (208, 170, 64), (176, 138, 44), (216, 182, 82), (212, 122, 40), (164, 136, 94), (132, 108, 54)],
    "silver": [(178, 184, 192), (196, 202, 210), (164, 172, 182), (150, 156, 165)],
}


def _build_prototype_tables() -> dict[str, tuple[np.ndarray, np.ndarray]]:
    tables: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    for name, rgbs in COLOR_PROTOTYPES_RGB.items():
        arr = np.array(rgbs, dtype=np.float64)
        lab = rgb_to_lab(arr)
        hsv = rgb_to_hsv(arr)
        tables[name] = (lab, hsv)
    return tables


PROTOTYPE_TABLES = _build_prototype_tables()


def _hue_diff(h1: float, h2: float) -> float:
    """Menor distância angular em graus entre duas matizes no círculo [0, 360)."""
    d = abs(h1 - h2) % 360.0
    return min(d, 360.0 - d)


def classify_band_color(
    rgb_sample: np.ndarray,
    allowed_colors: list[str] | None = None,
) -> tuple[str, float, dict[str, float]]:
    """
    Classifica uma cor RGB média/mediana de uma faixa usando distância combinada
    no espaço CIE L*a*b* (perceptualmente uniforme) com refinamento HSV para
    desambiguação de tons acromáticos (preto/cinza/prata/branco) e quentes
    (marrom/vermelho/laranja/amarelo/ouro).

    Retorna:
        (melhor_cor, menor_distancia, dicionario_de_distancias)
    """
    sample = np.asarray(rgb_sample, dtype=np.float64).reshape(1, 3)
    sample_lab = rgb_to_lab(sample)[0]
    sample_hsv = rgb_to_hsv(sample)[0]

    candidates = allowed_colors if allowed_colors is not None else COLOR_ORDER
    scores: dict[str, float] = {}

    h_s, s_s, v_s = float(sample_hsv[0]), float(sample_hsv[1]), float(sample_hsv[2])

    for cname in candidates:
        proto_labs, proto_hsvs = PROTOTYPE_TABLES[cname]
        best_dist = float("inf")
        for plab, phsv in zip(proto_labs, proto_hsvs):
            # Distância CIE Lab ponderada (menos sensível a sombras cilíndricas em L*)
            dL = sample_lab[0] - plab[0]
            da = sample_lab[1] - plab[1]
            db = sample_lab[2] - plab[2]
            lab_dist = float(np.sqrt((0.75 * dL) ** 2 + da ** 2 + db ** 2))

            # Penalidade auxiliar de matiz para cores cromáticas saturadas
            h_p, s_p, v_p = float(phsv[0]), float(phsv[1]), float(phsv[2])
            if s_s > 0.25 and s_p > 0.25:
                hd = _hue_diff(h_s, h_p)
                hue_pen = 0.22 * hd
            else:
                hue_pen = 0.0

            # Penalidade de saturação para evitar confundir cinza/prata/branco com cores cromáticas
            sat_pen = 18.0 * abs(s_s - s_p)
            val_pen = 12.0 * abs(v_s - v_p)

            total = lab_dist + hue_pen + sat_pen + val_pen
            if total < best_dist:
                best_dist = total
        scores[cname] = best_dist

    best_color = min(scores, key=lambda k: scores[k])
    return best_color, scores[best_color], scores


def format_resistance(ohms: float) -> str:
    """Formata o valor de resistência em Ω, kΩ, MΩ ou GΩ com notação legível."""
    if ohms >= 1e9:
        val, unit = ohms / 1e9, "GΩ"
    elif ohms >= 1e6:
        val, unit = ohms / 1e6, "MΩ"
    elif ohms >= 1e3:
        val, unit = ohms / 1e3, "kΩ"
    else:
        val, unit = ohms, "Ω"

    if abs(val - round(val)) < 1e-6:
        return f"{int(round(val))} {unit}"
    return f"{val:.2f}".rstrip("0").rstrip(".") + f" {unit}"


def format_tolerance(tol: float | None) -> str:
    if tol is None:
        return "±20%"
    if abs(tol - round(tol)) < 1e-6:
        return f"±{int(round(tol))}%"
    return f"±{tol:g}%"


def _score_direction(
    band_rgbs: list[np.ndarray],
    band_centers: list[float],
    reversed_order: bool,
) -> tuple[float, list[str], float | None, float | None]:
    """
    Avalia a verossimilhança de uma direção de leitura (normal ou invertida)
    para 4 ou 5 faixas, combinando:
      1) Distância cromática sob restrições válidas de cada posição IEC 60062;
      2) Assimetria de espaçamento (a faixa de tolerância costuma ficar mais afastada);
      3) Bônus para faixas metálicas típicas de tolerância (ouro/prata).
    """
    rgbs = list(reversed(band_rgbs)) if reversed_order else list(band_rgbs)
    centers = list(reversed(band_centers)) if reversed_order else list(band_centers)
    n = len(rgbs)
    if n not in (4, 5):
        return float("inf"), [], None, None

    digit_colors = [c for c, s in COLOR_SPECS.items() if s.digit is not None]
    first_digit_colors = [c for c in digit_colors if c != "black"]
    mult_colors = [c for c, s in COLOR_SPECS.items() if s.multiplier is not None]
    tol_colors = [c for c, s in COLOR_SPECS.items() if s.tolerance is not None]

    # Define cores permitidas por posição
    if n == 4:
        pos_allowed = [first_digit_colors, digit_colors, mult_colors, tol_colors]
    else:
        pos_allowed = [first_digit_colors, digit_colors, digit_colors, mult_colors, tol_colors]

    chosen_colors: list[str] = []
    total_cost = 0.0

    # Também classifica sem restrição para penalizar se a posição forçar uma cor incoerente
    for idx, (rgb, allowed) in enumerate(zip(rgbs, pos_allowed)):
        unconstrained_c, unconstrained_d, all_scores = classify_band_color(rgb, None)
        constrained_c, constrained_d, _ = classify_band_color(rgb, allowed)

        # Penalidade extra se a melhor cor livre não é válida nesta posição
        mismatch_pen = max(0.0, constrained_d - unconstrained_d) * 1.5
        total_cost += constrained_d + mismatch_pen
        chosen_colors.append(constrained_c)

    # Bônus estrutural: ouro/prata são quase exclusivamente faixas de tolerância
    tol_color = chosen_colors[-1]
    if tol_color in ("gold", "silver"):
        total_cost -= 18.0
    elif tol_color in ("brown", "red"):
        total_cost -= 4.0

    # Assimetria geométrica de espaçamento entre faixas
    if len(centers) >= 4:
        gaps = [abs(centers[i + 1] - centers[i]) for i in range(len(centers) - 1)]
        gap_before_tol = gaps[-1]
        gap_first = gaps[0]
        mean_digit_gap = float(np.mean(gaps[:-1])) if len(gaps) > 1 else gap_first
        # Se o espaçamento antes da última faixa for maior que o início, favorece esta direção
        if mean_digit_gap > 1e-6:
            ratio = (gap_before_tol - gap_first) / mean_digit_gap
            total_cost -= 25.0 * np.clip(ratio, -0.8, 1.2)

    # Calcula valor em Ohms + bônus suave para valores comerciais padrão da série E24
    if n == 4:
        d1 = COLOR_SPECS[chosen_colors[0]].digit
        d2 = COLOR_SPECS[chosen_colors[1]].digit
        mult = COLOR_SPECS[chosen_colors[2]].multiplier
        tol = COLOR_SPECS[chosen_colors[3]].tolerance
        assert d1 is not None and d2 is not None and mult is not None
        sig = 10 * d1 + d2
        if sig in E24_SIGNIFICANT:
            total_cost -= 3.0
        ohms = sig * mult
    else:
        d1 = COLOR_SPECS[chosen_colors[0]].digit
        d2 = COLOR_SPECS[chosen_colors[1]].digit
        d3 = COLOR_SPECS[chosen_colors[2]].digit
        mult = COLOR_SPECS[chosen_colors[3]].multiplier
        tol = COLOR_SPECS[chosen_colors[4]].tolerance
        assert d1 is not None and d2 is not None and d3 is not None and mult is not None
        ohms = (100 * d1 + 10 * d2 + d3) * mult

    return total_cost, chosen_colors, float(ohms), tol


def _try_decode_4band_plus_black(
    band_rgbs: list[np.ndarray],
    band_centers: list[float],
) -> dict | None:
    """
    Detecta o padrão especial de resistores comerciais de potência com 4 faixas + 5ª faixa preta
    (indicadora de confiabilidade / construção não-indutiva): a 5ª faixa é preta e a 4ª é
    metálica (ouro ou prata). Testa ambos os sentidos de leitura.
    """
    if len(band_rgbs) != 5:
        return None

    for rev in (False, True):
        rgbs = list(reversed(band_rgbs)) if rev else list(band_rgbs)
        centers = list(reversed(band_centers)) if rev else list(band_centers)
        c5, d5, _ = classify_band_color(rgbs[4], None)
        c4, d4, _ = classify_band_color(rgbs[3], None)
        if c5 == "black" and d5 < 24.0 and c4 in ("gold", "silver") and d4 < 34.0:
            cost4, colors4, ohms4, tol4 = _score_direction(rgbs[:4], centers[:4], False)
            if ohms4 is not None:
                return {
                    "success": True,
                    "num_bands": 5,
                    "colors": colors4 + ["black"],
                    "colors_pt": [COLOR_SPECS[c].pt_name for c in colors4] + ["Preto (5ª faixa)"],
                    "ohms": ohms4,
                    "resistance_str": format_resistance(ohms4),
                    "tolerance": tol4,
                    "tolerance_str": format_tolerance(tol4),
                    "reversed": rev,
                    "confidence": float(np.clip(1.0 - max(0.0, cost4) / 220.0, 0.55, 0.96)),
                }
    return None


def decode_resistor_bands(
    band_rgbs: list[np.ndarray],
    band_centers: list[float],
) -> dict:
    """
    Decodifica uma sequência de cores RGB das faixas (4 ou 5 faixas), testando
    automaticamente ambas as direções de leitura e escolhendo a de menor custo.
    Suporta também resistores comerciais de 4 faixas + 5ª faixa preta (confiabilidade).
    """
    n = len(band_rgbs)
    if n not in (4, 5):
        # Fallback: classifica individualmente sem decodificação IEC completa
        raw_colors = [classify_band_color(rgb)[0] for rgb in band_rgbs]
        return {
            "success": False,
            "num_bands": n,
            "colors": raw_colors,
            "colors_pt": [COLOR_SPECS[c].pt_name for c in raw_colors],
            "ohms": None,
            "resistance_str": "Indeterminado",
            "tolerance": None,
            "tolerance_str": "Indeterminado",
            "reversed": False,
            "confidence": 0.0,
        }

    # Verifica padrão especial 4 faixas + 5ª faixa preta (ex.: resistores de potência)
    if n == 5:
        special = _try_decode_4band_plus_black(band_rgbs, band_centers)
        if special is not None:
            return special

    cost_fwd, colors_fwd, ohms_fwd, tol_fwd = _score_direction(band_rgbs, band_centers, False)
    cost_rev, colors_rev, ohms_rev, tol_rev = _score_direction(band_rgbs, band_centers, True)

    if cost_rev < cost_fwd:
        chosen_colors, ohms, tol, best_cost, other_cost = colors_rev, ohms_rev, tol_rev, cost_rev, cost_fwd
        is_rev = True
    else:
        chosen_colors, ohms, tol, best_cost, other_cost = colors_fwd, ohms_fwd, tol_fwd, cost_fwd, cost_rev
        is_rev = False

    # Confiança heurística normalizada em [0, 1]
    margin = max(0.0, other_cost - best_cost)
    conf = float(np.clip(1.0 - max(0.0, best_cost) / (n * 55.0) + 0.005 * margin, 0.05, 0.99))

    return {
        "success": True,
        "num_bands": n,
        "colors": chosen_colors,
        "colors_pt": [COLOR_SPECS[c].pt_name for c in chosen_colors],
        "ohms": ohms,
        "resistance_str": format_resistance(ohms) if ohms is not None else "Indeterminado",
        "tolerance": tol,
        "tolerance_str": format_tolerance(tol),
        "reversed": is_rev,
        "confidence": conf,
    }
