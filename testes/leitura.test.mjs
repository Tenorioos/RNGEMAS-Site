// Rodar: node --test
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const raiz = new URL("../", import.meta.url);
const arquivo = (p) => readFileSync(new URL(p, raiz), "utf8");
const ctx = vm.createContext({});
vm.runInContext(arquivo("site/js/leitura.js") + "\nglobalThis.ler = ler;", ctx);
const de = (r, a) => r.an.find((d) => d.a === a);

test("lê óxidos, % e ppm na mesma tabela", () => {
  const r = ctx.ler(arquivo("exemplos/bulk_simulado.txt"), "x.txt");
  assert.equal(r.nome, "Areia simulada");
  assert.equal(r.filme, false);
  assert.ok(Math.abs(de(r, "SiO2").ppm - 814200) < 1);
  assert.equal(de(r, "Zr").ppm, 610);
  assert.equal(de(r, "Au").ok, true);
  assert.equal(de(r, "As").ok, false, "abaixo de 3 sigma");
});

test("filme fino: ignora a camada do filme e marca o aviso", () => {
  const r = ctx.ler(arquivo("exemplos/filme_fino_simulado.txt"), "x.txt");
  assert.equal(r.filme, true);
  assert.equal(de(r, "C3H6"), undefined);
  assert.equal(r.an.length, 3);
  assert.equal(de(r, "Pm").art, true, "identificação improvável");
});

test("arquivo sem resultado gera erro", () => {
  assert.throws(() => ctx.ler("nada", "x.txt"));
});
