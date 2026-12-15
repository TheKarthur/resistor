# INF01046 — Reconhecimento do Valor de Resistência e Faixa de Tolerância de Resistores

**Universidade Federal do Rio Grande do Sul (UFRGS) — Instituto de Informática**  
**Disciplina:** INF01046 — Processamento de Imagens e Visão Computacional (Turma B — 2026/2)

Sistema completo de Processamento de Imagens para reconhecimento automático do valor nominal de resistência (Ω, kΩ, MΩ) e da faixa de tolerância (%) de resistores axiais de **4 e 5 faixas** segundo a norma **IEC 60062:2016**, com interface web interativa em **React.js + FastAPI**.

---

## Como Rodar o Projeto (Passo a Passo para a Equipe)

### Pré-requisitos
- **Git**
- **Python 3.12+** e **[uv](https://docs.astral.sh/uv/getting-started/installation/)** *(gerenciador de ambiente Python)*
  - Windows (PowerShell): `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
  - Linux / macOS: `curl -LsSf https://astral.sh/uv/install.sh | sh`
- **Node.js 18+ (com npm)** — para compilar a interface web em React.js

### 1. Clonar o repositório
```bash
git clone https://github.com/TheKarthur/resistor.git
cd resistor
```

### 2. Instalar dependências do Backend (Python)
```bash
uv sync
```

### 3. Instalar e compilar o Frontend (React.js)
```bash
cd frontend
npm install
npm run build
cd ..
```

### 4. Iniciar a Aplicação (Interface Web React.js + API)
```bash
uv run python main.py
```
Abra no navegador: **`http://127.0.0.1:8000`**

> **Modo desenvolvimento (opcional, com hot-reload do React):**  
> Em um terminal rode `uv run python main.py` e em outro rode `cd frontend && npm run dev`, acessando `http://localhost:5173`.

---

## Outros Comandos Úteis

```bash
# Reconhecer uma imagem específica via terminal e salvar a figura diagnóstica 2x3
uv run python main.py --image data/commercial/3.9k_5pct.jpg --save-fig results/demo.png

# Reexecutar os benchmarks completos (60 sintéticas + 12 comerciais reais)
uv run python main.py --evaluate

# Regerar o relatório (HTML/MD) e os slides (PPTX)
uv run python main.py --build-docs
```

---

## Algoritmos Implementados do Zero (`src/ip_core/`)
Seguindo a diretriz do enunciado de INF01046, **todos os algoritmos centrais de Processamento de Imagens foram implementados do zero em Python + NumPy** (sem OpenCV, scikit-image ou MATLAB Toolbox):
- Conversão de espaços de cor (`RGB → Grayscale`, `RGB → HSV`, `sRGB → XYZ → CIE L*a*b*`) e **Balanço de Branco Gray World** adaptativo
- Convolução 2D, Filtro Gaussiano separável, Filtro da Mediana, **Filtro Bilateral** e Operador de Sobel
- Histograma e **Limiarização Automática de Otsu**
- **Morfologia Matemática Binária** (Erosão, Dilatação, Abertura, Fechamento e *Fill Holes* via BFS)
- **Rotulagem de Componentes Conexos** (Two-Pass com Union-Find, conectividade-8)
- Estimação de Orientação por **Momentos Centrais de 2ª Ordem (PCA 2D)** e **Rotação com Interpolação Bilinear**

---

## Resultados Experimentais
- **Fotos Comerciais Reais (`data/commercial/`, 12 imagens de lojas, 10 Ω a 10 MΩ):**
  - **75,0%** de acerto completo (`9/12` exatas) e **100,0%** na tolerância (`12/12`), tempo médio `748 ms`
- **Benchmark Sintético Controlado (`data/synthetic/`, 60 imagens em 6 cenários):**
  - Classificação por cor: **94,2%** (`241` faixas) | Contagem de faixas: **93,3%**
  - Valor (Ω): **85,0%** | Tolerância: **85,0%** | Completo: **80,0%** (`100%` em *Rotação* e *Luz Fria*, `90%` em *Neutra*), tempo médio `512 ms`

---

## Estrutura do Projeto
```text
├── main.py                      # Ponto de entrada unificado (servidor web, CLI, avaliação, docs)
├── pyproject.toml               # Dependências Python gerenciadas com uv
├── src/
│   ├── ip_core/                 # Algoritmos de PI implementados do zero (apenas NumPy)
│   ├── resistor/                # Tabela IEC 60062, pipeline de 7 etapas e visualização 2x3
│   ├── dataset/                 # Benchmark sintético (60) e catálogo comercial real (12)
│   ├── evaluation/              # Avaliação quantitativa, gráficos e matriz de confusão
│   └── api/                     # API REST (FastAPI) que expõe o pipeline e serve o React
├── frontend/                    # Interface web interativa em React.js + Vite
├── data/
│   ├── commercial/              # 12 fotografias comerciais reais (10 Ω a 10 MΩ)
│   └── synthetic/               # 60 resistores em 6 cenários experimentais
├── test-images/                 # Imagens comerciais adicionais rotuladas pelo valor
├── results/                     # Gráficos, matriz de confusão, métricas JSON e figuras diagnósticas
├── report/                      # Relatório final (HTML, MD e PDF pronto para impressão)
└── slides/                      # Apresentação oral em PowerPoint (18 slides, 16:9)
```
