# Relatório Final — INF01046 (UFRGS — 2026/2)
## Reconhecimento Automático do Valor de Resistência e Faixa de Tolerância de Resistores

> **Nota para impressão:** Para entregar o relatório impresso e grampeado conforme exigido no enunciado, abra [relatorio_final.html](relatorio_final.html) no navegador e utilize **Imprimir → Salvar como PDF / Impressora (A4)**. O arquivo HTML contém capa formatada, todas as figuras embutidas e o código-fonte completo no Apêndice A.

## 1. Resumo dos Resultados Experimentais (n = 60 imagens)

- **Acurácia Completa (Resistência + Tolerância):** 80.0%
- **Acurácia de Contagem de Faixas:** 93.3%
- **Acurácia na Classificação de Cores:** 94.2% (241 faixas avaliadas)
- **Resistores de 4 Faixas (Bege):** 81.0% (42 imagens)
- **Resistores de 5 Faixas (Azul):** 77.8% (18 imagens)
- **Tempo Médio por Imagem:** 511.8 ms

| Cenário Experimental | Imagens | Contagem | Resistência | Tolerância | Completo | Tempo |
|---|---:|---:|---:|---:|---:|---:|
| Iluminação neutra controlada | 10 | 100.0% | 90.0% | 90.0% | **90.0%** | 510 ms |
| Rotação acentuada e leitura invertida | 10 | 100.0% | 100.0% | 100.0% | **100.0%** | 527 ms |
| Iluminação quente (amarelada) | 10 | 90.0% | 80.0% | 70.0% | **60.0%** | 511 ms |
| Iluminação fria (azulada) | 10 | 100.0% | 100.0% | 100.0% | **100.0%** | 492 ms |
| Reflexo especular intenso e ruído | 10 | 90.0% | 80.0% | 70.0% | **70.0%** | 544 ms |
| Cenário adverso combinado (limite) | 10 | 80.0% | 60.0% | 80.0% | **60.0%** | 488 ms |


## 2. Pipeline Implementado do Zero (`src/ip_core/` e `src/resistor/`)
1. **Balanço de Branco (Gray World)** + **Filtro Bilateral** (`src/ip_core/color.py`, `src/ip_core/filters.py`)
2. **Segmentação ΔE (CIE L*a*b*)** + **Limiarização de Otsu** (`src/ip_core/thresholding.py`)
3. **Morfologia Matemática Binária** (Fill Holes, Abertura, Fechamento) + **Componentes Conexos (Union-Find)** (`src/ip_core/morphology.py`, `src/ip_core/geometry.py`)
4. **Orientação Principal (Momentos Centrais / PCA)** + **Rotação com Interpolação Bilinear** (`src/ip_core/geometry.py`)
5. **Remoção de Reflexo Especular (HSV)** + **Perfil Longitudinal 1D ΔE(x)** (`src/resistor/pipeline.py`)
6. **Classificação Cromática (CIE Lab + HSV)** + **Decodificação IEC 60062 (4 e 5 faixas)** (`src/resistor/iec60062.py`)

## 3. Como Executar na Apresentação Oral
```bash
# Interface gráfica interativa (recomendado para demonstração ao vivo)
uv run python main.py --gui

# Reconhecimento via linha de comando com figura passo a passo
uv run python main.py --image data/synthetic/res_01_clean_4b.png --save-fig results/demo.png

# Reexecução completa do benchmark experimental
uv run python main.py --evaluate
```
