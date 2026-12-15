# Relatório do Projeto Final — INF01046 (UFRGS — 2026/2)
## Reconhecimento do valor de resistência e faixa de tolerância de resistores

**Autores:**
- Arthur Rodrigues Padilha - 00590333
- Bernardo Lansing - 00329928
- Esthevan Ferretti da Silva - 00585310
- Maria Eduarda Louzada - 00342724

**Professor:** Jacob Scharcanski — Dezembro de 2026

> **Versão pronta para impressão:** utilize [relatorio_final.pdf](relatorio_final.pdf) (gerado a partir de [relatorio_final.html](relatorio_final.html)) com capa oficial UFRGS, formatação acadêmica clássica, figuras e código-fonte completo.

## 1. Resumo dos Resultados Experimentais

- **Fotos Comerciais Reais (`data/commercial/`, 12 imagens):** **75,0%** completo (`9/12` exatas) | **100,0%** tolerância (`12/12`)
- **Benchmark Sintético (`data/synthetic/`, 60 imagens):** **85,0%** em Ω | **85,0%** tolerância | **80,0%** completo | **94,2%** por cor (241 faixas) | **512 ms/imagem**

| Cenário Experimental | Imagens | Contagem | Resistência | Tolerância | Completo | Tempo |
|---|---:|---:|---:|---:|---:|---:|
| Iluminação neutra controlada | 10 | 100.0% | 90.0% | 90.0% | **90.0%** | 510 ms |
| Rotação acentuada e leitura invertida | 10 | 100.0% | 100.0% | 100.0% | **100.0%** | 527 ms |
| Iluminação quente (amarelada) | 10 | 90.0% | 80.0% | 70.0% | **60.0%** | 511 ms |
| Iluminação fria (azulada) | 10 | 100.0% | 100.0% | 100.0% | **100.0%** | 492 ms |
| Reflexo especular intenso e ruído | 10 | 90.0% | 80.0% | 70.0% | **70.0%** | 544 ms |
| Cenário adverso combinado (limite) | 10 | 80.0% | 60.0% | 80.0% | **60.0%** | 488 ms |


## 2. Como Executar
```bash
# Interface web em React.js (http://127.0.0.1:8000)
uv run python main.py

# Reconhecimento via linha de comando com figura passo a passo
uv run python main.py --image data/commercial/3.9k_5pct.jpg --save-fig results/demo.png

# Reexecução completa dos benchmarks
uv run python main.py --evaluate
```
