import csv
import datetime
import glob
import math
import os
import re

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, Rectangle
from matplotlib.ticker import FuncFormatter, LogLocator, NullLocator
from PIL import Image, ImageStat

# ------------------------- CONFIGURAÇÕES -------------------------
PASTA_RESULTADOS = "FRX-EDX-720"
ELEMENTO_ALVO = "Au"          # elemento destacado no gráfico
FATOR_PPM = {"%": 10000.0, "ppm": 1.0, "ppb": 0.001}   # 1 % = 10.000 ppm

# Linhas que caem perto de Au La (9,71 keV) ou Au Lb1 (11,44 keV)
INTERFERENTES_AU = {
    "Zn": "Zn Kb 9,57 keV sobre Au La",
    "W": "W Lb1 9,67 keV sobre Au La",
    "Ge": "Ge Ka 9,89 keV sobre Au La",
    "Hg": "Hg La 9,99 keV sobre Au La",
    "Se": "Se Ka 11,22 keV sobre Au Lb1",
    "As": "As Kb 11,73 keV sobre Au Lb1",
    "Br": "Br Ka 11,92 keV sobre Au Lb1",
}

# Sem ocorrência natural relevante: quase sempre erro de identificação de pico.
# Ficam na tabela (marcados) e fora do gráfico.
ARTEFATOS = {"Tc", "Pm", "Po", "At", "Rn", "Fr", "Ra", "Ac", "Pa"}

COR_ALVO = "#b8720a"
FUNDO_ALVO = "#fdf3dc"
TINTA = "#1c1c1c"
SUAVE = "#5f5f5f"

# Faixas de teor (limite superior em ppm)
CLASSES = [
    {"nome": "Traços", "regra": "< 0,1 %", "ate": 1000, "cor": "#6da7ec",
     "fundo": "#f3f7fc", "texto": "#3f74b5", "tinta_escura": True},
    {"nome": "Menores", "regra": "0,1 a 1 %", "ate": 10000, "cor": "#2a78d6",
     "fundo": "#e8f0fa", "texto": "#2a66b0", "tinta_escura": False},
    {"nome": "Maiores", "regra": "≥ 1 %", "ate": float("inf"), "cor": "#104281",
     "fundo": "#dbe6f4", "texto": "#104281", "tinta_escura": False},
]

NOMES = {
    "Na": "Sódio", "Mg": "Magnésio", "Al": "Alumínio", "Si": "Silício", "P": "Fósforo",
    "S": "Enxofre", "Cl": "Cloro", "K": "Potássio", "Ca": "Cálcio", "Sc": "Escândio",
    "Ti": "Titânio", "V": "Vanádio", "Cr": "Cromo", "Mn": "Manganês", "Fe": "Ferro",
    "Co": "Cobalto", "Ni": "Níquel", "Cu": "Cobre", "Zn": "Zinco", "Ga": "Gálio",
    "Ge": "Germânio", "As": "Arsênio", "Se": "Selênio", "Br": "Bromo", "Rb": "Rubídio",
    "Sr": "Estrôncio", "Y": "Ítrio", "Zr": "Zircônio", "Nb": "Nióbio", "Mo": "Molibdênio",
    "Ru": "Rutênio", "Rh": "Ródio", "Pd": "Paládio", "Ag": "Prata", "Cd": "Cádmio",
    "In": "Índio", "Sn": "Estanho", "Sb": "Antimônio", "Te": "Telúrio", "I": "Iodo",
    "Cs": "Césio", "Ba": "Bário", "La": "Lantânio", "Ce": "Cério", "Pr": "Praseodímio",
    "Nd": "Neodímio", "Sm": "Samário", "Eu": "Európio", "Gd": "Gadolínio", "Tb": "Térbio",
    "Dy": "Disprósio", "Ho": "Hólmio", "Er": "Érbio", "Tm": "Túlio", "Yb": "Itérbio",
    "Lu": "Lutécio", "Hf": "Háfnio", "Ta": "Tântalo", "W": "Tungstênio", "Re": "Rênio",
    "Os": "Ósmio", "Ir": "Irídio", "Pt": "Platina", "Au": "Ouro", "Hg": "Mercúrio",
    "Tl": "Tálio", "Pb": "Chumbo", "Bi": "Bismuto", "Th": "Tório", "U": "Urânio",
}

# Ex.: "Au   0.0035 %  [ 0.0010]"   "Zn  85.2 ppm ( 3.1)"   "SiO2  71,3 %"
PADRAO_LINHA = re.compile(
    r"^([A-Z][A-Za-z0-9]*)\s+([\d.,]+)\s*(?:wt|mass)?\s*(%|ppm|ppb)"
    r"(?:\s*[\[(]\s*([\d.,]+)\s*[\])])?",
    re.IGNORECASE,
)


def configurar_estilo():
    """Usa a primeira fonte disponível no computador."""
    instaladas = {f.name for f in font_manager.fontManager.ttflist}
    fonte = next((f for f in ("Segoe UI", "Arial", "Helvetica") if f in instaladas),
                 "DejaVu Sans")
    plt.rcParams.update({"font.family": [fonte, "DejaVu Sans"]})


def encontrar_arquivos():
    """Localiza os arquivos TXT e o logo no diretório."""
    arquivos_txt = sorted(glob.glob("*.txt"))
    if not arquivos_txt:
        raise FileNotFoundError("Nenhum arquivo .txt encontrado.")
    logos = [f for f in glob.glob("*logo*.*")
             if f.lower().endswith(('.png', '.jpg', '.jpeg'))
             and "nr_gems" in f.lower()]
    return arquivos_txt, (logos[0] if logos else None)


def elemento_base(analito):
    """Elemento principal: SiO2 -> Si, Fe2O3 -> Fe, SO3 -> S, Au -> Au."""
    m = re.match(r"[A-Z][a-z]?", analito)
    return m.group(0) if m else analito


def para_numero(texto):
    """Converte '12.5', '12,5', '1,234.5' ou '1.234,5' em float."""
    if "," in texto and "." in texto:
        if texto.rfind(",") > texto.rfind("."):
            texto = texto.replace(".", "").replace(",", ".")
        else:
            texto = texto.replace(",", "")
    return float(texto.replace(",", "."))


def formatar_ppm(valor, referencia=None):
    """Padrão brasileiro: 712.300 / 85,2 / 3,50. 'referencia' define as casas."""
    ref = valor if referencia is None else referencia
    casas = 0 if ref >= 1000 else 1 if ref >= 10 else 2
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_pct(ppm):
    """ppm em porcentagem: 49,45 % / 0,272 % / 0,0035 %."""
    pct = ppm / 10000
    casas = 2 if pct >= 1 else 3 if pct >= 0.1 else 4
    return f"{pct:.{casas}f} %".replace(".", ",")


def processar_dados(arquivo_txt):
    """Extrai a composição e devolve {analito: {'ppm', 'sigma3', 'detectado'}}.

    Lê a unidade de CADA linha (%, ppm ou ppb), pois o relatório pode misturá-las.
    """
    with open(arquivo_txt, 'r', encoding='utf-8', errors='ignore') as f:
        conteudo = f.readlines()

    dados = {}
    capturando = False
    fator_sigma = 3.0   # sem indicação no cabeçalho, supõe 1 desvio-padrão

    for linha in conteudo:
        if "Quantitative Result" in linha:
            capturando = True
            continue
        if not capturando:
            continue
        if linha.startswith("------") and dados:
            break
        # Filme/camada com valor fixado (ex.: C3H6 100 %) não é da amostra
        if re.search(r"\sFix\s", linha):
            continue
        # O cabeçalho diz se a incerteza já está em 3-sigma
        if re.search(r"3[\s-]*sig", linha, re.IGNORECASE):
            fator_sigma = 1.0

        m = PADRAO_LINHA.match(linha.strip())
        if not m:
            continue
        analito, valor, unidade, sigma = m.groups()
        fator = FATOR_PPM[unidade.lower()]
        ppm = para_numero(valor) * fator
        sigma3 = para_numero(sigma) * fator * fator_sigma if sigma else None
        dados[analito] = {
            "ppm": ppm,
            "sigma3": sigma3,
            # abaixo de 3 sigma o sinal não se distingue do ruído de fundo
            "detectado": ppm > 0 and (sigma3 is None or ppm > sigma3),
            "artefato": elemento_base(analito) in ARTEFATOS,
        }

    if not dados:
        raise ValueError("Dados de composição química não encontrados em "
                         f"{os.path.basename(arquivo_txt)}")
    return dados


def ler_picos(arquivo_txt):
    """Lê a Peak List: [(linha, keV, intensidade líquida)]."""
    picos, lendo = [], False
    with open(arquivo_txt, 'r', encoding='utf-8', errors='ignore') as f:
        for linha in f:
            if "Peak List" in linha:
                lendo = True
            elif "Quantitative Result" in linha:
                break
            elif lendo:
                m = re.search(r"(\S+(?: \S+)?)\s+(\d+\.\d+)\s+(\d+\.\d+)\s*$", linha)
                if m:
                    nome = m.group(1).replace(" ", "")
                    picos.append((nome, float(m.group(2)), float(m.group(3))))
    return picos


def avisos_do_arquivo(arquivo_txt, dados):
    """Verificações sobre o método e os picos."""
    with open(arquivo_txt, 'r', encoding='utf-8', errors='ignore') as f:
        texto = f.read()
    avisos = []
    if re.search(r"ug/cm2", texto):
        avisos.append("Quantificado como FILME FINO (ug/cm2). Para areia/rocha use "
                      "o método bulk: os ppm abaixo não são teores confiáveis.")
    artef = [a for a, d in dados.items() if d["artefato"]]
    if artef:
        avisos.append("Identificação improvável, fora do gráfico: " + ", ".join(artef))

    picos = ler_picos(arquivo_txt)
    inten = {}
    for nome, _, i in picos:
        inten[nome] = max(i, inten.get(nome, 0))
    if "Au" in dados:
        la, lb = inten.get("AuLa"), inten.get("AuLb1")
        if la and lb:
            zn = 0.12 * inten.get("ZnKa", 0)   # Zn Kb ~ 12 % de Zn Ka
            avisos.append(f"Au La e Au Lb1 presentes; Zn Kb explicaria ~{100 * zn / la:.0f} % "
                          "do pico Au La.")
        elif picos:
            avisos.append("Só uma linha L do Au aparece na lista de picos: Au duvidoso.")
    if not {"Pb", "As"} & {elemento_base(a) for a in dados}:
        if any(n.startswith("--") and 10.45 <= e <= 10.65 for n, e, _ in picos):
            avisos.append("Pico sem identificação em ~10,55 keV: provável Pb La e/ou As Ka. "
                          "Incluir Pb e As na quantificação.")
    return avisos


def avaliar_ouro(dados):
    """Texto de alerta sobre o resultado de Au."""
    if "Au" not in dados:
        return ("Au não reportado pelo equipamento. Isso NÃO comprova ausência: "
                "o teor pode estar abaixo do limite de detecção.")
    au = dados["Au"]
    if not au["detectado"]:
        return f"Au = {formatar_ppm(au['ppm'])} ppm, abaixo de 3 sigma: não detectado."
    texto = f"Au = {formatar_ppm(au['ppm'])} ppm"
    if au["sigma3"] is None:
        texto += " (sem incerteza no arquivo)"
    else:
        texto += f" ± {formatar_ppm(au['sigma3'], au['ppm'])} (3 sigma)"
    # aceita o elemento ou o óxido (Zn / ZnO, As / As2O3...)
    achados = [desc for el, desc in INTERFERENTES_AU.items()
               if any(re.match(rf"{el}(?![a-z])", a) and d["detectado"]
                      for a, d in dados.items())]
    if achados:
        texto += ". Possível falso positivo, conferir espectro: " + "; ".join(achados)
    return texto + ". Confirmar por fire assay."


def ler_identificacao(arquivo_txt):
    """Nome da amostra, data da medida e método, lidos do cabeçalho do EDX-720."""
    with open(arquivo_txt, 'r', encoding='utf-8', errors='ignore') as f:
        texto = f.read()

    def campo(nome):
        m = re.search(rf"^{nome}[ \t]*:[ \t]*(\S.*?)\s*$", texto, re.MULTILINE)
        return m.group(1) if m else None

    data = campo("Date")
    try:
        data = datetime.datetime.strptime(data, "%Y-%m-%d %H:%M:%S").strftime("%d/%m/%Y %H:%M")
    except (TypeError, ValueError):
        pass
    return {"amostra": campo("Sample"), "data": data,
            "filme_fino": "ug/cm2" in texto}


def classe_teor(ppm):
    """Índice da faixa de teor em CLASSES."""
    return next(i for i, c in enumerate(CLASSES) if ppm < c["ate"])


def preparar_logo(logo_path):
    """Abre o logo e diz se precisa de fundo claro (logo escuro transparente)."""
    img = Image.open(logo_path).convert("RGBA")
    img.thumbnail((500, 500), Image.Resampling.LANCZOS)
    alfa = img.getchannel("A")
    transparente = alfa.getextrema()[0] < 20
    brilho = ImageStat.Stat(img.convert("L"), mask=alfa).mean[0] if alfa.getbbox() else 255
    return img, transparente and brilho < 110


def criar_grafico_individual(dados, nome_amostra, logo_path=None, info=None):
    """Painel em ppm: cabeçalho, resumo, gráfico em escala log e tabela."""
    info = info or {}
    itens = sorted(((a, d) for a, d in dados.items()
                    if d["ppm"] > 0 and not d["artefato"]),
                   key=lambda x: x[1]["ppm"])
    n = len(itens)

    # Medidas em polegadas: a figura cresce com o número de analitos
    L, passo, rodape, topo = 12.0, 0.42, 1.75, 3.2
    A = rodape + n * passo + topo
    fig = plt.figure(figsize=(L, A), facecolor="white")
    base = fig.add_axes([0, 0, 1, 1])
    base.set_xlim(0, L)
    base.set_ylim(0, A)
    base.axis("off")

    def caixa(x, y, w, h, cor, borda="none", raio=0.07, z=1):
        base.add_patch(FancyBboxPatch((x, y), w, h, fc=cor, ec=borda, lw=1, zorder=z,
                                      boxstyle=f"round,pad=0,rounding_size={raio}"))

    def texto(x, y, t, tam=10, cor=TINTA, **k):
        k.setdefault("va", "center")
        return base.text(x, y, t, fontsize=tam, color=cor, zorder=5, **k)

    # ---------------- Cabeçalho ----------------
    base.add_patch(Rectangle((0, A - 1.3), L, 1.3, fc="black", zorder=1))
    base.add_patch(Rectangle((0, A - 1.35), L, 0.05, fc=COR_ALVO, zorder=1))
    texto(0.45, A - 0.3, "COMPOSIÇÃO QUÍMICA POR FRX  ·  RESULTADOS EM PPM", 10, "#e5c07b",
          fontweight="bold")
    titulo = info.get("amostra") or nome_amostra
    texto(0.45, A - 0.68, f"Amostra {titulo}", 22 if len(titulo) < 32 else 14, "white",
          fontweight="bold")
    gerado = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
    medida = f"Medida em {info['data']}  ·  " if info.get("data") else ""
    texto(0.45, A - 1.05, f"Shimadzu EDX-720  ·  {medida}Gerado em {gerado}", 9.5, "#c9c9c9")
    if logo_path:
        try:
            img, fundo_claro = preparar_logo(logo_path)
            h = min(1.0, 2.6 * img.height / img.width)
            w = h * img.width / img.height
            x0, y0 = L - 0.45 - w, A - 0.65 - h / 2
            if fundo_claro:
                caixa(x0 - 0.08, y0 - 0.05, w + 0.16, h + 0.1, "white")
            ax_logo = fig.add_axes([x0 / L, y0 / A, w / L, h / A], zorder=6)
            ax_logo.imshow(img)
            ax_logo.axis("off")
        except Exception as e:
            print(f"AVISO: Erro ao carregar logo - {e}")

    # ---------------- Cartões de resumo ----------------
    yc, hc = A - 2.45, 0.9

    def cartao(x, w, rotulo, valor, nota, fundo="#f4f4f2", cor=TINTA):
        caixa(x, yc, w, hc, fundo)
        texto(x + 0.18, yc + 0.71, rotulo, 8.5, SUAVE, fontweight="bold")
        texto(x + 0.18, yc + 0.43, valor, 17, cor, fontweight="bold")
        texto(x + 0.18, yc + 0.15, nota, 8.5, SUAVE)

    alvo = dados.get(ELEMENTO_ALVO)
    rot = f"{NOMES.get(ELEMENTO_ALVO, ELEMENTO_ALVO).upper()} ({ELEMENTO_ALVO})"
    if alvo and alvo["detectado"]:
        inc = (f"± {formatar_ppm(alvo['sigma3'], alvo['ppm'])} ppm (3σ)  ·  "
               if alvo["sigma3"] is not None else "")
        cartao(0.45, 4.1, rot, f"{formatar_ppm(alvo['ppm'])} ppm",
               f"{inc}{formatar_pct(alvo['ppm'])}", FUNDO_ALVO, COR_ALVO)
    else:
        cartao(0.45, 4.1, rot, "Não detectado",
               "Pode haver teor abaixo do limite de detecção", FUNDO_ALVO, COR_ALVO)
    maior, dm = itens[-1]
    cartao(4.75, 3.3, "MAIOR COMPONENTE", f"{maior}  {formatar_pct(dm['ppm'])}",
           NOMES.get(elemento_base(maior), "")
           + (" (como óxido)" if maior != elemento_base(maior) else ""))
    cartao(8.25, 3.3, "ANALITOS DETECTADOS", str(sum(d["detectado"] for _, d in itens)),
           "sinal acima de 3σ" if any(d["sigma3"] is not None for _, d in itens)
           else "arquivo sem incerteza")

    # ---------------- Gráfico ----------------
    x_ini, x_fim = 2.35, 8.1
    ax = fig.add_axes([x_ini / L, rodape / A, (x_fim - x_ini) / L, n * passo / A],
                      facecolor="none", zorder=3)
    valores = [d["ppm"] for _, d in itens]
    xmin = 10 ** math.floor(math.log10(min(valores) * 0.7))
    xmax = max(1.6e6, max(valores) * 1.5)
    ax.set_xscale("log")
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(-0.5, n - 0.5)

    # Faixas de fundo com o nome da classe no topo
    inicio = xmin
    for c in CLASSES:
        fim = min(c["ate"], xmax)
        if fim > inicio:
            ax.axvspan(inicio, fim, color=c["fundo"], zorder=0, lw=0)
            if math.log10(fim / inicio) >= 0.9:
                ax.text(math.sqrt(inicio * fim), n - 0.5 + 0.18, c["nome"].upper(),
                        ha="center", va="bottom", fontsize=9, fontweight="bold",
                        color=c["texto"])
            inicio = fim

    y_tab = rodape + n * passo + 0.17
    for x, t in ((9.55, "ppm"), (10.6, "± 3σ"), (11.5, "%")):
        texto(x, y_tab, t, 9, SUAVE, ha="right", fontweight="bold")

    for i, (analito, d) in enumerate(itens):
        eh_alvo = analito == ELEMENTO_ALVO
        classe = CLASSES[classe_teor(d["ppm"])]
        cor = COR_ALVO if eh_alvo else classe["cor"]
        y = rodape + (i + 0.5) * passo
        if eh_alvo:
            caixa(0.35, y - passo / 2 + 0.01, L - 0.7, passo - 0.02, FUNDO_ALVO, COR_ALVO)
        elif i:
            base.plot([8.3, 11.55], [y - passo / 2] * 2, color="#ebebeb", lw=0.7, zorder=1)

        # Bloco com o símbolo e nome do elemento
        cheio = d["detectado"]
        caixa(0.45, y - 0.155, 0.62, 0.31, cor if cheio else "white", cor, 0.05, z=3)
        texto(0.76, y, analito, 11 if len(analito) <= 2 else 8,
              (("#0b0b0b" if classe["tinta_escura"] and not eh_alvo else "white")
               if cheio else TINTA),
              ha="center", fontweight="bold")
        nome_el = NOMES.get(elemento_base(analito), "")
        texto(1.17, y, nome_el, 9.5, TINTA, fontweight="bold" if eh_alvo else "normal")

        # Haste, incerteza e marcador
        ax.plot([xmin, d["ppm"]], [i, i], color=cor, lw=2.2, alpha=0.45, zorder=2,
                ls="-" if cheio else ":")
        if d["sigma3"]:
            ax.plot([max(d["ppm"] - d["sigma3"], xmin), d["ppm"] + d["sigma3"]], [i, i],
                    color="#222222", lw=1.3, marker="|", ms=8, zorder=3)
        ax.plot(d["ppm"], i, "o", ms=11 if eh_alvo else 9.5, color=cor, zorder=4,
                mfc=cor if cheio else "white", mew=1.8, mec="white" if cheio else cor)

        # Tabela
        peso = "bold" if eh_alvo else "normal"
        tinta = TINTA if cheio else SUAVE
        sig = "–" if d["sigma3"] is None else formatar_ppm(d["sigma3"], d["ppm"])
        texto(9.55, y, formatar_ppm(d["ppm"]), 10, tinta, ha="right",
              fontweight="bold")
        texto(10.6, y, sig, 9.5, SUAVE, ha="right", fontweight=peso)
        texto(11.5, y, formatar_pct(d["ppm"]).replace(" %", ""), 9.5, tinta,
              ha="right", fontweight=peso)

    ax.set_yticks([])
    ax.xaxis.set_major_locator(LogLocator(base=10, numticks=12))
    ax.xaxis.set_major_formatter(FuncFormatter(
        lambda v, _: f"{v:,.0f}".replace(",", ".") if v >= 1 else f"{v:g}".replace(".", ",")))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.grid(axis="x", color="white", lw=1.2, zorder=1)
    ax.tick_params(axis="x", length=0, labelsize=9, colors=SUAVE)
    for s in ax.spines.values():
        s.set_visible(False)
    texto((x_ini + x_fim) / 2, rodape - 0.42,
          "Concentração em ppm (mg/kg)  ·  escala log: cada divisão = 10×",
          9.5, SUAVE, ha="center")

    # ---------------- Legenda ----------------
    y = 0.86
    base.plot([0.45, L - 0.45], [y + 0.24] * 2, color="#dddddd", lw=0.8)
    x = 0.5
    entradas = [(c["cor"], True, f"{c['nome']} ({c['regra']})", 2.15) for c in CLASSES[::-1]]
    entradas.append((COR_ALVO, True, f"{NOMES.get(ELEMENTO_ALVO, ELEMENTO_ALVO)}", 0.95))
    entradas.append(("#555555", False, "Não detectado (< 3σ)", 2.0))
    for cor, cheio, rotulo, largura in entradas:
        base.plot(x + 0.06, y, "o", ms=9, color=cor, mfc=cor if cheio else "white", mew=1.6)
        texto(x + 0.22, y, rotulo, 9)
        x += largura
    base.plot([x, x + 0.3], [y, y], color="#222222", lw=1.3, marker="|", ms=8)
    texto(x + 0.4, y, "Incerteza (± 3σ)", 9)

    # ---------------- Observação ----------------
    if info.get("filme_fino"):
        caixa(0.45, 0.2, L - 0.9, 0.38, "#fdecea", "#d03b3b")
        texto(0.6, 0.39, "ATENÇÃO", 9, "#a32020", fontweight="bold")
        texto(1.5, 0.39, "Quantificado em modo filme fino: em rocha ou areia os teores são "
              "apenas indicativos. Repetir em modo bulk.", 9)
    else:
        texto(0.45, 0.39, "Análise semiquantitativa por FRX. Teor de ouro deve ser confirmado "
              "por fire assay.", 9, SUAVE)
    return fig


def salvar_graficos_individuais(todos_dados, pasta, logo_path=None, infos=None):
    """Salva um gráfico (PNG e PDF) para cada amostra."""
    for nome, dados in todos_dados.items():
        try:
            fig = criar_grafico_individual(dados, nome, logo_path,
                                           (infos or {}).get(nome))
            ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            base = os.path.join(pasta, f"{nome}_COMPOSICAO_PPM_{ts}")
            fig.savefig(f"{base}.png", dpi=300)
            fig.savefig(f"{base}.pdf")
            plt.close(fig)
            print(f"✔ Gráfico salvo para {nome}")
        except Exception as e:
            print(f"❌ Erro ao salvar gráfico para {nome}: {e}")


def salvar_tabela(todos_dados, pasta):
    """Salva tabela única (CSV que abre direto no Excel em português)."""
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    caminho = os.path.join(pasta, f"RESUMO_PPM_{ts}.csv")

    def num(v):
        return "" if v is None else f"{v:.4f}".rstrip("0").rstrip(".").replace(".", ",")

    with open(caminho, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Amostra", "Analito", "ppm", "3 sigma (ppm)", "%", "Situação"])
        for nome, dados in todos_dados.items():
            for a, d in sorted(dados.items(), key=lambda x: -x[1]["ppm"]):
                situacao = ("Identificação improvável" if d["artefato"]
                            else "Não detectado (< 3 sigma)" if not d["detectado"]
                            else "Sem incerteza no arquivo" if d["sigma3"] is None
                            else "Detectado")
                w.writerow([nome, a, num(d["ppm"]), num(d["sigma3"]),
                            f"{d['ppm'] / 10000:.6f}".replace(".", ","), situacao])
    print(f"✔ Tabela salva em {caminho}")


def main():
    configurar_estilo()
    try:
        arquivos_txt, logo_path = encontrar_arquivos()
        os.makedirs(PASTA_RESULTADOS, exist_ok=True)

        todos_dados, infos = {}, {}
        for arquivo in arquivos_txt:
            nome = os.path.splitext(os.path.basename(arquivo))[0]
            try:
                todos_dados[nome] = processar_dados(arquivo)
                infos[nome] = ler_identificacao(arquivo)
                print(f"✔ {nome}: {len(todos_dados[nome])} analitos lidos")
                print(f"   {avaliar_ouro(todos_dados[nome])}")
                for aviso in avisos_do_arquivo(arquivo, todos_dados[nome]):
                    print(f"   ⚠ {aviso}")
            except Exception as e:
                print(f"❌ Erro ao processar {nome}: {e}")

        if not todos_dados:
            raise ValueError("Nenhum dado válido encontrado para gerar gráficos.")

        salvar_graficos_individuais(todos_dados, PASTA_RESULTADOS, logo_path, infos)
        salvar_tabela(todos_dados, PASTA_RESULTADOS)
    except Exception as e:
        print(f"\n❌ Erro: {e}")
    finally:
        input("\nPressione Enter para finalizar...")


if __name__ == "__main__":
    main()
