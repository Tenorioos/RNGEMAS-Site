// Verificação de laudos. O formato precisa ser igual ao de ferramentas/registrar_laudo.py
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";"),
  hex = (b) => [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, "0")).join(""),
  limpar = (s) => s.toUpperCase().replace(/[^A-Z0-9]/g, "");
let laudo = null,
  vez = 0;
async function abrirLaudo(cod) {
  const te = new TextEncoder(),
    k = await crypto.subtle.importKey("raw", te.encode(cod), "PBKDF2", false, ["deriveBits"]);
  const d = await crypto.subtle.deriveBits(
    {
      name: "PBKDF2",
      hash: "SHA-256",
      salt: te.encode("xrf-analytics-laudos-v1"),
      iterations: 200000,
    },
    k,
    384,
  );
  const r = await fetch("registros.json", { cache: "no-store" });
  if (!r.ok) throw Error("registro");
  const h = (await r.json())[hex(d.slice(0, 16))];
  if (!h) return null;
  const b = Uint8Array.from(h.match(/../g), (x) => parseInt(x, 16)),
    a = await crypto.subtle.importKey("raw", d.slice(16), "AES-GCM", false, ["decrypt"]);
  return JSON.parse(
    new TextDecoder().decode(
      await crypto.subtle.decrypt({ name: "AES-GCM", iv: b.slice(0, 12) }, a, b.slice(12)),
    ),
  );
}
function certificado(l) {
  const ok = l.situacao === "valido",
    c = [
      ["Número do laudo", l.numero],
      ["Data da análise", l.data],
      ["Código da amostra", l.amostra],
      ["Massa", l.massa],
      ["Métodos", l.metodos],
      ["Registrado em", l.registrado],
      ["Responsável técnica", l.responsavel],
      ["CREA", l.crea],
    ].filter((x) => x[1]);
  $("cert").innerHTML =
    `<div class="selo${ok ? "" : " nao"}"><svg viewBox="0 0 58 58" aria-hidden="true"><path d="M19 3h20l16 16v20L39 55H19L3 39V19z"/><path d="${ok ? "M18 30l8 8 15-17" : "M20 20l18 18M38 20L20 38"}"/></svg><div><h2>${l.exemplo ? "Exemplo de laudo autêntico" : ok ? "Laudo autêntico" : "Laudo cancelado"}</h2><p>${ok ? "Registro encontrado. Compare os dados abaixo com o laudo em mãos." : "Este laudo foi emitido, mas não vale mais." + (l.motivo ? " Motivo: " + esc(l.motivo) : "")}</p></div></div>
  <dl><div class="tudo"><dt>Conclusão registrada</dt><dd>${esc(l.conclusao)}</dd></div>${c.map(([t, v]) => `<div><dt>${t}</dt><dd>${esc(v)}</dd></div>`).join("")}</dl>` +
    (l.pdf
      ? `<div class="pdf"><h3>Confira também o PDF</h3><label class="drop"><b>Solte aqui o PDF recebido</b><span>o arquivo não sai do seu navegador</span><input type="file" id="f-pdf" accept="application/pdf,.pdf" aria-label="Selecionar PDF do laudo"></label><output id="m-pdf"></output></div>`
      : "");
  $("cert").hidden = false;
  if (l.pdf) {
    $("f-pdf").onchange = (e) => {
      conferir(e.target.files[0]);
      e.target.value = "";
    };
  }
}
async function conferir(f) {
  if (!f || !laudo?.pdf) return;
  const l = laudo,
    h = hex(await crypto.subtle.digest("SHA-256", await f.arrayBuffer()));
  if (l !== laudo) return;
  $("m-pdf").textContent =
    h === l.pdf
      ? `${f.name} é idêntico ao PDF registrado.`
      : `${f.name} é diferente do PDF registrado. Pode ter sido alterado, ou salvo de novo por outro programa. Peça o original à NR Gems.`;
}
// Dois jeitos de abrir o mesmo registro: o código do QR ou o número do laudo com a data da análise.
let porCodigo = false;
function trocarModo(cod) {
  porCodigo = cod;
  $("m-num").hidden = cod;
  $("m-cod").hidden = !cod;
  $("troca").textContent = cod ? "Usar número e data" : "Tenho o código do QR";
  $("m-ver").textContent = "";
}
// Igual a segredo_numero() em registrar_laudo.py
const segredoNumero = (numero, iso) => {
  const [a, m, d] = iso.split("-");
  return "N" + limpar(numero) + "D" + d + m + a;
};
async function verificar() {
  const eu = ++vez,
    aviso = (t) => {
      $("m-ver").textContent = t;
    };
  laudo = null;
  $("cert").hidden = true;
  aviso("");
  let segredo;
  if (porCodigo) {
    const c = limpar($("cod").value);
    if (c.length !== 12) return aviso(`O código tem 12 letras e números. Você digitou ${c.length}.`);
    if (/[01IO]/.test(c)) return aviso("O código não usa 0, 1, I nem O. Confira esses caracteres.");
    segredo = c;
  } else {
    const n = $("num").value,
      d = $("dat").value;
    if (!limpar(n)) return aviso("Digite o número do laudo.");
    if (!/^\d{4}-\d{2}-\d{2}$/.test(d)) return aviso("Informe a data da análise impressa no laudo.");
    segredo = segredoNumero(n, d);
  }
  aviso("Verificando...");
  try {
    const l = await abrirLaudo(segredo);
    if (eu !== vez) return;
    if (!l)
      return aviso(
        porCodigo
          ? "Código não encontrado no registro. Confira a digitação."
          : "Nenhum laudo com esse número nessa data. Confira os dois no papel.",
      );
    laudo = l;
    aviso("");
    certificado(l);
    $("s-ver").scrollIntoView();
  } catch {
    if (eu === vez)
      aviso("Não consegui consultar o registro agora. Isso não diz nada sobre o laudo; tente de novo.");
  }
}
