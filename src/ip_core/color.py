"""
Módulo de conversão de espaços de cor, normalização cromática e métricas de distância de cor.
Implementação própria (apenas NumPy) sem uso de bibliotecas prontas de visão computacional.

Referências:
- Gonzalez, R. C., & Woods, R. E. (2018). Digital Image Processing (4th ed.).
- CIE (1976). Colorimetry - CIE 1976 (L*a*b*) colour space.
- Buchsbaum, G. (1980). A spatial processor model for object colour perception (Gray World).
"""

import numpy as np


def rgb_to_grayscale(rgb: np.ndarray) -> np.ndarray:
    """
    Converte uma imagem RGB (H, W, 3) em [0, 255] para escala de cinza usando
    coeficientes de luminância ITU-R BT.601:
        Y = 0.299 * R + 0.587 * G + 0.114 * B
    """
    img = rgb.astype(np.float64)
    gray = 0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2]
    return np.clip(gray, 0.0, 255.0)


def gray_world_white_balance(rgb: np.ndarray, percentile_clip: float = 98.0) -> np.ndarray:
    """
    Aplica correção de iluminação (balanço de branco) baseada na hipótese Gray World
    (Buchsbaum, 1980), ajustando o ganho de cada canal para igualar as médias cromáticas.
    Exclui pixels muito saturados/especulares (acima do percentil especificado) e
    protege cenas com fundo fortemente colorido (ex.: mesa de madeira marrom), onde
    a hipótese acromática é violada.
    """
    img = rgb.astype(np.float64)
    # Verifica se o fundo da cena é fortemente colorido (viola hipótese Gray World)
    hsv = rgb_to_hsv(img)
    if float(np.median(hsv[..., 1])) > 0.26:
        return np.clip(img, 0.0, 255.0).astype(np.uint8)

    lum = rgb_to_grayscale(img)
    upper = np.percentile(lum, percentile_clip)
    lower = np.percentile(lum, 5.0)
    mask = (lum >= lower) & (lum <= upper)

    if np.sum(mask) < 100:
        mask = np.ones(lum.shape, dtype=bool)

    mean_r = np.mean(img[..., 0][mask])
    mean_g = np.mean(img[..., 1][mask])
    mean_b = np.mean(img[..., 2][mask])
    mean_gray = (mean_r + mean_g + mean_b) / 3.0

    # Limita ganhos para não amplificar ruído em cenas fortemente coloridas
    eps = 1e-6
    gain_r = np.clip(mean_gray / (mean_r + eps), 0.78, 1.32)
    gain_g = np.clip(mean_gray / (mean_g + eps), 0.78, 1.32)
    gain_b = np.clip(mean_gray / (mean_b + eps), 0.78, 1.32)

    balanced = np.empty_like(img)
    balanced[..., 0] = img[..., 0] * gain_r
    balanced[..., 1] = img[..., 1] * gain_g
    balanced[..., 2] = img[..., 2] * gain_b
    return np.clip(balanced, 0.0, 255.0).astype(np.uint8)


def rgb_to_hsv(rgb: np.ndarray) -> np.ndarray:
    """
    Converte RGB em [0, 255] para HSV:
      - H (Matiz): [0, 360) graus
      - S (Saturação): [0, 1]
      - V (Valor/Brilho): [0, 1]
    """
    img = rgb.astype(np.float64) / 255.0
    r, g, b = img[..., 0], img[..., 1], img[..., 2]

    cmax = np.maximum(np.maximum(r, g), b)
    cmin = np.minimum(np.minimum(r, g), b)
    delta = cmax - cmin

    h = np.zeros_like(cmax)
    mask_nonzero = delta > 1e-8

    mask_r = mask_nonzero & (cmax == r)
    mask_g = mask_nonzero & (cmax == g) & (~mask_r)
    mask_b = mask_nonzero & (~mask_r) & (~mask_g)

    h[mask_r] = (60.0 * ((g[mask_r] - b[mask_r]) / delta[mask_r])) % 360.0
    h[mask_g] = (60.0 * ((b[mask_g] - r[mask_g]) / delta[mask_g] + 2.0)) % 360.0
    h[mask_b] = (60.0 * ((r[mask_b] - g[mask_b]) / delta[mask_b] + 4.0)) % 360.0

    s = np.zeros_like(cmax)
    mask_v = cmax > 1e-8
    s[mask_v] = delta[mask_v] / cmax[mask_v]

    v = cmax
    return np.stack([h, s, v], axis=-1)


def _srgb_to_linear(c: np.ndarray) -> np.ndarray:
    """Remove a compressão gama do padrão sRGB (IEC 61966-2-1)."""
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def rgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """
    Converte sRGB em [0, 255] para o espaço perceptualmente uniforme CIE L*a*b*
    utilizando iluminante padrão D65 (Xn=0.95047, Yn=1.00000, Zn=1.08883).

    Retorna array float64 (..., 3) com:
      - L* em [0, 100]
      - a* em aproximadamente [-128, 127] (verde <-> vermelho)
      - b* em aproximadamente [-128, 127] (azul <-> amarelo)
    """
    srgb = np.clip(rgb.astype(np.float64) / 255.0, 0.0, 1.0)
    lin = _srgb_to_linear(srgb)
    r, g, b = lin[..., 0], lin[..., 1], lin[..., 2]

    # Matriz de conversão sRGB linear -> CIE XYZ (D65)
    x = 0.4124564 * r + 0.3575761 * g + 0.1804375 * b
    y = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
    z = 0.0193339 * r + 0.1191920 * g + 0.9503041 * b

    # Normalização pelo branco de referência D65
    xn, yn, zn = 0.95047, 1.00000, 1.08883
    xr, yr, zr = x / xn, y / yn, z / zn

    # Função não-linear f(t) da transformação CIE Lab
    epsilon = 216.0 / 24389.0  # (6/29)^3 ≈ 0.008856
    kappa = 24389.0 / 27.0     # (29/3)^3 ≈ 903.3

    def f(t: np.ndarray) -> np.ndarray:
        return np.where(t > epsilon, np.cbrt(t), (kappa * t + 16.0) / 116.0)

    fx, fy, fz = f(xr), f(yr), f(zr)

    L = 116.0 * fy - 16.0
    a = 500.0 * (fx - fy)
    b_ch = 200.0 * (fy - fz)
    return np.stack([L, a, b_ch], axis=-1)


def delta_e_cie76(lab1: np.ndarray, lab2: np.ndarray) -> np.ndarray:
    """
    Calcula a distância perceptual de cor CIE76 (distância Euclidiana em L*a*b*):
        DeltaE = sqrt((L1 - L2)^2 + (a1 - a2)^2 + (b1 - b2)^2)
    """
    diff = lab1.astype(np.float64) - lab2.astype(np.float64)
    return np.sqrt(np.sum(diff ** 2, axis=-1))


def delta_e_weighted(
    lab1: np.ndarray,
    lab2: np.ndarray,
    w_l: float = 0.65,
    w_a: float = 1.0,
    w_b: float = 1.0,
) -> np.ndarray:
    """
    Distância ponderada em CIE L*a*b* que reduz a sensibilidade a variações
    de luminosidade (sombreamento cilíndrico no corpo do resistor) enquanto
    preserva a discriminação cromática nos eixos a* e b*.
    """
    diff = lab1.astype(np.float64) - lab2.astype(np.float64)
    return np.sqrt(
        (w_l * diff[..., 0]) ** 2
        + (w_a * diff[..., 1]) ** 2
        + (w_b * diff[..., 2]) ** 2
    )
