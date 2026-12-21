// Toque de verdade (384 × 720) no galpão e no barracão: um toque abre o cartão; arrastar e dois dedos não selecionam.
// Uso: node tests/toque_mapas.cjs cena.html [pasta_do_three]
const { chromium } = require("playwright"), path = require("path"), assert = require("assert");
const [, , html, three] = process.argv;
(async () => {
  const nav = await chromium.launch({ args: ["--use-gl=swiftshader", "--enable-unsafe-swiftshader"] });
  const ctx = await nav.newContext({ viewport: { width: 384, height: 720 }, hasTouch: true, isMobile: true, deviceScaleFactor: 1 });
  const pg = await ctx.newPage(), erros = [];
  pg.on("pageerror", (e) => erros.push(String(e)));
  if (three) await ctx.route("**/npm/three@0.128.0/**", (r) => r.fulfill({ path: path.join(three, path.basename(new URL(r.request().url()).pathname)), contentType: "text/javascript" }));
  await pg.goto("file://" + path.resolve(html)); await pg.waitForFunction("window.__galpao || window.__barracao"); await pg.waitForTimeout(1500);
  const cdp = await ctx.newCDPSession(pg), espera = () => pg.waitForTimeout(200);
  const T = (type, pts) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints: pts.map(([x, y], id) => ({ x, y, id })) });
  // um ponto da tela, sem botão por cima, onde há posição; devolve também qual é
  const achar = () => pg.evaluate(() => {
    const m = window.__galpao || window.__barracao, c = m.controls.domElement, r = c.getBoundingClientRect(), ray = new THREE.Raycaster();
    for (let y = 0.5; y > -0.5; y -= 0.02) for (let x = -0.5; x < 0.5; x += 0.02) {
      const px = r.left + (x + 1) / 2 * r.width, py = r.top + (1 - y) / 2 * r.height;
      if (document.elementFromPoint(px, py) !== c) continue;
      ray.setFromCamera(new THREE.Vector2(x, y), m.camera);
      const h = ray.intersectObjects(m.alvos || m.hits, false)[0], u = h && h.object.userData, n = u && (u.n || (u.alvo && u.alvo.p.rot));
      if (n) return { p: [px, py], n: String(n) };
    }
  });
  // depois de arrastar, a câmera ainda desliza (inércia): só vale medir um ponto com ela parada
  const parada = async () => { for (let antes = "", i = 0; i < 60; i++) {
    const c = await pg.evaluate(() => (window.__galpao || window.__barracao).camera.position.toArray().map((v) => v.toFixed(3)).join()); if (c === antes) return; antes = c; await pg.waitForTimeout(150); } assert.fail("a câmera não parou"); };
  const campo = () => pg.inputValue("#qNum"), cartao = () => pg.isVisible("#info");
  await parada(); const a = await achar(); assert(a, "achou uma posição na tela"); const antes = await campo(), [x, y] = a.p;
  await T("touchStart", [[x, y]]); await T("touchMove", [[x + 20, y]]); await T("touchMove", [[x + 40, y]]); await T("touchEnd", []); await espera();
  assert.equal(await campo(), antes, "arrastar não seleciona");
  await T("touchStart", [[x, y], [x + 60, y + 60]]); await T("touchEnd", []); await espera();
  assert.equal(await campo(), antes, "dois dedos não selecionam");
  await parada(); const b = await achar(); await T("touchStart", [b.p]); await T("touchEnd", []); await espera();
  assert.equal(await campo(), b.n, "o toque seleciona a posição"); assert(await cartao(), "o cartão abre");
  assert.equal(await pg.isVisible("#tip"), false, "sem dica de mouse no toque");
  assert.deepEqual(erros, []); console.log("ok  " + b.n);
  await nav.close();
})().catch((e) => { console.error(e); process.exit(1); });
