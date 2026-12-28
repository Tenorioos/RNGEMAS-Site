"""Desconta a contribuição da liga metálica em gemas cravadas (EDX-720).

Pasta com: liga.txt (só o metal) e um .txt por pedra, medidos nas MESMAS condições.
Usa intensidades líquidas (cps/uA): I_pedra = I_medida - k * I_liga,
com k = Au(medida) / Au(liga).
"""
import csv
import glob
import math
import os
import re

MARCADOR = "Au"          # elemento que só existe na liga
ERRO_GEOMETRIA = 0.20    # 20 % de incerteza no desconto (posição, garras); ajustar com testes

LINHA = re.compile(
    r"^([A-Z][A-Za-z0-9]*)\s+([\d.,]+)\s*(%|ppm)\s*[\[(]\s*([\d.,]+)\s*[\])]"
    r"\s+\S+\s+(.+?)\s+([\d.,]+)\s*$")


def numero(t):
    if "," in t and "." in t:
        t = (t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".")
             else t.replace(",", ""))
    return float(t.replace(",", "."))


def ler(arquivo):
    """{analito: teor (%), intensidade, sigma da intensidade, linha}"""
    dados, lendo, tres_sigma = {}, False, False
    with open(arquivo, encoding="utf-8", errors="ignore") as f:
        for linha in f:
            if "Quantitative Result" in linha:
                lendo = True
            if not lendo or re.search(r"\sFix\s", linha):
                continue
            if re.search(r"3[\s-]*sig", linha, re.IGNORECASE):
                tres_sigma = True
            m = LINHA.match(linha.strip())
            if m:
                a, teor, un, dp, raia, inten = m.groups()
                teor, dp, inten = numero(teor), numero(dp), numero(inten)
                if teor > 0:
                    dados[a] = {"teor": teor / (10000 if un == "ppm" else 1), "I": inten,
                                "s": inten * dp / teor / (3 if tres_sigma else 1),
                                "raia": raia.replace(" ", "")}
    if not dados:
        raise ValueError("nenhum resultado com intensidade encontrado")
    return dados


def descontar(pedra, liga):
    """Devolve (k, linhas) com intensidade restante, incerteza e conclusão."""
    au_l = liga[MARCADOR]
    au_p = pedra.get(MARCADOR)
    k = au_p["I"] / au_l["I"] if au_p else 0.0
    rel_k = math.hypot(au_p["s"] / au_p["I"], au_l["s"] / au_l["I"]) if au_p else 0.0
    saida = []
    for a, p in pedra.items():
        ref = liga.get(a)
        desc = k * ref["I"] if ref else 0.0
        if a == MARCADOR:
            resto, s, concl = 0.0, p["s"], "Marcador da liga"
        else:
            s = p["s"]
            if ref and k:
                s = math.sqrt(p["s"] ** 2 + (k * ref["s"]) ** 2
                              + desc ** 2 * (rel_k ** 2 + ERRO_GEOMETRIA ** 2))
            resto = p["I"] - desc
            if resto <= 3 * s:
                concl = "Explicado pela liga" if desc else "Abaixo de 3 sigma"
            else:
                concl = "Pedra + liga" if desc > 0.05 * p["I"] else "Pedra"
            if ref and ref["raia"] != p["raia"]:
                concl = f"REVISAR: raias diferentes ({p['raia']} x {ref['raia']})"
        saida.append({"a": a, "I": p["I"], "liga": desc, "resto": resto, "s3": 3 * s,
                      "concl": concl, "bruto": p["teor"] * max(resto, 0) / p["I"]
                      if concl.startswith("Pedra") else 0.0})
    soma = sum(x["bruto"] for x in saida)
    for x in saida:
        x["pct"] = 100 * x["bruto"] / soma if soma else 0.0
    return k, sorted(saida, key=lambda x: -x["pct"])


def main():
    try:
        arquivos = sorted(glob.glob("*.txt"))
        ligas = [f for f in arquivos if os.path.basename(f).lower().startswith("liga")]
        if len(ligas) != 1:
            raise FileNotFoundError("Deixe na pasta UM arquivo de metal, com nome iniciado "
                                    f"por 'liga' (encontrados: {len(ligas)}).")
        liga = ler(ligas[0])
        if MARCADOR not in liga:
            raise ValueError(f"{MARCADOR} não aparece no arquivo da liga: sem marcador, "
                             "não há como descontar.")
        with open("RESULTADO_DESCONTO_LIGA.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["Pedra", "Analito", "Intensidade medida", "Parte da liga",
                        "Restante (pedra)", "3 sigma", "Conclusão", "% aproximada na pedra"])
            for arq in (x for x in arquivos if x not in ligas):
                nome = os.path.splitext(os.path.basename(arq))[0]
                try:
                    k, linhas = descontar(ler(arq), liga)
                except Exception as e:
                    print(f"\n❌ {nome}: {e}")
                    continue
                print(f"\n=== {nome} ===  metal no feixe: {100 * k:.1f} % do sinal da liga pura")
                if k > 0.3:
                    print("⚠ Muito metal no feixe: reposicionar a pedra e medir de novo.")
                print(f"{'':8}{'medido':>10}{'liga':>10}{'pedra':>10}{'± 3σ':>10}{'% aprox.':>10}  conclusão")
                for x in linhas:
                    print(f"{x['a']:8}{x['I']:10.4f}{x['liga']:10.4f}{x['resto']:10.4f}"
                          f"{x['s3']:10.4f}{x['pct']:10.2f}  {x['concl']}")
                    w.writerow([nome, x["a"]] + [f"{x[c]:.4f}".replace(".", ",")
                                for c in ("I", "liga", "resto", "s3")]
                               + [x["concl"], f"{x['pct']:.3f}".replace(".", ",")])
        print("\n✔ Tabela salva em RESULTADO_DESCONTO_LIGA.csv")
    except Exception as e:
        print(f"\n❌ Erro: {e}")
    finally:
        input("\nPressione Enter para finalizar...")


if __name__ == "__main__":
    main()
