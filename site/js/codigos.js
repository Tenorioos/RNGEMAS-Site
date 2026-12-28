// Download de arquivos e seção "Os códigos em Python"
function salvar(nome, blob) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = nome;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}
// Para oferecer outro código: coloque o arquivo em site/codigos/ e acrescente uma linha aqui.
const CODIGOS = [
  [
    "TenorioXRF-Scan-ppm.py",
    "Lê todos os .txt da pasta e gera um painel em ppm por amostra, com incerteza, avisos e tabela.",
  ],
  [
    "TenorioXRF-Desconto-Liga.py",
    "Para gemas cravadas: desconta a liga metálica e diz de onde vem cada elemento. Ainda não validado com padrões.",
  ],
];
CODIGOS.forEach(async ([nome, texto]) => {
  const art = document.createElement("article");
  art.className = "code";
  art.innerHTML = `<h3>${nome}</h3><p>${texto}</p><div class="bar"><a class="bt go" href="codigos/${nome}" download>Baixar .py</a><button>Copiar código</button><span role="status"></span></div><details><summary>Ver código</summary><pre tabindex="0"></pre></details>`;
  $("lista").append(art);
  const aviso = art.querySelector("span"),
    pre = art.querySelector("pre");
  try {
    const r = await fetch("codigos/" + nome);
    if (!r.ok) throw 0;
    pre.textContent = await r.text();
  } catch {
    pre.textContent = "Não foi possível carregar o código agora.";
    art.querySelector("button").disabled = true;
  }
  art.querySelector("button").onclick = () =>
    navigator.clipboard.writeText(pre.textContent).then(
      () => {
        aviso.textContent = "Copiado.";
      },
      () => {
        aviso.textContent = "Não consegui copiar. Abra o código e selecione o texto.";
      },
    );
});
