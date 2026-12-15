"""
Gera a apresentação de slides autoexplicável em PowerPoint (16:9, 21 slides)
para a defesa oral de até 40 minutos do Projeto Final de INF01046 (UFRGS - 2026/2).

Cada etapa matemática possui:
  - Origem teórica e referência bibliográfica explícita
  - Equação completa em destaque
  - Legenda detalhada de todas as variáveis e símbolos
  - Justificativa prática no reconhecimento de resistores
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
WARM_BG = RGBColor(0xFE, 0xF9, 0xE7)
WARM_BORDER = RGBColor(0xD4, 0xAC, 0x0D)
GREEN_BG = RGBColor(0xEA, 0xFA, 0xF1)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def _add_header(slide, title: str, subtitle: str = "", slide_num: int = 0, total: int = 21) -> None:
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.02))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    tf = bar.text_frame
    tf.margin_left = Inches(0.55)
    tf.margin_top = Inches(0.14)
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(22)
    p.font.bold = True
    p.font.color.rgb = WHITE

    if subtitle:
        p2 = tf.add_paragraph()
        p2.text = subtitle
        p2.font.size = Pt(12)
        p2.font.color.rgb = RGBColor(0xD6, 0xEA, 0xF8)

    foot = slide.shapes.add_textbox(Inches(0.5), Inches(7.12), Inches(11.3), Inches(0.28))
    fp = foot.text_frame.paragraphs[0]
    fp.text = "INF01046 — Processamento de Imagens e Visão Computacional (UFRGS • 2026/2)  |  Reconhecimento de Resistores"
    fp.font.size = Pt(9.2)
    fp.font.color.rgb = MUTED

    if slide_num > 0:
        num_box = slide.shapes.add_textbox(Inches(12.0), Inches(7.12), Inches(0.9), Inches(0.28))
        np_p = num_box.text_frame.paragraphs[0]
        np_p.text = f"{slide_num} / {total}"
        np_p.font.size = Pt(9.2)
        np_p.font.bold = True
        np_p.font.color.rgb = NAVY


def _add_bullets(slide, items: list[tuple[str, str]], left=0.6, top=1.25, width=12.1, height=5.5, font_size=14.5, space_after=8) -> None:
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


def _add_card(
    slide,
    card_title: str,
    lines: list[str],
    left: float,
    top: float,
    width: float,
    height: float,
    bg_color=LIGHT_BG,
    border_color=ACCENT,
    mono: bool = False,
    font_size: float = 12.5,
) -> None:
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = bg_color
    box.line.color.rgb = border_color
    box.line.width = Pt(1.4)

    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.22)
    tf.margin_right = Inches(0.22)
    tf.margin_top = Inches(0.12)

    p0 = tf.paragraphs[0]
    p0.text = card_title
    p0.font.size = Pt(12.5)
    p0.font.bold = True
    p0.font.color.rgb = DARK_BLUE
    p0.space_after = Pt(5)

    for line in lines:
        p = tf.add_paragraph()
        p.text = line
        p.space_after = Pt(4)
        p.font.size = Pt(font_size)
        p.font.color.rgb = DARK_TEXT
        if mono:
            p.font.name = "Consolas"
            p.font.bold = True
            p.font.color.rgb = DARK_BLUE


def _add_math_slide(
    prs: Presentation,
    blank,
    slide_num: int,
    title: str,
    subtitle: str,
    origin_text: str,
    equations: list[str],
    variables: list[str],
    why_text: list[str],
) -> None:
    """Layout padronizado e autoexplicável para slides com fundamentação matemática."""
    sl = prs.slides.add_slide(blank)
    _add_header(sl, title, subtitle, slide_num=slide_num)

    # 1. Origem teórica e referência (topo)
    _add_card(
        sl,
        "Origem Teórica e Referência Bibliográfica",
        [origin_text],
        left=0.55,
        top=1.18,
        width=12.23,
        height=1.12,
        bg_color=WARM_BG,
        border_color=WARM_BORDER,
        font_size=12.2,
    )

    # 2. Equação em destaque (meio)
    _add_card(
        sl,
        "Formulação Matemática",
        equations,
        left=0.55,
        top=2.42,
        width=12.23,
        height=1.52,
        bg_color=LIGHT_BG,
        border_color=ACCENT,
        mono=True,
        font_size=13.2,
    )

    # 3. Legenda das variáveis (baixo-esquerda)
    _add_card(
        sl,
        "Significado de Cada Variável / Símbolo",
        variables,
        left=0.55,
        top=4.08,
        width=6.35,
        height=2.88,
        bg_color=RGBColor(0xF8, 0xF9, 0xF9),
        border_color=RGBColor(0xBD, 0xC3, 0xC7),
        font_size=11.5,
    )

    # 4. Justificativa prática no problema (baixo-direita)
    _add_card(
        sl,
        "Papel no Reconhecimento de Resistores",
        why_text,
        left=7.08,
        top=4.08,
        width=5.70,
        height=2.88,
        bg_color=GREEN_BG,
        border_color=GREEN,
        font_size=11.8,
    )


def build_slides() -> None:
    summary = json.loads(Path("results/evaluation_summary.json").read_text(encoding="utf-8"))
    comm_path = Path("results/commercial_evaluation_summary.json")
    csum = json.loads(comm_path.read_text(encoding="utf-8")) if comm_path.exists() else None
    ov = summary["overall"]
    by_bands = summary["by_num_bands"]
    hits_full = int(round(ov["full_acc"] * ov["count"] / 100.0))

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
        # Cartão branco discreto no canto superior direito para a logo da UFRGS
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
    sp.text = "Pipeline Completo de Processamento de Imagens Implementado do Zero (Python + NumPy) + Interface React.js"
    sp.font.size = Pt(15.5)
    sp.font.color.rgb = RGBColor(0xD6, 0xEA, 0xF8)

    authors_box = s1.shapes.add_textbox(Inches(0.8), Inches(4.65), Inches(11.7), Inches(1.55))
    atf = authors_box.text_frame
    atf.word_wrap = True
    authors = [
        "Arthur Rodrigues Padilha — 00590333",
        "Bernardo Lansing — 00329928",
        "Esthevan Ferretti da Silva — 00585310",
        "Maria Eduarda Louzada — 00342724",
    ]
    for i, a_txt in enumerate(authors):
        ap = atf.paragraphs[0] if i == 0 else atf.add_paragraph()
        ap.text = a_txt
        ap.font.size = Pt(13.5)
        ap.font.bold = True
        ap.font.color.rgb = WHITE
        ap.space_after = Pt(2)

    meta = s1.shapes.add_textbox(Inches(0.8), Inches(6.45), Inches(11.7), Inches(0.65))
    mp = meta.text_frame.paragraphs[0]
    mp.text = "Professor Jacob Scharcanski  |  Projeto Final • Apresentação Oral  |  Porto Alegre, Dezembro de 2026"
    mp.font.size = Pt(12.5)
    mp.font.color.rgb = RGBColor(0xAE, 0xD6, 0xF1)

    # --- SLIDE 2: PROBLEMA E NORMA IEC 60062 ---
    s2 = prs.slides.add_slide(blank)
    _add_header(s2, "1. Problema, Motivação e Norma IEC 60062:2016", "Como o valor elétrico é codificado visualmente em resistores axiais", slide_num=2)
    _add_bullets(s2, [
        ("Motivação:", "Resistores axiais são pequenos, suscetíveis a erro humano sob má iluminação e inacessíveis a pessoas com discromatopsia (daltonismo)."),
        ("Desafios de Visão Computacional:", "Orientação arbitrária (incluindo inversão 180°), terminais metálicos, sombreamento cilíndrico, reflexo especular no verniz e desvios na temperatura de cor da iluminação."),
        ("Restrição da Disciplina (INF01046):", "Todos os algoritmos centrais de PI foram implementados do zero em Python + NumPy (sem OpenCV, scikit-image ou funções prontas do MATLAB Toolbox)."),
    ], top=1.2, height=2.55, font_size=14)
    _add_card(
        s2,
        "Equação da Norma Internacional IEC 60062:2016 (4 e 5 Faixas)",
        [
            "4 Faixas (filme de carbono):   R = (10 · d₁ + d₂) · 10^m   ± tol",
            "5 Faixas (filme metálico):     R = (100 · d₁ + 10 · d₂ + d₃) · 10^m   ± tol",
        ],
        left=0.6, top=3.82, width=12.1, height=1.32, bg_color=LIGHT_BG, border_color=ACCENT, mono=True, font_size=13.5,
    )
    _add_card(
        s2,
        "Significado das Variáveis na Norma IEC 60062",
        [
            "• d₁ ∈ {1..9} (1º dígito, nunca preto/ouro/prata);   d₂, d₃ ∈ {0..9} (Preto=0, Marrom=1, ..., Branco=9).",
            "• m ∈ {-2, -1, 0, ..., 9}: expoente multiplicador (Prata=10⁻², Ouro=10⁻¹, Preto=10⁰, ..., Branco=10⁹).",
            "• tol: tolerância percentual (Ouro=±5%, Prata=±10%, Marrom=±1%, Vermelho=±2%, Verde=±0,5%, Azul=±0,25%, Violeta=±0,1%, Cinza=±0,05%).",
        ],
        left=0.6, top=5.28, width=12.1, height=1.65, bg_color=RGBColor(0xF8, 0xF9, 0xF9), border_color=RGBColor(0xBD, 0xC3, 0xC7), font_size=12,
    )

    # --- SLIDE 3: ARQUITETURA DO PIPELINE ---
    s3 = prs.slides.add_slide(blank)
    _add_header(s3, "2. Visão Geral da Arquitetura — Pipeline de 7 Etapas", "Fluxo completo implementado do zero em src/ip_core/ e src/resistor/", slide_num=3)
    steps_txt = [
        ("Etapa 1 — Pré-processamento", "Balanço de Branco Gray World (constância de cor) + Filtro Bilateral na ROI (preserva bordas)"),
        ("Etapa 2 — Espaço CIE L*a*b* e Segmentação", "Conversão sRGB → XYZ (D65) → L*a*b*, mapa de distância ΔE ao fundo e Limiarização de Otsu"),
        ("Etapa 3 — Morfologia & Componentes Conexos", "Fill Holes (BFS), Abertura/Fechamento com disco (acelerado 2×) e Union-Find (conectividade-8)"),
        ("Etapa 4 — Alinhamento Geométrico", "Estimação do eixo principal por Momentos Centrais (PCA 2D) + Rotação por Interpolação Bilinear"),
        ("Etapa 5 — Perfil Longitudinal 1D", "Remoção de reflexo especular (HSV), mediana robusta por coluna e sinal ΔE(x) em relação ao corpo"),
        ("Etapa 6 — Segmentação das Faixas", "Suavização Gaussiana 1D, limiar adaptativo com teto, divisão de vales e recuperação de 4ª faixa"),
        ("Etapa 7 — Classificação e Decodificação", "Métrica híbrida Lab + HSV, desempate E24, resolução de sentido (Esq↔Dir) e norma IEC 60062"),
    ]
    for idx, (st_title, st_desc) in enumerate(steps_txt):
        y = 1.22 + idx * 0.80
        box = s3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.65), Inches(y), Inches(12.0), Inches(0.68))
        box.fill.solid()
        box.fill.fore_color.rgb = LIGHT_BG if idx % 2 == 0 else RGBColor(0xF4, 0xF6, 0xF7)
        box.line.color.rgb = ACCENT
        tf = box.text_frame
        tf.margin_left = Inches(0.22)
        tf.margin_top = Inches(0.14)
        p = tf.paragraphs[0]
        r1 = p.add_run()
        r1.text = f"{st_title}:  "
        r1.font.bold = True
        r1.font.size = Pt(14)
        r1.font.color.rgb = NAVY
        r2 = p.add_run()
        r2.text = st_desc
        r2.font.size = Pt(13.5)
        r2.font.color.rgb = DARK_TEXT

    # --- SLIDE 4: GRAY WORLD ---
    _add_math_slide(
        prs, blank, 4,
        "3. Etapa 1a — Balanço de Branco (Algoritmo Gray World)",
        "Correção de desvios de temperatura de cor da iluminação (luz quente ou fria)",
        "Deriva da Hipótese do Mundo Cinza proposta por Buchsbaum (1980) para constância de cor: assume-se que, em uma cena natural suficientemente variada, a reflectância média de todas as superfícies é acromática (cinza neutro). Logo, qualquer desvio na média dos canais R, G, B provém da cor da fonte iluminante.",
        [
            "μ_c = (1 / |M|) · Σ_{(x,y) ∈ M} I_c(x, y),   para c ∈ {R, G, B}     |     μ_cinza = (μ_R + μ_G + μ_B) / 3",
            "g_c = clip( μ_cinza / μ_c , 0,78 , 1,32 )     ⇒     I'_c(x, y) = clip( g_c · I_c(x, y) , 0 , 255 )",
        ],
        [
            "• I_c(x, y): intensidade do canal c ∈ {R, G, B} no pixel (x, y).",
            "• M: máscara de pixels válidos entre o 5º e 98º percentil de luminância (exclui sombras absolutas e brilhos especulares saturados).",
            "• μ_c e μ_cinza: média do canal c e média global acromática desejada.",
            "• g_c: fator de ganho multiplicativo limitado a [0,78 ; 1,32] para evitar amplificação de ruído.",
        ],
        [
            "• Sob lâmpada incandescente (quente), faixas brancas/cinzas ficam amareladas e marrom se aproxima de vermelho; o ganho g_B > 1 compensa o desvio.",
            "• Proteção implementada: se a saturação mediana da cena (HSV) for > 0,26 (ex.: mesa de madeira marrom), a hipótese acromática é violada e o algoritmo é desativado automaticamente.",
            "• Na interface React, o usuário pode ligar/desligar Gray World ao vivo para comprovar o efeito.",
        ],
    )

    # --- SLIDE 5: FILTRO BILATERAL ---
    _add_math_slide(
        prs, blank, 5,
        "4. Etapa 1b — Filtro Bilateral (Preservação de Bordas)",
        "Suavização não-linear que remove ruído sem borrar as fronteiras das faixas",
        "Proposto por Tomasi & Manduchi (1998, ICCV) como generalização não-linear do filtro Gaussiano clássico (Gonzalez & Woods, 2018). Enquanto a convolução Gaussiana pondera vizinhos apenas pela proximidade geométrica — borrando bordas —, o filtro bilateral multiplica o peso espacial por um peso fotométrico que zera a contribuição de vizinhos de cor muito diferente.",
        [
            "I_filt(p) = (1 / W_p) · Σ_{q ∈ Ω(p)} I(q) · G_{σ_s}(||p - q||) · G_{σ_r}(||I(p) - I(q)||)",
            "onde  G_σ(d) = exp( -d² / (2·σ²) )   e   W_p = Σ_{q ∈ Ω(p)} G_{σ_s}(||p - q||) · G_{σ_r}(||I(p) - I(q)||)",
        ],
        [
            "• p = (x, y): pixel central;   q ∈ Ω(p): pixels vizinhos na janela 5×5.",
            "• ||p - q||: distância Euclidiana espacial entre os pixels p e q.",
            "• ||I(p) - I(q)||: distância Euclidiana de cor RGB entre p e q.",
            "• σ_s = 2,0: controla o alcance espacial da suavização.",
            "• σ_r = 22,0: controla a tolerância fotométrica (bordas > σ_r são preservadas).",
            "• W_p: soma dos pesos (normalização para manter o brilho médio).",
        ],
        [
            "• Em um resistor, as faixas de cor têm bordas verticais abruptas sobre o corpo cerâmico.",
            "• O filtro Gaussiano linear misturaria a cor da faixa com o corpo bege/azul, distorcendo a classificação.",
            "• O filtro bilateral suaviza ruído do sensor e granulação cerâmica no interior de cada faixa, preservando nitidamente as transições.",
            "• Aplicado diretamente na ROI recortada do corpo para manter baixo custo computacional.",
        ],
    )

    # --- SLIDE 6: ESPAÇO CIE LAB E DELTA-E ---
    _add_math_slide(
        prs, blank, 6,
        "5. Etapa 2a — Conversão sRGB → CIE L*a*b* e Distância ΔE",
        "Representação cromática perceptualmente uniforme segundo a norma CIE 1976",
        "No espaço RGB, distâncias Euclidianas não correspondem à percepção humana e brilho está acoplado à cor. A CIE (1976, ISO 11664-4) definiu o espaço L*a*b* a partir do espaço tristímulo CIE XYZ (iluminante padrão D65) após linearizar a curva gama do padrão sRGB (IEC 61966-2-1).",
        [
            "1) Linearização sRGB → [X, Y, Z]ᵀ = M_D65 · [R_lin, G_lin, B_lin]ᵀ   (X_n=0,95047; Y_n=1,0; Z_n=1,08883)",
            "2) L* = 116·f(Y/Y_n) - 16   |   a* = 500·[f(X/X_n) - f(Y/Y_n)]   |   b* = 200·[f(Y/Y_n) - f(Z/Z_n)]",
            "3) ΔE_w(c₁, c₂) = sqrt( (w_L · (L₁* - L₂*))² + (a₁* - a₂*)² + (b₁* - b₂*)² )",
        ],
        [
            "• f(t) = t^(1/3) se t > (6/29)³, senão (1/3)·(29/6)²·t + 4/29 (função não-linear de resposta visual).",
            "• L* ∈ [0, 100]: luminosidade (preto → branco).",
            "• a* ∈ [-128, 127]: eixo cromático verde (−) ↔ vermelho (+).",
            "• b* ∈ [-128, 127]: eixo cromático azul (−) ↔ amarelo (+).",
            "• w_L ∈ [0,55 ; 0,80]: peso reduzido na luminância na distância perceptual ΔE_w.",
        ],
        [
            "• Separa explicitamente iluminação (L*) de cromaticidade pura (a*, b*).",
            "• Reduzir o peso w_L torna a segmentação e a detecção de faixas menos sensíveis ao sombreamento cilíndrico do corpo do resistor.",
            "• Permite tratar uniformemente tanto resistores de corpo bege quanto de corpo azul ou rosa.",
        ],
    )

    # --- SLIDE 7: LIMIARIZAÇÃO DE OTSU ---
    _add_math_slide(
        prs, blank, 7,
        "6. Etapa 2b — Limiarização Automática de Otsu",
        "Separação não-supervisionada entre fundo e resistor no mapa de distância ΔE",
        "Proposta por Nobuyuki Otsu (1979, IEEE Trans. SMC) a partir da Análise Discriminante Linear sobre o histograma normalizado de intensidades. Busca o limiar t* ∈ [0, 255] que separa os pixels em duas classes (fundo C₀ ≤ t e objeto C₁ > t) maximizando a variância entre classes σ_B²(t) — o que equivale a minimizar a variância intraclasse.",
        [
            "t* = argmax_{t ∈ [0,255]}  σ_B²(t),     onde   σ_B²(t) = w₀(t) · w₁(t) · [ μ₀(t) - μ₁(t) ]²",
            "w₀(t) = Σ_{i=0}^{t} p(i),    w₁(t) = 1 - w₀(t),    μ₀(t) = (1/w₀) · Σ_{i=0}^{t} i·p(i),    μ₁(t) = (μ_T - w₀·μ₀) / w₁",
        ],
        [
            "• p(i) = h(i) / N: probabilidade empírica do nível i no histograma do mapa ΔE escalado para [0, 255].",
            "• w₀(t), w₁(t): frações acumuladas de pixels nas classes C₀ (fundo) e C₁ (resistor).",
            "• μ₀(t), μ₁(t), μ_T: intensidades médias de C₀, C₁ e média global da imagem.",
            "• σ_B²(t): variância entre classes (mede o grau de separabilidade das duas classes).",
        ],
        [
            "• Aplicado sobre o mapa ΔE em relação à mediana das bordas (e não sobre escala de cinza), garantindo contraste mesmo para resistores claros em fundo claro.",
            "• Refinamento para catálogos em fundo branco uniforme (MAD das bordas < 3,0): limita o teto do limiar para que Otsu não corte o corpo bege fora da máscara deixando apenas faixas escuras.",
        ],
    )

    # --- SLIDE 8: MORFOLOGIA E COMPONENTES CONEXOS ---
    _add_math_slide(
        prs, blank, 8,
        "7. Etapa 3 — Morfologia Matemática Binária e Union-Find",
        "Eliminação dos terminais metálicos e isolamento do corpo principal do resistor",
        "Baseada na Teoria dos Conjuntos e Morfologia Matemática de Jean Serra (1982) e Gonzalez & Woods (2018, Cap. 9). Operadores morfológicos sondam a máscara binária A com um elemento estruturante geométrico B (disco de raio r), filtrando estruturas pela forma e escala.",
        [
            "Erosão:     A ⊖ B = { z | (B)_z ⊆ A }          |     Dilatação:   A ⊕ B = { z | (B̂)_z ∩ A ≠ ∅ }",
            "Abertura:   A ○ B = (A ⊖ B) ⊕ B                |     Fechamento:  A • B = (A ⊕ B) ⊖ B",
        ],
        [
            "• A ⊆ Z²: conjunto de pixels ativos (True) da máscara binária segmentada.",
            "• B: elemento estruturante circular (disco de raio r proporcional à escala da imagem); B̂ é sua reflexão.",
            "• (B)_z: translação do disco B para o ponto z = (x, y).",
            "• Fill Holes (BFS): busca em largura a partir das bordas da imagem para fechar buracos internos.",
            "• Union-Find (Two-Pass): rotula componentes conexos em conectividade-8 em tempo quase linear O(N·α(N)).",
        ],
        [
            "• Abertura (A ○ B) apaga os terminais metálicos finos e ruídos isolados (menores que o diâmetro de B), preservando o corpo cilíndrico espesso.",
            "• Fechamento (A • B) + Fill Holes fecha cavidades criadas por reflexos especulares ou faixas da cor do fundo.",
            "• Componentes Conexos seleciona o corpo principal por área, razão de aspecto alongada (1,32–7,5) e centralidade, ignorando selos/textos no fundo.",
            "• Executado em escala 2× reduzida (4× mais rápido) sem perda geométrica.",
        ],
    )

    # --- SLIDE 9: MOMENTOS CENTRAIS / PCA 2D ---
    _add_math_slide(
        prs, blank, 9,
        "8. Etapa 4a — Orientação Principal (Momentos Centrais / PCA 2D)",
        "Estimação analítica do ângulo de inclinação do resistor para invariância à rotação",
        "Deriva dos Momentos Geométricos Centrais de 2ª Ordem (Hu, 1962; Gonzalez & Woods, 2018, Cap. 11), que são matematicamente equivalentes à matriz de covariância da Análise de Componentes Principais (PCA 2D) sobre as coordenadas (x, y) da máscara binária. O eixo de maior variância (1º autovetor) coincide com o eixo longitudinal do resistor.",
        [
            "x̄ = (1/N)·Σ x_i,   ȳ = (1/N)·Σ y_i     |     μ_pq = (1/N)·Σ (x_i - x̄)^p · (y_i - ȳ)^q",
            "Matriz de Covariância:  Σ = [[μ_20, μ_11], [μ_11, μ_02]]     ⇒     θ = 0,5 · arctan2( 2·μ_11 , μ_20 - μ_02 )",
        ],
        [
            "• (x_i, y_i): coordenadas dos N pixels pertencentes à máscara do corpo.",
            "• (x̄, ȳ): centroide (centro de massa) do corpo do resistor.",
            "• μ_20, μ_02: variâncias espaciais ao longo dos eixos horizontal (x) e vertical (y).",
            "• μ_11: covariância entre x e y (mede a inclinação diagonal da forma).",
            "• θ ∈ (-90°, +90°]: ângulo do eixo principal de inércia (1º autovetor de Σ).",
        ],
        [
            "• Permite fotografar o resistor em qualquer inclinação (ex.: ±45° em fotos comerciais ou rotações aleatórias).",
            "• Cálculo fechado e determinístico (sem iterações nem busca exaustiva de ângulos), com precisão subgrau.",
            "• Os autovalores λ₁, λ₂ de Σ também fornecem a razão de aspecto sqrt(λ₁/λ₂) usada para filtrar regiões quadradas de fundo.",
        ],
    )

    # --- SLIDE 10: ROTAÇÃO BILINEAR ---
    _add_math_slide(
        prs, blank, 10,
        "9. Etapa 4b — Rotação por Mapeamento Inverso e Interpolação Bilinear",
        "Alinhamento horizontal do resistor sem buracos de amostragem",
        "Conforme Szeliski (2022, Cap. 3) e Gonzalez & Woods (2018, Cap. 2), aplicar a rotação diretamente (forward mapping) gera pixels vazios ('buracos') na imagem de destino. O mapeamento inverso (backward mapping) percorre cada pixel inteiro do destino, projeta de volta na imagem original por R(−θ) e estima a cor por interpolação bilinear dos 4 vizinhos.",
        [
            "[x_src, y_src]ᵀ = R(-θ) · [x_dst - x̄, y_dst - ȳ]ᵀ + [x̄, ȳ]ᵀ,   onde  R(-θ) = [[cos θ, sin θ], [-sin θ, cos θ]]",
            "I(x,y) = (1-w_y)·[(1-w_x)·I(x₀,y₀) + w_x·I(x₁,y₀)] + w_y·[(1-w_x)·I(x₀,y₁) + w_x·I(x₁,y₁)]",
        ],
        [
            "• (x_dst, y_dst): coordenadas inteiras na imagem alinhada de saída.",
            "• (x_src, y_src): coordenadas contínuas correspondentes na imagem original.",
            "• x₀ = ⌊x_src⌋, y₀ = ⌊y_src⌋, x₁ = x₀ + 1, y₁ = y₀ + 1: os 4 pixels inteiros vizinhos.",
            "• w_x = x_src - x₀ ∈ [0, 1)  e  w_y = y_src - y₀ ∈ [0, 1): pesos fracionários.",
        ],
        [
            "• Garante imagem de saída densa, contínua e livre de serrilhamento excessivo (muito superior ao vizinho mais próximo).",
            "• Após o alinhamento horizontal, um recorte baseado no 92º percentil da altura do corpo remove eventuais sobras de terminais metálicos grossos nas extremidades.",
            "• Transforma o problema 2D de localizar faixas inclinadas em um problema 1D simples ao longo do eixo x.",
        ],
    )

    # --- SLIDE 11: REFLEXO ESPECULAR E PERFIL 1D ---
    _add_math_slide(
        prs, blank, 11,
        "10. Etapas 5 e 6 — Supressão Especular (HSV) e Perfil 1D ΔE(x)",
        "Extração robusta do sinal cromático longitudinal e localização das faixas",
        "Baseada no Modelo de Reflexão Dicromática (Shafer, 1985): superfícies dielétricas envernizadas (cerâmica de resistores) combinam reflexão difusa (cor do pigmento) com reflexão especular (cor branca da luz: brilho V muito alto e saturação S muito baixa). A mediana vertical elimina outliers residuais de brilho e sombra.",
        [
            "Máscara Especular (HSV):   spec(x,y) = (V(x,y) > 0,92) ∧ (S(x,y) < 0,20)   [aplicada se ≥45% válidos]",
            "Perfil 1D:   c_lab(x) = mediana_{y ∈ [0,22H; 0,78H]} Lab(x,y)     ⇒     D(x) = ΔE_w( c_lab(x) , c_corpo )",
            "Limiar Adaptativo:   T = max( P₂₅ + 8,0 ,  min( 0,72·T_Otsu1D , P₂₅ + 17,5 , P₂₅ + 0,30·(P₉₅ - P₂₅) ) )",
        ],
        [
            "• V, S: Valor (brilho) e Saturação no espaço HSV (Gonzalez & Woods, 2018).",
            "• [0,22H; 0,78H]: faixa vertical central do corpo (descarta sombras nas bordas do cilindro).",
            "• c_corpo: cor base do corpo cerâmico estimada pela região de maior densidade local em CIE L*a*b*.",
            "• D(x): distância cromática suavizada (Gaussiano 1D, σ=1,0) entre a coluna x e o corpo.",
            "• P₂₅, P₉₅: percentis do perfil D(x); T_Otsu1D: limiar de Otsu aplicado em 1D.",
        ],
        [
            "• A regra '≥45% válidos' remove reflexos especulares estreitos sem apagar faixas legitimamente brancas.",
            "• O teto (P₂₅ + 17,5) impede que faixas de altíssimo contraste (ΔE > 100) escondam faixas claras ou metálicas (branco no azul / ouro no bege).",
            "• Cada faixa é amostrada nos seus 60% centrais (evitando mistura de cores nas bordas); segmentos muito largos são divididos no vale local.",
        ],
    )

    # --- SLIDE 12: CLASSIFICAÇÃO E DECODIFICAÇÃO ---
    _add_math_slide(
        prs, blank, 12,
        "11. Etapa 7 — Classificação Cromática e Resolução de Orientação",
        "Função de custo híbrida (Lab + HSV), desempate E24 e decodificação IEC 60062",
        "Combina a uniformidade perceptual de CIE L*a*b* com a separabilidade angular de matiz (H) e pureza (S) do espaço HSV, somada às restrições estruturais da norma IEC 60062:2016 e à série comercial padrão E24 (IEC 60063).",
        [
            "Custo de Cor:   d(x, c) = min_{p ∈ P_c} [ ΔE_w(x, p) + 0,22·ΔH(x, p) + 18·|S_x - S_p| + 12·|V_x - V_p| ]",
            "Custo da Direção:   J(dir) = Σ_k [ d_restr(k) + 1,5·Δpen(k) ] - B_tol - 25·((g_tol - g_1)/ḡ) - B_E24",
        ],
        [
            "• P_c: conjunto de protótipos calibrados da cor c ∈ {12 cores IEC 60062}.",
            "• ΔH(x, p): menor distância angular em graus no círculo de matiz [0°, 360°) para cores saturadas (S > 0,25).",
            "• d_restr(k): distância restrita às cores válidas na posição k (ex.: 1º dígito ≠ preto/ouro/prata).",
            "• g_tol, g_1, ḡ: espaçamento antes da tolerância, 1º espaçamento e média dos espaçamentos entre dígitos.",
            "• B_tol (ouro/prata) e B_E24 (par de dígitos na série comercial E24): bônus estruturais.",
        ],
        [
            "• Testa automaticamente os dois sentidos (Esq → Dir e Dir → Esq) e escolhe o de menor custo global J(dir).",
            "• Resolve resistores fotografados de cabeça para baixo usando simultaneamente cor válida de tolerância e assimetria física de espaçamento.",
            "• Inclui regra dedicada para resistores comerciais de 4 faixas + 5ª faixa preta (confiabilidade / não-indutivo).",
        ],
    )

    # --- SLIDE 13: DADOS UTILIZADOS ---
    s13 = prs.slides.add_slide(blank)
    _add_header(s13, "12. Dados Utilizados e Protocolo Experimental", "Benchmark sintético controlado (60 imagens) + 12 fotografias comerciais reais", slide_num=13)
    _add_bullets(s13, [
        ("Dataset Sintético Fisicamente Plausível (60 imagens, 480×300):", "Renderizador próprio (src/dataset/generator.py) modelando geometria axial, terminais metálicos, sombreamento cilíndrico Lambertiano, reflexo especular, sombra projetada, rotação, desfoque e ruído Gaussiano."),
        ("Cobertura Completa da Norma IEC 60062:", "42 resistores de 4 faixas (corpo bege) + 18 resistores de 5 faixas (corpo azul), cobrindo todas as 12 cores da norma."),
        ("6 Cenários Experimentais (10 imagens cada):", "Neutra controlada; Rotação (±18°–42°) + inversão 180°; Luz quente; Luz fria; Reflexo especular + ruído (σ=7,5); Adverso combinado (σ=13,5 + blur + reflexo extremo)."),
        ("Conjunto Comercial Real (data/commercial/, 12 fotos de lojas):", "Fotografias reais de catálogos comerciais (10 Ω a 10 MΩ) com inclinação a ±45°, selos de potência, marcas d'água e padrão 4 faixas + 5ª faixa preta."),
    ], font_size=14.8)

    # --- SLIDE 14: RESULTADOS POR CENÁRIO ---
    s14 = prs.slides.add_slide(blank)
    _add_header(
        s14,
        "13. Resultados Experimentais — Desempenho por Cenário (Sintético)",
        f"Valor (Ω): {ov['resistance_acc']:.1f}%  |  Completo: {ov['full_acc']:.1f}% ({hits_full}/{ov['count']})  |  4 Faixas: {by_bands['4']['full_acc']:.1f}%  |  5 Faixas: {by_bands['5']['full_acc']:.1f}%",
        slide_num=14,
    )
    s14.shapes.add_picture("results/accuracy_by_condition.png", Inches(0.5), Inches(1.22), width=Inches(8.55))
    _add_bullets(s14, [
        ("100% em Rotação/Invertido e Luz Fria:", "Valida o alinhamento PCA + interpolação bilinear e o balanço Gray World."),
        ("90% em Neutra e 85,0% em Ω no geral:", "Contagem correta de faixas em 93,3% das 60 imagens avaliadas."),
        ("Tempo Médio Otimizado:", f"{ov['avg_ms']:.0f} ms/imagem em Python puro + NumPy (aceleração 2× na morfologia)."),
    ], left=9.2, top=1.6, width=3.7, height=5.0, font_size=14)

    # --- SLIDE 15: MATRIZ DE CONFUSÃO ---
    s15 = prs.slides.add_slide(blank)
    _add_header(
        s15,
        "14. Resultados — Matriz de Confusão das 12 Cores IEC 60062",
        f"Precisão cromática de {summary['band_color_acc']:.1f}% nas {summary['total_bands_evaluated']} faixas localizadas",
        slide_num=15,
    )
    s15.shapes.add_picture("results/confusion_matrix.png", Inches(0.85), Inches(1.18), height=Inches(5.75))
    _add_bullets(s15, [
        (f"Alta precisão cromática ({summary['band_color_acc']:.1f}%):", f"Avaliadas {summary['total_bands_evaluated']} faixas nas 12 classes IEC 60062."),
        ("Separação de tons críticos:", "Métrica híbrida CIE L*a*b* + HSV separa marrom, vermelho, laranja, amarelo, ouro e prata."),
        ("Robustez a iluminação:", "Eventuais confusões residuais concentram-se apenas nos cenários de degradação extrema (luz quente severa / ruído σ=13,5)."),
    ], left=7.7, top=1.7, width=5.1, height=4.8, font_size=14.5)

    # --- SLIDE 16: EXEMPLOS VISUAIS 4 E 5 FAIXAS ---
    s16 = prs.slides.add_slide(blank)
    _add_header(s16, "15. Visualização Passo a Passo — 4 Faixas (Bege) e 5 Faixas (Azul)", "Todas as 6 etapas intermediárias geradas pelo pipeline implementado do zero", slide_num=16)
    s16.shapes.add_picture("results/examples/ex_clean_4band.png", Inches(0.35), Inches(1.42), width=Inches(6.2))
    s16.shapes.add_picture("results/examples/ex_clean_5band.png", Inches(6.75), Inches(1.42), width=Inches(6.2))

    # --- SLIDE 17: ROBUSTEZ ---
    s17 = prs.slides.add_slide(blank)
    _add_header(s17, "16. Robustez — Rotação + Inversão 180° e Reflexo Especular", "Validação de invariância geométrica e supressão de ruído e brilho", slide_num=17)
    s17.shapes.add_picture("results/examples/ex_rotated_inverted.png", Inches(0.35), Inches(1.42), width=Inches(6.2))
    s17.shapes.add_picture("results/examples/ex_specular_noisy.png", Inches(6.75), Inches(1.42), width=Inches(6.2))

    # --- SLIDE 18: VALIDAÇÃO COMERCIAL REAL ---
    s18 = prs.slides.add_slide(blank)
    if csum is not None:
        _add_header(
            s18,
            "17. Validação em Fotografias Comerciais Reais (Lojas / Catálogos)",
            f"n = {csum['total_images']} fotos comerciais reais (10 Ω a 10 MΩ)  |  Resistência: {csum['resistance_acc']:.0f}%  |  Tolerância: {csum['tolerance_acc']:.0f}%  |  Completo: {csum['full_acc']:.0f}%",
            slide_num=18,
        )
        if Path("results/examples/ex_commercial_4band.png").exists():
            s18.shapes.add_picture("results/examples/ex_commercial_4band.png", Inches(0.35), Inches(1.22), width=Inches(6.2))
        if Path("results/examples/ex_commercial_5band.png").exists():
            s18.shapes.add_picture("results/examples/ex_commercial_5band.png", Inches(6.75), Inches(1.22), width=Inches(6.2))
        _add_card(
            s18,
            "Destaques nas Fotos Comerciais Reais",
            [f"{csum['full_acc']:.0f}% de acerto completo (9/12) e {csum['tolerance_acc']:.0f}% na tolerância (12/12) — acertando 10 Ω, 100 Ω, 560 Ω, 1 kΩ, 1,5 kΩ, 3,9 kΩ, 27 kΩ, 3,3 MΩ e 10 MΩ."],
            left=0.4, top=5.82, width=12.5, height=1.12, bg_color=GREEN_BG, border_color=GREEN, font_size=12.5,
        )

    # --- SLIDE 19: DEMONSTRAÇÃO AO VIVO ---
    s19 = prs.slides.add_slide(blank)
    _add_header(s19, "18. Demonstração ao Vivo — Interface Web React.js + FastAPI", "Execução interativa do código durante a apresentação oral", slide_num=19)
    _add_bullets(s19, [
        ("Interface Web Interativa (React.js + Vite + FastAPI):", "Permite navegar pelo Catálogo Comercial (12) e Benchmark Sintético (60), fazer upload de imagens, criar resistores personalizados (cores, 4/5 faixas, ângulo, luz, ruído), exportar figuras 2×3 e visualizar a aba Métricas & Gráficos."),
        ("Iniciar a Interface Web:", "uv run python main.py   →   http://127.0.0.1:8000"),
        ("Execução via CLI (imagem + figura diagnóstica):", "uv run python main.py --image data/commercial/3.9k_5pct.jpg --save-fig results/demo.png"),
        ("Reexecução completa dos Benchmarks:", "uv run python main.py --evaluate"),
    ], height=3.9, font_size=15)
    _add_card(
        s19,
        "Roteiro da Demonstração ao Vivo",
        ["1) Abrir http://127.0.0.1:8000  →  2) Testar fotos comerciais reais (3,9 kΩ e 3,3 MΩ)  →  3) Criar resistor personalizado com rotação e luz quente  →  4) Alternar Gray World ao vivo  →  5) Mostrar aba Métricas & Gráficos."],
        left=0.6, top=5.35, width=12.1, height=1.35, bg_color=LIGHT_BG, border_color=ACCENT, font_size=13,
    )

    # --- SLIDE 20: ANÁLISE CRÍTICA E LIMITAÇÕES ---
    s20 = prs.slides.add_slide(blank)
    _add_header(s20, "19. Análise Crítica — Caso de Falha e Limitações Conhecidas", "Avaliação honesta dos limites da abordagem clássica de Processamento de Imagens", slide_num=20)
    s20.shapes.add_picture("results/examples/ex_failure_case.png", Inches(0.45), Inches(1.32), width=Inches(6.5))
    _add_bullets(s20, [
        ("Caso de Falha (cenário adverso):", "Degradação extrema simultânea (reflexo 0,78 + ruído σ=13,5 + blur + desvio quente) reduz o contraste das faixas no perfil ΔE."),
        ("Fundos Complexos (PCBs / múltiplos resistores):", "Segmentação por ΔE do fundo assume um único resistor sobre fundo relativamente uniforme."),
        ("Violação da hipótese Gray World:", "Iluminação monocromática extrema ou fundos saturados exigem calibração com cartão de referência."),
        ("Ilustrações e tintas metálicas:", "Marrom muito avermelhado ou ouro fosco podem gerar ambiguidade entre classes vizinhas."),
        ("Desempenho:", f"~{ov['avg_ms']:.0f} ms em Python puro; reimplementação em C/Cython reduziria para <50 ms (tempo real em vídeo)."),
    ], left=7.15, top=1.32, width=5.8, height=5.5, font_size=13.2)

    # --- SLIDE 21: CONCLUSÕES E REFERÊNCIAS ---
    s21 = prs.slides.add_slide(blank)
    _add_header(s21, "20. Conclusões, Trabalhos Futuros e Referências Bibliográficas", "Síntese técnica e embasamento bibliográfico completo (INF01046)", slide_num=21)
    _add_bullets(s21, [
        ("Conclusão:", f"O pipeline 100% implementado do zero integrou os principais tópicos de INF01046, atingindo {ov['resistance_acc']:.1f}% de acurácia em Ω e {summary['band_color_acc']:.1f}% por cor no benchmark sintético, e 75% completo / 100% na tolerância em fotos comerciais reais (~{ov['avg_ms']:.0f} ms/imagem)."),
        ("Trabalhos Futuros:", "Detecção híbrida em PCBs (YOLO + decodificador explicável IEC 60062), iluminação polarizada cruzada para eliminar reflexos fisicamente, suporte a 6 faixas (ppm/K) e resistores SMD (OCR)."),
    ], top=1.18, height=2.2, font_size=13.8)
    _add_card(
        s21,
        "Referências Bibliográficas Citadas",
        [
            "• Buchsbaum, G. (1980). A spatial processor model for object colour perception. J. Franklin Inst., 310(1), 1–26.",
            "• ISO/CIE (2019). Colorimetry — Part 4: CIE 1976 L*a*b* Colour Space. ISO/CIE 11664-4:2019.",
            "• Gonzalez, R. C., & Woods, R. E. (2018). Digital Image Processing (4th ed.). Pearson Education.",
            "• Hu, M. K. (1962). Visual pattern recognition by moment invariants. IRE Trans. Information Theory, 8(2), 179–187.",
            "• IEC 60062:2016. Marking codes for resistors and capacitors (6th ed.)  |  IEC 60063:2015 (E-series).",
            "• Otsu, N. (1979). A Threshold Selection Method from Gray-Level Histograms. IEEE Trans. SMC, 9(1), 62–66.",
            "• Serra, J. (1982). Image Analysis and Mathematical Morphology. Academic Press.",
            "• Shafer, S. A. (1985). Using color to separate reflection components. Color Research & Application, 10(4), 210–218.",
            "• Szeliski, R. (2022). Computer Vision: Algorithms and Applications (2nd ed.). Springer.",
            "• Tomasi, C., & Manduchi, R. (1998). Bilateral Filtering for Gray and Color Images. Proc. IEEE ICCV, 839–846.",
        ],
        left=0.55, top=3.48, width=12.23, height=3.52, bg_color=RGBColor(0xF8, 0xF9, 0xF9), border_color=RGBColor(0xBD, 0xC3, 0xC7), font_size=10.6,
    )

    out_dir = Path("slides")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "apresentacao_inf01046.pptx"
    prs.save(out_path)
    print(f"Apresentação autoexplicável ({len(prs.slides)} slides) salva com sucesso em {out_path}")


if __name__ == "__main__":
    build_slides()
