// Envio de arquivos, botões e navegação
async function mostrar() {
  $("msg").textContent = "";
  R = null;
  foto = null;
  if (E.foto)
    try {
      foto = await img(E.foto.t);
    } catch {
      E.foto = null;
    }
  quando =
    quando ||
    new Date().toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" }).replace(",", "");
  try {
    R = E.txt ? ler(E.txt.t, E.txt.n) : ler(EXEMPLO, "");
  } catch (e) {
    $("msg").textContent = `Não foi possível ler ${E.txt.n}: ${e.message}.`;
  }
  $("d-txt").textContent = E.txt ? E.txt.n : "Arquivo TXT";
  $("d-foto").textContent = E.foto ? E.foto.n : "Foto da amostra";
  $("mini").hidden = !E.foto;
  $("ico").toggleAttribute("hidden", !!E.foto);
  if (E.foto) $("mini").src = E.foto.t;
  $("h-res").textContent = E.txt ? "Seu resultado" : "Exemplo de resultado";
  $("novo").hidden = !E.txt;
  $("resultado").hidden = !R || !$("a-ver").hidden;
  if (!E.txt) foto = null;
  desenhar();
}
async function receber(fs) {
  let er = "";
  const temTxt = fs.some((f) => /\.txt$/i.test(f.name));
  if (E.txt && temTxt) E.foto = null; // amostra nova: não herda a foto anterior
  for (const f of fs) {
    if (/\.txt$/i.test(f.name) || f.type === "text/plain") {
      E.txt = { n: f.name, t: await f.text() };
      quando = "";
    } else if (f.type.startsWith("image/") || /\.(jpe?g|png|webp|heic)$/i.test(f.name)) {
      const u = URL.createObjectURL(f);
      try {
        const i = await img(u),
          k = Math.min(1, 1100 / Math.max(i.width, i.height)),
          c = document.createElement("canvas");
        c.width = i.width * k;
        c.height = i.height * k;
        c.getContext("2d").drawImage(i, 0, 0, c.width, c.height);
        E.foto = { n: f.name, t: c.toDataURL("image/jpeg", 0.9) };
      } catch {
        er = `Não consegui abrir ${f.name}. Use JPG ou PNG.`;
      }
      URL.revokeObjectURL(u);
    } else er = `${f.name} não é um TXT nem uma foto.`;
  }
  await mostrar();
  if (er) $("msg").textContent = er;
  else if (E.txt && R) $("resultado").scrollIntoView();
  else if (!E.txt) $("msg").textContent = "Foto recebida. Agora arraste o TXT.";
}
document.querySelectorAll(".drop").forEach((z) => {
  z.ondragover = () => z.classList.add("on");
  z.ondragleave = z.ondrop = () => z.classList.remove("on");
});
addEventListener("dragover", (e) => e.preventDefault());
addEventListener("drop", (e) => {
  e.preventDefault();
  if (!$("a-ver").hidden) {
    conferir(e.dataTransfer.files[0]);
    return;
  }
  if (e.dataTransfer.files.length) receber([...e.dataTransfer.files]);
});
for (const i of ["f-txt", "f-foto"])
  $(i).onchange = async (e) => {
    const f = [...e.target.files];
    e.target.value = "";
    if (f.length) await receber(f);
  };
$("u-pct").onclick = () => {
  E.un = "%";
  desenhar();
};
$("u-ppm").onclick = () => {
  E.un = "ppm";
  desenhar();
};
$("novo").onclick = async () => {
  E.txt = E.foto = null;
  quando = "";
  await mostrar();
  $("inicio").scrollIntoView();
};
function salvar(nome, blob) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = nome;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}
$("png").onclick = () =>
  $("cv").toBlob((b) => salvar(R.nome.replace(/[^\p{L}\d._-]+/gu, "_") + "_composicao.png", b));
$("troca").onclick = () => {
  trocarModo(!porCodigo);
  $(porCodigo ? "cod" : "num").focus();
};
$("vf").onsubmit = (e) => {
  e.preventDefault();
  verificar();
};
function rota() {
  const h = location.hash.slice(1),
    v = /^(verificar$|laudo-)/i.test(h);
  $("a-graf").hidden = v;
  $("a-ver").hidden = $("s-ver").hidden = !v;
  $("resultado").hidden = v || !R;
  $("fatos").hidden = v;
  if (/^laudo-/i.test(h)) {
    trocarModo(true);
    $("cod").value = h.slice(6).toUpperCase();
    verificar();
  } else if (v) scrollTo(0, 0);
  else if (h) $(h)?.scrollIntoView();
  desenhar();
}
addEventListener("hashchange", rota);
mostrar().then(() => {
  if (location.hash) rota();
});
