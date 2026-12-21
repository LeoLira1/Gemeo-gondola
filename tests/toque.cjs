// Teste da tela da loja com TOQUE de verdade (384 × 720), em Chromium. Uso: node tests/toque.cjs cena.html [pasta_do_three]
// cena.html = a cena já montada com dados (tests/test_toque.py monta com os dados de exemplo).
const { chromium } = require("playwright"), path = require("path"), assert = require("assert");
const [, , html, three] = process.argv;
(async () => {
  const nav = await chromium.launch({ args: ["--use-gl=swiftshader", "--enable-unsafe-swiftshader"] });
  const ctx = await nav.newContext({ viewport: { width: 384, height: 720 }, hasTouch: true, isMobile: true, deviceScaleFactor: 1 });
  const pg = await ctx.newPage(), erros = [];
  pg.on("pageerror", (e) => erros.push(String(e))); pg.on("console", (m) => { if (m.type() === "error") erros.push(m.text()); });
  if (three) await ctx.route("**/npm/three@0.128.0/**", (r) => r.fulfill({ path: path.join(three, path.basename(new URL(r.request().url()).pathname)), contentType: "text/javascript" }));
  await pg.goto("file://" + path.resolve(html)); await pg.waitForFunction("window.__loja && __loja.Detalhe");
  const cdp = await ctx.newCDPSession(pg), espera = (ms) => pg.waitForTimeout(ms);
  const T = (type, pts) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints: pts.map(([x, y], id) => ({ x, y, id })) });
  const toque = async (x, y) => { await T("touchStart", [[x, y]]); await T("touchEnd", []); await espera(120); };
  const arrasto = async (x, y, dx) => { await T("touchStart", [[x, y]]); await T("touchMove", [[x + dx / 2, y]]); await T("touchMove", [[x + dx, y]]); await T("touchEnd", []); await espera(120); };
  const tela = () => pg.evaluate(() => { const t = __loja.Detalhe.tela(); return { aberto: __loja.Detalhe.aberto, rot: t.v && t.v.rot, sel: t.sel && { cel: t.sel.cel, c: t.sel.p && t.sel.p.c, pos: t.sel.p && t.sel.p.pos }, face: t.face, andar: t.andar }; });
  const abrir = async (rot) => { await pg.evaluate((r) => __loja.Detalhe.abrir(__loja.D.vistas.find((v) => v.rot === r)), rot); await espera(150); };
  // onde está na tela, em pixels, um ponto da caixa/posição que não esteja encoberto
  const achar = (filtro) => pg.evaluate((f) => {
    const t = __loja.Detalhe.tela(), r = t.cv.getBoundingClientRect(), ray = new THREE.Raycaster(), quer = eval(f), cx = new Set(t.caixas);
    for (let y = -0.95; y < 0.95; y += 0.03) for (let x = -0.95; x < 0.95; x += 0.03) {
      ray.setFromCamera(new THREE.Vector2(x, y), t.cam);
      const c = ray.intersectObjects(t.caixas, false)[0], a = ray.intersectObjects(t.alvos, false)[0];
      if (document.elementFromPoint(r.left + (x + 1) / 2 * r.width, r.top + (1 - y) / 2 * r.height) !== t.cv) continue;
      if (quer(c && c.object.userData, a && a.object.userData.cel, t)) return [r.left + (x + 1) / 2 * r.width, r.top + (1 - y) / 2 * r.height];
    }
    return null;
  }, filtro);
  const passo = async (nome, fn) => { await fn(); console.log("ok  " + nome); };

  await passo("mapa: toque abre o cartão, com o botão Abrir", async () => {
    const pt = await pg.evaluate(() => { const l = __loja, c = document.querySelector("#gl"), r = c.getBoundingClientRect(), ray = new THREE.Raycaster();
      for (let y = 0.8; y > -0.8; y -= 0.02) for (let x = -0.8; x < 0.8; x += 0.02) { const px = r.left + (x + 1) / 2 * r.width, py = r.top + (1 - y) / 2 * r.height;
        if (document.elementFromPoint(px, py) !== c) continue; ray.setFromCamera(new THREE.Vector2(x, y), l.camera); if (ray.intersectObjects(l.hits, false)[0]) return [px, py]; } });
    assert(pt); await arrasto(pt[0], pt[1], 40);
    assert.equal(await pg.isVisible("#info .abrir"), false, "arrastar não pode selecionar");
    await T("touchStart", [pt, [pt[0] + 60, pt[1] + 60]]); await T("touchEnd", []); await espera(120);
    assert.equal(await pg.isVisible("#info .abrir"), false, "dois dedos não selecionam");
    const pt2 = await pg.evaluate(() => { const l = __loja, c = document.querySelector("#gl"), r = c.getBoundingClientRect(), ray = new THREE.Raycaster();
      for (let y = 0.6; y > -0.6; y -= 0.02) for (let x = -0.6; x < 0.6; x += 0.02) { const px = r.left + (x + 1) / 2 * r.width, py = r.top + (1 - y) / 2 * r.height;
        if (document.elementFromPoint(px, py) !== c) continue; ray.setFromCamera(new THREE.Vector2(x, y), l.camera); if (ray.intersectObjects(l.hits, false)[0]) return [px, py]; } });
    await toque(...pt2); assert(await pg.isVisible("#info .abrir"), "toque abre o cartão");
    await pg.tap("#info .abrir"); await espera(200); assert((await tela()).aberto);
    await pg.tap("#dVoltar"); assert(!(await tela()).aberto);
  });
  await passo("caixa mostra posição, nome, código e quantidade; vazia mostra 'vazia'", async () => {
    await abrir("E1");
    const p = await achar("(c) => c && c.p"); assert(p); await toque(...p);
    const t = await tela(); assert(t.sel && t.sel.c);
    const f = await pg.innerText("#dFicha"); assert(f.includes("Posição " + t.sel.pos) && f.includes(t.sel.c) && /un|sem contagem/.test(f), f);
    assert.equal(await pg.locator("#dLista .ln.sel").count(), 1);
    const comVazia = await pg.evaluate(() => __loja.D.vistas.filter((v) => { const n = new Set([...__loja.D.itens, ...__loja.D.fora].flatMap((i) => i.prod).filter((p) => p.slots && p.e === v.n).map((p) => p.pos)); return v.t === "estante" && v.pos.length > n.size; }).map((v) => v.rot));
    assert(comVazia.length); await abrir(comVazia[0]);
    const v = await achar("(c, a, t) => !c && a && !t.prod.some((p) => p.col + ',' + p.niv === a)"); assert(v); await toque(...v);
    assert.match(await pg.innerText("#dFicha"), /vazia/);
    const antes = await tela(); await arrasto(v[0], v[1], 60); assert.deepEqual(await tela(), antes, "arrastar gira, não seleciona");
  });
  await passo("tocar na linha destaca a caixa", async () => {
    await abrir("E1");
    await pg.locator("#dLista .ln").last().tap(); const t = await tela(); assert(t.sel.c);
    assert(await pg.evaluate(() => { const t = __loja.Detalhe.tela(); return t.caixas.some((m) => m.userData.p === t.sel.p && [0xe87722, 0x2e9e4f].includes(m.material.color.getHex())); }));
  });
  await passo("anterior, próxima, seções da parede e faces da gôndola", async () => {
    await pg.tap("#dProx"); assert.equal((await tela()).rot, "E2"); await pg.tap("#dAnt"); assert.equal((await tela()).rot, "E1");
    await abrir("E13"); assert.equal(await pg.locator("#dChips [data-sec]").count(), 6);
    await pg.tap('#dChips [data-sec="17"]'); assert.equal((await tela()).rot, "E17");
    await abrir("G1"); await pg.tap('#dChips [data-face="3"]'); await pg.tap('#dChips [data-andar="1"]'); await espera(700);
    const t = await tela(); assert.deepEqual([t.face, t.andar], [3, 1]);
    assert(await pg.evaluate(() => { const { cam, ctl } = __loja.Detalhe.tela(), d = cam.position.clone().sub(ctl.target); return GeoLoja.faceDe(d.x, d.z) === 3; }), "a câmera olha a face 3");
    const g = await achar("(c) => true"); assert(g);
  });
  await passo("campo Nº: E14 abre a seção 14; estante fora do mapa abre direto", async () => {
    await pg.tap("#dVoltar"); await pg.fill("#qNum", "E14"); await pg.press("#qNum", "Enter"); await espera(500);
    assert.equal((await tela()).rot, "E14"); await pg.tap("#dVoltar");
    const fora = await pg.evaluate(() => __loja.D.fora.map((f) => f.rot)); assert(fora.length);
    for (const r of fora) { await pg.fill("#qNum", r); await pg.press("#qNum", "Enter"); await espera(500); assert.equal((await tela()).rot, r); await pg.tap("#dVoltar"); }
    await pg.fill("#qNum", ""); await espera(400); await pg.tap("#bFora"); await pg.locator("#fora .ln").first().tap(); await espera(150); assert((await tela()).aberto); await pg.tap("#dVoltar");
  });
  await passo("vindo da busca, abre com o produto em verde", async () => {
    const [cod, rot] = await pg.evaluate(() => { const i = __loja.D.itens.find((i) => i.tipo === "estante" && i.prod.length); return [i.prod[0].c, i.rot]; });
    await pg.fill("#qProd", cod); await espera(700);
    await pg.evaluate((r) => __loja.Detalhe.abrirDoMapa(r), rot); await espera(200);
    assert.equal((await tela()).sel.c, cod);
    assert(await pg.evaluate(() => { const t = __loja.Detalhe.tela(); return t.caixas.some((m) => m.userData.p === t.sel.p && m.material.color.getHex() === 0x2e9e4f); }));
  });
  await passo("todas as estruturas abrem", async () => {
    for (const r of await pg.evaluate(() => __loja.D.vistas.map((v) => v.rot))) { await abrir(r); assert.equal((await tela()).rot, r); }
  });
  assert.deepEqual(erros, []);
  await nav.close();
})().catch((e) => { console.error(e); process.exit(1); });
