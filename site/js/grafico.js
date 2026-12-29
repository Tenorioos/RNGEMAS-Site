// Estado da página e desenho do gráfico em canvas
const E = { txt: null, foto: null, un: "%" };
let R = null,
  foto = null,
  quando = "",
  marca = null;
const EXEMPLO =
  "Sample : Exemplo simulado\nQuantitative Result\n" +
  [
    ["Si", 44.8],
    ["Al", 21.4],
    ["Fe", 12.6],
    ["K", 9.3],
    ["Ca", 5.2],
    ["Mn", 3.1],
    ["Ti", 1.9],
    ["Zr", 0.82],
    ["Rb", 0.41],
    ["Sr", 0.27],
    ["Zn", 0.13],
    ["Cu", 0.07],
  ]
    .map((r) => `${r[0]}  ${r[1]} %  ( ${(r[1] * 0.01).toFixed(4)})`)
    .join("\n");
const img = (u) =>
  new Promise((ok, er) => {
    const i = new Image();
    i.onload = () => ok(i);
    i.onerror = er;
    i.src = u;
  });
img($("logo").src).then((i) => {
  marca = i;
  desenhar();
});
document.fonts?.load &&
  Promise.all(
    ['700 60px "Public Sans"', '400 26px "Public Sans"', '600 26px "Public Sans"'].map((f) =>
      document.fonts.load(f),
    ),
  ).then(
    () => desenhar(),
    () => {},
  );

const RESSALVA_AU = "Au: leitura dentro da margem de erro, presença não confirmada.";
function desenhar() {
  if (!R) return;
  const cv = $("cv"),
    W = 2000,
    H = 1240 + (R.filme ? 40 : 0);
  cv.width = W;
  cv.height = H;
  const x = cv.getContext("2d"),
    F = '"Public Sans","Segoe UI",Arial,sans-serif',
    S = F,
    INK = "#111111",
    SO = "#5a5a5a";
  // O Au entra mesmo abaixo de 3σ, com a ressalva no rodapé da imagem
  const it = R.an.filter((d) => (d.ok || d.a === "Au") && !d.art),
    pp = E.un === "ppm",
    val = (d) => (pp ? d.ppm : d.ppm / 1e4),
    rot = (d) => (pp ? fp(d.ppm) : pc(d.ppm / 1e4)),
    top = val(it[0]) * 1.13,
    n = it.length;
  const T = (s, a, b, f, al = "center", c = INK, fam = F) => {
      x.font = f + " " + fam;
      x.textAlign = al;
      x.fillStyle = c;
      x.fillText(s, a, b);
    },
    rr = (a, b, w, h, r) => {
      x.beginPath();
      x.roundRect(a, b, w, h, r);
    };
  x.fillStyle = "#fff";
  x.fillRect(0, 0, W, H);
  const L = pp ? 210 : 150,
    M = 70,
    y0 = 230,
    y1 = 1100,
    lado = 430,
    fx = W - M - lado,
    fy = 44,
    lm = 150, // largura da logo; com foto, ela fica centralizada logo abaixo
    lh = marca ? (lm * marca.height) / marca.width : 0,
    lx = foto ? fx + (lado - lm) / 2 : W - M - lm,
    ly = foto ? fy + lado + 28 : 40,
    fim = foto ? ly + lh : 0;
  let xr = W - M,
    tf = 66;
  x.font = `700 ${tf}px ${S}`;
  while (tf > 30 && x.measureText(R.nome).width > (foto ? fx - M - 40 : W - 2 * M - 210)) x.font = `700 ${--tf}px ${S}`;
  T("COMPOSIÇÃO QUÍMICA (FRX)", M, 72, "700 26px", "left", SO);
  T(R.nome, M, 140, `700 ${tf}px`, "left", INK, S);
  T("Gerado em " + quando, M, 184, "400 26px", "left", SO);
  const Y = (v) => y1 - ((y1 - y0) * v) / top,
    slot = () => (xr - L) / n;
  if (foto && it.some((d, i) => L + (i + 1) * slot() > fx - 16 && Y(val(d)) - 50 < fim + 16))
    xr = fx - 36;
  const bruto = top / 6,
    mg = 10 ** Math.floor(Math.log10(bruto)),
    ps = [1, 2, 2.5, 5, 10].map((k) => k * mg).find((k) => k >= bruto);
  for (let v = 0; v <= top; v += ps) {
    x.fillStyle = v ? "#e6e6e6" : "#111111";
    x.fillRect(L, Y(v) - 1, xr - L, 2);
    T(
      nf(v, ps < 1 ? Math.ceil(-Math.log10(ps)) : ps % 1 ? 1 : 0),
      L - 18,
      Y(v) + 9,
      "400 26px",
      "right",
      SO,
    );
  }
  x.save();
  x.translate(pp ? 42 : 62, (y0 + y1) / 2);
  x.rotate(-Math.PI / 2);
  T(pp ? "Concentração (ppm)" : "Porcentagem (%)", 0, 0, "400 28px", "center", SO);
  x.restore();
  const s = slot(),
    mx = Math.max(...it.map((d) => rot(d).length)),
    fr = Math.max(13, Math.min(28, s / (mx * 0.6))),
    b = Math.min(s * 0.62, 150),
    g = x.createLinearGradient(0, y0, 0, y1);
  g.addColorStop(0, "#5b2d8e");
  g.addColorStop(1, "#4b2479");
  it.forEach((d, i) => {
    const cx = L + (i + 0.5) * s,
      h = Math.max(4, y1 - Y(val(d)));
    x.fillStyle = g;
    x.beginPath();
    x.roundRect(cx - b / 2, y1 - h, b, h, [Math.min(2, h), Math.min(2, h), 0, 0]);
    x.fill();
    T(rot(d), cx, y1 - h - 14, `600 ${fr}px`);
    T(
      d.a,
      cx,
      y1 + 48,
      `400 ${Math.max(16, Math.min(36, s / (Math.max(2, d.a.length) * 0.62)))}px`,
      "center",
      INK,
      S,
    );
  });
  if (foto) {
    const q = Math.min(foto.width, foto.height);
    x.save();
    x.shadowColor = "#0000";
    x.shadowBlur = 40;
    x.shadowOffsetY = 16;
    x.fillStyle = "#fff";
    rr(fx, fy, lado, lado, 0);
    x.fill();
    x.restore();
    x.save();
    rr(fx, fy, lado, lado, 0);
    x.clip();
    x.drawImage(foto, (foto.width - q) / 2, (foto.height - q) / 2, q, q, fx, fy, lado, lado);
    x.restore();
    x.lineWidth = 5;
    x.strokeStyle = INK;
    x.strokeRect(fx, fy, lado, lado);
  }
  if (marca) {
    if (foto) {
      x.fillStyle = "#fff"; // apaga as linhas de grade atrás da logo
      x.fillRect(lx - 20, ly - 10, lm + 40, lh + 20);
    }
    x.filter = "invert(1)";
    x.drawImage(marca, lx, ly, lm, lh);
    x.filter = "none";
  }
  // Au abaixo de 3σ: a barra aparece, mas a imagem diz que não está confirmado
  const semAu = R.an.some((d) => d.a === "Au" && !d.ok && !d.art);
  if (semAu) T(RESSALVA_AU, M, 1196, "400 26px", "left", SO);
  if (R.filme)
    T(
      "Medida em modo filme fino: em rocha ou areia, os teores são apenas indicativos.",
      M,
      H - 46,
      "600 28px",
      "left",
      "#a32020",
    );
  cv.setAttribute(
    "aria-label",
    "Composição química de " + R.nome + ": " + it.map((d) => d.a + " " + rot(d)).join(", ") + (semAu ? ". " + RESSALVA_AU : ""),
  );
  $("u-pct").setAttribute("aria-pressed", !pp);
  $("u-ppm").setAttribute("aria-pressed", pp);
  const m = E.txt ? "" : "Valores inventados, só para mostrar o formato. ",
    a = R.an.filter((d) => d.art).map((d) => d.a),
    c = R.an.filter((d) => !d.ok && !d.art && d.a !== "Au").map((d) => d.a);
  const nd = it.filter((d) => d.ok).length;
  $("sub").textContent = m + `${nd} ${nd === 1 ? "elemento detectado" : "elementos detectados"}.`;
  // A nota é só para quem opera: fica na página, nunca no canvas (PNG). O Au já está na imagem
  $("nota").textContent =
    (a.length || c.length ? "Só nesta tela, não sai no PNG. " : "") +
    (a.length ? `Fora do gráfico por identificação improvável: ${a.join(", ")}. ` : "") +
    (c.length ? `Não detectados (abaixo de 3σ): ${c.join(", ")}.` : "");
}
