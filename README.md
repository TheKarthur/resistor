# INF01046 — Trabalho Final: Reconhecimento do Valor de Resistência e Faixa de Tolerância de Resistores

**Universidade Federal do Rio Grande do Sul (UFRGS) — Instituto de Informática**  
**Disciplina:** INF01046 — Processamento de Imagens e Visão Computacional (Turma B — 2026/2)

## Visão Geral
Sistema completo de Processamento de Imagens para reconhecimento automático do valor nominal de resistência (Ω, kΩ, MΩ) e da faixa de tolerância (%) de resistores axiais de **4 e 5 faixas** segundo a norma **IEC 60062:2016**.

Seguindo a diretriz do enunciado, **todos os algoritmos centrais de Processamento de Imagens foram implementados do zero em Python + NumPy** (`src/ip_core/`), sem chamadas a OpenCV, scikit-image ou MATLAB Image Processing Toolbox:
- Conversão de espaços de cor (`RGB → Grayscale`, `RGB → HSV`, `sRGB → XYZ → CIE L*a*b*`) e **Balanço de Branco Gray World** adaptativo
- Convolução 2D, Filtro Gaussiano separável, Filtro da Mediana, **Filtro Bilateral** e Operador de Sobel
- Histograma e **Limiarização Automática de Otsu**
- **Morfologia Matemática Binária** (Erosão, Dilatação, Abertura, Fechamento e *Fill Holes* via BFS)
- **Rotulagem de Componentes Conexos** (Two-Pass com Union-Find, conectividade-8)
- Estimação de Orientação por **Momentos Centrais de 2ª Ordem (PCA 2D)** e **Rotação com Interpolação Bilinear**

## Estrutura do Projeto
```text
c:\img_final\
├── main.py                      # Ponto de entrada unificado (GUI padrão, CLI, avaliação e docs)
├── pyproject.toml               # Dependências gerenciadas com uv
├── README.md                    # Documentação principal
├── src/
│   ├── ip_core/                 # Algoritmos de PI implementados do zero (apenas NumPy)
│   │   ├── color.py             # Grayscale, HSV, CIE Lab, Gray World, ΔE
│   │   ├── filters.py           # Convolução 2D, Gaussiano separável, Mediana, Bilateral, Sobel
│   │   ├── thresholding.py      # Histograma e Otsu
│   │   ├── morphology.py        # Erosão, Dilatação, Abertura, Fechamento, Fill Holes
│   │   └── geometry.py          # Componentes Conexos (Union-Find), PCA 2D, Rotação Bilinear
│   ├── resistor/
│   │   ├── iec60062.py          # Tabela IEC 60062 (4 e 5 faixas), classificador Lab+HSV, orientação
│   │   ├── pipeline.py          # Pipeline completo de 7 etapas
│   │   └── visualize.py         # Geração de figuras diagnósticas 2x3
│   ├── dataset/
│   │   ├── generator.py         # Gerador do benchmark sintético (60 imagens, 6 cenários)
│   │   └── commercial.py        # Gerador/avaliador do catálogo comercial (12 imagens de estúdio)
│   ├── evaluation/
│   │   └── evaluate.py          # Avaliação experimental, gráficos e matriz de confusão
│   └── api/
│       └── server.py            # API REST (FastAPI) que expõe o pipeline e serve o React
├── frontend/                    # Interface web interativa em React.js + Vite
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── App.jsx              # Upload, datasets, construtor de resistores e 6 etapas
│       └── components/ProfileChart.jsx
├── data/
│   ├── commercial/              # 12 resistores de catálogo comercial (4 e 5 faixas)
│   └── synthetic/               # 60 resistores em 6 cenários experimentais
├── results/                     # Gráficos, matriz de confusão, métricas JSON e figuras de exemplo
├── report/
│   ├── build_report.py          # Gerador do relatório
│   ├── relatorio_final.html     # Relatório A4 pronto para imprimir/PDF (com código no Apêndice A)
│   └── relatorio_final.md       # Resumo em Markdown
└── slides/
    ├── build_slides.py          # Gerador da apresentação
    └── apresentacao_inf01046.pptx # Slides 16:9 para a defesa oral (18 slides)
```

## Resultados Experimentais
- **Catálogo Comercial de Estúdio (`data/commercial/`, 12 imagens, 4 e 5 faixas):** **100,0%** de acerto completo (`12/12`)
- **Benchmark Sintético (`data/synthetic/`, 60 imagens, 6 cenários):**
  - Contagem de faixas: **96,7%** | Classificação por cor: **96,4%** (248 faixas)
  - Acurácia do valor (Ω): **93,3%** (`100%` em *Neutra*, *Rotação + Invertido* e *Luz Quente*)
  - Acurácia completa (Ω + tolerância): **86,7%** (`100%` em *Neutra* e *Rotação + Invertido*; `90%` em *Luz Quente* e *Luz Fria*)

## Como Executar

### 1. Interface Web em React.js (Entrada de Dados e Demonstração ao Vivo)
```powershell
uv run python main.py
```
Acesse **`http://127.0.0.1:8000`** no navegador. Na interface React você pode:
- **Datasets:** navegar pelo **Catálogo Comercial (12)** e **Benchmark Sintético (60)**;
- **Criar Resistor:** entrar diretamente com 4 ou 5 faixas, cores IEC 60062, ângulo de rotação, inversão 180°, iluminação, reflexo especular e ruído Gaussiano para testar ao vivo;
- **Upload:** enviar qualquer imagem (`.png`, `.jpg`, `.bmp`) do computador;
- **Balanço de Branco (Gray World):** alternar em tempo real e inspecionar todas as 6 etapas + gráfico SVG do perfil `ΔE(x)`.

*(Opcional — modo desenvolvimento frontend com hot-reload: em outro terminal rode `cd frontend; npm run dev` e acesse `http://localhost:5173`.)*

### 2. Linha de Comando (CLI), Avaliação e Documentos
```powershell
# Reconhecer uma imagem específica e salvar figura passo a passo
uv run python main.py --image data/commercial/cat_07_4K7_4b.png --save-fig results/demo.png

# Reexecutar toda a avaliação experimental (60 sintéticas + 12 comerciais)
uv run python main.py --evaluate

# Regerar relatório (HTML/MD) e slides (PPTX)
uv run python main.py --build-docs
```
