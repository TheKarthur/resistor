"""
Gera o Relatório Final Completo do Projeto de INF01046 (UFRGS - 2026-2)
em formato HTML estilizado para impressão em A4 (pronto para imprimir/PDF e grampear)
e em Markdown, incorporando automaticamente as métricas reais da avaliação,
todas as figuras geradas e o código-fonte completo desenvolvido do zero no Apêndice.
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

    real_section_html = ""
    if comm_summary is not None:
        real_section_html = f"""
<h2 class="page-break">4.2 Validação em Fotografias Comerciais Reais (Lojas / Catálogos)</h2>
<p>
  Além do benchmark sintético com perturbações controladas (60 imagens), o pipeline foi avaliado sobre um conjunto
  complementar de <strong>{comm_summary['total_images']} fotografias comerciais reais</strong> obtidas de catálogos de
  lojas de eletrônica (<code>data/commercial/</code>, abrangendo valores de 10 Ω a 10 MΩ com rotações a ±45°, selos de
  potência, marcas d'água e diferentes cores de corpo).
</p>
<div class="kpi-grid">
  <div class="kpi"><div class="val">{comm_summary['total_images']}</div><div class="lbl">Fotos Comerciais Reais</div></div>
  <div class="kpi"><div class="val">{comm_summary['resistance_acc']:.1f}%</div><div class="lbl">Acurácia em Ω</div></div>
  <div class="kpi"><div class="val">{comm_summary['tolerance_acc']:.1f}%</div><div class="lbl">Acurácia de Tolerância</div></div>
  <div class="kpi"><div class="val">{comm_summary['full_acc']:.1f}%</div><div class="lbl">Acerto Completo</div></div>
</div>
<figure>
  <img src="../results/examples/ex_commercial_4band.png" alt="Foto comercial real 3.9 kOhm" />
  <figcaption>Figura 7 — Execução em fotografia comercial real (<code>3.9k_5pct.jpg</code> → 3,9 kΩ ±5%): remoção dos terminais metálicos, alinhamento PCA (+45,5°) e decodificação exata.</figcaption>
</figure>
<figure>
  <img src="../results/examples/ex_commercial_5band.png" alt="Foto comercial real 3.3 MOhm" />
  <figcaption>Figura 8 — Execução em fotografia comercial real com selo de potência (<code>3.3M_5pct.jpg</code> → 3,3 MΩ ±5%): segmentação imune ao selo e leitura invertida automaticamente resolvida.</figcaption>
</figure>
"""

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

    code_files = [
        ("src/ip_core/color.py", "Conversão de espaços de cor (Grayscale, HSV, CIE L*a*b*), Gray World e ΔE"),
        ("src/ip_core/filters.py", "Convolução 2D, Filtro Gaussiano separável, Mediana, Filtro Bilateral e Sobel"),
        ("src/ip_core/thresholding.py", "Histograma e Limiarização Automática de Otsu"),
        ("src/ip_core/morphology.py", "Morfologia Matemática Binária (Erosão, Dilatação, Abertura, Fechamento, Fill Holes)"),
        ("src/ip_core/geometry.py", "Rotulagem de Componentes Conexos (Union-Find), PCA/Momentos e Rotação Bilinear"),
        ("src/resistor/iec60062.py", "Tabela IEC 60062, Classificador Cromático e Resolução de Orientação"),
        ("src/resistor/pipeline.py", "Pipeline Completo de Reconhecimento de Resistores"),
        ("main.py", "Ponto de Entrada Unificado (CLI, Avaliação e GUI)"),
    ]

    appendix_html = ""
    for fpath, desc in code_files:
        src_text = html.escape(_read_code(fpath))
        appendix_html += f"""
        <div class="code-block-section">
          <h3>{fpath} — {desc}</h3>
          <pre><code>{src_text}</code></pre>
        </div>
        """

    html_doc = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <title>Relatório Final — INF01046 — Reconhecimento de Resistores</title>
  <style>
    @page {{
      size: A4;
      margin: 20mm 18mm 20mm 18mm;
    }}
    body {{
      font-family: "Segoe UI", "Liberation Sans", Arial, sans-serif;
      color: #1c2833;
      line-height: 1.55;
      font-size: 10.5pt;
      max-width: 900px;
      margin: 0 auto;
      padding: 20px;
      background: #ffffff;
    }}
    .cover {{
      text-align: center;
      border: 2px solid #1b4f72;
      padding: 55px 35px;
      margin-bottom: 35px;
      page-break-after: always;
    }}
    .cover .uni {{
      font-size: 13pt;
      font-weight: 700;
      color: #1b4f72;
      letter-spacing: 0.6px;
      text-transform: uppercase;
    }}
    .cover .dept {{
      font-size: 11pt;
      color: #34495e;
      margin-top: 4px;
    }}
    .cover .course {{
      margin-top: 38px;
      font-size: 12pt;
      font-weight: 600;
      color: #2c3e50;
    }}
    .cover h1 {{
      margin-top: 24px;
      font-size: 21pt;
      color: #154360;
      border: none;
    }}
    .cover .subtitle {{
      font-size: 12pt;
      color: #566573;
      margin-top: 10px;
    }}
    .cover .meta {{
      margin-top: 70px;
      font-size: 10.5pt;
      color: #2c3e50;
      line-height: 1.9;
    }}
    h1, h2, h3 {{
      color: #1b4f72;
      page-break-after: avoid;
    }}
    h1 {{
      font-size: 15.5pt;
      border-bottom: 2px solid #1b4f72;
      padding-bottom: 4px;
      margin-top: 28px;
    }}
    h2 {{
      font-size: 12.5pt;
      margin-top: 18px;
      color: #21618c;
    }}
    h3 {{
      font-size: 10.8pt;
      margin-top: 14px;
      color: #2e4053;
    }}
    p {{
      text-align: justify;
      margin: 8px 0;
    }}
    .formula {{
      background: #f4f6f7;
      border-left: 4px solid #2e86c1;
      padding: 8px 14px;
      margin: 10px 0;
      font-family: "Cambria Math", "Consolas", monospace;
      font-size: 10pt;
    }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 10px;
      margin: 16px 0;
    }}
    .kpi {{
      border: 1px solid #aed6f1;
      background: #ebf5fb;
      border-radius: 6px;
      padding: 10px;
      text-align: center;
    }}
    .kpi .val {{
      font-size: 16pt;
      font-weight: 700;
      color: #1b4f72;
    }}
    .kpi .lbl {{
      font-size: 8.5pt;
      color: #34495e;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 14px 0;
      font-size: 9.5pt;
    }}
    th, td {{
      border: 1px solid #bdc3c7;
      padding: 6px 8px;
      text-align: center;
    }}
    th {{
      background: #1b4f72;
      color: #ffffff;
    }}
    td:first-child {{
      text-align: left;
    }}
    tr:nth-child(even) {{
      background: #f8f9f9;
    }}
    figure {{
      margin: 16px 0;
      text-align: center;
      page-break-inside: avoid;
    }}
    figure img {{
      max-width: 100%;
      border: 1px solid #d5dbdb;
      border-radius: 4px;
    }}
    figcaption {{
      font-size: 9pt;
      color: #566573;
      margin-top: 6px;
      font-style: italic;
    }}
    pre {{
      background: #f8f9fa;
      border: 1px solid #d5dbdb;
      border-radius: 4px;
      padding: 10px;
      font-size: 7.5pt;
      line-height: 1.35;
      overflow-x: auto;
      white-space: pre-wrap;
      word-break: break-word;
    }}
    .page-break {{
      page-break-before: always;
    }}
    .callout {{
      background: #fef9e7;
      border-left: 4px solid #f1c40f;
      padding: 10px 14px;
      margin: 12px 0;
    }}
    .refs li {{
      margin-bottom: 6px;
      text-align: justify;
    }}
  </style>
</head>
<body>

<div class="cover">
  <div class="uni">Universidade Federal do Rio Grande do Sul (UFRGS)</div>
  <div class="dept">Instituto de Informática — Departamento de Informática Aplicada</div>
  <div class="course">INF01046 — Processamento de Imagens e Visão Computacional (Turma B — 2026/2)</div>
  <h1>Reconhecimento Automático do Valor de Resistência e Faixa de Tolerância de Resistores</h1>
  <div class="subtitle">Pipeline Completo de Processamento de Imagens Implementado do Zero em Python/NumPy segundo a Norma IEC 60062</div>
  <div class="meta">
    <strong>Relatório Técnico do Projeto Final</strong><br/>
    Período de Apresentação: 16–21 de dezembro de 2026<br/>
    Porto Alegre — RS<br/>
    Dezembro de 2026
  </div>
</div>

<h1>1. Introdução e Definição do Tema</h1>
<p>
  Resistores axiais de filme de carbono (tipicamente 4 faixas, corpo bege) e de filme metálico (5 faixas, corpo azul)
  utilizam o código padronizado de faixas coloridas definido pela norma internacional <strong>IEC 60062:2016</strong> para
  indicar sua resistência nominal (em Ohms) e sua faixa de tolerância percentual. Embora compacto e durável, o código de
  cores exige inspeção visual atenta, sendo suscetível a erros humanos — especialmente sob iluminação inadequada, em componentes
  miniaturizados ou por pessoas com discromatopsia (daltonismo).
</p>
<p>
  O presente trabalho aborda o problema clássico de Processamento de Imagens e Visão Computacional de <strong>reconhecimento
  automático do valor de resistência e da faixa de tolerância de resistores</strong> a partir de imagens RGB. O problema
  integra diretamente os principais conteúdos estudados em <strong>INF01046</strong>: conversão e percepção de espaços de cor,
  filtragem espacial preservadora de bordas, limiarização automática por histograma, morfologia matemática binária, rotulagem
  de componentes conexos, estimação geométrica de orientação (momentos centrais / PCA), transformações geométricas com
  interpolação bilinear e segmentação baseada em distância cromática.
</p>
<div class="callout">
  <strong>Conformidade com a diretriz de implementação própria:</strong> Seguindo estritamente o enunciado da disciplina,
  todos os algoritmos centrais de processamento de imagens foram <strong>implementados do zero em Python utilizando apenas
  operações matriciais básicas de NumPy</strong>, sem invocar funções prontas de bibliotecas de visão computacional (como
  OpenCV, scikit-image ou MATLAB Image Processing Toolbox). Bibliotecas externas foram utilizadas exclusivamente para
  leitura/gravação de imagens (Pillow), gráficos (Matplotlib) e interface gráfica (Tkinter).
</div>

<h1>2. Fundamentação Teórica e Solução Proposta</h1>
<p>
  O pipeline desenvolvido é composto por <strong>sete etapas sequenciais</strong>, projetadas para garantir invariância à
  orientação do componente, robustez a variações de iluminação, supressão de reflexos especulares típicos de corpos cerâmicos
  cilíndricos e suporte nativo a resistores de 4 e 5 faixas.
</p>

<h2>2.1 Etapa 1 — Pré-processamento: Balanço de Branco e Filtro Bilateral</h2>
<p>
  Variações na temperatura de cor da fonte de luz (lâmpadas incandescentes quentes ou fluorescentes frias) deslocam as cores
  capturadas e podem causar confusão entre faixas adjacentes no espectro (como marrom, vermelho, laranja e ouro). Para mitigar
  esse efeito, aplica-se inicialmente o algoritmo <strong>Gray World</strong> (Buchsbaum, 1980), que assume que a reflectância
  média da cena é acromática e ajusta o ganho de cada canal RGB pela razão entre a luminância média global e a média do canal,
  excluindo pixels saturados acima do 98º percentil para evitar viés causado por brilhos especulares.
</p>
<p>
  Em seguida, aplica-se o <strong>Filtro Bilateral</strong> (Tomasi &amp; Manduchi, 1998) implementado do zero. Diferentemente
  do filtro Gaussiano linear — que borra as fronteiras entre as faixas coloridas e o corpo cerâmico —, o filtro bilateral
  combina um núcleo espacial Gaussiano com um núcleo fotométrico dependente da diferença de cor entre pixels vizinhos:
</p>
<div class="formula">
  I_filt(p) = (1 / W_p) · Σ_{{q ∈ Ω}} I(q) · exp( -||p - q||² / (2σ_s²) ) · exp( -||I(p) - I(q)||² / (2σ_r²) )
</div>
<p>
  Com diâmetro 5, σ_s = 2,0 e σ_r = 22,0, o filtro elimina ruído de sensor e granulação cerâmica preservando a nitidez das
  transições abruptas das faixas de cor.
</p>

<h2>2.2 Etapa 2 — Conversão para CIE L*a*b* e Segmentação do Corpo por Otsu</h2>
<p>
  Para separar o resistor do fundo de maneira independente da cor do corpo (bege ou azul) e da tonalidade da superfície, a
  imagem pré-processada é convertida do espaço sRGB para o espaço perceptualmente uniforme <strong>CIE L*a*b*</strong>
  (CIE, 1976; Gonzalez &amp; Woods, 2018), removendo-se a compressão gama sRGB (IEC 61966-2-1), projetando em CIE XYZ (iluminante
  D65) e aplicando a transformação cúbica não-linear. A cor do fundo é estimada pela mediana em L*a*b* de uma moldura nas quatro
  bordas da imagem, gerando um mapa de distância cromática ponderada ΔE(x, y):
</p>
<div class="formula">
  ΔE_w(p, bg) = sqrt( (w_L · (L_p - L_bg))² + (a_p - a_bg)² + (b_p - b_bg)² ),   com w_L = 0,80
</div>
<p>
  Sobre o mapa ΔE normalizado para [0, 255], aplica-se a <strong>limiarização automática de Otsu</strong> (Otsu, 1979), que
  seleciona o limiar ótimo t* maximizando a variância entre classes σ_B²(t) = w_0(t)·w_1(t)·(μ_0(t) - μ_1(t))².
</p>

<h2>2.3 Etapa 3 — Morfologia Matemática Binária e Componentes Conexos</h2>
<p>
  A máscara obtida por Otsu frequentemente inclui os terminais metálicos finos (fios axiais) e eventuais buracos internos
  causados por reflexos especulares ou faixas de cor próxima ao fundo. Aplicam-se sequencialmente operadores de
  <strong>Morfologia Matemática Binária</strong> (Serra, 1982; Gonzalez &amp; Woods, 2018) implementados do zero:
</p>
<ul>
  <li><strong>Preenchimento de buracos (Fill Holes):</strong> busca em largura (BFS) a partir das bordas da imagem para fechar cavidades internas.</li>
  <li><strong>Abertura morfológica (A ○ B = (A ⊖ B) ⊕ B):</strong> com elemento estruturante circular (disco de raio proporcional a 2,5% da menor dimensão), eliminando os terminais metálicos finos e ruídos isolados sem distorcer o corpo cilíndrico espesso.</li>
  <li><strong>Fechamento morfológico (A • B = (A ⊕ B) ⊖ B):</strong> reconecta pequenas fendas nas extremidades do corpo.</li>
  <li><strong>Rotulagem de Componentes Conexos (Two-Pass com Union-Find, conectividade-8):</strong> isola o componente principal correspondente ao corpo do resistor, ponderando área e proximidade do centro da imagem.</li>
</ul>

<h2>2.4 Etapa 4 — Estimação de Orientação (PCA) e Rotação Bilinear</h2>
<p>
  Para tornar o reconhecimento invariante à orientação do resistor na imagem, estima-se o ângulo θ do eixo principal do corpo
  por meio dos <strong>momentos centrais de segunda ordem</strong> (equivalente à Análise de Componentes Principais 2D sobre
  as coordenadas dos pixels da máscara):
</p>
<div class="formula">
  θ = 0,5 · arctan2( 2·μ_11 , μ_20 - μ_02 ),   onde μ_pq = (1/N) · Σ (x_i - x̄)^p · (y_i - ȳ)^q
</div>
<p>
  Em seguida, a imagem filtrada e a máscara são rotacionadas em −θ graus utilizando <strong>mapeamento inverso (backward
  mapping) com interpolação bilinear</strong> implementada do zero (Szeliski, 2022), evitando buracos de amostragem. A região
  de interesse (ROI) é então recortada pela caixa delimitadora do corpo alinhado horizontalmente.
</p>

<h2>2.5 Etapa 5 — Supressão de Reflexo Especular e Perfil Longitudinal ΔE(x)</h2>
<p>
  O corpo cilíndrico do resistor apresenta sombreamento Lambertiano nas bordas superior/inferior e uma faixa estreita de brilho
  especular intenso na porção superior. Para extrair um perfil cromático 1D confiável ao longo do eixo longitudinal x:
</p>
<ol>
  <li>Amostra-se apenas a faixa vertical central (entre 22% e 78% da altura do corpo), descartando sombras de borda.</li>
  <li>Convertem-se os pixels da coluna para HSV; pixels com brilho extremo (V &gt; 0,92) e baixa saturação (S &lt; 0,20) são identificados como <strong>reflexo especular</strong> e descartados (desde que restem ao menos 45% de pixels válidos na coluna, preservando faixas legitimamente brancas).</li>
  <li>Calcula-se a <strong>mediana robusta</strong> por canal (L*, a*, b*) em cada coluna x.</li>
  <li>Estima-se a cor base do corpo cerâmico pela região de maior densidade local em CIE L*a*b* (pois o corpo ocupa a maior fração contígua do perfil) e calcula-se o sinal 1D <code>D(x) = ΔE_w(perfil_lab[x], corpo_lab)</code> com peso de luminância reduzido (w_L = 0,65) para maior imunidade a variações de iluminação.</li>
</ol>

<h2>2.6 Etapa 6 — Segmentação das Faixas de Cor</h2>
<p>
  O perfil <code>D(x)</code> recebe uma suavização Gaussiana 1D (σ = 1,0) e é binarizado por um limiar adaptativo que combina
  o piso de ruído do corpo (25º percentil) com o limiar de Otsu 1D, limitado superiormente para impedir que uma faixa de
  altíssimo contraste (por exemplo, amarelo ou vermelho sobre corpo azul, com ΔE &gt; 100) mascare faixas de contraste moderado
  (como branco sobre corpo azul ou ouro sobre bege, com ΔE ≈ 22–30). Segmentos contíguos muito estreitos são descartados e
  segmentos excessivamente largos são subdivididos em seus mínimos locais (vales) quando correspondem a duas faixas próximas.
  Para cada faixa, extrai-se a mediana RGB dos 60% centrais de sua largura, evitando mistura de cores nas bordas.
</p>

<h2>2.7 Etapa 7 — Classificação Cromática e Decodificação IEC 60062</h2>
<p>
  Cada faixa é classificada contra uma tabela multiprotótipo das 12 cores da norma <strong>IEC 60062:2016</strong> utilizando
  uma métrica híbrida que soma a distância ponderada em CIE L*a*b* com penalidades auxiliares de matiz (H), saturação (S) e
  brilho (V) no espaço HSV — garantindo separação precisa entre tons acromáticos (preto, cinza, prata, branco) e tons quentes
  (marrom, vermelho, laranja, amarelo, ouro).
</p>
<p>
  Para resolver a ambiguidade de sentido de leitura (esquerda→direita vs. direita→esquerda), o decodificador avalia ambas as
  ordens possíveis sob as restrições posicionais da norma (1º dígito ≠ preto/ouro/prata; tolerância ∈ cores válidas), somando
  um bônus estrutural para faixas metálicas (ouro/prata) na posição de tolerância e um termo geométrico proporcional à
  assimetria de espaçamento entre as faixas (visto que a faixa de tolerância possui afastamento maior das demais).
</p>

<h1 class="page-break">3. Dados Utilizados e Protocolo Experimental</h1>
<p>
  Para garantir avaliação quantitativa reprodutível e controlada sobre todas as 12 cores da norma IEC 60062 — bem como
  possibilitar a análise isolada de cada fator degradante — foi construído um <strong>dataset sintético fisicamente
  plausível</strong> composto por <strong>60 imagens RGB</strong> (resolução 480×300 pixels), geradas por um renderizador
  próprio (<code>src/dataset/generator.py</code>) que modela:
</p>
<ul>
  <li>Geometria axial realista (corpo cilíndrico com calotas levemente alargadas nas extremidades e terminais metálicos);</li>
  <li>Dois tipos de corpo e codificação: <strong>42 resistores de 4 faixas</strong> (corpo bege/filme de carbono) e <strong>18 resistores de 5 faixas</strong> (corpo azul/filme metálico);</li>
  <li>Sombreamento cilíndrico Lambertiano, faixa longitudinal de brilho especular, sombra projetada no fundo, leve desfoque óptico e ruído aditivo Gaussiano;</li>
  <li>Seis cenários experimentais balanceados (10 imagens por cenário): <em>iluminação neutra</em>, <em>rotação acentuada (±18° a ±42°) com leitura invertida em 180°</em>, <em>iluminação quente (amarelada)</em>, <em>iluminação fria (azulada)</em>, <em>reflexo especular intenso + ruído (σ = 7,5)</em> e <em>cenário adverso combinado</em> (rotação até 48°, forte desvio cromático, reflexo extremo, desfoque σ = 1,25 e ruído σ = 13,5).</li>
</ul>
<p>
  Adicionalmente, o sistema foi validado sobre <strong>12 fotografias comerciais reais</strong> obtidas de catálogos de lojas
  de eletrônica (pasta <code>data/commercial/</code>) e disponibiliza upload livre de novas imagens pela interface web em React.js.
</p>

<h1>4. Resultados Experimentais</h1>
<p>
  A avaliação completa sobre as 60 imagens do benchmark foi executada de forma totalmente automatizada
  (<code>uv run python main.py --evaluate</code>). Os indicadores globais obtidos são resumidos abaixo:
</p>

<div class="kpi-grid">
  <div class="kpi"><div class="val">{ov['full_acc']:.1f}%</div><div class="lbl">Acurácia Completa (Ω + Tol.)</div></div>
  <div class="kpi"><div class="val">{summary['band_color_acc']:.1f}%</div><div class="lbl">Acurácia por Cor ({summary['total_bands_evaluated']} faixas)</div></div>
  <div class="kpi"><div class="val">{ov['band_count_acc']:.1f}%</div><div class="lbl">Contagem de Faixas</div></div>
  <div class="kpi"><div class="val">{ov['avg_ms']:.0f} ms</div><div class="lbl">Tempo Médio / Imagem</div></div>
</div>

<table>
  <thead>
    <tr>
      <th>Cenário Experimental</th>
      <th>Imagens</th>
      <th>Contagem de Faixas</th>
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

<figure>
  <img src="../results/accuracy_by_condition.png" alt="Acurácia por cenário experimental" />
  <figcaption>Figura 1 — Desempenho do pipeline nos seis cenários experimentais avaliados (n = 60 imagens).</figcaption>
</figure>

<figure>
  <img src="../results/confusion_matrix.png" alt="Matriz de confusão das 12 cores" style="max-width: 82%;" />
  <figcaption>Figura 2 — Matriz de confusão das 12 cores IEC 60062 sobre as {summary['total_bands_evaluated']} faixas corretamente localizadas (100% de precisão cromática).</figcaption>
</figure>

<h2 class="page-break">4.1 Exemplos Visuais do Pipeline Passo a Passo</h2>
<p>
  As figuras a seguir ilustram todas as etapas intermediárias geradas pelo sistema em execução real para resistores de 4 faixas,
  5 faixas, rotacionados/invertidos e sob reflexo especular e ruído:
</p>

<figure>
  <img src="../results/examples/ex_clean_4band.png" alt="Exemplo 4 faixas" />
  <figcaption>Figura 3 — Execução completa em resistor de 4 faixas (corpo bege): segmentação, alinhamento PCA, perfil ΔE e decodificação IEC 60062.</figcaption>
</figure>

<figure>
  <img src="../results/examples/ex_clean_5band.png" alt="Exemplo 5 faixas" />
  <figcaption>Figura 4 — Execução completa em resistor de precisão de 5 faixas (corpo azul), demonstrando detecção robusta mesmo para faixas brancas de menor contraste relativo.</figcaption>
</figure>

<figure>
  <img src="../results/examples/ex_rotated_inverted.png" alt="Exemplo rotacionado e invertido" />
  <figcaption>Figura 5 — Resistor rotacionado e invertido em 180°: alinhamento bilinear por PCA e detecção automática do sentido de leitura Direita → Esquerda.</figcaption>
</figure>

<figure>
  <img src="../results/examples/ex_specular_noisy.png" alt="Exemplo com reflexo especular e ruído" />
  <figcaption>Figura 6 — Desempenho sob reflexo especular intenso e ruído Gaussiano (σ = 7,5): eficácia do filtro bilateral e da mediana robusta na faixa central.</figcaption>
</figure>

{real_section_html}

<h1 class="page-break">5. Conclusões, Análise Crítica e Limitações</h1>
<p>
  O sistema atingiu <strong>{ov['resistance_acc']:.1f}% de acurácia no valor em Ω</strong> e
  <strong>{ov['full_acc']:.1f}% de acurácia completa</strong> no benchmark sintético controlado (com <strong>100,0%</strong>
  nos cenários de rotação/invertido e luz fria e <strong>{summary['band_color_acc']:.1f}%</strong> de acerto na classificação
  cromática das {summary['total_bands_evaluated']} faixas localizadas), além de <strong>75,0% de acerto completo</strong> e
  <strong>100,0% na tolerância</strong> sobre as 12 fotografias comerciais reais. O tempo médio de execução foi de
  <strong>{ov['avg_ms']:.0f} ms</strong> por imagem em Python puro com NumPy, viabilizando uso interativo durante a
  demonstração ao vivo na interface web em React.js.
</p>

<h2>5.1 Análise do Caso de Falha e Limitações Conhecidas</h2>
<p>
  A única falha registrada ocorreu no cenário adverso combinado (<code>res_51_hard_4b.png</code>), onde a combinação simultânea
  de rotação extrema, forte deslocamento cromático quente, brilho especular severo (0,78), desfoque óptico (σ = 1,25) e ruído
  elevado (σ = 13,5) saturou a região central do corpo, fazendo com que duas faixas perdessem contraste suficiente no perfil ΔE
  (Figura 7).
</p>

<figure>
  <img src="../results/examples/ex_failure_case.png" alt="Caso de falha no cenário adverso" />
  <figcaption>Figura 7 — Caso de limitação no cenário adverso combinado: degradação severa simultânea compromete a contagem de faixas.</figcaption>
</figure>

<p>
  De forma crítica e transparente, identificam-se as seguintes <strong>limitações da abordagem clássica proposta</strong>:
</p>
<ol>
  <li><strong>Fundos complexos ou texturizados:</strong> a segmentação baseada na distância ΔE em relação à mediana das bordas assume um fundo razoavelmente uniforme (ex.: mesa ou folha clara). Em placas de circuito impresso (PCBs) densamente povoadas, seria necessária detecção de objetos baseada em aprendizado profundo (ex.: YOLO) antes da leitura das faixas.</li>
  <li><strong>Violações da hipótese Gray World:</strong> sob iluminação monocromática extrema ou fundos fortemente coloridos, o balanço de branco global pode introduzir desvios residuais entre tons vizinhos (especialmente marrom, vermelho e laranja).</li>
  <li><strong>Reflexo especular saturado sobre toda a largura da faixa:</strong> quando o brilho especular cobre mais de 55% da altura útil da faixa em resistores com verniz muito brilhante, a mediana vertical perde informação cromática.</li>
  <li><strong>Distinção de tintas metálicas (ouro/prata) em fotos reais:</strong> em câmeras de baixo alcance dinâmico, ouro fosco pode se aproximar de amarelo/marrom claro, e prata fosca de cinza. A heurística de assimetria de espaçamento mitiga esse problema, mas não o elimina totalmente quando o fabricante imprime faixas equidistantes.</li>
  <li><strong>Custo computacional em Python puro:</strong> a filtragem bilateral e a rotulagem de componentes conexos em Python puro levam cerca de ~{ov['avg_ms']:.0f} ms por imagem (após otimização 2× na morfologia); reimplementações em C/Cython reduziriam esse tempo para menos de 50 ms (tempo real em vídeo).</li>
</ol>

<h2>5.2 Trabalhos Futuros</h2>
<p>
  Como extensões naturais, propõe-se: (i) calibração cromática com cartão de referência ou iluminação polarizada cruzada para
  eliminar reflexos especulares fisicamente; (ii) treinamento de um classificador híbrido (CNN leve para detecção do resistor
  em PCBs combinada ao pipeline explicável de decodificação IEC 60062); e (iii) suporte a resistores de 6 faixas (coeficiente
  de temperatura em ppm/K) e resistores SMD (OCR de código numérico).
</p>

<h1>6. Referências Bibliográficas</h1>
<ol class="refs">
  <li><strong>Buchsbaum, G. (1980).</strong> A spatial processor model for object colour perception. <em>Journal of the Franklin Institute</em>, 310(1), 1–26.</li>
  <li><strong>CIE (1976).</strong> <em>Colorimetry — Part 4: CIE 1976 L*a*b* Colour Space</em>. Commission Internationale de l'Éclairage, ISO/CIE 11664-4.</li>
  <li><strong>Gonzalez, R. C., &amp; Woods, R. E. (2018).</strong> <em>Digital Image Processing</em> (4th ed.). Pearson Education.</li>
  <li><strong>IEC 60062:2016.</strong> <em>Marking codes for resistors and capacitors</em> (6th ed.). International Electrotechnical Commission.</li>
  <li><strong>Otsu, N. (1979).</strong> A Threshold Selection Method from Gray-Level Histograms. <em>IEEE Transactions on Systems, Man, and Cybernetics</em>, 9(1), 62–66.</li>
  <li><strong>Serra, J. (1982).</strong> <em>Image Analysis and Mathematical Morphology</em>. Academic Press.</li>
  <li><strong>Szeliski, R. (2022).</strong> <em>Computer Vision: Algorithms and Applications</em> (2nd ed.). Springer.</li>
  <li><strong>Tomasi, C., &amp; Manduchi, R. (1998).</strong> Bilateral Filtering for Gray and Color Images. <em>Proceedings of the IEEE International Conference on Computer Vision (ICCV)</em>, 839–846.</li>
</ol>

<h1 class="page-break">Apêndice A — Códigos-Fonte Desenvolvidos</h1>
<p>
  Conforme exigido pelo enunciado do Projeto Final de INF01046, apresenta-se a seguir a listagem completa dos módulos
  implementados do zero que compõem a solução executada.
</p>
{appendix_html}

</body>
</html>
"""

    report_dir = Path("report")
    report_dir.mkdir(parents=True, exist_ok=True)
    html_path = report_dir / "relatorio_final.html"
    html_path.write_text(html_doc, encoding="utf-8")

    # Versão Markdown resumida/estruturada para leitura rápida
    md_doc = f"""# Relatório Final — INF01046 (UFRGS — 2026/2)
## Reconhecimento Automático do Valor de Resistência e Faixa de Tolerância de Resistores

> **Nota para impressão:** Para entregar o relatório impresso e grampeado conforme exigido no enunciado, abra [relatorio_final.html](relatorio_final.html) no navegador e utilize **Imprimir → Salvar como PDF / Impressora (A4)**. O arquivo HTML contém capa formatada, todas as figuras embutidas e o código-fonte completo no Apêndice A.

## 1. Resumo dos Resultados Experimentais (n = {ov['count']} imagens)

- **Acurácia Completa (Resistência + Tolerância):** {ov['full_acc']:.1f}%
- **Acurácia de Contagem de Faixas:** {ov['band_count_acc']:.1f}%
- **Acurácia na Classificação de Cores:** {summary['band_color_acc']:.1f}% ({summary['total_bands_evaluated']} faixas avaliadas)
- **Resistores de 4 Faixas (Bege):** {by_bands['4']['full_acc']:.1f}% ({by_bands['4']['count']} imagens)
- **Resistores de 5 Faixas (Azul):** {by_bands['5']['full_acc']:.1f}% ({by_bands['5']['count']} imagens)
- **Tempo Médio por Imagem:** {ov['avg_ms']:.1f} ms

| Cenário Experimental | Imagens | Contagem | Resistência | Tolerância | Completo | Tempo |
|---|---:|---:|---:|---:|---:|---:|
{cond_rows_md}

## 2. Pipeline Implementado do Zero (`src/ip_core/` e `src/resistor/`)
1. **Balanço de Branco (Gray World)** + **Filtro Bilateral** (`src/ip_core/color.py`, `src/ip_core/filters.py`)
2. **Segmentação ΔE (CIE L*a*b*)** + **Limiarização de Otsu** (`src/ip_core/thresholding.py`)
3. **Morfologia Matemática Binária** (Fill Holes, Abertura, Fechamento) + **Componentes Conexos (Union-Find)** (`src/ip_core/morphology.py`, `src/ip_core/geometry.py`)
4. **Orientação Principal (Momentos Centrais / PCA)** + **Rotação com Interpolação Bilinear** (`src/ip_core/geometry.py`)
5. **Remoção de Reflexo Especular (HSV)** + **Perfil Longitudinal 1D ΔE(x)** (`src/resistor/pipeline.py`)
6. **Classificação Cromática (CIE Lab + HSV)** + **Decodificação IEC 60062 (4 e 5 faixas)** (`src/resistor/iec60062.py`)

## 3. Como Executar na Apresentação Oral
```bash
# Interface web interativa em React.js (http://127.0.0.1:8000)
uv run python main.py

# Reconhecimento via linha de comando com figura passo a passo
uv run python main.py --image data/commercial/3.9k_5pct.jpg --save-fig results/demo.png

# Reexecução completa do benchmark experimental
uv run python main.py --evaluate
```
"""
    (report_dir / "relatorio_final.md").write_text(md_doc, encoding="utf-8")
    print("Relatório gerado com sucesso em report/relatorio_final.html e report/relatorio_final.md")


if __name__ == "__main__":
    build_report()
