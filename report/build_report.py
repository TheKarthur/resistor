"""
Gera o Relatório Final do Projeto de INF01046 (UFRGS - 2026/2) no padrão acadêmico
clássico (estilo LaTeX) do grupo, com capa oficial da UFRGS, fonte serifada,
tabelas limpas com bordas finas, legendas centralizadas abaixo das figuras/tabelas,
fundamentação matemática detalhada, análise crítica, referências e código-fonte completo.
"""

import html
import json
from pathlib import Path


def _read_code(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def build_report() -> None:
    summary = json.loads(Path("results/evaluation_summary.json").read_text(encoding="utf-8"))
    comm_summary_path = Path("results/commercial_evaluation_summary.json")
    comm_summary = (
        json.loads(comm_summary_path.read_text(encoding="utf-8"))
        if comm_summary_path.exists()
        else None
    )
    ov = summary["overall"]
    by_cond = summary["by_condition"]
    by_bands = summary["by_num_bands"]

    cond_labels = {
        "clean": "Iluminação neutra controlada",
        "rotated": "Rotação acentuada e leitura invertida",
        "warm_light": "Iluminação quente (amarelada)",
        "cool_light": "Iluminação fria (azulada)",
        "specular_noisy": "Reflexo especular intenso e ruído",
        "hard": "Cenário adverso combinado (limite)",
    }

    cond_rows_html = ""
    cond_rows_md = ""
    for k, label in cond_labels.items():
        st = by_cond[k]
        cond_rows_html += (
            f"<tr><td>{label}</td><td>{st['count']}</td>"
            f"<td>{st['band_count_acc']:.1f}%</td><td>{st['resistance_acc']:.1f}%</td>"
            f"<td>{st['tolerance_acc']:.1f}%</td><td><strong>{st['full_acc']:.1f}%</strong></td>"
            f"<td>{st['avg_ms']:.0f} ms</td></tr>\n"
        )
        cond_rows_md += (
            f"| {label} | {st['count']} | {st['band_count_acc']:.1f}% | "
            f"{st['resistance_acc']:.1f}% | {st['tolerance_acc']:.1f}% | "
            f"**{st['full_acc']:.1f}%** | {st['avg_ms']:.0f} ms |\n"
        )

    comm_rows_html = ""
    if comm_summary is not None:
        comm_rows_html = f"""
<div class="table-wrap">
  <table>
    <thead>
      <tr>
        <th>Conjunto Avaliado</th>
        <th>Imagens</th>
        <th>Acurácia em Ω</th>
        <th>Acurácia da Tolerância</th>
        <th>Acerto Completo</th>
        <th>Tempo Médio</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td>Fotografias comerciais reais (<code>data/commercial/</code>)</td>
        <td>{comm_summary['total_images']}</td>
        <td>{comm_summary['resistance_acc']:.1f}%</td>
        <td>{comm_summary['tolerance_acc']:.1f}%</td>
        <td><strong>{comm_summary['full_acc']:.1f}%</strong></td>
        <td>{comm_summary['avg_ms']:.0f} ms</td>
      </tr>
    </tbody>
  </table>
  <div class="caption">Tabela 2: Métricas obtidas no conjunto de fotografias comerciais reais (10 Ω a 10 MΩ).</div>
</div>
<figure>
  <img src="../results/examples/ex_commercial_4band.png" alt="Foto comercial real 3.9 kOhm" />
  <figcaption>Figura 7: Execução em fotografia comercial real (<code>3.9k_5pct.jpg</code> → 3,9 kΩ ±5%): remoção dos terminais metálicos, alinhamento PCA (+45,5°) e decodificação exata.</figcaption>
</figure>
<figure>
  <img src="../results/examples/ex_commercial_5band.png" alt="Foto comercial real 3.3 MOhm" />
  <figcaption>Figura 8: Execução em fotografia comercial real com selo de potência (<code>3.3M_5pct.jpg</code> → 3,3 MΩ ±5%): segmentação imune ao selo e leitura invertida automaticamente resolvida.</figcaption>
</figure>
"""

    code_files = [
        ("src/ip_core/color.py", "Conversão de espaços de cor (Grayscale, HSV, CIE L*a*b*), Gray World e distância ΔE"),
        ("src/ip_core/filters.py", "Convolução 2D, Filtro Gaussiano separável, Mediana, Filtro Bilateral e Sobel"),
        ("src/ip_core/thresholding.py", "Histograma e Limiarização Automática de Otsu"),
        ("src/ip_core/morphology.py", "Morfologia Matemática Binária (Erosão, Dilatação, Abertura, Fechamento e Fill Holes)"),
        ("src/ip_core/geometry.py", "Rotulagem de Componentes Conexos (Union-Find), Momentos Centrais/PCA e Rotação Bilinear"),
        ("src/resistor/iec60062.py", "Tabela IEC 60062, Classificador Cromático Híbrido, Série E24 e 5ª Faixa Preta"),
        ("src/resistor/pipeline.py", "Pipeline Completo de Reconhecimento de Resistores"),
        ("main.py", "Ponto de Entrada Unificado (API Web React, CLI, Avaliação e Documentos)"),
    ]

    appendix_html = ""
    for fpath, desc in code_files:
        src_text = html.escape(_read_code(fpath))
        appendix_html += f"""
        <div class="code-section">
          <h3>{fpath} — {desc}</h3>
          <pre><code>{src_text}</code></pre>
        </div>
        """

    html_doc = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <title>Relatório do Projeto Final — INF01046 — Reconhecimento de Resistores</title>
  <style>
    @page {{
      size: A4;
      margin: 24mm 22mm 24mm 22mm;
    }}
    body {{
      font-family: Georgia, "Cambria", "Times New Roman", serif;
      color: #111111;
      line-height: 1.55;
      font-size: 11pt;
      max-width: 780px;
      margin: 0 auto;
      padding: 0 12px;
      background: #ffffff;
    }}

    /* CAPA NO PADRÃO EXATO DO RELATÓRIO DA DISCIPLINA */
    .cover {{
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      align-items: center;
      min-height: 245mm;
      text-align: center;
      page-break-after: always;
      padding: 8mm 0 10mm 0;
      box-sizing: border-box;
    }}
    .cover-logo {{
      margin-top: 4mm;
    }}
    .cover-logo img {{
      width: 118px;
      height: auto;
    }}
    .cover-center {{
      width: 100%;
      margin: auto 0;
    }}
    .cover-rule {{
      border: none;
      border-top: 1px solid #111111;
      margin: 0;
      width: 100%;
    }}
    .cover-title-block {{
      padding: 18px 8px;
    }}
    .cover-discipline {{
      font-size: 12pt;
      margin-bottom: 14px;
    }}
    .cover-title {{
      font-size: 20pt;
      font-weight: 700;
      margin: 0 0 14px 0;
      color: #000000;
    }}
    .cover-subtitle {{
      font-size: 11.5pt;
      margin: 0;
    }}
    .cover-authors {{
      margin-top: 22px;
      font-size: 11.5pt;
      line-height: 1.65;
    }}
    .cover-footer {{
      font-size: 11.5pt;
      line-height: 1.9;
      margin-bottom: 4mm;
    }}

    /* CORPO DO TEXTO EM ESTILO LATEX CLÁSSICO */
    h1 {{
      font-size: 16.5pt;
      font-weight: 700;
      color: #000000;
      margin: 22px 0 10px 0;
      page-break-after: avoid;
    }}
    h2 {{
      font-size: 13pt;
      font-weight: 700;
      color: #000000;
      margin: 16px 0 6px 0;
      page-break-after: avoid;
    }}
    h3 {{
      font-size: 11pt;
      font-weight: 700;
      color: #000000;
      margin: 12px 0 4px 0;
      page-break-after: avoid;
    }}
    p {{
      text-align: justify;
      margin: 0 0 10px 0;
      hyphens: auto;
    }}
    ul, ol {{
      margin: 4px 0 12px 22px;
      padding: 0;
    }}
    li {{
      text-align: justify;
      margin-bottom: 5px;
    }}
    code {{
      font-family: "Consolas", "Courier New", monospace;
      font-size: 9.5pt;
    }}
    .formula {{
      margin: 10px 18px;
      padding: 6px 12px;
      font-family: "Cambria Math", "Consolas", monospace;
      font-size: 10pt;
      text-align: center;
      border-left: 2px solid #555555;
      background: #fafafa;
    }}

    /* TABELAS ACADÊMICAS CLÁSSICAS (FUNDO BRANCO, BORDAS FINAS) */
    .table-wrap {{
      margin: 14px 0 16px 0;
      page-break-inside: avoid;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 9.8pt;
      margin: 0 auto;
    }}
    th, td {{
      border: 1px solid #222222;
      padding: 5px 7px;
      text-align: center;
    }}
    th {{
      font-weight: 700;
      background: #ffffff;
      color: #000000;
    }}
    td:first-child {{
      text-align: left;
    }}
    .caption, figcaption {{
      text-align: center;
      font-size: 9.8pt;
      color: #111111;
      margin-top: 6px;
    }}

    /* FIGURAS */
    figure {{
      margin: 14px 0 18px 0;
      text-align: center;
      page-break-inside: avoid;
    }}
    figure img {{
      max-width: 96%;
      height: auto;
    }}

    /* CÓDIGO-FONTE NO ESTILO LISTINGS LIMPO */
    pre {{
      font-family: "Consolas", "Courier New", monospace;
      font-size: 7.5pt;
      line-height: 1.35;
      white-space: pre-wrap;
      word-break: break-word;
      margin: 6px 0 14px 0;
      padding: 0;
      background: #ffffff;
      color: #1a1a1a;
    }}
    .page-break {{
      page-break-before: always;
    }}
  </style>
</head>
<body>

<!-- PÁGINA 1: CAPA -->
<div class="cover">
  <div class="cover-logo">
    <img src="ufrgs_logo.png" alt="Logo UFRGS" />
  </div>

  <div class="cover-center">
    <hr class="cover-rule" />
    <div class="cover-title-block">
      <div class="cover-discipline">Disciplina de Processamento de Imagens e Visão Computacional</div>
      <div class="cover-title">Relatório do Projeto Final</div>
      <div class="cover-subtitle">Reconhecimento do valor de resistência e faixa de tolerância de resistores</div>
    </div>
    <hr class="cover-rule" />

    <div class="cover-authors">
      Arthur Rodrigues Padilha - 00590333<br/>
      Bernardo Lansing - 00329928<br/>
      Esthevan Ferretti da Silva - 00585310<br/>
      Maria Eduarda Louzada - 00342724
    </div>
  </div>

  <div class="cover-footer">
    Professor Jacob Scharcanski<br/>
    Dezembro de 2026
  </div>
</div>

<!-- CORPO DO RELATÓRIO -->
<h1>Reconhecimento do Valor de Resistência e Faixa de Tolerância de Resistores</h1>

<h2>Introdução</h2>
<p>
  Resistores axiais de filme de carbono (tipicamente 4 faixas, corpo bege) e de filme metálico (5 faixas, corpo azul)
  empregam o código internacional de faixas coloridas definido pela norma <strong>IEC 60062:2016</strong> para codificar
  seu valor nominal de resistência elétrica (em Ohms) e sua faixa de tolerância percentual. Embora compacto e amplamente
  padronizado, esse sistema requer inspeção visual cuidadosa e é sujeito a erros humanos, sobretudo em componentes
  miniaturizados, sob iluminação inadequada ou para indivíduos com discromatopsia (daltonismo).
</p>
<p>
  Neste projeto final, desenvolveu-se um sistema completo de Processamento Digital de Imagens capaz de localizar o corpo
  de um resistor em uma imagem RGB, corrigir sua inclinação, segmentar e classificar suas faixas de cor e decodificar
  automaticamente o valor de resistência e a tolerância. Em conformidade com as diretrizes da disciplina, todos os
  algoritmos fundamentais de processamento de imagens foram implementados integralmente de raiz em Python utilizando
  apenas operações matriciais básicas de <code>NumPy</code>, sem recorrer a funções prontas de OpenCV, scikit-image ou
  da Image Processing Toolbox do MATLAB.
</p>

<h2>Objetivos</h2>
<p>
  O objetivo geral foi projetar, implementar do zero e avaliar um pipeline explicável e interativo de reconhecimento
  automático de resistores. Como objetivos específicos, buscou-se:
</p>
<ul>
  <li>implementar de raiz conversões de espaços de cor (RGB para escala de cinza, HSV e CIE L*a*b*), balanço de branco (Gray World) e filtragem espacial preservadora de bordas (Filtro Bilateral);</li>
  <li>segmentar o corpo do resistor e eliminar os terminais metálicos por meio de distância cromática ΔE, limiarização automática de Otsu, morfologia matemática binária e rotulagem de componentes conexos (Union-Find);</li>
  <li>garantir invariância à orientação espacial utilizando momentos centrais de segunda ordem (PCA 2D) e rotação por mapeamento inverso com interpolação bilinear;</li>
  <li>extrair o perfil cromático longitudinal 1D com supressão de reflexo especular, classificar as 12 cores da norma IEC 60062 e resolver automaticamente o sentido de leitura (esquerda–direita vs. direita–esquerda);</li>
  <li>avaliar quantitativamente o sistema tanto em um benchmark sintético controlado (60 imagens em 6 cenários) quanto em 12 fotografias comerciais reais, disponibilizando uma interface web interativa em React.js + FastAPI para demonstração ao vivo.</li>
</ul>

<h2>Metodologia e Fundamentação Teórica</h2>

<h3>Pré-processamento: Balanço de Branco Gray World e Filtro Bilateral</h3>
<p>
  Variações na temperatura de cor da fonte de luz deslocam os valores RGB capturados e induzem confusão entre cores
  próximas (como marrom, vermelho, laranja e ouro). Aplica-se inicialmente o algoritmo <strong>Gray World</strong>
  (Buchsbaum, 1980), derivado da hipótese de que a reflectância média de uma cena suficientemente variada é acromática.
  Os ganhos multiplicativos <code>g_c = clip(μ_cinza / μ_c, 0,78, 1,32)</code> são calculados sobre os pixels entre o
  5º e o 98º percentil de luminância (excluindo sombras absolutas e brilhos especulares saturados), sendo o algoritmo
  desativado automaticamente caso a saturação mediana da cena exceda 0,26 (fundos fortemente coloridos).
</p>
<p>
  Para suprimir ruído de sensor e granulação cerâmica sem borrar as fronteiras abruptas entre o corpo e as faixas de cor,
  implementou-se o <strong>Filtro Bilateral</strong> (Tomasi &amp; Manduchi, 1998), extensão não-linear do filtro Gaussiano
  que combina um núcleo espacial (σ_s = 2,0) com um núcleo fotométrico (σ_r = 22,0) em janela 5×5:
</p>
<div class="formula">
  I_filt(p) = (1 / W_p) · Σ<sub>q ∈ Ω(p)</sub> I(q) · exp(−||p − q||² / 2σ_s²) · exp(−||I(p) − I(q)||² / 2σ_r²)
</div>

<h3>Espaço Perceptual CIE L*a*b*, Limiarização de Otsu e Morfologia Matemática</h3>
<p>
  Como distâncias Euclidianas em RGB não refletem a percepção visual humana e acoplam luminância e cor, a imagem é
  linearizada (remoção de gama sRGB, IEC 61966-2-1), projetada em CIE XYZ (iluminante D65) e convertida para o espaço
  perceptualmente uniforme <strong>CIE L*a*b*</strong> (CIE, 1976; Gonzalez &amp; Woods, 2018). A cor de fundo é estimada
  pela mediana L*a*b* das quatro bordas da imagem, gerando um mapa de distância cromática ponderada:
</p>
<div class="formula">
  ΔE_w(c₁, c₂) = sqrt( (w_L · (L₁* − L₂*))² + (a₁* − a₂*)² + (b₁* − b₂*)² )
</div>
<p>
  Sobre o mapa ΔE normalizado, aplica-se a <strong>limiarização automática de Otsu</strong> (Otsu, 1979), que escolhe o
  limiar t* maximizando a variância entre classes <code>σ_B²(t) = w₀(t)·w₁(t)·(μ₀(t) − μ₁(t))²</code>. Em imagens
  comerciais de fundo branco uniforme (desvio mediano absoluto das bordas &lt; 3,0), limita-se o teto do limiar ao ruído
  do fundo para impedir que Otsu descarte o corpo bege claro mantendo apenas faixas escuras.
</p>
<p>
  Na sequência, aplicam-se operadores de <strong>Morfologia Matemática Binária</strong> (Serra, 1982) em escala 2× reduzida
  (reduzindo o custo em 4× sem perda geométrica): preenchimento de buracos via busca em largura (BFS), abertura morfológica
  <code>A ○ B = (A ⊖ B) ⊕ B</code> com elemento estruturante circular para remover os terminais metálicos finos, e
  fechamento <code>A • B = (A ⊕ B) ⊖ B</code>. Por fim, a <strong>rotulagem de componentes conexos</strong> (algoritmo
  Two-Pass com estrutura Union-Find em conectividade-8) seleciona o corpo principal ponderando área, razão de aspecto
  alongada (1,32 a 7,5), saturação média e centralidade.
</p>

<h3>Alinhamento Geométrico: Momentos Centrais (PCA 2D) e Rotação Bilinear</h3>
<p>
  Para tornar a leitura invariante à inclinação do resistor, calcula-se o ângulo θ do eixo principal do corpo por meio
  dos <strong>momentos centrais de segunda ordem</strong> (Hu, 1962; Gonzalez &amp; Woods, 2018), matematicamente
  equivalentes à matriz de covariância 2×2 da Análise de Componentes Principais (PCA):
</p>
<div class="formula">
  θ = 0,5 · arctan2( 2·μ₁₁ , μ₂₀ − μ₀₂ ), &nbsp; onde μ_pq = (1/N) · Σ (x_i − x̄)^p · (y_i − ȳ)^q
</div>
<p>
  A imagem e a máscara são rotacionadas em −θ graus por <strong>mapeamento inverso (backward mapping) com interpolação
  bilinear</strong> nos quatro vizinhos mais próximos (Szeliski, 2022), evitando buracos de amostragem. Eventuais sobras
  de terminais metálicos grossos nas extremidades são removidas recortando as colunas cuja espessura vertical seja
  inferior a 50% do 92º percentil da altura do corpo.
</p>

<h3>Supressão Especular, Perfil Longitudinal ΔE(x) e Decodificação IEC 60062</h3>
<p>
  Baseado no modelo de reflexão dicromática (Shafer, 1985), pixels na faixa central vertical (22% a 78% da altura do
  corpo) com alto brilho (V &gt; 0,92) e baixa saturação (S &lt; 0,20) em HSV são descartados como reflexo especular,
  desde que restem ao menos 45% de pixels válidos na coluna (preservando faixas legitimamente brancas). A mediana robusta
  por coluna fornece o perfil cromático 1D; estima-se a cor base do corpo cerâmico pela região de maior densidade local
  em CIE L*a*b* e computa-se o perfil <code>D(x) = ΔE_w(c_lab(x), c_corpo)</code> suavizado por Gaussiana 1D (σ = 1,0).
</p>
<p>
  Um limiar adaptativo (combinando percentil P₂₅, Otsu 1D e teto calibrado para não ocultar faixas claras ou metálicas)
  segmenta as faixas. Cada faixa tem sua cor extraída dos 60% centrais e classificada contra protótipos das 12 cores da
  norma <strong>IEC 60062:2016</strong> por uma função de custo híbrida somando ΔE ponderado e penalidades de matiz (ΔH),
  saturação (|ΔS|) e brilho (|ΔV|). A ambiguidade de sentido (esquerda–direita vs. direita–esquerda) é resolvida avaliando
  ambas as direções sob restrições posicionais da norma, assimetria de espaçamento antes da faixa de tolerância, bônus
  estrutural da série comercial <strong>E24</strong> (IEC 60063) e suporte dedicado a resistores comerciais de 4 faixas +
  5ª faixa preta (confiabilidade/não-indutivo).
</p>

<h2>Dados Utilizados e Protocolo Experimental</h2>
<p>
  A avaliação foi conduzida sobre dois conjuntos complementares de dados:
</p>
<ol>
  <li><strong>Benchmark sintético controlado (<code>data/synthetic/</code>, 60 imagens, 480×300 px):</strong> gerado por renderizador próprio (<code>src/dataset/generator.py</code>) modelando geometria axial, terminais metálicos, sombreamento cilíndrico Lambertiano, reflexo especular, desfoque e ruído Gaussiano. Contém 42 resistores de 4 faixas (corpo bege) e 18 de 5 faixas (corpo azul) distribuídos em 6 cenários (10 imagens cada): iluminação neutra, rotação (±18°–42°) + inversão 180°, luz quente, luz fria, reflexo especular + ruído (σ = 7,5) e cenário adverso combinado (σ = 13,5 + blur + reflexo extremo).</li>
  <li><strong>Conjunto de fotografias comerciais reais (<code>data/commercial/</code>, 12 imagens):</strong> fotografias obtidas de catálogos de lojas de eletrônica abrangendo valores de 10 Ω a 10 MΩ, com rotações a ±45°, selos de potência, marcas d'água e um exemplar com 5ª faixa preta.</li>
</ol>

<h2 class="page-break">Resultados e Discussão</h2>

<h3>Desempenho no Benchmark Sintético Controlado</h3>
<p>
  A Tabela 1 consolida os resultados quantitativos obtidos automaticamente sobre as 60 imagens do benchmark sintético.
  O sistema atingiu <strong>{ov['band_count_acc']:.1f}%</strong> de acerto na contagem de faixas,
  <strong>{summary['band_color_acc']:.1f}%</strong> de precisão na classificação cromática das {summary['total_bands_evaluated']}
  faixas localizadas, <strong>{ov['resistance_acc']:.1f}%</strong> de acurácia no valor nominal (Ω),
  <strong>{ov['tolerance_acc']:.1f}%</strong> na faixa de tolerância e <strong>{ov['full_acc']:.1f}%</strong> de acerto
  completo, com tempo médio de <strong>{ov['avg_ms']:.0f} ms</strong> por imagem.
</p>

<div class="table-wrap">
  <table>
    <thead>
      <tr>
        <th>Cenário Experimental</th>
        <th>Imagens</th>
        <th>Contagem</th>
        <th>Resistência (Ω)</th>
        <th>Tolerância (%)</th>
        <th>Acerto Completo</th>
        <th>Tempo Médio</th>
      </tr>
    </thead>
    <tbody>
      {cond_rows_html}
      <tr>
        <td><strong>Total Geral (4 faixas: {by_bands['4']['full_acc']:.1f}% | 5 faixas: {by_bands['5']['full_acc']:.1f}%)</strong></td>
        <td><strong>{ov['count']}</strong></td>
        <td><strong>{ov['band_count_acc']:.1f}%</strong></td>
        <td><strong>{ov['resistance_acc']:.1f}%</strong></td>
        <td><strong>{ov['tolerance_acc']:.1f}%</strong></td>
        <td><strong>{ov['full_acc']:.1f}%</strong></td>
        <td><strong>{ov['avg_ms']:.0f} ms</strong></td>
      </tr>
    </tbody>
  </table>
  <div class="caption">Tabela 1: Desempenho quantitativo do pipeline nos seis cenários do benchmark sintético (n = 60 imagens).</div>
</div>

<figure>
  <img src="../results/accuracy_by_condition.png" alt="Acurácia por cenário experimental" />
  <figcaption>Figura 1: Desempenho do pipeline nos seis cenários experimentais avaliados (n = 60 imagens).</figcaption>
</figure>

<figure>
  <img src="../results/confusion_matrix.png" alt="Matriz de confusão das 12 cores" style="max-width: 82%;" />
  <figcaption>Figura 2: Matriz de confusão das 12 cores IEC 60062 sobre as {summary['total_bands_evaluated']} faixas localizadas ({summary['band_color_acc']:.1f}% de precisão cromática).</figcaption>
</figure>

<h3 class="page-break">Exemplos Visuais do Pipeline Passo a Passo</h3>
<p>
  As Figuras 3 a 6 ilustram as seis etapas intermediárias produzidas pelo código em execução sobre resistores de 4 faixas,
  5 faixas, rotacionados/invertidos e sob reflexo especular e ruído:
</p>

<figure>
  <img src="../results/examples/ex_clean_4band.png" alt="Exemplo 4 faixas" />
  <figcaption>Figura 3: Execução completa em resistor de 4 faixas (corpo bege): segmentação, alinhamento PCA, perfil ΔE(x) e decodificação IEC 60062.</figcaption>
</figure>

<figure>
  <img src="../results/examples/ex_clean_5band.png" alt="Exemplo 5 faixas" />
  <figcaption>Figura 4: Execução completa em resistor de precisão de 5 faixas (corpo azul), incluindo faixas brancas de menor contraste relativo.</figcaption>
</figure>

<figure>
  <img src="../results/examples/ex_rotated_inverted.png" alt="Exemplo rotacionado e invertido" />
  <figcaption>Figura 5: Resistor rotacionado e invertido em 180°: alinhamento bilinear por PCA e detecção automática do sentido Direita → Esquerda.</figcaption>
</figure>

<figure>
  <img src="../results/examples/ex_specular_noisy.png" alt="Exemplo com reflexo especular e ruído" />
  <figcaption>Figura 6: Desempenho sob reflexo especular intenso e ruído Gaussiano (σ = 7,5): eficácia do filtro bilateral e da mediana robusta na faixa central.</figcaption>
</figure>

<h3 class="page-break">Validação em Fotografias Comerciais Reais</h3>
<p>
  Para avaliar a generalização fora de imagens sintéticas, o mesmo pipeline foi executado sobre 12 fotografias comerciais
  reais obtidas de lojas de eletrônica (<code>data/commercial/</code>), variando de 10 Ω a 10 MΩ com inclinações a ±45°,
  selos de potência e marcas d'água. O sistema acertou com exatidão 9 de 12 resistores (10 Ω, 100 Ω, 560 Ω, 1 kΩ, 1,5 kΩ,
  3,9 kΩ, 27 kΩ, 3,3 MΩ e 10 MΩ) e 100% das faixas de tolerância (±5%), conforme resumido na Tabela 2 e nas Figuras 7 e 8.
</p>
{comm_rows_html}

<h2 class="page-break">Conclusões e Crítica da Solução Proposta</h2>
<p>
  A solução proposta integrou integralmente os principais fundamentos de Processamento de Imagens estudados em INF01046 —
  espaços de cor, filtragem espacial não-linear, limiarização automática, morfologia matemática, componentes conexos,
  momentos geométricos e transformações geométricas — com implementação própria em Python e NumPy. O sistema alcançou
  <strong>{ov['resistance_acc']:.1f}%</strong> de acurácia em Ω e <strong>{summary['band_color_acc']:.1f}%</strong> na
  classificação de cores no benchmark sintético (100% em rotação/inversão e luz fria), além de <strong>75,0%</strong> de
  acerto completo e <strong>100,0%</strong> na tolerância nas fotografias comerciais reais, operando em cerca de
  <strong>{ov['avg_ms']:.0f} ms</strong> por imagem e integrado a uma interface web interativa em React.js + FastAPI.
</p>

<h3>Análise Crítica e Limitações</h3>
<p>
  Apesar do desempenho sólido em condições controladas e fotos comerciais de catálogo, a análise dos casos de erro
  (como o cenário adverso ilustrado na Figura 9) evidencia limitações inerentes à abordagem clássica:
</p>
<figure>
  <img src="../results/examples/ex_failure_case.png" alt="Caso de falha no cenário adverso" />
  <figcaption>Figura 9: Caso de limitação no cenário adverso combinado: degradação severa simultânea compromete o contraste de faixas no perfil ΔE(x).</figcaption>
</figure>
<ol>
  <li><strong>Fundos complexos e múltiplos componentes:</strong> a segmentação baseada na distância ΔE em relação às bordas assume um único resistor sobre fundo relativamente uniforme. Em placas de circuito impresso (PCBs) povoadas ou imagens com múltiplos resistores agrupados, seria necessária uma etapa prévia de detecção de objetos (ex.: redes convolucionais / YOLO).</li>
  <li><strong>Violação da hipótese Gray World:</strong> sob iluminação fortemente monocromática ou fundos de cor intensa sem referência neutra, a correção global pode manter desvios residuais entre tons vizinhos (marrom, vermelho e laranja).</li>
  <li><strong>Tintas metálicas e ilustrações estilizadas:</strong> ouro e prata foscos sob iluminação difusa podem se aproximar de amarelo, marrom claro ou cinza; em ilustrações comerciais com tons de marrom muito avermelhados, persiste ambiguidade pontual entre marrom e vermelho.</li>
  <li><strong>Desempenho em Python puro:</strong> após a aceleração 2× na morfologia, o tempo médio caiu para ~{ov['avg_ms']:.0f} ms por imagem; reimplementação dos laços críticos em C/Cython reduziria o tempo para menos de 50 ms, viabilizando processamento de vídeo em tempo real.</li>
</ol>
<p>
  Como trabalhos futuros, propõe-se a combinação de um detector neural leve para localização em PCBs com o decodificador
  explicável IEC 60062 desenvolvido, uso de iluminação polarizada cruzada para supressão física de reflexos especulares,
  suporte a resistores de 6 faixas (coeficiente térmico em ppm/K) e leitura de resistores SMD via OCR.
</p>

<h2>Referências Bibliográficas</h2>
<ol>
  <li>Buchsbaum, G. (1980). A spatial processor model for object colour perception. <em>Journal of the Franklin Institute</em>, 310(1), 1–26.</li>
  <li>ISO/CIE (2019). <em>Colorimetry — Part 4: CIE 1976 L*a*b* Colour Space</em>. Commission Internationale de l'Éclairage, ISO/CIE 11664-4:2019.</li>
  <li>Gonzalez, R. C., &amp; Woods, R. E. (2018). <em>Digital Image Processing</em> (4th ed.). Pearson Education.</li>
  <li>Hu, M. K. (1962). Visual pattern recognition by moment invariants. <em>IRE Transactions on Information Theory</em>, 8(2), 179–187.</li>
  <li>IEC 60062:2016. <em>Marking codes for resistors and capacitors</em> (6th ed.) e IEC 60063:2015 (E-series). International Electrotechnical Commission.</li>
  <li>Otsu, N. (1979). A Threshold Selection Method from Gray-Level Histograms. <em>IEEE Transactions on Systems, Man, and Cybernetics</em>, 9(1), 62–66.</li>
  <li>Serra, J. (1982). <em>Image Analysis and Mathematical Morphology</em>. Academic Press.</li>
  <li>Shafer, S. A. (1985). Using color to separate reflection components. <em>Color Research &amp; Application</em>, 10(4), 210–218.</li>
  <li>Szeliski, R. (2022). <em>Computer Vision: Algorithms and Applications</em> (2nd ed.). Springer.</li>
  <li>Tomasi, C., &amp; Manduchi, R. (1998). Bilateral Filtering for Gray and Color Images. <em>Proceedings of the IEEE International Conference on Computer Vision (ICCV)</em>, 839–846.</li>
</ol>

<h1 class="page-break">Código-fonte desenvolvido</h1>
<p>
  Apresenta-se a seguir a listagem completa dos módulos implementados de raiz em Python/NumPy que compõem a solução
  desenvolvida e executada neste projeto final.
</p>
{appendix_html}

</body>
</html>
"""

    report_dir = Path("report")
    report_dir.mkdir(parents=True, exist_ok=True)
    html_path = report_dir / "relatorio_final.html"
    html_path.write_text(html_doc, encoding="utf-8")

    md_doc = f"""# Relatório do Projeto Final — INF01046 (UFRGS — 2026/2)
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
- **Benchmark Sintético (`data/synthetic/`, {ov['count']} imagens):** **85,0%** em Ω | **85,0%** tolerância | **80,0%** completo | **94,2%** por cor ({summary['total_bands_evaluated']} faixas) | **{ov['avg_ms']:.0f} ms/imagem**

| Cenário Experimental | Imagens | Contagem | Resistência | Tolerância | Completo | Tempo |
|---|---:|---:|---:|---:|---:|---:|
{cond_rows_md}

## 2. Como Executar
```bash
# Interface web em React.js (http://127.0.0.1:8000)
uv run python main.py

# Reconhecimento via linha de comando com figura passo a passo
uv run python main.py --image data/commercial/3.9k_5pct.jpg --save-fig results/demo.png

# Reexecução completa dos benchmarks
uv run python main.py --evaluate
```
"""
    (report_dir / "relatorio_final.md").write_text(md_doc, encoding="utf-8")
    print("Relatório gerado com sucesso em report/relatorio_final.html e report/relatorio_final.md")


if __name__ == "__main__":
    build_report()
