"""Registro de laudos para a página de verificação do XRF Analytics.

Instalar uma vez:  pip install -r requirements.txt
Cada laudo fica no registro duas vezes, com a mesma cifra: uma aberta pelo
código do QR e outra pelo número do laudo junto com a data da análise.

Arquivos gerados:
  site/registros.json           -> vai para o site (cifrado, não expõe dados)
  privado/codigos_PRIVADO.csv   -> NÃO publicar: guarda o código de cada laudo
  privado/QR_<laudo>.png        -> colar no laudo, junto com o código
"""
import csv
import datetime
import hashlib
import json
import os
import re
import secrets

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# Endereço definitivo do site. Preencha ANTES de imprimir o primeiro QR code.
ENDERECO = "https://rngemas-site.onrender.com/"

RESPONSAVEL = "Camila Louyse Oliveira da Rocha"
CREA = "2122990678"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRO = os.path.join(RAIZ, "site", "registros.json")
PASTA = os.path.join(RAIZ, "privado")            # ignorada pelo Git
PRIVADO = os.path.join(PASTA, "codigos_PRIVADO.csv")
LETRAS = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"     # sem 0, 1, I e O
SAL = b"xrf-analytics-laudos-v1"
VOLTAS = 200_000


def limpar(codigo):
    return re.sub(r"[^A-Z0-9]", "", codigo.upper())


def chaves(codigo):
    """Do código saem o identificador do registro e a chave que o abre."""
    d = hashlib.pbkdf2_hmac("sha256", limpar(codigo).encode(), SAL, VOLTAS, 48)
    return d[:16].hex(), d[16:]


def normalizar_data(texto):
    """Aceita 5/3/2026, 05-03-2026 ou 05.03.2026 e devolve 05/03/2026."""
    m = re.fullmatch(r"\s*(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\s*", texto or "")
    if not m:
        raise ValueError(f"data da análise inválida: {texto!r}. Use dd/mm/aaaa")
    d, mes, a = (int(x) for x in m.groups())
    return datetime.date(a, mes, d).strftime("%d/%m/%Y")


def segredo_numero(numero, data):
    """Igual a segredoNumero() em site/js/verificacao.js."""
    d, mes, a = normalizar_data(data).split("/")
    return "N" + limpar(numero) + "D" + d + mes + a


def ler_registro():
    if not os.path.exists(REGISTRO):
        return {}
    with open(REGISTRO, encoding="utf-8") as f:
        return json.load(f)


def gravar(reg, codigo, dados):
    ident, chave = chaves(codigo)
    iv = secrets.token_bytes(12)
    texto = json.dumps(dados, ensure_ascii=False).encode()
    reg[ident] = (iv + AESGCM(chave).encrypt(iv, texto, None)).hex()
    temporario = REGISTRO + ".tmp"
    with open(temporario, "w", encoding="utf-8") as f:
        json.dump(reg, f, indent=1)
    os.replace(temporario, REGISTRO)


def gravar_ambos(reg, codigo, dados):
    """Grava pelo código e pelo número + data. Devolve False se a data não servir."""
    gravar(reg, codigo, dados)
    try:
        segredo = segredo_numero(dados["numero"], dados["data"])
    except ValueError:
        return False
    gravar(reg, segredo, dados)
    return True


def abrir(reg, codigo):
    ident, chave = chaves(codigo)
    if ident not in reg:
        raise ValueError("código não encontrado no registro")
    b = bytes.fromhex(reg[ident])
    return json.loads(AESGCM(chave).decrypt(b[:12], b[12:], None))


def registrar(reg, dados):
    """Cria o registro e devolve o código no formato XXXX-XXXX-XXXX."""
    if chaves(segredo_numero(dados["numero"], dados["data"]))[0] in reg:
        raise ValueError("já existe um laudo com esse número e essa data")
    puro = "".join(secrets.choice(LETRAS) for _ in range(12))
    codigo = "-".join(puro[i:i + 4] for i in (0, 4, 8))
    dados = {**dados, "situacao": "valido",
             "registrado": datetime.date.today().strftime("%d/%m/%Y")}
    gravar_ambos(reg, codigo, dados)
    os.makedirs(PASTA, exist_ok=True)
    novo = not os.path.exists(PRIVADO)
    with open(PRIVADO, "a", newline="", encoding="utf-8-sig" if novo else "utf-8") as f:
        w = csv.writer(f, delimiter=";")
        if novo:
            w.writerow(["Laudo", "Amostra", "Código", "Registrado em"])
        w.writerow([dados["numero"], dados["amostra"], codigo, dados["registrado"]])
    return codigo


def vincular_pdf(reg, codigo, caminho):
    """Guarda a impressão digital do PDF final, já assinado."""
    dados = abrir(reg, codigo)
    with open(caminho, "rb") as f:
        dados["pdf"] = hashlib.sha256(f.read()).hexdigest()
    gravar_ambos(reg, codigo, dados)
    return dados


def cancelar(reg, codigo, motivo):
    dados = abrir(reg, codigo)
    dados.update(situacao="cancelado", motivo=motivo)
    gravar_ambos(reg, codigo, dados)
    return dados


def gerar_qr(numero, codigo):
    import qrcode
    os.makedirs(PASTA, exist_ok=True)
    nome = os.path.join(PASTA, "QR_" + re.sub(r"[^\w.-]+", "_", numero) + ".png")
    qrcode.make(f"{ENDERECO.rstrip('/')}/#laudo-{codigo}").save(nome)
    return nome


def main():
    print("1  Registrar laudo novo\n2  Vincular o PDF final (depois de assinar)\n3  Cancelar laudo\n"
          "4  Liberar consulta por número e data (laudo registrado antes dessa opção)")
    op = input("Opção: ").strip()
    try:
        reg = ler_registro()
        if op == "1":
            campos = [("numero", "Número do laudo"), ("data", "Data da análise (dd/mm/aaaa)"),
                      ("amostra", "Código da amostra"), ("massa", "Massa"),
                      ("metodos", "Métodos (ex.: FRX, densidade)"),
                      ("conclusao", "Conclusão, em uma frase")]
            dados = {c: input(f"{t}: ").strip() for c, t in campos}
            if not dados["numero"] or not dados["conclusao"]:
                raise ValueError("número e conclusão são obrigatórios")
            dados["data"] = normalizar_data(dados["data"])
            dados.update(responsavel=RESPONSAVEL, crea=CREA)
            codigo = registrar(reg, dados)
            print(f"\n✔ Código do laudo {dados['numero']}: {codigo}")
            if ENDERECO:
                print("✔ QR code salvo em", gerar_qr(dados["numero"], codigo))
            else:
                print("⚠ QR não gerado: preencha ENDERECO no início deste arquivo.")
        elif op == "2":
            codigo = input("Código do laudo: ")
            d = vincular_pdf(reg, codigo, input("Caminho do PDF: ").strip().strip('"'))
            print("✔ PDF vinculado ao laudo", d["numero"])
        elif op == "3":
            codigo = input("Código do laudo: ")
            d = cancelar(reg, codigo, input("Motivo (aparece no site): ").strip())
            print("✔ Laudo cancelado:", d["numero"])
        elif op == "4":
            codigo = input("Código do laudo: ")
            d = abrir(reg, codigo)
            if not gravar_ambos(reg, codigo, d):
                raise ValueError(f"a data {d.get('data')!r} do laudo não está em dd/mm/aaaa")
            print(f"✔ Laudo {d['numero']} agora abre também pelo número e pela data {d['data']}")
        else:
            raise ValueError("opção inválida")
        print(f"\nAgora envie site/registros.json ao GitHub (git add, commit, push).\nNunca publique a pasta privado/.")
    except Exception as e:
        print(f"\n❌ {e}")
    input("\nPressione Enter para finalizar...")


if __name__ == "__main__":
    main()
