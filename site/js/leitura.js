// Leitura do .txt exportado pelo Shimadzu EDX-720
const $ = (i) => document.getElementById(i);
const ART = new Set(["Tc", "Pm", "Po", "At", "Rn", "Fr", "Ra", "Ac", "Pa"]),
  base = (a) => (a.match(/^[A-Z][a-z]?/) || [a])[0];
const num = (t) => {
  if (t.includes(",") && t.includes("."))
    t =
      t.lastIndexOf(",") > t.lastIndexOf(".")
        ? t.replace(/\./g, "").replace(",", ".")
        : t.replace(/,/g, "");
  return parseFloat(t.replace(",", "."));
};
const nf = (v, d) =>
  v.toLocaleString("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d });
const fp = (v) => nf(v, v >= 100 ? 0 : v >= 10 ? 1 : 2),
  pc = (v) => nf(v, v >= 0.1 ? 2 : v >= 0.01 ? 3 : 4) + "%";
function ler(txt, arq) {
  const R = { an: [], filme: /ug\/cm2/.test(txt) };
  R.nome = (txt.match(/^Sample[ \t]*:[ \t]*(\S.*?)\s*$/m) || [])[1] || arq.replace(/\.txt$/i, "");
  let on = false,
    fs = 3;
  for (const l of txt.split(/\r?\n/)) {
    if (l.includes("Quantitative Result")) {
      on = true;
      continue;
    }
    if (!on) continue;
    if (l.startsWith("------") && R.an.length) break;
    if (/\sFix\s/.test(l)) continue;
    if (/3[\s-]*sig/i.test(l)) fs = 1;
    const m = l
      .trim()
      .match(
        /^([A-Z][A-Za-z0-9]*)\s+([\d.,]+)\s*(?:wt|mass)?\s*(%|ppm|ppb)(?:\s*[[(]\s*([\d.,]+)\s*[\])])?/i,
      );
    if (!m) continue;
    const f = { "%": 1e4, ppm: 1, ppb: 0.001 }[m[3].toLowerCase()],
      ppm = num(m[2]) * f,
      s = m[4] ? num(m[4]) * f * fs : null;
    if (ppm > 0) R.an.push({ a: m[1], ppm, ok: s === null || ppm > s, art: ART.has(base(m[1])) });
  }
  if (!R.an.some((d) => d.ok && !d.art))
    throw Error("não encontrei teores na seção “Quantitative Result”");
  R.an.sort((x, y) => y.ppm - x.ppm);
  return R;
}
