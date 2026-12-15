"""Algoritmos fundamentais de Processamento de Imagens implementados do zero."""

from .color import (
    delta_e_cie76,
    delta_e_weighted,
    gray_world_white_balance,
    rgb_to_grayscale,
    rgb_to_hsv,
    rgb_to_lab,
)
from .filters import (
    bilateral_filter,
    convolve_2d,
    gaussian_blur,
    median_filter,
    sobel_gradient,
)
from .geometry import (
    bounding_box,
    connected_components,
    principal_orientation,
    rotate_image_bilinear,
)
from .morphology import (
    binary_closing,
    binary_dilation,
    binary_erosion,
    binary_opening,
    disk_structuring_element,
    fill_holes,
    rect_structuring_element,
)
from .thresholding import compute_histogram, otsu_threshold

__all__ = [
    "rgb_to_grayscale",
    "gray_world_white_balance",
    "rgb_to_hsv",
    "rgb_to_lab",
    "delta_e_cie76",
    "delta_e_weighted",
    "convolve_2d",
    "gaussian_blur",
    "median_filter",
    "bilateral_filter",
    "sobel_gradient",
    "compute_histogram",
    "otsu_threshold",
    "disk_structuring_element",
    "rect_structuring_element",
    "binary_erosion",
    "binary_dilation",
    "binary_opening",
    "binary_closing",
    "fill_holes",
    "connected_components",
    "principal_orientation",
    "rotate_image_bilinear",
    "bounding_box",
]
