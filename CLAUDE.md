# RNGEMAS-Site (XRF Analytics)

Site estático em português do Brasil que lê o `.txt` do Shimadzu EDX-720 e gera o gráfico de composição química (FRX) e verifica a autenticidade de laudos. Hospedado no Render, a partir do repositório https://github.com/Tenorioos/RNGEMAS-Site. Responda sempre em português do Brasil.

## Estrutura
- `site/`: única pasta publicada. HTML, CSS e JavaScript puros, sem build nem framework.
  - `js/leitura.js`: lê o .txt. `js/grafico.js`: estado e desenho em canvas. `js/verificacao.js`: laudos. `js/app.js`: eventos e navegação. São scripts comuns que dividem o escopo global; a ordem no `index.html` importa.
  - `registros.json`: laudos cifrados. Só o `registrar_laudo.py` deve alterar.
- `codigos/`: scripts Python do TenorioXRF. Saíram do site em 28/12/2026 e não são publicados.
- `ferramentas/registrar_laudo.py`: registra, vincula PDF e cancela laudos.
- `privado/`: códigos e QR codes dos laudos. Ignorada pelo Git.
- `referencia/`: script original, só para consulta. Descarta linhas em ppm e óxidos com número; não reaproveite a expressão regular dele.
- `exemplos/`: arquivos .txt simulados, usados nos testes.

## Comandos
- Ver o site: `python -m http.server 8000 -d site` e abrir http://localhost:8000 (abrir o arquivo direto não funciona).
- Testes: `node --test` (Node 20 ou mais novo).
- Registrar laudo: `python ferramentas/registrar_laudo.py`

## Regras
- Nunca faça commit de nada em `privado/`, de PDFs de laudo, nem de nomes ou dados de clientes. Confira `git status` antes de cada commit.
- Peça confirmação antes de `git push`: ele publica o site.
- Os arquivos do usuário são lidos no navegador. Não envie .txt, foto ou PDF a servidor algum.
- Escape com `esc()` ou use `textContent` para qualquer texto vindo de arquivo ou do registro.
- A cifra do registro precisa ser igual em `verificacao.js` e `registrar_laudo.py`: PBKDF2-SHA256, sal `xrf-analytics-laudos-v1`, 200.000 voltas, 48 bytes (16 de identificador, 32 de chave), AES-GCM com IV de 12 bytes. Mudar isso invalida os laudos já emitidos.
- O endereço `#laudo-XXXX-XXXX-XXXX` está nos QR codes impressos. Não mude esse formato.
- Cada laudo fica duas vezes no registro, com a mesma cifra: pelo código e pelo segredo `N` + número só com letras e algarismos em maiúsculas + `D` + data da análise em ddmmaaaa (ex.: `NRNG0042026D05032026`). `segredoNumero()` em `verificacao.js` e `segredo_numero()` no script precisam continuar iguais. O site pede número + data; o código fica como alternativa e para o QR.

## Regras de FRX
- 1 % = 10.000 ppm. A coluna Std.Dev. é 1 sigma; abaixo de 3 sigma o elemento é "não detectado".
- Linhas com `Fix` são do filme (C3H6), não da amostra. `ug/cm2` indica modo filme fino: mantenha o aviso vermelho no gráfico.
- Tc, Pm, Po, At, Rn, Fr, Ra, Ac e Pa ficam fora do gráfico, com nota.
- Não apresente teor de ouro por FRX como definitivo.

## Visual
A mesma identidade dos laudos da NR Gems: preto e branco, Public Sans, faixa preta no topo e no rodapé, rótulos em caixa alta como nos campos do laudo, botões retos. A foto `site/img/ametista.jpg` (a primeira gema da NR Gems) é a única cor forte; o roxo (#5b2d8e) aparece só nas barras do gráfico, em links e no foco. Evite enfeites genéricos: itálico colorido em título, rótulos dourados, losangos, ícones decorativos. Textos diretos e concretos. Cores em variáveis no topo de `estilo.css`. Precisa funcionar em 360 px, no modo claro e no escuro.
