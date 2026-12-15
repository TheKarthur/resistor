"""
Pipeline completo de reconhecimento do valor de resistência e faixa de tolerância
de resistores utilizando exclusivamente algoritmos implementados do zero em `src.ip_core`.

Etapas do Pipeline:
  1. Pré-processamento: balanço de branco (Gray World) + filtro bilateral (preserva bordas)
  2. Segmentação do corpo: mapa ΔE em relação ao fundo + Otsu + morfologia (abertura/fechamento/fill_holes)
  3. Rotulagem de componentes conexos e seleção do corpo principal
  4. Alinhamento geométrico: orientação principal (momentos centrais / PCA) + rotação bilinear
  5. Análise longitudinal do corpo: remoção de reflexo especular + perfil 1D de distância ΔE ao corpo
  6. Detecção de faixas (4 ou 5 faixas) via limiarização adaptativa e refino de picos
  7. Classificação cromática (CIE Lab + HSV) e decodificação IEC 60062
"""

from dataclasses import dataclass, field
import time
import numpy as np
from PIL import Image

from src.ip_core.color import (
    delta_e_weighted,
    gray_world_white_balance,
    rgb_to_hsv,
    rgb_to_lab,
)
from src.ip_core.filters import bilateral_filter, convolve_1d_horizontal, gaussian_blur, gaussian_kernel_1d
from src.ip_core.geometry import (
    bounding_box,
    connected_components,
    principal_orientation,
    rotate_image_bilinear,
)
from src.ip_core.morphology import (
    binary_closing,
    binary_opening,
    disk_structuring_element,
    fill_holes,
)
from src.ip_core.thresholding import otsu_threshold
from src.resistor.iec60062 import decode_resistor_bands


@dataclass
class BandSegment:
    x_start: int
    x_end: int
    center: float
    width: int
    mean_rgb: np.ndarray
    peak_delta_e: float


@dataclass
class ResistorResult:
    success: bool
    num_bands: int
    colors: list[str]
    colors_pt: list[str]
    ohms: float | None
    resistance_str: str
    tolerance: float | None
    tolerance_str: str
    reversed_reading: bool
    confidence: float
    angle_deg: float
    elapsed_ms: float
    body_rgb: np.ndarray
    bands: list[BandSegment] = field(default_factory=list)
    # Imagens e sinais intermediários para visualização / relatório / GUI
    original_rgb: np.ndarray | None = None
    preprocessed_rgb: np.ndarray | None = None
    bg_delta_e_map: np.ndarray | None = None
    body_mask: np.ndarray | None = None
    aligned_rgb: np.ndarray | None = None
    cropped_body_rgb: np.ndarray | None = None
    profile_delta_e: np.ndarray | None = None
    profile_threshold: float = 0.0
    error_message: str = ""


def load_image_rgb(path: str, max_side: int = 640) -> np.ndarray:
    """Carrega uma imagem RGB e redimensiona mantendo proporção se exceder `max_side`."""
    img = Image.open(path).convert("RGB")
    w, h = img.size
    if max(w, h) > max_side:
        scale = max_side / float(max(w, h))
        img = img.resize((int(round(w * scale)), int(round(h * scale))), Image.Resampling.BILINEAR)
    return np.array(img, dtype=np.uint8)


def _estimate_background_lab(lab_img: np.ndarray, border_px: int = 12) -> tuple[np.ndarray, float]:
    """
    Estima a cor mediana do fundo e sua dispersão (MAD) em CIE L*a*b*
    a partir de uma moldura nas 4 bordas da imagem.
    """
    h, w, _ = lab_img.shape
    b = min(border_px, h // 8, w // 8)
    b = max(b, 2)
    top = lab_img[:b, :, :].reshape(-1, 3)
    bot = lab_img[h - b :, :, :].reshape(-1, 3)
    left = lab_img[b : h - b, :b, :].reshape(-1, 3)
    right = lab_img[b : h - b, w - b :, :].reshape(-1, 3)
    border_pixels = np.concatenate([top, bot, left, right], axis=0)
    bg_med = np.median(border_pixels, axis=0)
    border_de = delta_e_weighted(border_pixels, bg_med, w_l=0.80, w_a=1.0, w_b=1.0)
    bg_mad = float(np.median(border_de)) * 1.4826
    return bg_med, bg_mad


def _select_resistor_component(mask: np.ndarray, hsv_img: np.ndarray | None = None) -> np.ndarray:
    """
    Executa rotulagem de componentes conexos e seleciona o componente principal
    correspondente ao corpo do resistor (área compatível, razão de aspecto alongada,
    centralidade e maior cromaticidade para rejeitar textos/marcas pretas no fundo).
    """
    labels, num = connected_components(mask)
    if num == 0:
        return mask

    h, w = mask.shape
    total_px = h * w
    img_cx, img_cy = w / 2.0, h / 2.0
    best_label = 0
    best_score = -1.0

    for lbl in range(1, num + 1):
        comp = labels == lbl
        area = int(np.sum(comp))
        if area < 120 or area > 0.45 * total_px:
            continue
        ys, xs = np.nonzero(comp)
        cx, cy = float(np.mean(xs)), float(np.mean(ys))
        dist_center = np.hypot((cx - img_cx) / w, (cy - img_cy) / h)

        # Calcula alongamento pelos autovalores da matriz de covariância 2D
        dx = xs - cx
        dy = ys - cy
        mu20 = float(np.mean(dx * dx)) + 1e-6
        mu02 = float(np.mean(dy * dy)) + 1e-6
        mu11 = float(np.mean(dx * dy))
        common = np.sqrt(max(0.0, (mu20 - mu02) ** 2 + 4.0 * mu11 * mu11))
        lam1 = 0.5 * (mu20 + mu02 + common)
        lam2 = max(1e-6, 0.5 * (mu20 + mu02 - common))
        aspect = float(np.sqrt(lam1 / lam2))

        # Penaliza fortemente regiões quadradas de fundo ou fios extremamente finos
        if aspect < 1.32 or aspect > 7.5:
            continue
        aspect_bonus = 1.0 if 1.5 <= aspect <= 5.5 else 0.55

        # Bônus de saturação: corpos de resistores (bege/azul) têm maior saturação que letras pretas
        sat_bonus = 1.0
        if hsv_img is not None:
            mean_sat = float(np.mean(hsv_img[..., 1][comp]))
            sat_bonus = 0.6 + 2.2 * min(mean_sat, 0.45)

        score = area * (1.0 - 0.30 * dist_center) * aspect_bonus * sat_bonus
        if score > best_score:
            best_score = score
            best_label = lbl

    if best_label == 0:
        return mask
    return labels == best_label


def _extract_robust_column_profiles(
    crop_rgb: np.ndarray,
    crop_mask: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Para cada coluna horizontal x do corpo alinhado do resistor, extrai a cor
    representativa (RGB e Lab) da região central do cilindro, filtrando pixels
    de reflexo especular (alta luminosidade + baixa saturação) e sombras extremas.
    """
    h, w, _ = crop_rgb.shape
    hsv = rgb_to_hsv(crop_rgb)
    lab = rgb_to_lab(crop_rgb)

    # Faixa vertical central (evita bordas superior/inferior do cilindro onde há sombra forte)
    y_top = int(round(h * 0.22))
    y_bot = max(y_top + 3, int(round(h * 0.78)))

    col_rgb = np.zeros((w, 3), dtype=np.float64)
    col_lab = np.zeros((w, 3), dtype=np.float64)

    for x in range(w):
        ys_valid = np.where(crop_mask[y_top:y_bot, x])[0] + y_top
        if len(ys_valid) < 3:
            ys_valid = np.arange(y_top, y_bot)

        patch_rgb = crop_rgb[ys_valid, x, :].astype(np.float64)
        patch_hsv = hsv[ys_valid, x, :]
        patch_lab = lab[ys_valid, x, :]

        # Detecção de reflexo especular: brilho muito alto (V > 0.90) e baixa saturação (S < 0.22)
        # exceto se toda a coluna for branca (faixa branca)
        specular = (patch_hsv[:, 2] > 0.92) & (patch_hsv[:, 1] < 0.20)
        if np.sum(~specular) >= max(3, int(0.45 * len(ys_valid))):
            patch_rgb = patch_rgb[~specular]
            patch_lab = patch_lab[~specular]

        # Mediana robusta por canal (imune a outliers residuais de brilho/sombra)
        col_rgb[x] = np.median(patch_rgb, axis=0)
        col_lab[x] = np.median(patch_lab, axis=0)

    return col_rgb, col_lab


def _estimate_body_color_lab(col_lab: np.ndarray) -> np.ndarray:
    """
    Estima a cor de fundo do corpo cerâmico do resistor a partir do perfil 1D.
    Como o corpo ocupa a maior fração contígua (tipicamente 50-65% das colunas)
    e tem cor consistente entre as faixas, seleciona as colunas com maior densidade
    local (menor distância média aos vizinhos cromáticos) e calcula a mediana.
    """
    w = len(col_lab)
    # Ignora 3% das bordas laterais extremas
    margin = max(2, int(round(w * 0.03)))
    sub = col_lab[margin : w - margin]
    if len(sub) < 10:
        return np.median(col_lab, axis=0)

    # Amostra até 80 colunas uniformemente para matriz de distância par-a-par rápida
    step = max(1, len(sub) // 80)
    samples = sub[::step]
    diff = samples[:, None, :] - samples[None, :, :]
    dist_mat = np.sqrt(
        (0.65 * diff[..., 0]) ** 2 + diff[..., 1] ** 2 + diff[..., 2] ** 2
    )
    # Para cada amostra, mede a distância ao 35º percentil (vizinhança densa)
    kth = max(1, int(0.35 * len(samples)))
    local_density = np.partition(dist_mat, kth, axis=1)[:, kth]
    best_idx = int(np.argmin(local_density))
    anchor = samples[best_idx]

    # Refina pegando todas as colunas próximas à âncora (dentro de ΔE <= 12)
    d_anchor = delta_e_weighted(sub, anchor, w_l=0.65)
    inliers = sub[d_anchor <= max(10.0, float(np.percentile(d_anchor, 35)))]
    if len(inliers) < 5:
        return anchor
    return np.median(inliers, axis=0)


def _find_band_segments(
    profile: np.ndarray,
    col_rgb: np.ndarray,
) -> tuple[list[BandSegment], float]:
    """
    Segmenta as faixas de cor a partir do perfil 1D de distância cromática ΔE(x).
    Inclui suavização 1D, limiarização adaptativa, separação de picos fundidos
    e seleção das 4 ou 5 faixas mais proeminentes.
    """
    w = len(profile)
    # Suavização Gaussiana 1D leve para eliminar micro-oscilações
    k1d = gaussian_kernel_1d(sigma=1.0, size=5)
    smooth = convolve_1d_horizontal(profile[None, :], k1d)[0]

    # Limiar adaptativo: combina piso de ruído do corpo com Otsu 1D escalado
    p_low = float(np.percentile(smooth, 25))
    p_high = float(np.percentile(smooth, 95))
    if p_high - p_low < 4.0:
        return [], p_low + 8.0

    # Escala perfil para [0, 255] e aplica Otsu implementado do zero
    scaled = np.clip((smooth - p_low) / (p_high - p_low + 1e-6) * 255.0, 0, 255)
    otsu_val, _ = otsu_threshold(scaled[None, :])
    thr_otsu = p_low + (otsu_val / 255.0) * (p_high - p_low)

    # Limiar conservador para não perder faixas de menor contraste (ex: branco/azul no corpo azul ou ouro no bege)
    # mesmo quando existem outras faixas de altíssimo contraste (ΔE > 100) no mesmo resistor
    thr = max(
        p_low + 8.0,
        min(thr_otsu * 0.72, p_low + 17.5, p_low + 0.30 * (p_high - p_low)),
    )

    active = smooth > thr

    # Ignora artefatos nas extremidades (primeiros e últimos 3% da largura)
    edge_pad = max(2, int(round(w * 0.03)))
    active[:edge_pad] = False
    active[w - edge_pad :] = False

    # Extrai segmentos contíguos
    raw_runs: list[tuple[int, int]] = []
    in_run = False
    start = 0
    for i in range(w):
        if active[i] and not in_run:
            start = i
            in_run = True
        elif not active[i] and in_run:
            raw_runs.append((start, i - 1))
            in_run = False
    if in_run:
        raw_runs.append((start, w - 1))

    # Filtra segmentos muito estreitos e rampas coladas nas extremidades (sombra das calotas/terminais)
    min_width = 2 if w < 95 else max(3, int(round(w * 0.022)))
    max_single_width = int(round(w * 0.19))

    refined_runs: list[tuple[int, int]] = []
    for s, e in raw_runs:
        width = e - s + 1
        if width < min_width:
            continue
        # Descarta rampas nas bordas que não caem formando um vale antes do limite do recorte
        if s <= edge_pad and smooth[max(0, s - 1)] > 0.72 * np.max(smooth[s : e + 1]):
            continue
        if e >= w - 1 - edge_pad and smooth[min(w - 1, e + 1)] > 0.72 * np.max(smooth[s : e + 1]):
            continue
        # Se um segmento for largo demais, verifica se há vale interno (duas faixas juntas)
        if width > max_single_width:
            sub = smooth[s : e + 1]
            mid_start = width // 4
            mid_end = (3 * width) // 4
            if mid_end > mid_start:
                valley_rel = mid_start + int(np.argmin(sub[mid_start:mid_end]))
                left_peak = float(np.max(sub[:valley_rel]))
                right_peak = float(np.max(sub[valley_rel:]))
                valley_val = float(sub[valley_rel])
                if valley_val < 0.75 * min(left_peak, right_peak):
                    refined_runs.append((s, s + valley_rel - 1))
                    refined_runs.append((s + valley_rel + 1, e))
                    continue
        refined_runs.append((s, e))

    # Constrói objetos BandSegment extraindo cor da porção interna (miolo) de cada faixa
    segments: list[BandSegment] = []
    for s, e in refined_runs:
        width = e - s + 1
        if width < min_width:
            continue
        # Usa 60% centrais da largura da faixa para evitar mistura de cores nas bordas
        trim = max(1, int(round(width * 0.20))) if width >= 6 else 0
        cs = min(s + trim, e)
        ce = max(e - trim, cs)
        band_rgb = np.median(col_rgb[cs : ce + 1], axis=0)
        peak_de = float(np.max(smooth[s : e + 1]))
        center = 0.5 * (s + e)
        segments.append(
            BandSegment(
                x_start=s,
                x_end=e,
                center=center,
                width=width,
                mean_rgb=band_rgb,
                peak_delta_e=peak_de,
            )
        )

    # Recuperação de 4ª faixa de menor contraste (ex.: faixa Ouro sobre corpo bege em fotos reais)
    # quando exatamente 3 faixas fortes foram detectadas: procura o pico local mais proeminente
    # fora dos 3 intervalos já detectados.
    if len(segments) == 3:
        occupied = np.zeros(w, dtype=bool)
        occupied[:edge_pad] = True
        occupied[w - edge_pad :] = True
        for seg in segments:
            pad_s = max(2, seg.width // 2)
            occupied[max(0, seg.x_start - pad_s) : min(w, seg.x_end + pad_s + 1)] = True

        # Encontra máximos locais fora das regiões ocupadas
        best_peak_idx = -1
        best_prom = 0.0
        for i in range(edge_pad + 1, w - edge_pad - 1):
            if occupied[i]:
                continue
            if smooth[i] >= smooth[i - 1] and smooth[i] >= smooth[i + 1]:
                # Estima proeminência local em janela ±12% da largura
                win = max(4, int(round(w * 0.12)))
                left_min = float(np.min(smooth[max(0, i - win) : i]))
                right_min = float(np.min(smooth[i + 1 : min(w, i + win + 1)]))
                prom = float(smooth[i] - max(left_min, right_min))
                if prom > best_prom and smooth[i] > p_low + 4.5 and prom > 2.8:
                    best_prom = prom
                    best_peak_idx = i

        if best_peak_idx >= 0:
            half_band = max(1, int(round(np.median([seg.width for seg in segments]) * 0.45)))
            s = max(edge_pad, best_peak_idx - half_band)
            e = min(w - 1 - edge_pad, best_peak_idx + half_band)
            band_rgb = np.median(col_rgb[s : e + 1], axis=0)
            segments.append(
                BandSegment(
                    x_start=s,
                    x_end=e,
                    center=float(best_peak_idx),
                    width=e - s + 1,
                    mean_rgb=band_rgb,
                    peak_delta_e=float(smooth[best_peak_idx]),
                )
            )
            segments = sorted(segments, key=lambda b: b.center)
        else:
            # Fallback geométrico para faixa de tolerância metálica (Ouro sobre corpo bege)
            # Avalia ambos os lados (esquerdo e direito) onde há espaço livre e escolhe o lado
            # cuja cor amostrada melhor corresponde a uma faixa de tolerância (Ouro/Prata/Marrom/Vermelho).
            from src.resistor.iec60062 import classify_band_color

            centers_3 = [seg.center for seg in segments]
            mean_gap = 0.5 * ((centers_3[1] - centers_3[0]) + (centers_3[2] - centers_3[1]))
            left_space = centers_3[0]
            right_space = (w - 1) - centers_3[2]
            tol_cands = ["gold", "silver", "brown", "red"]

            side_options: list[tuple[float, int]] = []
            if right_space >= 0.75 * mean_gap:
                est_r = int(round(min(w - 2, centers_3[2] + 1.30 * mean_gap)))
                lo, hi = max(1, est_r - 4), min(w - 2, est_r + 4)
                c_r = lo + int(np.argmax(smooth[lo : hi + 1]))
                _, d_r, _ = classify_band_color(col_rgb[c_r], tol_cands)
                side_options.append((d_r - 0.5 * smooth[c_r], c_r))
            if left_space >= 0.75 * mean_gap:
                est_l = int(round(max(1, centers_3[0] - 1.30 * mean_gap)))
                lo, hi = max(1, est_l - 4), min(w - 2, est_l + 4)
                c_l = lo + int(np.argmax(smooth[lo : hi + 1]))
                _, d_l, _ = classify_band_color(col_rgb[c_l], tol_cands)
                side_options.append((d_l - 0.5 * smooth[c_l], c_l))

            if side_options:
                side_options.sort(key=lambda t: t[0])
                best_c = side_options[0][1]
                half_band = max(1, int(round(np.median([seg.width for seg in segments]) * 0.45)))
                s = max(1, best_c - half_band)
                e = min(w - 2, best_c + half_band)
                sample_rgb = np.median(col_rgb[s : e + 1], axis=0)
                segments.append(
                    BandSegment(
                        x_start=s,
                        x_end=e,
                        center=float(best_c),
                        width=e - s + 1,
                        mean_rgb=sample_rgb,
                        peak_delta_e=float(smooth[best_c]),
                    )
                )
                segments = sorted(segments, key=lambda b: b.center)

    # Se detectar mais de 5 segmentos (ex: sombra nas pontas), mantém os 5 de maior proeminência
    # (ou 4 se o 5º for muito mais fraco que o 4º)
    if len(segments) > 5:
        by_strength = sorted(segments, key=lambda b: b.peak_delta_e * np.sqrt(b.width), reverse=True)
        top5 = by_strength[:5]
        # Verifica se o 5º é provável ruído
        if top5[4].peak_delta_e < 0.45 * top5[3].peak_delta_e:
            top5 = top5[:4]
        segments = sorted(top5, key=lambda b: b.center)

    return segments, float(thr)


def recognize_resistor(
    image_rgb: np.ndarray,
    apply_white_balance: bool = True,
) -> ResistorResult:
    """
    Executa o pipeline completo de reconhecimento de resistor sobre uma imagem RGB (H, W, 3).
    """
    t0 = time.perf_counter()
    orig = image_rgb.astype(np.uint8)

    # 1. Pré-processamento: Balanço de branco (Gray World) + Suavização Gaussiana para segmentação
    wb = gray_world_white_balance(orig) if apply_white_balance else orig.copy()
    seg_smooth = np.clip(gaussian_blur(wb, sigma=1.0, size=3), 0, 255).astype(np.uint8)

    # 2. Segmentação do corpo do resistor via CIE L*a*b* + Otsu / Fundo Uniforme
    lab_img = rgb_to_lab(seg_smooth)
    hsv_img = rgb_to_hsv(seg_smooth)
    bg_lab, bg_mad = _estimate_background_lab(lab_img)
    bg_de = delta_e_weighted(lab_img, bg_lab, w_l=0.80, w_a=1.0, w_b=1.0)

    de_max = float(np.percentile(bg_de, 99.5))
    if de_max < 1e-3:
        elapsed = (time.perf_counter() - t0) * 1000.0
        return ResistorResult(
            success=False,
            num_bands=0,
            colors=[],
            colors_pt=[],
            ohms=None,
            resistance_str="Erro",
            tolerance=None,
            tolerance_str="Erro",
            reversed_reading=False,
            confidence=0.0,
            angle_deg=0.0,
            elapsed_ms=elapsed,
            body_rgb=np.zeros(3),
            original_rgb=orig,
            preprocessed_rgb=wb,
            bg_delta_e_map=bg_de,
            error_message="Imagem uniforme: nenhum resistor detectado.",
        )

    de_scaled = np.clip(bg_de / de_max * 255.0, 0.0, 255.0)
    otsu_val, otsu_mask = otsu_threshold(de_scaled)
    otsu_de = (otsu_val / 255.0) * de_max

    # Em imagens comerciais com fundo uniforme (ex.: branco puro, bg_mad < 3.0), o Otsu pode
    # cortar entre faixas muito escuras e o corpo bege claro. Limitar o limiar ao teto do ruído
    # do fundo garante que o corpo bege inteiro (e faixas claras) permaneçam na máscara.
    if bg_mad < 3.0:
        bg_thr = max(8.5, 4.5 * bg_mad + 5.0)
        raw_mask = bg_de > min(otsu_de, max(bg_thr, 11.5))
    else:
        raw_mask = otsu_mask

    # Verifica se houve contaminação por vinhetamento/gradiente de fundo (apenas se o fundo não for uniforme)
    fg_ratio = float(np.mean(raw_mask))
    if bg_mad >= 3.0 and fg_ratio > 0.22:
        h_img, w_img = lab_img.shape[:2]
        small_lab = lab_img[::4, ::4, :]
        small_bg = gaussian_blur(small_lab, sigma=9.0, size=27)
        ys_up = np.clip(np.arange(h_img) // 4, 0, small_bg.shape[0] - 1)
        xs_up = np.clip(np.arange(w_img) // 4, 0, small_bg.shape[1] - 1)
        local_bg_lab = small_bg[ys_up[:, None], xs_up[None, :], :]

        bg_de = delta_e_weighted(lab_img, local_bg_lab, w_l=0.55, w_a=1.0, w_b=1.0)
        de_max = float(np.percentile(bg_de, 99.8)) + 1e-6
        de_scaled = np.clip(bg_de / de_max * 255.0, 0.0, 255.0)
        otsu_val, _ = otsu_threshold(de_scaled)
        med_de = float(np.median(bg_de))
        mad_de = float(np.median(np.abs(bg_de - med_de))) + 1e-6
        stat_thr = med_de + max(7.5, 4.5 * 1.4826 * mad_de)
        raw_mask = bg_de > max((otsu_val / 255.0) * de_max, stat_thr)

    # 3. Morfologia matemática + Componentes Conexos (em escala reduzida 2x para imagens > 260 px,
    # reduzindo o custo em 4x sem perda de precisão geométrica na máscara do corpo)
    h_full, w_full = orig.shape[:2]
    ds = 2 if max(h_full, w_full) > 260 else 1
    raw_ds = raw_mask[::ds, ::ds]
    hsv_ds = hsv_img[::ds, ::ds]

    min_dim = min(raw_ds.shape[:2])
    open_r = max(2, min(4, int(round(min_dim * 0.014))))
    close_r = max(2, min(5, int(round(min_dim * 0.018))))

    mask_filled = fill_holes(raw_ds)
    mask_opened = binary_opening(mask_filled, disk_structuring_element(open_r))
    mask_closed = binary_closing(mask_opened, disk_structuring_element(close_r))
    body_ds = fill_holes(mask_closed)
    body_ds = _select_resistor_component(body_ds, hsv_img=hsv_ds)

    if int(np.sum(body_ds)) < max(45, 180 // (ds * ds)):
        mask_opened = binary_opening(mask_filled, disk_structuring_element(1))
        body_ds = _select_resistor_component(fill_holes(mask_opened), hsv_img=hsv_ds)

    # Reamostra a máscara binária do corpo para a resolução original
    if ds > 1:
        ys_up = np.clip(np.arange(h_full) // ds, 0, body_ds.shape[0] - 1)
        xs_up = np.clip(np.arange(w_full) // ds, 0, body_ds.shape[1] - 1)
        body_mask = body_ds[ys_up[:, None], xs_up[None, :]]
    else:
        body_mask = body_ds

    if int(np.sum(body_mask)) < 120:
        elapsed = (time.perf_counter() - t0) * 1000.0
        return ResistorResult(
            success=False,
            num_bands=0,
            colors=[],
            colors_pt=[],
            ohms=None,
            resistance_str="Erro",
            tolerance=None,
            tolerance_str="Erro",
            reversed_reading=False,
            confidence=0.0,
            angle_deg=0.0,
            elapsed_ms=elapsed,
            body_rgb=np.zeros(3),
            original_rgb=orig,
            preprocessed_rgb=wb,
            bg_delta_e_map=bg_de,
            body_mask=body_mask,
            error_message="Não foi possível segmentar o corpo do resistor.",
        )

    # 4. Estimação de orientação via PCA / Momentos Centrais + Rotação Bilinear
    angle_deg, center = principal_orientation(body_mask)
    aligned_rgb = rotate_image_bilinear(wb, -angle_deg, center=center, fill_value=0.0)
    aligned_rgb_u8 = np.clip(aligned_rgb, 0, 255).astype(np.uint8)
    aligned_mask = rotate_image_bilinear(
        body_mask.astype(np.float64), -angle_deg, center=center, fill_value=0.0
    ) > 0.5

    # Recorte da caixa delimitadora do corpo alinhado + Filtro Bilateral na ROI (preserva bordas com alto desempenho)
    y0, y1, x0, x1 = bounding_box(aligned_mask)
    crop_raw = aligned_rgb_u8[y0:y1, x0:x1]
    crop_mask = aligned_mask[y0:y1, x0:x1]

    # Garante que o corpo esteja na horizontal (largura > altura)
    if crop_raw.shape[0] > crop_raw.shape[1]:
        crop_raw = np.rot90(crop_raw)
        crop_mask = np.rot90(crop_mask)
        angle_deg = (angle_deg + 90.0) % 180.0

    # Remove terminais metálicos remanescentes nas extremidades usando o 92º percentil
    # da espessura vertical (altura real do corpo), evitando que fios longos dominem a mediana.
    col_heights = np.sum(crop_mask, axis=0)
    nonzero_h = col_heights[col_heights > 0]
    if len(nonzero_h) >= 10:
        body_h = float(np.percentile(nonzero_h, 92.0))
        thick_cols = np.where(col_heights >= 0.50 * body_h)[0]
        if len(thick_cols) >= 12:
            # Mantém o maior trecho contíguo de colunas espessas (corpo principal)
            cx0, cx1 = int(thick_cols[0]), int(thick_cols[-1]) + 1
            crop_raw = crop_raw[:, cx0:cx1]
            crop_mask = crop_mask[:, cx0:cx1]
            # Recorta também verticalmente para a altura real do corpo sem bordas vazias
            row_widths = np.sum(crop_mask, axis=1)
            valid_rows = np.where(row_widths > 0)[0]
            if len(valid_rows) >= 8:
                ry0, ry1 = int(valid_rows[0]), int(valid_rows[-1]) + 1
                crop_raw = crop_raw[ry0:ry1, :]
                crop_mask = crop_mask[ry0:ry1, :]

    crop_rgb = np.clip(
        bilateral_filter(crop_raw, diameter=5, sigma_spatial=2.0, sigma_range=22.0),
        0,
        255,
    ).astype(np.uint8)
    filtered_u8 = wb

    # 5. Perfil longitudinal robusto (remoção de reflexo especular) + ΔE em relação ao corpo
    col_rgb, col_lab = _extract_robust_column_profiles(crop_rgb, crop_mask)
    body_lab = _estimate_body_color_lab(col_lab)
    profile_de = delta_e_weighted(col_lab, body_lab, w_l=0.65, w_a=1.0, w_b=1.0)

    # Estima RGB do corpo a partir das colunas de menor ΔE
    body_cols = profile_de <= np.percentile(profile_de, 30)
    body_rgb = np.median(col_rgb[body_cols], axis=0) if np.any(body_cols) else np.median(col_rgb, axis=0)

    # Normalização fotométrica suave para fotos comerciais/reais com corpo mais escuro (body_max < 178),
    # sem alterar imagens já bem iluminadas (body_max >= 178).
    body_max = float(np.max(body_rgb))
    if 65.0 < body_max < 178.0:
        roi_gain = float(np.clip(214.0 / body_max, 1.0, 1.45))
        col_rgb_cal = np.clip(col_rgb * roi_gain, 0.0, 255.0)
    else:
        col_rgb_cal = col_rgb

    # 6. Detecção das faixas de cor
    bands, thr = _find_band_segments(profile_de, col_rgb_cal)

    # 7. Classificação de cores e decodificação IEC 60062
    band_rgbs = [b.mean_rgb for b in bands]
    band_centers = [b.center for b in bands]
    decoded = decode_resistor_bands(band_rgbs, band_centers)

    elapsed = (time.perf_counter() - t0) * 1000.0
    return ResistorResult(
        success=decoded["success"],
        num_bands=decoded["num_bands"],
        colors=decoded["colors"],
        colors_pt=decoded["colors_pt"],
        ohms=decoded["ohms"],
        resistance_str=decoded["resistance_str"],
        tolerance=decoded["tolerance"],
        tolerance_str=decoded["tolerance_str"],
        reversed_reading=decoded["reversed"],
        confidence=decoded["confidence"],
        angle_deg=angle_deg,
        elapsed_ms=elapsed,
        body_rgb=body_rgb,
        bands=bands,
        original_rgb=orig,
        preprocessed_rgb=filtered_u8,
        bg_delta_e_map=bg_de,
        body_mask=body_mask,
        aligned_rgb=aligned_rgb_u8,
        cropped_body_rgb=crop_rgb,
        profile_delta_e=profile_de,
        profile_threshold=thr,
        error_message="" if decoded["success"] else f"Detectadas {len(bands)} faixas (esperado 4 ou 5).",
    )
