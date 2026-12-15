"""
Módulo de histogramas e limiarização implementado do zero com NumPy.

Referências:
- Otsu, N. (1979). A Threshold Selection Method from Gray-Level Histograms.
  IEEE Transactions on Systems, Man, and Cybernetics, 9(1), 62-66.
"""

import numpy as np


def compute_histogram(gray: np.ndarray, bins: int = 256) -> np.ndarray:
    """Calcula o histograma de intensidades para uma imagem em [0, 255]."""
    clipped = np.clip(np.round(gray), 0, bins - 1).astype(np.int64)
    hist = np.bincount(clipped.ravel(), minlength=bins)
    return hist.astype(np.float64)


def otsu_threshold(gray: np.ndarray) -> tuple[float, np.ndarray]:
    """
    Implementação do método de limiarização automática de Otsu (1979).
    Encontra o limiar t* que maximiza a variância entre classes:
        sigma_B^2(t) = w0(t) * w1(t) * (mu0(t) - mu1(t))^2

    Retorna:
        (limiar_otimo, mascara_binaria_bool) onde True indica pixels > limiar_otimo.
    """
    hist = compute_histogram(gray, 256)
    total = np.sum(hist)
    if total == 0:
        return 0.0, np.zeros(gray.shape, dtype=bool)

    prob = hist / total
    levels = np.arange(256, dtype=np.float64)

    # Probabilidades acumuladas das classes C0 (<= t) e C1 (> t)
    w0 = np.cumsum(prob)
    w1 = 1.0 - w0

    # Médias acumuladas
    cum_mean = np.cumsum(prob * levels)
    global_mean = cum_mean[-1]

    # Evita divisão por zero onde w0 ou w1 é nulo
    valid = (w0 > 1e-10) & (w1 > 1e-10)
    between_var = np.zeros(256, dtype=np.float64)

    mu0 = np.zeros(256, dtype=np.float64)
    mu1 = np.zeros(256, dtype=np.float64)
    mu0[valid] = cum_mean[valid] / w0[valid]
    mu1[valid] = (global_mean - cum_mean[valid]) / w1[valid]

    between_var[valid] = w0[valid] * w1[valid] * ((mu0[valid] - mu1[valid]) ** 2)

    best_t = float(np.argmax(between_var))
    mask = gray > best_t
    return best_t, mask
