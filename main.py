"""
Ponto de entrada unificado do Trabalho Final de INF01046 (UFRGS - 2026-2):
Reconhecimento do Valor de Resistência e Faixa de Tolerância de Resistores.

Uso rápido:
  1) Iniciar a interface web em React.js + API FastAPI (padrão sem argumentos):
       uv run python main.py
       (acesse http://127.0.0.1:8000 no navegador)
  2) Reconhecer uma imagem específica via terminal:
       uv run python main.py --image data/commercial/cat_07_4K7_4b.png --save-fig results/demo.png
  3) Executar avaliação completa (60 sintéticas + 12 comerciais):
       uv run python main.py --evaluate
  4) Regerar relatório (HTML/MD) e slides (PPTX):
       uv run python main.py --build-docs
"""

import argparse
from pathlib import Path
import uvicorn

from src.dataset.commercial import generate_and_evaluate_commercial
from src.evaluation.evaluate import run_full_evaluation
from src.resistor.pipeline import load_image_rgb, recognize_resistor
from src.resistor.visualize import save_pipeline_figure


def main() -> None:
    parser = argparse.ArgumentParser(
        description="INF01046 — Reconhecimento do valor de resistência e tolerância de resistores"
    )
    parser.add_argument("--web", action="store_true", help="Inicia o servidor web React.js + FastAPI (padrão)")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Host do servidor web (padrão: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Porta do servidor web (padrão: 8000)")
    parser.add_argument("--image", type=str, default=None, help="Caminho para uma imagem de resistor")
    parser.add_argument("--save-fig", type=str, default=None, help="Salva figura diagnóstica 2x3 da imagem")
    parser.add_argument("--no-wb", action="store_true", help="Desativa o balanço de branco Gray World")
    parser.add_argument("--evaluate", action="store_true", help="Executa a avaliação nos datasets sintético e comercial")
    parser.add_argument("--regenerate", action="store_true", help="Regera o dataset sintético antes de avaliar")
    parser.add_argument("--build-docs", action="store_true", help="Regera o relatório (HTML/MD) e os slides (PPTX)")
    args = parser.parse_args()

    if args.evaluate:
        summary = run_full_evaluation(regenerate=args.regenerate)
        comm = generate_and_evaluate_commercial()
        ov = summary["overall"]
        print("\n=== BENCHMARK SINTÉTICO CONTROLADO (60 IMAGENS / 6 CENÁRIOS) ===")
        print(f"Contagem de faixas       : {ov['band_count_acc']:.1f}%")
        print(f"Classificação por cor    : {summary['band_color_acc']:.1f}% ({summary['total_bands_evaluated']} faixas)")
        print(f"Acurácia do valor (Ω)    : {ov['resistance_acc']:.1f}%")
        print(f"Acurácia da tolerância   : {ov['tolerance_acc']:.1f}%")
        print(f"Acurácia completa        : {ov['full_acc']:.1f}%")
        print(f"Tempo médio por imagem   : {ov['avg_ms']:.1f} ms")
        for cond, stats in summary["by_condition"].items():
            print(
                f"  - {cond:<15s}: Completo={stats['full_acc']:5.1f}% | "
                f"Resistência={stats['resistance_acc']:5.1f}% | Tolerância={stats['tolerance_acc']:5.1f}%"
            )
        print("\n=== CATÁLOGO COMERCIAL DE ESTÚDIO (12 IMAGENS / 4 E 5 FAIXAS) ===")
        print(
            f"Resistência: {comm['resistance_acc']:.1f}% | "
            f"Tolerância: {comm['tolerance_acc']:.1f}% | "
            f"Completo: {comm['full_acc']:.1f}% | Tempo médio: {comm['avg_ms']:.1f} ms"
        )
        return

    if args.build_docs:
        from report.build_report import build_report
        from slides.build_slides import build_slides

        build_report()
        build_slides()
        return

    if args.image and not args.web:
        img_path = Path(args.image)
        if not img_path.exists():
            raise FileNotFoundError(f"Imagem não encontrada: {img_path}")
        img = load_image_rgb(str(img_path))
        res = recognize_resistor(img, apply_white_balance=not args.no_wb)
        print(f"\nImagem      : {img_path}")
        print(f"Sucesso     : {res.success}")
        print(f"Resistência : {res.resistance_str}")
        print(f"Tolerância  : {res.tolerance_str}")
        print(f"Faixas ({res.num_bands})  : {' - '.join(res.colors_pt)}")
        print(f"Leitura     : {'Direita -> Esquerda' if res.reversed_reading else 'Esquerda -> Direita'}")
        print(f"Ângulo PCA  : {res.angle_deg:.2f}°")
        print(f"Confiança   : {res.confidence * 100:.1f}%")
        print(f"Tempo       : {res.elapsed_ms:.1f} ms")
        if res.error_message:
            print(f"Aviso       : {res.error_message}")
        if args.save_fig:
            out = save_pipeline_figure(res, args.save_fig, title=img_path.name)
            print(f"Figura salva: {out}")
        return

    # Padrão: inicia a interface web em React.js + API FastAPI
    print(f"\nServidor INF01046 iniciado em http://{args.host}:{args.port}")
    print("Pressione Ctrl+C para encerrar.\n")
    uvicorn.run("src.api.server:app", host=args.host, port=args.port, reload=False)


if __name__ == "__main__":
    main()
