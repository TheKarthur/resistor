"""
Módulo de análise geométrica e topológica implementado do zero com NumPy:
- Rotulagem de Componentes Conexos (Two-Pass com Union-Find, conectividade-8)
- Momentos geométricos centrais e estimação de orientação por PCA (eixo principal)
- Rotação de imagens com interpolação bilinear inversa (backward mapping)

Referências:
- Gonzalez, R. C., & Woods, R. E. (2018). Digital Image Processing (4th ed.), Cap. 2 e 11.
- Szeliski, R. (2022). Computer Vision: Algorithms and Applications (2nd ed.).
"""

import numpy as np


def connected_components(mask: np.ndarray) -> tuple[np.ndarray, int]:
    """
    Rotulagem de Componentes Conexos (conectividade-8) via algoritmo de duas passadas
    com estrutura Union-Find (compressão de caminho).

    Retorna:
        (labels, num_components) onde labels tem inteiros em [0, num_components]
        e 0 representa o fundo.
    """
    mask_b = mask.astype(bool)
    h, w = mask_b.shape
    labels = np.zeros((h, w), dtype=np.int32)
    parent: list[int] = [0]
    next_label = 1

    def find(x: int) -> int:
        root = x
        while parent[root] != root:
            root = parent[root]
        while parent[x] != root:
            nxt = parent[x]
            parent[x] = root
            x = nxt
        return root

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            if ra < rb:
                parent[rb] = ra
            else:
                parent[ra] = rb

    # Primeira passada: atribui rótulos provisórios e registra equivalências
    for y in range(h):
        for x in range(w):
            if not mask_b[y, x]:
                continue
            neighbors = []
            if y > 0:
                if x > 0 and labels[y - 1, x - 1] > 0:
                    neighbors.append(labels[y - 1, x - 1])
                if labels[y - 1, x] > 0:
                    neighbors.append(labels[y - 1, x])
                if x + 1 < w and labels[y - 1, x + 1] > 0:
                    neighbors.append(labels[y - 1, x + 1])
            if x > 0 and labels[y, x - 1] > 0:
                neighbors.append(labels[y, x - 1])

            if not neighbors:
                labels[y, x] = next_label
                parent.append(next_label)
                next_label += 1
            else:
                min_lbl = min(neighbors)
                labels[y, x] = min_lbl
                for nb in neighbors:
                    if nb != min_lbl:
                        union(min_lbl, nb)

    # Segunda passada: resolve raízes e compacta rótulos sequencialmente
    remap = np.zeros(next_label, dtype=np.int32)
    current = 0
    for lbl in range(1, next_label):
        root = find(lbl)
        if remap[root] == 0:
            current += 1
            remap[root] = current
        remap[lbl] = remap[root]

    labels = remap[labels]
    return labels, current


def principal_orientation(mask: np.ndarray) -> tuple[float, tuple[float, float]]:
    """
    Calcula o centroide (cx, cy) e o ângulo de orientação do eixo principal (em graus)
    de uma região binária usando momentos centrais de 2ª ordem (equivalente a PCA 2D):
        theta = 0.5 * arctan2(2 * mu_11, mu_20 - mu_02)
    """
    ys, xs = np.nonzero(mask)
    if len(xs) < 2:
        return 0.0, (mask.shape[1] / 2.0, mask.shape[0] / 2.0)

    cx = float(np.mean(xs))
    cy = float(np.mean(ys))
    dx = xs - cx
    dy = ys - cy

    mu20 = float(np.mean(dx * dx))
    mu02 = float(np.mean(dy * dy))
    mu11 = float(np.mean(dx * dy))

    angle_rad = 0.5 * np.arctan2(2.0 * mu11, mu20 - mu02)
    angle_deg = float(np.degrees(angle_rad))
    return angle_deg, (cx, cy)


def rotate_image_bilinear(
    image: np.ndarray,
    angle_deg: float,
    center: tuple[float, float] | None = None,
    fill_value: float = 0.0,
) -> np.ndarray:
    """
    Rotaciona uma imagem (2D ou 3D) em `angle_deg` graus (anti-horário positivo
    no plano de coordenadas da imagem: x direita, y baixo) usando mapeamento inverso
    (backward mapping) e interpolação bilinear implementados do zero.
    """
    h, w = image.shape[:2]
    if center is None:
        cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    else:
        cx, cy = center

    rad = np.radians(angle_deg)
    cos_a = np.cos(rad)
    sin_a = np.sin(rad)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    dx = xx - cx
    dy = yy - cy

    # Mapeamento inverso: encontra coordenadas de origem (src_x, src_y)
    src_x = cos_a * dx + sin_a * dy + cx
    src_y = -sin_a * dx + cos_a * dy + cy

    valid = (src_x >= 0) & (src_x <= w - 1) & (src_y >= 0) & (src_y <= h - 1)

    x0 = np.clip(np.floor(src_x).astype(np.int64), 0, w - 1)
    y0 = np.clip(np.floor(src_y).astype(np.int64), 0, h - 1)
    x1 = np.clip(x0 + 1, 0, w - 1)
    y1 = np.clip(y0 + 1, 0, h - 1)

    wx = src_x - x0
    wy = src_y - y0

    img = image.astype(np.float64)
    if img.ndim == 3:
        wx = wx[..., None]
        wy = wy[..., None]
        valid_mask = valid[..., None]
    else:
        valid_mask = valid

    top = (1.0 - wx) * img[y0, x0] + wx * img[y0, x1]
    bot = (1.0 - wx) * img[y1, x0] + wx * img[y1, x1]
    interp = (1.0 - wy) * top + wy * bot

    out = np.where(valid_mask, interp, fill_value)
    return out


def bounding_box(mask: np.ndarray) -> tuple[int, int, int, int]:
    """Retorna a caixa delimitadora (y_min, y_max, x_min, x_max) de uma máscara binária."""
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return 0, mask.shape[0], 0, mask.shape[1]
    return int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
