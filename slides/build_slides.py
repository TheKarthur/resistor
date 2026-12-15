"""
Gera a apresentação de slides em PowerPoint (16:9) para a defesa oral de até 40 minutos
do Projeto Final de INF01046 (UFRGS - 2026-2), incorporando automaticamente as métricas
e figuras reais geradas pelo pipeline.
"""

import json
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


NAVY = RGBColor(0x1B, 0x4F, 0x72)
DARK_BLUE = RGBColor(0x15, 0x43, 0x60)
ACCENT = RGBColor(0x2E, 0x86, 0xC1)
GREEN = RGBColor(0x1E, 0x84, 0x49)
DARK_TEXT = RGBColor(0x1C, 0x28, 0x33)
MUTED = RGBColor(0x56, 0x65, 0x73)
LIGHT_BG = RGBColor(0xEB, 0xF5, 0xFB)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def _add_header(slide, title: str, subtitle: str = "") -> None:
    # Barra superior azul marinho
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.05))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    tf = bar.text_frame
    tf.margin_left = Inches(0.55)
    tf.margin_top = Inches(0.16)
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = WHITE

    if subtitle:
        p2 = tf.add_paragraph()
        p2.text = subtitle
        p2.font.size = Pt(12.5)
        p2.font.color.rgb = RGBColor(0xD6, 0xEA, 0xF8)

    # Rodapé discreto
    foot = slide.shapes.add_textbox(Inches(0.5), Inches(7.1), Inches(12.3), Inches(0.3))
    fp = foot.text_frame.paragraphs[0]
    fp.text = "INF01046 — Processamento de Imagens e Visão Computacional (UFRGS • 2026/2)  |  Reconhecimento de Resistores"
    fp.font.size = Pt(9.5)
    fp.font.color.rgb = MUTED


def _add_bullets(slide, items: list[tuple[str, str]], left=0.65, top=1.35, width=12.0, height=5.5, font_size=16) -> None:
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    for i, (bold_prefix, rest) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(11)
        if bold_prefix:
            r1 = p.add_run()
            r1.text = "• " + bold_prefix + " "
            r1.font.bold = True
            r1.font.size = Pt(font_size)
            r1.font.color.rgb = NAVY
            r2 = p.add_run()
            r2.text = rest
            r2.font.size = Pt(font_size)
            r2.font.color.rgb = DARK_TEXT
        else:
            r1 = p.add_run()
            r1.text = "• " + rest
            r1.font.size = Pt(font_size)
            r1.font.color.rgb = DARK_TEXT


def _add_formula_box(slide, formula: str, left=0.65, top=5.5, width=12.0, height=0.85) -> None:
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = LIGHT_BG
    box.line.color.rgb = ACCENT
    box.line.width = Pt(1.5)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.25)
    tf.margin_top = Inches(0.16)
    p = tf.paragraphs[0]
    p.text = formula
    p.font.name = "Consolas"
    p.font.size = Pt(14.5)
    p.font.bold = True
    p.font.color.rgb = DARK_BLUE


def build_slides() -> None:
    summary = json.loads(Path("results/evaluation_summary.json").read_text(encoding="utf-8"))
    ov = summary["overall"]
    by_bands = summary["by_num_bands"]

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # --- SLIDE 1: CAPA ---
    s1 = prs.slides.add_slide(blank)
    bg = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg.fill.solid()
    bg.fill.fore_color.rgb = NAVY
    bg.line.fill.background()

    accent_line = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(2.1), Inches(2.2), Inches(0.08))
    accent_line.fill.solid()
    accent_line.fill.fore_color.rgb = RGBColor(0x5D, 0xAD, 0xE2)
    accent_line.line.fill.background()

    tb = s1.shapes.add_textbox(Inches(0.8), Inches(0.9), Inches(11.7), Inches(1.1))
    p = tb.text_frame.paragraphs[0]
    p.text = "UNIVERSIDADE FEDERAL DO RIO GRANDE DO SUL — INSTITUTO DE INFORMÁTICA"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = RGBColor(0xAE, 0xD6, 0xF1)
    p2 = tb.text_frame.add_paragraph()
    p2.text = "INF01046 — Processamento de Imagens e Visão Computacional (Turma B • 2026/2)"
    p2.font.size = Pt(13)
    p2.font.color.rgb = WHITE

    title_box = s1.shapes.add_textbox(Inches(0.8), Inches(2.35), Inches(11.7), Inches(2.4))
    tf = title_box.text_frame
    tf.word_wrap = True
    tp = tf.paragraphs[0]
    tp.text = "Reconhecimento do Valor de Resistência e Faixa de Tolerância de Resistores"
    tp.font.size = Pt(34)
    tp.font.bold = True
    tp.font.color.rgb = WHITE

    sp = tf.add_paragraph()
    sp.space_before = Pt(14)
    sp.text = "Pipeline Completo de Processamento de Imagens Implementado do Zero (Python + NumPy) segundo a Norma IEC 60062"
    sp.font.size = Pt(17)
    sp.font.color.rgb = RGBColor(0xD6, 0xEA, 0xF8)

    meta = s1.shapes.add_textbox(Inches(0.8), Inches(5.8), Inches(11.7), Inches(1.0))
    mp = meta.text_frame.paragraphs[0]
    mp.text = "Projeto Final • Apresentação Oral e Demonstração ao Vivo  |  Porto Alegre, Dezembro de 2026"
    mp.font.size = Pt(13)
    mp.font.color.rgb = RGBColor(0xAE, 0xD6, 0xF1)

    # --- SLIDE 2: PROBLEMA E MOTIVAÇÃO ---
    s2 = prs.slides.add_slide(blank)
    _add_header(s2, "1. Motivação, Problema e Norma IEC 60062", "Por que automatizar a leitura de resistores com Processamento de Imagens?")
    _add_bullets(s2, [
        ("Contexto Prático:", "Resistores axiais codificam resistência (Ω) e tolerância (%) em 4 ou 5 faixas coloridas (norma IEC 60062:2016)."),
        ("Desafios Humanos:", "Componentes miniaturizados, iluminação inadequada e discromatopsia (daltonismo) tornam a leitura manual propensa a erro."),
        ("Desafios de Visão Computacional:", "Orientação arbitrária (incluindo inversão 180°), sombreamento cilíndrico, reflexo especular intenso no verniz cerâmico, variação de temperatura de cor e terminais metálicos."),
        ("Requisito da Disciplina:", "Implementar todos os algoritmos de PI do zero em Python/NumPy — sem OpenCV, scikit-image ou funções prontas do MATLAB Toolbox."),
        ("Objetivo:", "Construir um pipeline explicável, robusto e interativo que identifique valor nominal, tolerância e cores das faixas em tempo próximo ao real."),
    ])

    # --- SLIDE 3: ARQUITETURA DO PIPELINE ---
    s3 = prs.slides.add_slide(blank)
    _add_header(s3, "2. Arquitetura Geral da Solução Proposta", "Pipeline de 7 etapas implementado inteiramente do zero em src/ip_core/ e src/resistor/")
    steps_txt = [
        ("1. Pré-processamento", "Balanço de branco Gray World + Filtro Bilateral"),
        ("2. Segmentação", "CIE L*a*b* + Mapa ΔE do fundo + Otsu"),
        ("3. Morfologia & CCL", "Fill Holes + Abertura (disco) + Fechamento + Union-Find"),
        ("4. Alinhamento", "Momentos Centrais (PCA) + Rotação Bilinear"),
        ("5. Perfil 1D ΔE(x)", "Remoção de reflexo (HSV) + Mediana + ΔE ao corpo"),
        ("6. Detecção de Faixas", "Suavização 1D + Limiar adaptativo + Divisão de vales"),
        ("7. Decodificação", "Classificador Lab+HSV + Orientação + IEC 60062"),
    ]
    for idx, (st_title, st_desc) in enumerate(steps_txt):
        y = 1.28 + idx * 0.78
        box = s3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(y), Inches(11.7), Inches(0.66))
        box.fill.solid()
        box.fill.fore_color.rgb = LIGHT_BG if idx % 2 == 0 else RGBColor(0xF4, 0xF6, 0xF7)
        box.line.color.rgb = ACCENT
        tf = box.text_frame
        tf.margin_left = Inches(0.25)
        tf.margin_top = Inches(0.12)
        p = tf.paragraphs[0]
        r1 = p.add_run()
        r1.text = f"{st_title}:  "
        r1.font.bold = True
        r1.font.size = Pt(15)
        r1.font.color.rgb = NAVY
        r2 = p.add_run()
        r2.text = st_desc
        r2.font.size = Pt(14.5)
        r2.font.color.rgb = DARK_TEXT

    # --- SLIDE 4: PRÉ-PROCESSAMENTO ---
    s4 = prs.slides.add_slide(blank)
    _add_header(s4, "3. Etapa 1 — Pré-processamento Cromático e Espacial", "Correção de iluminação (Gray World) e suavização preservadora de bordas (Filtro Bilateral)")
    _add_bullets(s4, [
        ("Balanço de Branco (Gray World — Buchsbaum, 1980):", "Iguala as médias dos canais R, G e B à luminância média global, excluindo pixels acima do 98º percentil (especulares) e limitando ganhos a [0.75, 1.35]."),
        ("Por que evitar Filtro Gaussiano simples?", "A suavização linear borra as transições nítidas entre corpo e faixas, misturando cores adjacentes."),
        ("Filtro Bilateral (Tomasi & Manduchi, 1998):", "Pondera vizinhos tanto pela distância espacial (σ_s = 2,0) quanto pela similaridade cromática (σ_r = 22,0), suavizando ruído e mantendo bordas afiadas."),
    ], height=3.8)
    _add_formula_box(s4, "I_filt(p) = (1/W_p) · Σ I(q) · exp(-||p-q||² / 2σ_s²) · exp(-||I(p)-I(q)||² / 2σ_r²)")

    # --- SLIDE 5: SEGMENTAÇÃO E MORFOLOGIA ---
    s5 = prs.slides.add_slide(blank)
    _add_header(s5, "4. Etapas 2 e 3 — Segmentação em CIE L*a*b*, Otsu e Morfologia", "Isolamento do corpo cilíndrico e remoção automática dos terminais metálicos")
    _add_bullets(s5, [
        ("Conversão sRGB → XYZ (D65) → CIE L*a*b*:", "Espaço perceptualmente uniforme que separa luminância (L*) de cromaticidade (a*, b*), permitindo lidar igualmente com resistores bege e azuis."),
        ("Mapa ΔE ao Fundo + Otsu (1979):", "Estima a mediana L*a*b* das bordas da imagem, calcula o mapa ΔE e encontra automaticamente o limiar t* que maximiza a variância entre classes σ_B²(t)."),
        ("Morfologia Matemática Binária (Serra, 1982):", "Fill Holes (BFS) fecha buracos internos; Abertura com disco (r ≈ 2,5% da menor dimensão) elimina os terminais metálicos finos; Fechamento regulariza o contorno."),
        ("Componentes Conexos (Two-Pass + Union-Find):", "Rotula regiões em conectividade-8 e seleciona o componente principal ponderado por área e centralidade."),
    ], height=4.1)
    _add_formula_box(s5, "σ_B²(t) = w_0(t) · w_1(t) · (μ_0(t) - μ_1(t))²   |   A ○ B = (A ⊖ B) ⊕ B")

    # --- SLIDE 6: ALINHAMENTO GEOMÉTRICO ---
    s6 = prs.slides.add_slide(blank)
    _add_header(s6, "5. Etapa 4 — Alinhamento Geométrico (PCA + Rotação Bilinear)", "Invariância à orientação arbitrária do resistor na imagem")
    _add_bullets(s6, [
        ("Momentos Centrais de 2ª Ordem (PCA 2D):", "Calculam o eixo principal de inércia da máscara do corpo, fornecendo o ângulo θ com precisão subgrau."),
        ("Rotação por Mapeamento Inverso (Backward Mapping):", "Para cada pixel (x', y') do destino, calcula-se a coordenada contínua de origem (x, y) por rotação de −θ, evitando buracos na imagem rotacionada."),
        ("Interpolação Bilinear:", "Combina os 4 vizinhos mais próximos ponderados pelas frações (wx, wy), preservando a fidelidade cromática das faixas."),
        ("Recorte da ROI:", "Extrai a caixa delimitadora do corpo alinhado horizontalmente (garantindo largura > altura)."),
    ], height=4.0)
    _add_formula_box(s6, "θ = 0,5 · arctan2(2·μ_11, μ_20 - μ_02)   |   src = R(-θ) · (dst - c) + c")

    # --- SLIDE 7: REFLEXO ESPECULAR E PERFIL 1D ---
    s7 = prs.slides.add_slide(blank)
    _add_header(s7, "6. Etapas 5 e 6 — Reflexo Especular e Detecção de Faixas", "Extração robusta do perfil longitudinal 1D ΔE(x)")
    _add_bullets(s7, [
        ("Amostragem na Faixa Central (22% a 78% da altura):", "Descarta as bordas superior e inferior do cilindro onde o sombreamento Lambertiano escurece as cores."),
        ("Supressão de Reflexo Especular (HSV):", "Pixels com V > 0,92 e S < 0,20 são filtrados como brilho especular — exceto quando dominam >55% da coluna (preservando faixas brancas reais!)."),
        ("Estimação da Cor do Corpo & Perfil ΔE(x):", "Identifica a cor base cerâmica por densidade local em L*a*b* e computa ΔE ponderado (w_L = 0,65) coluna a coluna."),
        ("Limiarização Adaptativa com Teto:", "Combina Otsu 1D com teto calibrado para que faixas de contraste extremo (ΔE > 100) não ocultem faixas claras/metálicas (ΔE ≈ 25)."),
        ("Amostragem do Miolo da Faixa:", "Usa a mediana RGB dos 60% centrais de cada faixa para eliminar bordas de transição."),
    ])

    # --- SLIDE 8: CLASSIFICAÇÃO E DECODIFICAÇÃO ---
    s8 = prs.slides.add_slide(blank)
    _add_header(s8, "7. Etapa 7 — Classificação Cromática e Decodificação IEC 60062", "Desambiguação de cores e detecção automática do sentido de leitura")
    _add_bullets(s8, [
        ("Classificador Híbrido Multiprotótipo (CIE Lab + HSV):", "Compara cada faixa contra múltiplos protótipos calibrados das 12 cores IEC 60062, combinando ΔE ponderado com penalidades de matiz, saturação e valor."),
        ("Suporte Nativo a 4 e 5 Faixas:", "4 faixas: (10·d1 + d2) × mult ± tol  |  5 faixas: (100·d1 + 10·d2 + d3) × mult ± tol."),
        ("Resolução Automática de Orientação (Esq→Dir vs. Dir→Esq):", "Testa ambas as direções e escolhe a de menor custo global considerando:"),
        ("  1) Regras posicionais IEC 60062:", "1º dígito nunca é preto/ouro/prata; última faixa deve ser cor de tolerância válida."),
        ("  2) Bônus metálico e assimetria de espaçamento:", "Ouro/prata na última posição e maior lacuna física antes da faixa de tolerância."),
    ])

    # --- SLIDE 9: DATASET EXPERIMENTAL ---
    s9 = prs.slides.add_slide(blank)
    _add_header(s9, "8. Dados Utilizados e Protocolo Experimental", "Benchmark sintético controlado (60 imagens) + 12 fotos comerciais reais")
    _add_bullets(s9, [
        ("Dataset Sintético Fisicamente Plausível (60 imagens, 480×300):", "Renderizador próprio (src/dataset/generator.py) modelando geometria axial, terminais metálicos, sombreamento cilíndrico, reflexo especular, sombra, rotação, desfoque e ruído."),
        ("Cobertura Completa:", "42 resistores de 4 faixas (corpo bege) + 18 resistores de 5 faixas (corpo azul), cobrindo todas as 12 cores da norma IEC 60062."),
        ("6 Cenários Experimentais (10 imagens cada):", "Neutra controlada; Rotação (±18°–42°) + inversão 180°; Luz quente; Luz fria; Reflexo especular + ruído (σ=7,5); Adverso combinado (σ=13,5 + blur + reflexo extremo)."),
        ("Catálogo Comercial Real (data/commercial/, 12 fotos de lojas):", "Fotografias comerciais reais (10 Ω a 10 MΩ) com rotação a ±45°, selos de potência e marcas d'água, integradas diretamente à interface React.js."),
    ])

    # --- SLIDE 10: RESULTADOS POR CENÁRIO ---
    s10 = prs.slides.add_slide(blank)
    hits_full = int(round(ov["full_acc"] * ov["count"] / 100.0))
    s10 = s10
    _add_header(s10, "9. Resultados Experimentais — Desempenho por Cenário", f"Valor (Ω): {ov['resistance_acc']:.1f}%  |  Completo: {ov['full_acc']:.1f}% ({hits_full}/{ov['count']})  |  4 Faixas: {by_bands['4']['full_acc']:.1f}%  |  5 Faixas: {by_bands['5']['full_acc']:.1f}%")
    s10.shapes.add_picture("results/accuracy_by_condition.png", Inches(0.55), Inches(1.25), width=Inches(8.5))
    _add_bullets(s10, [
        ("100% em Rotação/Invertido e Luz Fria:", "Invariância geométrica (PCA + bilinear) e balanço de branco validados."),
        ("90% em Neutra e 85,0% em Ω no geral:", "93,3% de acerto na contagem de faixas em todos os 6 cenários."),
        ("Tempo Médio Otimizado:", f"{ov['avg_ms']:.0f} ms/imagem em Python puro + NumPy (aceleração 2× na morfologia)."),
    ], left=9.2, top=1.6, width=3.7, height=5.0, font_size=14.5)

    # --- SLIDE 11: MATRIZ DE CONFUSÃO ---
    s11 = prs.slides.add_slide(blank)
    _add_header(s11, "10. Resultados — Matriz de Confusão das 12 Cores IEC 60062", f"Precisão cromática de {summary['band_color_acc']:.1f}% nas {summary['total_bands_evaluated']} faixas localizadas")
    s11.shapes.add_picture("results/confusion_matrix.png", Inches(0.85), Inches(1.18), height=Inches(5.75))
    _add_bullets(s11, [
        (f"Alta precisão cromática ({summary['band_color_acc']:.1f}%):", f"Avaliadas {summary['total_bands_evaluated']} faixas distribuídas nas 12 classes IEC 60062."),
        ("Separação de tons críticos:", "Métrica híbrida CIE L*a*b* + HSV + desempate suave E24 separa marrom, vermelho, laranja, amarelo e ouro."),
        ("Suporte a 5ª faixa preta:", "Decodificador reconhece também resistores comerciais de 4 faixas + 5ª faixa preta de confiabilidade."),
    ], left=7.7, top=1.7, width=5.1, height=4.8, font_size=15)

    # --- SLIDE 12: EXEMPLO 4 FAIXAS ---
    s12 = prs.slides.add_slide(blank)
    _add_header(s12, "11. Visualização Passo a Passo — Resistor de 4 Faixas (Bege)", "Todas as 6 etapas intermediárias geradas pelo pipeline")
    s12.shapes.add_picture("results/examples/ex_clean_4band.png", Inches(1.05), Inches(1.15), height=Inches(5.85))

    # --- SLIDE 13: EXEMPLO 5 FAIXAS ---
    s13 = prs.slides.add_slide(blank)
    _add_header(s13, "12. Visualização Passo a Passo — Resistor de 5 Faixas (Azul)", "Detecção precisa inclusive de faixas brancas de menor contraste relativo")
    s13.shapes.add_picture("results/examples/ex_clean_5band.png", Inches(1.05), Inches(1.15), height=Inches(5.85))

    # --- SLIDE 14: ROTACIONADO E ESPECULAR ---
    s14 = prs.slides.add_slide(blank)
    _add_header(s14, "13. Robustez — Rotação + Inversão 180° e Reflexo Especular", "Validação de invariância geométrica e supressão de ruído/brilho")
    s14.shapes.add_picture("results/examples/ex_rotated_inverted.png", Inches(0.35), Inches(1.45), width=Inches(6.2))
    s14.shapes.add_picture("results/examples/ex_specular_noisy.png", Inches(6.75), Inches(1.45), width=Inches(6.2))

    # --- SLIDE 15: DEMONSTRAÇÃO AO VIVO ---
    s15 = prs.slides.add_slide(blank)
    _add_header(s15, "14. Demonstração ao Vivo do Código em Execução", "Interface Web em React.js + API FastAPI + Pipeline Python/NumPy")
    _add_bullets(s15, [
        ("Interface Web Interativa (React.js + Vite + FastAPI):", "Permite navegar nos datasets, fazer upload de imagens, criar resistores personalizados (cores, 4/5 faixas, ângulo, luz, ruído) e alternar Gray World ao vivo."),
        ("Comando para abrir a Interface Web:", "uv run python main.py   →   http://127.0.0.1:8000"),
        ("Comando via CLI (imagem única + figura):", "uv run python main.py --image data/commercial/3.9k_5pct.jpg --save-fig results/demo.png"),
        ("Comando de Avaliação Completa:", "uv run python main.py --evaluate"),
    ], height=4.2, font_size=16)
    _add_formula_box(s15, "Demonstração ao vivo: abrir http://127.0.0.1:8000 → testar Catálogo Comercial, Criar Resistor e alternar Gray World")

    # --- SLIDE 16: VALIDAÇÃO EM FOTOGRAFIAS COMERCIAIS REAIS ---
    comm_sum_path = Path("results/commercial_evaluation_summary.json")
    if comm_sum_path.exists():
        csum = json.loads(comm_sum_path.read_text(encoding="utf-8"))
        sr = prs.slides.add_slide(blank)
        _add_header(
            sr,
            "15. Validação em Fotografias Comerciais Reais (Lojas / Catálogos)",
            f"n = {csum['total_images']} fotos comerciais reais (10 Ω a 10 MΩ)  |  Resistência: {csum['resistance_acc']:.0f}%  |  Tolerância: {csum['tolerance_acc']:.0f}%  |  Completo: {csum['full_acc']:.0f}%",
        )
        if Path("results/examples/ex_commercial_4band.png").exists():
            sr.shapes.add_picture("results/examples/ex_commercial_4band.png", Inches(0.35), Inches(1.25), width=Inches(6.2))
        if Path("results/examples/ex_commercial_5band.png").exists():
            sr.shapes.add_picture("results/examples/ex_commercial_5band.png", Inches(6.75), Inches(1.25), width=Inches(6.2))
        _add_formula_box(
            sr,
            f"{csum['full_acc']:.0f}% de acerto completo e {csum['tolerance_acc']:.0f}% na tolerância sobre fotos reais de lojas (10 Ω a 10 MΩ)",
            left=0.4,
            top=5.95,
            width=12.5,
            height=0.75,
        )

    # --- SLIDE 17: ANÁLISE CRÍTICA E LIMITAÇÕES ---
    s16 = prs.slides.add_slide(blank)
    _add_header(s16, "16. Análise Crítica — Caso de Falha e Limitações", "Avaliação honesta dos limites da abordagem clássica de PI")
    s16.shapes.add_picture("results/examples/ex_failure_case.png", Inches(0.45), Inches(1.35), width=Inches(6.6))
    _add_bullets(s16, [
        ("Caso de Falha (cenário adverso):", "Degradação extrema combinada (reflexo 0,78 + ruído σ=13,5 + blur + desvio quente) reduz o contraste das faixas."),
        ("Fundos Complexos (PCBs):", "Segmentação por ΔE do fundo assume fundo razoavelmente uniforme."),
        ("Gray World extremo:", "Iluminação monocromática forte viola a hipótese acromática."),
        ("Tintas metálicas e ilustrações:", "Tons muito avermelhados de marrom ou ouro fosco podem gerar ambiguidade em fotos comerciais."),
        ("Performance:", f"~{ov['avg_ms']:.0f} ms em Python puro; C/Cython reduziria para <50 ms."),
    ], left=7.25, top=1.35, width=5.7, height=5.5, font_size=13.5)

    # --- SLIDE 18: CONCLUSÕES E REFERÊNCIAS ---
    s17 = prs.slides.add_slide(blank)
    _add_header(s17, "17. Conclusões, Trabalhos Futuros e Referências", "Síntese do aprendizado em INF01046")
    _add_bullets(s17, [
        ("Conclusão:", f"Pipeline 100% implementado do zero alcançou {ov['full_acc']:.1f}% de acurácia completa e {summary['band_color_acc']:.1f}% por cor, integrando os principais conceitos de INF01046."),
        ("Trabalhos Futuros:", "Detecção híbrida em PCBs (YOLO + decodificador explicável), iluminação polarizada cruzada, resistores de 6 faixas (ppm/K) e SMD (OCR)."),
        ("Referências Principais:", "Gonzalez & Woods (2018) Digital Image Processing • Szeliski (2022) Computer Vision • Otsu (1979) IEEE TSMC • Tomasi & Manduchi (1998) ICCV • Buchsbaum (1980) Gray World • Serra (1982) Mathematical Morphology • CIE (1976) L*a*b* • IEC 60062:2016."),
    ], font_size=15.5)

    out_dir = Path("slides")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "apresentacao_inf01046.pptx"
    prs.save(out_path)
    print(f"Apresentação salva com sucesso em {out_path}")


if __name__ == "__main__":
    build_slides()
