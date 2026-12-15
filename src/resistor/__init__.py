"""Módulo de reconhecimento e decodificação de resistores."""

from .iec60062 import COLOR_SPECS, decode_resistor_bands, format_resistance, format_tolerance
from .pipeline import BandSegment, ResistorResult, load_image_rgb, recognize_resistor
from .visualize import save_pipeline_figure

__all__ = [
    "COLOR_SPECS",
    "decode_resistor_bands",
    "format_resistance",
    "format_tolerance",
    "BandSegment",
    "ResistorResult",
    "load_image_rgb",
    "recognize_resistor",
    "save_pipeline_figure",
]
