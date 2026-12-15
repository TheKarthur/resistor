"""
Módulo de Morfologia Matemática Binária implementado do zero com NumPy.
Inclui geração de elementos estruturantes, erosão, dilatação, abertura,
fechamento e preenchimento de buracos internos.

Referências:
- Gonzalez, R. C., & Woods, R. E. (2018). Digital Image Processing (4th ed.), Cap. 9.
- Serra, J. (1982). Image Analysis and Mathematical Morphology.
"""

from collections import deque
import numpy as np


def disk_structuring_element(radius: int) -> np.ndarray:
    """Cria um elemento estruturante circular (disco) de raio especificado."""
    y, x = np.ogrid[-radius : radius + 1, -radius : radius + 1]
    return (x * x + y * y) <= (radius * radius)


def rect_structuring_element(height: int, width: int) -> np.ndarray:
    """Cria um elemento estruturante retangular (height x width)."""
    return np.ones((height, width), dtype=bool)


def binary_erosion(mask: np.ndarray, selem: np.ndarray) -> np.ndarray:
    """
    Erosão binária: (A ⊖ B)(x, y) = 1 sse B transladado para (x, y) está
    inteiramente contido em A.
    """
    mask_b = mask.astype(bool)
    sh, sw = selem.shape
    rh, rw = sh // 2, sw // 2
    h, w = mask_b.shape
    padded = np.pad(mask_b, ((rh, rh), (rw, rw)), mode="constant", constant_values=False)

    out = np.ones((h, w), dtype=bool)
    ys, xs = np.nonzero(selem)
    for dy, dx in zip(ys, xs):
        out &= padded[dy : dy + h, dx : dx + w]
    return out


def binary_dilation(mask: np.ndarray, selem: np.ndarray) -> np.ndarray:
    """
    Dilatação binária: (A ⊕ B)(x, y) = 1 sse a reflexão de B transladada
    para (x, y) intersecta A.
    """
    mask_b = mask.astype(bool)
    selem_ref = selem[::-1, ::-1]
    sh, sw = selem_ref.shape
    rh, rw = sh // 2, sw // 2
    h, w = mask_b.shape
    padded = np.pad(mask_b, ((rh, rh), (rw, rw)), mode="constant", constant_values=False)

    out = np.zeros((h, w), dtype=bool)
    ys, xs = np.nonzero(selem_ref)
    for dy, dx in zip(ys, xs):
        out |= padded[dy : dy + h, dx : dx + w]
    return out


def binary_opening(mask: np.ndarray, selem: np.ndarray) -> np.ndarray:
    """Abertura morfológica: A ○ B = (A ⊖ B) ⊕ B. Remove ruídos e terminais finos."""
    return binary_dilation(binary_erosion(mask, selem), selem)


def binary_closing(mask: np.ndarray, selem: np.ndarray) -> np.ndarray:
    """Fechamento morfológico: A • B = (A ⊕ B) ⊖ B. Fecha fendas e pequenos buracos."""
    return binary_erosion(binary_dilation(mask, selem), selem)


def fill_holes(mask: np.ndarray) -> np.ndarray:
    """
    Preenche buracos internos em uma máscara binária utilizando busca em largura (BFS)
    a partir do fundo conectado às bordas da imagem.
    """
    mask_b = mask.astype(bool)
    h, w = mask_b.shape
    visited = np.zeros((h, w), dtype=bool)
    queue: deque[tuple[int, int]] = deque()

    # Inicializa sementes em todos os pixels de fundo (False) nas bordas
    for x in range(w):
        if not mask_b[0, x] and not visited[0, x]:
            visited[0, x] = True
            queue.append((0, x))
        if not mask_b[h - 1, x] and not visited[h - 1, x]:
            visited[h - 1, x] = True
            queue.append((h - 1, x))
    for y in range(h):
        if not mask_b[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            queue.append((y, 0))
        if not mask_b[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            queue.append((y, w - 1))

    while queue:
        cy, cx = queue.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and not mask_b[ny, nx]:
                visited[ny, nx] = True
                queue.append((ny, nx))

    # Qualquer pixel não visitado a partir da borda pertence ao objeto ou é um buraco interno
    return ~visited
