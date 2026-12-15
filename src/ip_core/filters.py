"""
Módulo de filtragem espacial implementado do zero com NumPy.
Inclui convolução 2D, filtro Gaussiano separável, filtro da mediana,
filtro bilateral (preservação de bordas) e gradiente de Sobel.

Referências:
- Gonzalez, R. C., & Woods, R. E. (2018). Digital Image Processing (4th ed.), Cap. 3.
- Tomasi, C., & Manduchi, R. (1998). Bilateral Filtering for Gray and Color Images. ICCV.
"""

import numpy as np


def pad_reflect(image: np.ndarray, pad_h: int, pad_w: int) -> np.ndarray:
    """Aplica preenchimento por reflexão de borda para evitar artefatos de fronteira."""
    if image.ndim == 2:
        return np.pad(image, ((pad_h, pad_h), (pad_w, pad_w)), mode="edge")
    return np.pad(image, ((pad_h, pad_h), (pad_w, pad_w), (0, 0)), mode="edge")


def convolve_1d_horizontal(image: np.ndarray, kernel_1d: np.ndarray) -> np.ndarray:
    """Convolução 1D ao longo do eixo horizontal (colunas)."""
    k = len(kernel_1d)
    r = k // 2
    img = image.astype(np.float64)
    padded = pad_reflect(img, 0, r)
    out = np.zeros_like(img, dtype=np.float64)
    w = img.shape[1]
    for i in range(k):
        out += kernel_1d[i] * padded[:, i : i + w]
    return out


def convolve_1d_vertical(image: np.ndarray, kernel_1d: np.ndarray) -> np.ndarray:
    """Convolução 1D ao longo do eixo vertical (linhas)."""
    k = len(kernel_1d)
    r = k // 2
    img = image.astype(np.float64)
    padded = pad_reflect(img, r, 0)
    out = np.zeros_like(img, dtype=np.float64)
    h = img.shape[0]
    for i in range(k):
        out += kernel_1d[i] * padded[i : i + h, :]
    return out


def convolve_2d(image: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """Convolução espacial 2D direta com núcleo arbitrário (H_k, W_k)."""
    kh, kw = kernel.shape
    rh, rw = kh // 2, kw // 2
    # Inverte o kernel para convolução matemática estrita
    k_flipped = kernel[::-1, ::-1]
    img = image.astype(np.float64)
    padded = pad_reflect(img, rh, rw)
    h, w = img.shape[:2]
    out = np.zeros_like(img, dtype=np.float64)
    for dy in range(kh):
        for dx in range(kw):
            weight = k_flipped[dy, dx]
            if weight != 0.0:
                out += weight * padded[dy : dy + h, dx : dx + w]
    return out


def gaussian_kernel_1d(sigma: float, size: int | None = None) -> np.ndarray:
    """Gera um núcleo Gaussiano 1D normalizado: G(x) = exp(-x^2 / (2*sigma^2))."""
    if size is None:
        size = int(2 * np.ceil(3.0 * sigma) + 1)
    if size % 2 == 0:
        size += 1
    r = size // 2
    x = np.arange(-r, r + 1, dtype=np.float64)
    kernel = np.exp(-(x ** 2) / (2.0 * sigma ** 2))
    return kernel / np.sum(kernel)


def gaussian_blur(image: np.ndarray, sigma: float = 1.2, size: int | None = None) -> np.ndarray:
    """
    Aplica suavização Gaussiana explorando a propriedade de separabilidade
    G(x, y) = G(x) * G(y), reduzindo a complexidade de O(k^2 * N) para O(2k * N).
    """
    k1d = gaussian_kernel_1d(sigma, size)
    temp = convolve_1d_horizontal(image, k1d)
    return convolve_1d_vertical(temp, k1d)


def median_filter(image: np.ndarray, size: int = 3) -> np.ndarray:
    """
    Filtro não-linear da mediana em janela quadrada (size x size).
    Eficaz contra ruído impulsivo (sal e pimenta) e pequenos reflexos preservando bordas.
    """
    assert size % 2 == 1, "O tamanho da janela da mediana deve ser ímpar."
    r = size // 2
    padded = pad_reflect(image, r, r)
    h, w = image.shape[:2]
    neighbors = []
    for dy in range(size):
        for dx in range(size):
            neighbors.append(padded[dy : dy + h, dx : dx + w])
    stacked = np.stack(neighbors, axis=0)
    return np.median(stacked, axis=0)


def bilateral_filter(
    image: np.ndarray,
    diameter: int = 5,
    sigma_spatial: float = 2.0,
    sigma_range: float = 25.0,
) -> np.ndarray:
    """
    Filtro Bilateral (Tomasi & Manduchi, 1998) para suavização preservadora de bordas.
    Combina peso espacial Gaussiano com peso fotométrico (diferença de intensidade/cor):
        w(p, q) = exp(-||p - q||^2 / (2*sigma_s^2)) * exp(-||I(p) - I(q)||^2 / (2*sigma_r^2))

    Crucial para resistores: suaviza textura cerâmica e ruído sem borrar as transições
    nítidas entre o corpo do resistor e as faixas de cor.
    """
    r = diameter // 2
    img = image.astype(np.float64)
    padded = pad_reflect(img, r, r)
    h, w = img.shape[:2]

    num = np.zeros_like(img, dtype=np.float64)
    den = np.zeros((h, w), dtype=np.float64)

    inv_2s2 = 1.0 / (2.0 * sigma_spatial ** 2)
    inv_2r2 = 1.0 / (2.0 * sigma_range ** 2)

    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            spatial_w = np.exp(-(dx * dx + dy * dy) * inv_2s2)
            shifted = padded[r + dy : r + dy + h, r + dx : r + dx + w]
            diff = shifted - img
            if img.ndim == 3:
                color_dist_sq = np.sum(diff ** 2, axis=-1)
            else:
                color_dist_sq = diff ** 2
            range_w = np.exp(-color_dist_sq * inv_2r2)
            total_w = spatial_w * range_w
            if img.ndim == 3:
                num += shifted * total_w[..., None]
            else:
                num += shifted * total_w
            den += total_w

    if img.ndim == 3:
        out = num / np.maximum(den[..., None], 1e-8)
    else:
        out = num / np.maximum(den, 1e-8)
    return np.clip(out, 0.0, 255.0)


def sobel_gradient(gray: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Calcula os gradientes horizontais (Gx), verticais (Gy) e a magnitude do gradiente
    utilizando os operadores de Sobel 3x3.
    """
    kx = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float64)
    ky = np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]], dtype=np.float64)
    gx = convolve_2d(gray, kx)
    gy = convolve_2d(gray, ky)
    mag = np.sqrt(gx ** 2 + gy ** 2)
    return gx, gy, mag
