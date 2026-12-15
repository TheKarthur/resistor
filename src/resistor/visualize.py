"""
Visualização diagnóstica passo a passo do pipeline de reconhecimento de resistores.
Gera figuras de alta qualidade para o relatório, slides e depuração.
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

from src.resistor.iec60062 import COLOR_SPECS
from src.resistor.pipeline import ResistorResult


def save_pipeline_figure(
    result: ResistorResult,
    output_path: str | Path,
    title: str | None = None,
    ground_truth: str | None = None,
) -> Path:
    """
    Salva uma figura 2x3 detalhando todas as etapas do processamento de imagens
    sobre a imagem do resistor.
    """
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    fig, axes = plt.subplots(2, 3, figsize=(15, 8.5), dpi=150)
    fig.patch.set_facecolor("#FFFFFF")

    header = title or "Pipeline de Reconhecimento de Resistores (INF01046)"
    if ground_truth:
        header += f"  |  Real: {ground_truth}"
    fig.suptitle(header, fontsize=13, fontweight="bold", y=0.98)

    # 1. Imagem original
    ax = axes[0, 0]
    if result.original_rgb is not None:
        ax.imshow(result.original_rgb)
    ax.set_title("1. Imagem Original", fontsize=10, fontweight="bold")
    ax.axis("off")

    # 2. Pré-processamento (Gray World + Bilateral)
    ax = axes[0, 1]
    if result.preprocessed_rgb is not None:
        ax.imshow(result.preprocessed_rgb)
    ax.set_title("2. Balanço de Branco + Filtro Bilateral", fontsize=10, fontweight="bold")
    ax.axis("off")

    # 3. Segmentação do corpo (ΔE + Otsu + Morfologia)
    ax = axes[0, 2]
    if result.body_mask is not None and result.original_rgb is not None:
        overlay = result.original_rgb.copy().astype(np.float64)
        overlay[~result.body_mask] *= 0.28
        ax.imshow(np.clip(overlay, 0, 255).astype(np.uint8))
    ax.set_title(
        f"3. Segmentação (Otsu + Morfologia)\nÂngulo PCA: {result.angle_deg:.1f}°",
        fontsize=10,
        fontweight="bold",
    )
    ax.axis("off")

    # 4. Corpo alinhado e faixas localizadas
    ax = axes[1, 0]
    if result.cropped_body_rgb is not None:
        ax.imshow(result.cropped_body_rgb)
        h_c = result.cropped_body_rgb.shape[0]
        # Mostra faixa central amostrada
        ax.axhline(h_c * 0.22, color="cyan", linestyle="--", linewidth=1.0, alpha=0.8)
        ax.axhline(h_c * 0.78, color="cyan", linestyle="--", linewidth=1.0, alpha=0.8)
        ordered_bands = list(reversed(result.bands)) if result.reversed_reading else result.bands
        for idx, b in enumerate(ordered_bands):
            rect = patches.Rectangle(
                (b.x_start, 0),
                b.width,
                h_c - 1,
                linewidth=1.8,
                edgecolor="#00FF66",
                facecolor="none",
            )
            ax.add_patch(rect)
            ax.text(
                b.center,
                max(6, h_c * 0.12),
                f"F{idx + 1}",
                color="yellow",
                fontsize=8,
                fontweight="bold",
                ha="center",
                bbox=dict(facecolor="black", alpha=0.6, pad=1, edgecolor="none"),
            )
    ax.set_title("4. Corpo Alinhado (Rotação Bilinear) e Faixas", fontsize=10, fontweight="bold")
    ax.axis("off")

    # 5. Perfil 1D ΔE(x)
    ax = axes[1, 1]
    if result.profile_delta_e is not None:
        xs = np.arange(len(result.profile_delta_e))
        ax.plot(xs, result.profile_delta_e, color="#1F4E79", linewidth=1.8, label="Perfil ΔE (CIE Lab)")
        ax.axhline(
            result.profile_threshold,
            color="#D9534F",
            linestyle="--",
            linewidth=1.3,
            label=f"Limiar ({result.profile_threshold:.1f})",
        )
        for b in result.bands:
            ax.axvspan(b.x_start, b.x_end, color="#2ECC71", alpha=0.25)
        ax.set_xlabel("Posição longitudinal x (pixels)", fontsize=9)
        ax.set_ylabel("Distância cromática ΔE", fontsize=9)
        ax.grid(True, alpha=0.3)
        ax.legend(fontsize=8, loc="upper right")
    ax.set_title("5. Perfil 1D ΔE(x) e Segmentação de Faixas", fontsize=10, fontweight="bold")

    # 6. Resultado decodificado IEC 60062
    ax = axes[1, 2]
    ax.axis("off")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.set_title("6. Decodificação IEC 60062", fontsize=10, fontweight="bold")

    status_color = "#1E8449" if result.success else "#C0392B"
    ax.text(
        5.0,
        8.6,
        f"{result.resistance_str}  {result.tolerance_str}",
        fontsize=16,
        fontweight="bold",
        color=status_color,
        ha="center",
        va="center",
        bbox=dict(boxstyle="round,pad=0.45", facecolor="#F4F6F7", edgecolor=status_color, linewidth=2),
    )

    dir_str = "Direita → Esquerda (invertido)" if result.reversed_reading else "Esquerda → Direita"
    ax.text(
        5.0,
        6.8,
        f"Faixas: {result.num_bands}  |  Leitura: {dir_str}\n"
        f"Confiança: {result.confidence * 100:.1f}%  |  Tempo: {result.elapsed_ms:.0f} ms",
        fontsize=9,
        ha="center",
        va="center",
        color="#2C3E50",
    )

    # Desenha amostras das faixas classificadas
    if result.colors:
        n = len(result.colors)
        total_w = 8.4
        box_w = total_w / max(n, 1) - 0.25
        start_x = 0.9
        for i, cname in enumerate(result.colors):
            spec = COLOR_SPECS[cname]
            x0 = start_x + i * (box_w + 0.25)
            rect = patches.FancyBboxPatch(
                (x0, 3.0),
                box_w,
                2.2,
                boxstyle="round,pad=0.08",
                facecolor=spec.hex_color,
                edgecolor="#2C3E50",
                linewidth=1.2,
            )
            ax.add_patch(rect)
            ax.text(
                x0 + box_w / 2.0,
                2.2,
                f"F{i + 1}\n{spec.pt_name}",
                fontsize=8.5,
                ha="center",
                va="top",
                fontweight="bold",
                color="#2C3E50",
            )

    if result.error_message:
        ax.text(5.0, 0.6, result.error_message, fontsize=8.5, color="#C0392B", ha="center")

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out
