# RNGEMAS-Site

Gráfico de composição química por FRX (Shimadzu EDX-720) e verificação de laudos. Site no ar: https://rngemas-site.onrender.com

## Ver no computador
```
python -m http.server 8000 -d site
```
Abra http://localhost:8000.

## Primeira publicação
Dentro desta pasta:
```
git init -b main
git add .
git status
git commit -m "Primeira versão do site"
git remote add origin https://github.com/Tenorioos/RNGEMAS-Site.git
git push -u origin main
```
No `git status`, a pasta `privado/` deve mostrar só o `LEIA-ME.txt`.

Se o repositório já tiver algum arquivo (um README, por exemplo), o push será recusado. Nesse caso, clone o repositório e copie o conteúdo desta pasta para dentro dele.

## Render
New > Static Site, conecte o repositório, deixe **Build Command** vazio e use `site` em **Publish Directory**. Cada push atualiza o site.

## Registrar um laudo
1. `pip install -r requirements.txt` (uma vez).
2. Preencha `ENDERECO` em `ferramentas/registrar_laudo.py` com o endereço definitivo do site.
3. `python ferramentas/registrar_laudo.py`, opção 1: gera o código e o QR code em `privado/`.
4. Coloque os dois no laudo, gere o PDF, assine e vincule pela opção 2.
   O cliente confere no site pelo número do laudo + data da análise, ou pelo QR code.
   Laudos registrados antes da consulta por número: use a opção 4 (pede o código).
5. Envie `site/registros.json` ao GitHub.
