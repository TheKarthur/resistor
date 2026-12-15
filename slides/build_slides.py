"""
Gera a apresentação enxuta, visual e fácil de explicar em PowerPoint (16:9, 12 slides)
para a defesa oral do Projeto Final de INF01046 (UFRGS - 2026/2).
"""

import json
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt


NAVY = RGBColor(0x1B, 0x4F, 0x72)
DARK_BLUE = RGBColor(0x15, 0x43, 0x60)
ACCENT = RGBColor(0x2E, 0x86, 0xC1)
GREEN = RGBColor(0x1E, 0x84, 0x49)
DARK_TEXT = RGBColor(0x1C, 0x28, 0x33)
MUTED = RGBColor(0x56, 0x65, 0x73)
LIGHT_BG = RGBColor(0xEB, 0xF5, 0xFB)
GREEN_BG = RGBColor(0xEA, 0xFA, 0xF1)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def _add_header(slide, title: str, subtitle: str = "", slide_num: int = 0, total: int = 12) -> None:
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.05))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    tf = bar.text_frame
    tf.margin_left = Inches(0.55)
    tf.margin_top = Inches(0.15)
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = WHITE

    if subtitle:
        p2 = tf.add_paragraph()
        p2.text = subtitle
        p2.font.size = Pt(13)
        p2.font.color.rgb = RGBColor(0xD6, 0xEA, 0xF8)

    foot = slide.shapes.add_textbox(Inches(0.55), Inches(7.1), Inches(11.0), Inches(0.3))
    fp = foot.text_frame.paragraphs[0]
    fp.text = "INF01046 — Processamento de Imagens e Visão Computacional (UFRGS • 2026/2)"
    fp.font.size = Pt(9.5)
    fp.font.color.rgb = MUTED

    if slide_num > 0:
        nb = slide.shapes.add_textbox(Inches(12.0), Inches(7.1), Inches(0.9), Inches(0.3))
        np_p = nb.text_frame.paragraphs[0]
        np_p.text = f"{slide_num} / {total}"
        np_p.font.size = Pt(9.5)
        np_p.font.bold = True
        np_p.font.color.rgb = NAVY


def _add_bullets(slide, items: list[tuple[str, str]], left=0.65, top=1.35, width=12.0, height=4.2, font_size=17, space_after=14) -> None:
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    for i, (bold_prefix, rest) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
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


def _add_highlight_box(slide, title: str, body: str, left=0.65, top=5.35, width=12.0, height=1.35, bg=LIGHT_BG, border=ACCENT, mono=False) -> None:
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = bg
    box.line.color.rgb = border
    box.line.width = Pt(1.5)

    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.28)
    tf.margin_right = Inches(0.28)
    tf.margin_top = Inches(0.16)

    p0 = tf.paragraphs[0]
    p0.text = title
    p0.font.size = Pt(13)
    p0.font.bold = True
    p0.font.color.rgb = DARK_BLUE
    p0.space_after = Pt(6)

    p1 = tf.add_paragraph()
    p1.text = body
    p1.font.size = Pt(15 if mono else 14.5)
    p1.font.bold = mono
    if mono:
        p1.font.name = "Consolas"
    p1.font.color.rgb = DARK_BLUE if mono else DARK_TEXT


def build_slides() -> None:
    summary = json.loads(Path("results/evaluation_summary.json").read_text(encoding="utf-8"))
    comm_path = Path("results/commercial_evaluation_summary.json")
    csum = json.loads(comm_path.read_text(encoding="utf-8")) if comm_path.exists() else None
    ov = summary["overall"]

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

    logo_path = Path("report/ufrgs_logo.png")
    if logo_path.exists():
        logo_bg = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(10.85), Inches(0.55), Inches(1.85), Inches(1.55))
        logo_bg.fill.solid()
        logo_bg.fill.fore_color.rgb = WHITE
        logo_bg.line.fill.background()
        s1.shapes.add_picture(str(logo_path), Inches(11.02), Inches(0.68), width=Inches(1.5))

    accent_line = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.95), Inches(2.4), Inches(0.07))
    accent_line.fill.solid()
    accent_line.fill.fore_color.rgb = RGBColor(0x5D, 0xAD, 0xE2)
    accent_line.line.fill.background()

    tb = s1.shapes.add_textbox(Inches(0.8), Inches(0.75), Inches(9.8), Inches(1.05))
    p = tb.text_frame.paragraphs[0]
    p.text = "UNIVERSIDADE FEDERAL DO RIO GRANDE DO SUL — INSTITUTO DE INFORMÁTICA"
    p.font.size = Pt(13.5)
    p.font.bold = True
    p.font.color.rgb = RGBColor(0xAE, 0xD6, 0xF1)
    p2 = tb.text_frame.add_paragraph()
    p2.text = "INF01046 — Processamento de Imagens e Visão Computacional (Turma B • 2026/2)"
    p2.font.size = Pt(12.5)
    p2.font.color.rgb = WHITE

    title_box = s1.shapes.add_textbox(Inches(0.8), Inches(2.15), Inches(11.7), Inches(2.15))
    tf = title_box.text_frame
    tf.word_wrap = True
    tp = tf.paragraphs[0]
    tp.text = "Reconhecimento do Valor de Resistência e Faixa de Tolerância de Resistores"
    tp.font.size = Pt(32)
    tp.font.bold = True
    tp.font.color.rgb = WHITE

    sp = tf.add_paragraph()
    sp.space_before = Pt(10)
    sp.text = "Algoritmos de Processamento de Imagens Implementados do Zero (Python/NumPy) + Interface React.js"
    sp.font.size = Pt(15.5)
    sp.font.color.rgb = RGBColor(0xD6, 0xEA, 0xF8)

    authors_box = s1.shapes.add_textbox(Inches(0.8), Inches(4.65), Inches(11.7), Inches(1.55))
    atf = authors_box.text_frame
    for i, a_txt in enumerate([
        "Arthur Rodrigues Padilha — 00590333",
        "Bernardo Lansing — 00329928",
        "Esthevan Ferretti da Silva — 00585310",
        "Maria Eduarda Louzada — 00342724",
    ]):
        ap = atf.paragraphs[0] if i == 0 else atf.add_paragraph()
        ap.text = a_txt
        ap.font.size = Pt(14)
        ap.font.bold = True
        ap.font.color.rgb = WHITE
        ap.space_after = Pt(2)

    meta = s1.shapes.add_textbox(Inches(0.8), Inches(6.45), Inches(11.7), Inches(0.65))
    mp = meta.text_frame.paragraphs[0]
    mp.text = "Professor Jacob Scharcanski  |  Projeto Final  |  Porto Alegre, Dezembro de 2026"
    mp.font.size = Pt(12.5)
    mp.font.color.rgb = RGBColor(0xAE, 0xD6, 0xF1)

    # --- SLIDE 2: PROBLEMA E NORMA IEC 60062 ---
    s2 = prs.slides.add_slide(blank)
    _add_header(s2, "1. O Problema e a Norma IEC 60062", "Por que automatizar a leitura de resistores?", slide_num=2)
    _add_bullets(s2, [
        ("Motivação:", "Ler faixas coloridas manualmente em resistores pequenos é lento, sujeito a erro humano e inacessível a pessoas com daltonismo."),
        ("Principais desafios:", "Inclinação arbitrária, leitura invertida (180°), brilho/reflexo no verniz, variações de luz e terminais metálicos."),
        ("Implementação própria:", "Todos os algoritmos de PI foram programados do zero em Python + NumPy (sem OpenCV ou MATLAB Toolbox)."),
    ], height=3.6, font_size=17)
    _add_highlight_box(
        s2,
        "Norma IEC 60062:2016 (4 e 5 faixas)",
        "4 faixas:  R = (10·d₁ + d₂) × 10^m  ± tol     |     5 faixas:  R = (100·d₁ + 10·d₂ + d₃) × 10^m  ± tol",
        top=5.2, height=1.35, mono=True,
    )

    # --- SLIDE 3: VISÃO GERAL EM 5 BLOCOS ---
    s3 = prs.slides.add_slide(blank)
    _add_header(s3, "2. Visão Geral do Pipeline", "Da imagem RGB bruta até o valor em Ohms e a tolerância", slide_num=3)
    blocks = [
        ("1. Pré-processamento", "Corrige iluminação (Gray World) e reduz ruído preservando bordas (Filtro Bilateral)."),
        ("2. Segmentação do Corpo", "Usa CIE L*a*b* + Otsu para separar do fundo e Morfologia + Union-Find para apagar os fios."),
        ("3. Alinhamento Geométrico", "Calcula a inclinação do resistor (PCA 2D) e rotaciona na horizontal (Interpolação Bilinear)."),
        ("4. Localização das Faixas", "Remove brilho especular (HSV) e encontra os picos das faixas no perfil 1D ΔE(x)."),
        ("5. Classificação e Decodificação", "Identifica as cores (Lab + HSV), descobre o sentido (Esq↔Dir) e aplica a norma IEC 60062."),
    ]
    for idx, (b_title, b_desc) in enumerate(blocks):
        y = 1.32 + idx * 1.12
        box = s3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.75), Inches(y), Inches(11.8), Inches(0.92))
        box.fill.solid()
        box.fill.fore_color.rgb = LIGHT_BG if idx % 2 == 0 else RGBColor(0xF4, 0xF6, 0xF7)
        box.line.color.rgb = ACCENT
        tf = box.text_frame
        tf.word_wrap = True
        tf.margin_left = Inches(0.28)
        tf.margin_top = Inches(0.16)
        p = tf.paragraphs[0]
        r1 = p.add_run()
        r1.text = f"{b_title}:  "
        r1.font.bold = True
        r1.font.size = Pt(16.5)
        r1.font.color.rgb = NAVY
        r2 = p.add_run()
        r2.text = b_desc
        r2.font.size = Pt(15.5)
        r2.font.color.rgb = DARK_TEXT

    # --- SLIDE 4: PRÉ-PROCESSAMENTO ---
    s4 = prs.slides.add_slide(blank)
    _add_header(s4, "3. Pré-processamento: Gray World e Filtro Bilateral", "Corrigindo cor da luz e ruído sem borrar as faixas", slide_num=4)
    _add_bullets(s4, [
        ("Balanço de Branco Gray World (Buchsbaum, 1980):", "Assume que a cor média da cena é neutra e ajusta o ganho de R, G e B para compensar luz quente (amarelada) ou fria (azulada)."),
        ("Proteção contra fundos coloridos:", "Se a cena for muito saturada (ex.: mesa de madeira), o algoritmo é desativado automaticamente."),
        ("Filtro Bilateral (Tomasi & Manduchi, 1998):", "Diferente do filtro Gaussiano comum, pondera vizinhos pela distância espacial E pela diferença de cor — suaviza ruído sem borrar as bordas nítidas das faixas."),
    ], height=3.8, font_size=16.5)
    _add_highlight_box(
        s4,
        "Ideia matemática (Gray World + Bilateral)",
        "Ganho: g_c = μ_cinza / μ_c     |     Bilateral: peso(p, q) = G_espacial(||p − q||) · G_cor(||I(p) − I(q)||)",
        top=5.25, height=1.35, mono=True,
    )

    # --- SLIDE 5: SEGMENTAÇÃO DO CORPO ---
    s5 = prs.slides.add_slide(blank)
    _add_header(s5, "4. Segmentação: CIE L*a*b*, Otsu e Morfologia", "Isolando o corpo do resistor e removendo os terminais metálicos", slide_num=5)
    _add_bullets(s5, [
        ("Por que CIE L*a*b* (ISO/CIE 11664-4)?", "Separa luminosidade (L*) de cor (a*, b*) e mede distância perceptual ΔE com peso menor em L*, reduzindo efeito de sombras."),
        ("Limiarização de Otsu (1979):", "Encontra automaticamente o limiar no histograma de ΔE maximizando a separação entre fundo e resistor."),
        ("Morfologia Binária (Serra, 1982):", "Fill Holes fecha buracos internos e a Abertura (erosão seguida de dilatação com disco) apaga os fios finos preservando o corpo."),
        ("Componentes Conexos (Union-Find):", "Seleciona apenas o corpo principal (maior área alongada e centralizada), ignorando selos ou ruídos no fundo."),
    ], height=4.1, font_size=16)
    _add_highlight_box(
        s5,
        "Equações centrais",
        "Otsu: max σ_B²(t) = w₀·w₁·(μ₀ − μ₁)²     |     Abertura Morfológica: A ○ B = (A ⊖ B) ⊕ B",
        top=5.45, height=1.25, mono=True,
    )

    # --- SLIDE 6: ALINHAMENTO GEOMÉTRICO ---
    s6 = prs.slides.add_slide(blank)
    _add_header(s6, "5. Alinhamento Geométrico: PCA 2D e Rotação Bilinear", "Deixando qualquer resistor inclinado perfeitamente na horizontal", slide_num=6)
    _add_bullets(s6, [
        ("Momentos Centrais de 2ª Ordem (Hu, 1962 / PCA 2D):", "Calculam a direção de maior alongamento (eixo principal) da máscara do resistor, fornecendo o ângulo θ diretamente."),
        ("Rotação por Mapeamento Inverso (Szeliski, 2022):", "Rotaciona em −θ buscando cada pixel de destino na imagem original (evita buracos) com interpolação bilinear dos 4 vizinhos."),
        ("Recorte limpo do corpo:", "Remove eventuais pontas de fios grossos usando o 92º percentil da altura do corpo, transformando a leitura em um sinal 1D horizontal."),
    ], height=3.8, font_size=16.5)
    _add_highlight_box(
        s6,
        "Ângulo do eixo principal (Momentos Centrais)",
        "θ = 0,5 · arctan2( 2·μ₁₁ , μ₂₀ − μ₀₂ )     onde μ_pq = média de (x − x̄)^p · (y − ȳ)^q",
        top=5.3, height=1.3, mono=True,
    )

    # --- SLIDE 7: LEITURA E DECODIFICAÇÃO DAS FAIXAS ---
    s7 = prs.slides.add_slide(blank)
    _add_header(s7, "6. Detecção das Faixas e Decodificação IEC 60062", "Do corpo alinhado ao valor nominal e tolerância", slide_num=7)
    _add_bullets(s7, [
        ("Supressão de reflexo especular (HSV — Shafer, 1985):", "Filtra pixels de brilho branco no verniz (V alto e S baixo) e usa a mediana vertical por coluna na região central do cilindro."),
        ("Perfil longitudinal 1D ΔE(x):", "Mede a diferença de cor de cada coluna para a cor base do corpo cerâmico — cada pico acima do limiar adaptativo marca uma faixa."),
        ("Classificação híbrida (Lab + HSV):", "Compara a cor mediana de cada faixa com os protótipos das 12 cores IEC 60062."),
        ("Sentido automático (Esq↔Dir):", "Testa os dois sentidos usando regras da norma, maior espaçamento antes da tolerância, série comercial E24 e suporte a 5ª faixa preta."),
    ], height=4.4, font_size=16)
    _add_highlight_box(
        s7,
        "Resumo prático",
        "Corpo 2D alinhado  →  Perfil 1D ΔE(x)  →  4 ou 5 faixas segmentadas  →  Valor em Ω + Tolerância (%)",
        top=5.55, height=1.15, bg=GREEN_BG, border=GREEN, mono=False,
    )

    # --- SLIDE 8: RESULTADOS QUANTITATIVOS (SINTÉTICO) ---
    s8 = prs.slides.add_slide(blank)
    _add_header(
        s8,
        "7. Resultados — Benchmark Sintético Controlado (60 imagens)",
        f"6 cenários (4 e 5 faixas)  |  Valor (Ω): {ov['resistance_acc']:.1f}%  |  Cores: {summary['band_color_acc']:.1f}%  |  Tempo médio: {ov['avg_ms']:.0f} ms",
        slide_num=8,
    )
    s8.shapes.add_picture("results/accuracy_by_condition.png", Inches(0.35), Inches(1.25), width=Inches(6.95))
    s8.shapes.add_picture("results/confusion_matrix.png", Inches(7.45), Inches(1.20), height=Inches(5.45))

    # --- SLIDE 9: EXEMPLOS PASSO A PASSO (SINTÉTICO) ---
    s9 = prs.slides.add_slide(blank)
    _add_header(s9, "8. Exemplos Passo a Passo no Pipeline", "4 faixas (bege) e resistor rotacionado + invertido em 180°", slide_num=9)
    s9.shapes.add_picture("results/examples/ex_clean_4band.png", Inches(0.35), Inches(1.42), width=Inches(6.2))
    s9.shapes.add_picture("results/examples/ex_rotated_inverted.png", Inches(6.75), Inches(1.42), width=Inches(6.2))

    # --- SLIDE 10: VALIDAÇÃO EM FOTOS COMERCIAIS REAIS ---
    s10 = prs.slides.add_slide(blank)
    if csum is not None:
        _add_header(
            s10,
            "9. Validação em Fotografias Comerciais Reais (12 lojas)",
            f"10 Ω a 10 MΩ  |  Acerto completo: {csum['full_acc']:.0f}% (9/12)  |  Tolerância: {csum['tolerance_acc']:.0f}% (12/12)",
            slide_num=10,
        )
    else:
        _add_header(s10, "9. Validação em Fotografias Comerciais Reais", "", slide_num=10)
    if Path("results/examples/ex_commercial_4band.png").exists():
        s10.shapes.add_picture("results/examples/ex_commercial_4band.png", Inches(0.35), Inches(1.25), width=Inches(6.2))
    if Path("results/examples/ex_commercial_5band.png").exists():
        s10.shapes.add_picture("results/examples/ex_commercial_5band.png", Inches(6.75), Inches(1.25), width=Inches(6.2))
    _add_highlight_box(
        s10,
        "Acertos exatos em fotos reais de lojas",
        "10 Ω, 100 Ω, 560 Ω, 1 kΩ, 1,5 kΩ, 3,9 kΩ, 27 kΩ, 3,3 MΩ e 10 MΩ (todos ±5%) — inclusive com selo de potência e marca d'água.",
        left=0.45, top=5.8, width=12.4, height=1.1, bg=GREEN_BG, border=GREEN,
    )

    # --- SLIDE 11: DEMONSTRAÇÃO AO VIVO ---
    s11 = prs.slides.add_slide(blank)
    _add_header(s11, "10. Demonstração ao Vivo (React.js + FastAPI)", "Executando o código em tempo real na interface web", slide_num=11)
    _add_bullets(s11, [
        ("Interface Web Interativa:", "Frontend em React.js conectado via API FastAPI ao pipeline Python/NumPy implementado do zero."),
        ("O que vamos testar ao vivo:", "1) Fotos comerciais reais (3,9 kΩ e 3,3 MΩ);  2) Upload livre de imagem;  3) Criar resistor personalizado (cores, rotação, luz quente, ruído);  4) Ligar/desligar Gray World;  5) Aba Métricas & Gráficos."),
        ("Comando de execução:", "uv run python main.py   →   http://127.0.0.1:8000"),
    ], height=3.8, font_size=17)
    _add_highlight_box(
        s11,
        "Repositório GitHub (reprodução completa pela equipe)",
        "https://github.com/TheKarthur/resistor.git",
        top=5.35, height=1.25, mono=True,
    )

    # --- SLIDE 12: LIMITAÇÕES, CONCLUSÕES E REFERÊNCIAS ---
    s12 = prs.slides.add_slide(blank)
    _add_header(s12, "11. Limitações, Conclusões e Referências", "Análise crítica honesta e síntese do trabalho", slide_num=12)
    s12.shapes.add_picture("results/examples/ex_failure_case.png", Inches(0.4), Inches(1.25), width=Inches(5.9))
    _add_bullets(s12, [
        ("Limitações:", "Assume 1 resistor sobre fundo relativamente uniforme (não detecta em PCBs lotadas); luz extrema + ruído forte degrada o perfil ΔE; tintas metálicas foscas podem gerar ambiguidade."),
        ("Conclusão:", f"Pipeline 100% do zero validado em ~{ov['avg_ms']:.0f} ms/img (94,2% por cor no sintético; 75% completo e 100% tolerância em fotos comerciais reais)."),
        ("Trabalhos futuros:", "Detector neural (YOLO) para PCBs + iluminação polarizada + 6 faixas e SMD."),
    ], left=6.5, top=1.25, width=6.4, height=3.8, font_size=14, space_after=10)
    _add_highlight_box(
        s12,
        "Referências Principais",
        "Gonzalez & Woods (2018) • Szeliski (2022) • Otsu (1979) • Tomasi & Manduchi (1998) • Buchsbaum (1980) • Serra (1982) • Hu (1962) • Shafer (1985) • ISO/CIE 11664-4:2019 • IEC 60062:2016 / 60063:2015",
        left=0.4, top=5.35, width=12.5, height=1.45,
    )

    out_dir = Path("slides")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "apresentacao_inf01046.pptx"
    prs.save(out_path)
    print(f"Apresentação enxuta ({len(prs.slides)} slides) salva com sucesso em {out_path}")


if __name__ == "__main__":
    build_slides()
