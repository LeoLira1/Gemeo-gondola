// Tela de detalhe: uma gôndola, estante, expositor ou palete aberta em 3D, com a lista dos produtos por posição.
// SOMENTE LEITURA. Usa D (dados), state.matched (busca) e os utilitários de cena_loja.html, e GeoLoja (geometria).
const Detalhe = (function () {
  "use strict";
  const VERDE = 0x2e9e4f, LARANJA = 0xe87722, ANDAR = ["Base", "Meio", "Topo"];
  const el = $("det"), palco = $("dPalco"), cv = $("dGl"), lista = $("dLista"), ficha = $("dFicha");
  let R = null, cena, cam, ctl, grupo = null;           // criados no primeiro Abrir
  let v = null, geo = null, prod = [], caixas = [], etiquetas = [], alvos = [], estrutura = null, contorno = null;
  let sel = null, face = 0, andar = -1, sujo = true, raf = 0, voo = null, ultimaSecao = null;

  const casa = (p) => state.matched.has(normCod(p.c));
  const chave = (p) => (v.t === "gondola" ? p.face + "," + p.andar : p.col + "," + p.niv);
  const qtd = (p) => (p.q == null ? "sem contagem" : fmt.format(p.q) + " un");
  const donos = (x) => (x.mapa ? D.itens.find((i) => i.rot === x.mapa) : D.fora.find((f) => f.rot === x.rot)).prod.filter((p) => p.e === x.n);
  const irmas = () => D.vistas.filter((x) => x.t === v.t);
  const noFiltro = (p) => v.t !== "gondola" || ((!face || p.face === face) && (andar < 0 || p.andar === andar));

  // ── Three.js ──────────────────────────────────────────────────────────────
  function iniciar() {
    R = new THREE.WebGLRenderer({ canvas: cv, antialias: true });
    R.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    cena = new THREE.Scene(); cam = new THREE.PerspectiveCamera(42, 1, 0.05, 200);
    ctl = new THREE.OrbitControls(cam, cv);
    ctl.enableDamping = true; ctl.dampingFactor = 0.12; ctl.maxPolarAngle = Math.PI * 0.53;
    ctl.addEventListener("change", () => { sujo = true; }); ctl.addEventListener("start", () => { voo = null; });
    // mesmo sombreamento do Gondolas: 0,35 + 0,65 · (normal · luz)
    cena.add(new THREE.AmbientLight(0xffffff, 0.35)); cena.luz = new THREE.DirectionalLight(0xffffff, 0.65); cena.add(cena.luz);
    new ResizeObserver(() => { if (v) { medir(); enquadrar(false); } }).observe(palco);
    aoTocar(cv, tocar);
  }
  function medir() {
    const w = palco.clientWidth, h = palco.clientHeight; if (!w || !h) return;
    R.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); sujo = true;
  }

  const quadros = ([x0, x1, y0, y1, z0, z1]) => [
    [[x0, y1, z0], [x0, y1, z1], [x1, y1, z1], [x1, y1, z0]], [[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]],
    [[x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0]], [[x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1]],
    [[x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0]], [[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]]];
  function malha(poligonos) {                           // [[vértices, cor]…] → uma malha só, cor por vértice
    const pos = [], cor = [], c = new THREE.Color();
    for (const [vs, hex] of poligonos) {
      c.setHex(hex);
      for (let i = 1; i < vs.length - 1; i++) for (const p of [vs[0], vs[i], vs[i + 1]]) { pos.push(p[0], p[1], p[2]); cor.push(c.r, c.g, c.b); }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("color", new THREE.Float32BufferAttribute(cor, 3));
    g.computeVertexNormals();
    const m = new THREE.Mesh(g, new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide }));
    m.add(new THREE.LineSegments(new THREE.EdgesGeometry(g, 20), new THREE.LineBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.3 })));
    return m;
  }
  function montarEstrutura() {
    if (estrutura) { grupo.remove(estrutura); limpar(estrutura); }
    const pol = geo.pol.map(([vs, c]) => [vs, c]);
    for (const s of geo.sol) for (const q of quadros(s)) pol.push([q, s[6]]);
    for (const [cx, cz, y0, y1, r, cor] of geo.pri) {
      const a = [0, 1, 2, 3, 4, 5, 6].map((i) => [cx + r * Math.cos(i * Math.PI / 3), cz + r * Math.sin(i * Math.PI / 3)]);
      for (let i = 0; i < 6; i++) {
        const f = GeoLoja.faceDe(Math.cos((30 + i * 60) * Math.PI / 180), Math.sin((30 + i * 60) * Math.PI / 180));
        pol.push([[[a[i][0], y0, a[i][1]], [a[i][0], y1, a[i][1]], [a[i + 1][0], y1, a[i + 1][1]], [a[i + 1][0], y0, a[i + 1][1]]],
          r > 1 && f === face ? lerpHex(cor, LARANJA, 0.55) : cor]);
      }
      pol.push([a.slice(0, 6).reverse().map(([x, z]) => [x, y1, z]), cor]);
    }
    estrutura = malha(pol); grupo.add(estrutura);
  }
  function limpar(o) { o.traverse((x) => { if (x.geometry) x.geometry.dispose(); if (x.material) { if (x.material.map) x.material.map.dispose(); x.material.dispose(); } }); }

  function etiqueta(txt, ponto, dados) {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ transparent: true, depthTest: false }));
    s.position.set(...ponto); s.renderOrder = 10; s.userData = { txt, estilo: "", larg: txt.length > 2 ? 1 + (txt.length - 2) * 0.32 : 1, ...dados };
    grupo.add(s); etiquetas.push(s); return s;
  }
  function pintarEtiqueta(s, estilo) {                  // disco escuro com aro e letra laranja CAMDA, como no app
    if (s.userData.estilo === estilo) return;
    s.userData.estilo = estilo;
    const H = 96, W = Math.round(H * s.userData.larg), c = document.createElement("canvas"); c.width = W; c.height = H;
    const g = c.getContext("2d"), [fundo, aro, letra] = { n: ["rgba(11,12,14,.86)", "#e87722", "#ff9a4a"], s: ["#e87722", "#fff", "#fff"], m: ["#2e9e4f", "#fff", "#fff"] }[estilo];
    const r = H / 2 - 5; g.fillStyle = fundo; g.strokeStyle = aro; g.lineWidth = 6; g.beginPath();
    g.arc(H / 2, H / 2, r, Math.PI / 2, Math.PI * 1.5); g.arc(W - H / 2, H / 2, r, Math.PI * 1.5, Math.PI / 2); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = letra; g.font = `bold ${s.userData.txt.length > 1 ? 46 : 56}px system-ui, Segoe UI, Arial, sans-serif`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(s.userData.txt, W / 2, H / 2 + 3);
    if (s.material.map) s.material.map.dispose();
    s.material.map = new THREE.CanvasTexture(c); s.material.needsUpdate = true;
  }

  function porCaixa(lim, p, cel, corFixa) {
    const [x0, x1, y0, y1, z0, z1] = lim, g = new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0);
    const m = new THREE.Mesh(g, new THREE.MeshLambertMaterial({ color: corFixa == null ? p.cor : corFixa }));
    m.position.set((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
    m.add(new THREE.LineSegments(new THREE.EdgesGeometry(g), new THREE.LineBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.55 })));
    m.userData = { p, cel, corFixa }; grupo.add(m); caixas.push(m);
  }
  function montar() {
    if (grupo) { cena.remove(grupo); limpar(grupo); }
    grupo = new THREE.Group(); cena.add(grupo); caixas = []; etiquetas = []; alvos = []; estrutura = null; contorno = null;
    geo = GeoLoja.geometriaDe(v.k); prod = donos(v);
    cena.background = new THREE.Color(geo.fundo); cena.luz.position.set(...geo.luz);
    montarEstrutura();
    if (v.t === "gondola") {
      for (const p of prod) for (const [x, z] of p.xz) porCaixa(GeoLoja.caixaGondola(p.andar, ...GeoLoja.clampAoAndar(p.andar, x, z))[0], p, chave(p), null);
      for (const f of geo.faces) etiqueta(String(f.f), f.et, { face: f.f });
    } else {
      const nome = new Map(v.pos.map(([c, n, r]) => [c + "," + n, r]));
      for (const c of geo.cel) {
        const k = c.c + "," + c.v, daqui = prod.filter((p) => chave(p) === k), porSlot = new Map();
        for (const p of daqui) for (const s of p.slots) {
          const i = Math.max(0, Math.min(s, c.slots - 1)); if (!porSlot.has(i)) porSlot.set(i, new Set()); porSlot.get(i).add(p);
        }
        // dois produtos gravados no MESMO slot dividem a altura da caixa: assim nenhum fica escondido dentro do outro
        for (const [s, ps] of porSlot) for (const b of c.caixa(s)) {
          if (b[6] != null) { porCaixa(b, [...ps][0], k, b[6]); continue; }
          [...ps].forEach((p, i) => { const h = (b[3] - b[2]) / ps.size; porCaixa([b[0], b[1], b[2] + h * i, b[2] + h * (i + 1), b[4], b[5]], p, k, null); });
        }
        const [x0, x1, y0, y1, z0, z1] = c.alvo, a = new THREE.Mesh(new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0), new THREE.MeshBasicMaterial({ visible: false }));
        a.position.set((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); a.userData.cel = k; grupo.add(a); alvos.push(a);
        etiqueta(nome.get(k), !daqui.length && c.etVazia ? c.etVazia : c.et, { cel: k });
      }
      // ilha: de longe só cabe o número do espaço; a etiqueta de cada produto (3-2) aparece ao chegar perto
      for (const g of geo.grupos || []) etiqueta(g.txt, g.et, { grupo: true });
    }
    grupo.updateMatrixWorld(true);
  }

  // ── Câmera ────────────────────────────────────────────────────────────────
  function enquadrar(animar, rotY) {
    const b = geo.lim ? new THREE.Box3(new THREE.Vector3(geo.lim[0], geo.lim[2], geo.lim[4]), new THREE.Vector3(geo.lim[1], geo.lim[3], geo.lim[5])) : new THREE.Box3();
    if (!geo.lim) for (const o of [estrutura, ...caixas]) b.expandByObject(o);
    const alvo = b.getCenter(new THREE.Vector3()), [ry, rx] = [rotY == null ? geo.cam[0] : rotY, geo.cam[1]];
    const dir = new THREE.Vector3(Math.sin(ry) * Math.cos(rx), Math.sin(rx), Math.cos(ry) * Math.cos(rx));
    const t = new THREE.PerspectiveCamera(cam.fov, cam.aspect, 0.01, 500), p = new THREE.Vector3();
    let lo = 0.1, hi = 60;
    for (let i = 0; i < 26; i++) {
      const d = (lo + hi) / 2; t.position.copy(alvo).addScaledVector(dir, d); t.lookAt(alvo); t.updateMatrixWorld(); t.matrixWorldInverse.copy(t.matrixWorld).invert();
      let cabe = true;
      for (const x of [b.min.x, b.max.x]) for (const y of [b.min.y, b.max.y]) for (const z of [b.min.z, b.max.z]) {
        p.set(x, y, z).applyMatrix4(t.matrixWorldInverse); if (p.z > -0.05) { cabe = false; continue; }
        p.applyMatrix4(t.projectionMatrix); if (Math.abs(p.x) > 0.93 || Math.abs(p.y) > 0.9) cabe = false;
      }
      if (cabe) hi = d; else lo = d;
    }
    ctl.minDistance = hi * 0.12; ctl.maxDistance = hi * 2.2; cam.near = hi * 0.02; cam.far = hi * 8; cam.updateProjectionMatrix();
    const fim = alvo.clone().addScaledVector(dir, hi);
    if (animar) voo = { t0: performance.now(), a0: ctl.target.clone(), a1: alvo, e0: new THREE.Spherical().setFromVector3(cam.position.clone().sub(ctl.target)), e1: new THREE.Spherical().setFromVector3(fim.sub(alvo)) };
    else { voo = null; cam.position.copy(fim); ctl.target.copy(alvo); ctl.update(); }
    sujo = true;
  }
  function voar(agora) {                                // gira em volta da estrutura, pelo lado mais curto
    const k = Math.min((agora - voo.t0) / 450, 1), e = k * k * (3 - 2 * k), { a0, a1, e0, e1 } = voo;
    let dt = e1.theta - e0.theta; while (dt > Math.PI) dt -= 2 * Math.PI; while (dt < -Math.PI) dt += 2 * Math.PI;
    ctl.target.lerpVectors(a0, a1, e);
    cam.position.setFromSpherical(new THREE.Spherical(e0.radius + (e1.radius - e0.radius) * e, e0.phi + (e1.phi - e0.phi) * e, e0.theta + dt * e)).add(ctl.target);
    cam.lookAt(ctl.target); if (k >= 1) voo = null; sujo = true;
  }
  const verFace = (f) => enquadrar(true, (f - 1) * Math.PI / 3);

  // ── Seleção ───────────────────────────────────────────────────────────────
  const rotulo = (cel) => {
    const [a, b] = cel.split(",").map(Number);
    return v.t === "gondola" ? `Face ${a} · ${ANDAR[b]}` : `Posição ${v.pos.find(([c, n]) => c === a && n === b)[2]}`;
  };
  function selecionarPos(cel, p, rolar) {
    sel = cel ? { cel, p } : null;
    ficha.style.display = sel ? "block" : "none";
    if (sel) {
      const outros = prod.filter((x) => chave(x) === cel && x !== p).length;
      ficha.className = p ? (casa(p) ? "v" : "") : "vazia";
      ficha.innerHTML = `<div class="p">${esc(v.rot)} · ${esc(rotulo(cel))}</div>` + (p
        ? `<b>${esc(p.n || p.c)}</b><div class="q">Cód. ${esc(p.c)} · <b>${qtd(p)}</b>${outros ? ` · +${outros} nesta posição` : ""}</div>` : "<b>vazia</b>");
    }
    pintarTudo();
    if (rolar && p) { const l = lista.querySelector(`[data-i="${prod.indexOf(p)}"]`); if (l) l.scrollIntoView({ block: "nearest" }); }
  }
  function pintarTudo() {
    if (contorno) { grupo.remove(contorno); limpar(contorno); contorno = null; }
    const pts = [];
    for (const m of caixas) {
      const { p, corFixa } = m.userData, eSel = sel && sel.p === p;
      m.material.color.set(corFixa != null ? corFixa : casa(p) ? VERDE : eSel ? LARANJA : p.cor);
      const apagada = !noFiltro(p); m.material.transparent = apagada; m.material.opacity = apagada ? 0.16 : 1; m.material.needsUpdate = true;
      if (eSel) {
        const q = m.geometry.parameters, f = 1.05, w = q.width * f / 2, h = q.height * f / 2, d = q.depth * f / 2, o = m.position;
        const e = new THREE.EdgesGeometry(new THREE.BoxGeometry(w * 2, h * 2, d * 2)).attributes.position;
        for (let i = 0; i < e.count; i++) pts.push(e.getX(i) + o.x, e.getY(i) + o.y, e.getZ(i) + o.z);
      }
    }
    if (pts.length) {
      const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
      contorno = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: 0xffffff })); grupo.add(contorno);
    }
    const achadas = new Set(prod.filter(casa).map((p) => (v.t === "gondola" ? "f" + p.face : chave(p))));
    for (const s of etiquetas) {
      const u = s.userData; if (u.grupo) { pintarEtiqueta(s, "n"); continue; }
      const eSel = u.face ? u.face === face : sel && sel.cel === u.cel;
      pintarEtiqueta(s, achadas.has(u.face ? "f" + u.face : u.cel) ? "m" : eSel ? "s" : "n");
    }
    lista.querySelectorAll(".ln").forEach((l) => l.classList.toggle("sel", !!sel && prod[+l.dataset.i] === sel.p));
    sujo = true;
  }

  const raio = new THREE.Raycaster();
  function tocar(x, y) {
    raio.setFromCamera(new THREE.Vector2(x, y), cam);
    const [visto] = raio.intersectObjects([estrutura, ...caixas], false), m = visto && visto.object;
    if (m && m.userData.p) {
      // a aba da marca (corFixa) é comum ao gancho: vale o produto de cima
      return selecionarPos(m.userData.cel, m.userData.p, true);
    }
    let cel = null, perto = null;
    if (v.t === "gondola") {
      if (!visto) return;
      const q = visto.point, a = q.y > 3.2 ? 2 : q.y > 1.9 ? 1 : 0, f = GeoLoja.faceDe(q.x, q.z); cel = f + "," + a; perto = q;
    } else {
      const [h] = raio.intersectObjects(alvos, false);
      if (!h || (visto && visto.distance < h.distance - ctl.minDistance)) return;
      cel = h.object.userData.cel; perto = h.point;
    }
    // tocou na posição, mas ao lado das caixas: vale a mais próxima
    const daqui = caixas.filter((c) => c.userData.cel === cel).sort((a, b) => a.position.distanceTo(perto) - b.position.distanceTo(perto));
    selecionarPos(cel, daqui.length ? daqui[0].userData.p : null, true);
  }

  // ── Botões e lista ────────────────────────────────────────────────────────
  function desenharChips() {
    const c = $("dChips"), marca = (s) => (s ? " m" : "");
    let h = "";
    if (v.k === "parede") {
      h = "<span>" + D.vistas.filter((x) => x.k === "parede").map((x) => `<button data-sec="${x.n}" aria-label="Seção ${x.n}" class="${(x.n === v.n ? "on" : "") + marca(donos(x).some(casa))}">${x.n}</button>`).join("") + "</span>";
    } else if (v.t === "gondola") {
      h = '<span>' + [1, 2, 3, 4, 5, 6].map((f) => `<button data-face="${f}" aria-label="Face ${f}" class="${(f === face ? "on" : "") + marca(prod.some((p) => p.face === f && casa(p)))}">${f}</button>`).join("") + "</span><span>"
        + ANDAR.map((n, a) => `<button data-andar="${a}" class="${(a === andar ? "on" : "") + marca(prod.some((p) => p.andar === a && casa(p)))}">${n}</button>`).join("") + "</span>";
    }
    c.innerHTML = h; c.classList.toggle("on", !!h);
  }
  function desenharLista() {
    const gond = v.t === "gondola", vis = prod.filter(noFiltro);
    const linhas = vis.map((p) => `<button class="ln${casa(p) ? " m" : ""}" data-i="${prod.indexOf(p)}"><span class="et">${gond ? p.face : esc(p.pos)}</span><span class="nm"><b>${esc(p.n || p.c)}</b><small><i style="background:${p.cor}"></i>Cód. ${esc(p.c)} · ${esc(p.loc)}</small></span><span class="qt${p.q == null ? " sem" : ""}">${qtd(p)}</span></button>`).join("");
    // legenda: só as famílias de produto que estão nesta estrutura, da mais comum para a menos; "Outros" por último
    const fams = new Map(); for (const p of vis) { const f = fams.get(p.fam) || { cor: p.cor, n: 0 }; f.n++; fams.set(p.fam, f); }
    const leg = [...fams].sort(([a, x], [b, y]) => (a === "Outros") - (b === "Outros") || y.n - x.n).map(([f, x]) => `<span><i style="background:${x.cor}"></i>${esc(f)}</span>`).join("");
    const cheias = new Set(prod.map(chave)), vazias = gond ? [] : v.pos.filter(([c, n]) => !cheias.has(c + "," + n)).map((x) => x[2]);
    lista.innerHTML = (leg ? `<div class="leg">${leg}</div>` : "") + `<div class="grade">${linhas}</div>` + (vis.length ? "" : `<div class="vz">${prod.length ? "Nenhum produto nesta face/andar." : "Nenhum produto endereçado."}</div>`)
      + (vazias.length ? `<div class="vz">Vazias (${vazias.length}): ${vazias.join(", ")}</div>` : "");
    const un = vis.reduce((s, p) => s + (p.q || 0), 0);
    $("dTit").innerHTML = `<b>${esc(v.nome)}</b><small>${vis.length} endereço${vis.length === 1 ? "" : "s"} · ${fmt.format(un)} un</small>`;
  }
  function filtrar(f, a, girar) {
    face = f; andar = a;
    if (sel && ((face && +sel.cel.split(",")[0] !== face) || (andar >= 0 && +sel.cel.split(",")[1] !== andar))) selecionarPos(null);
    montarEstrutura(); desenharChips(); desenharLista(); pintarTudo(); lista.scrollTop = 0;
    if (girar && face) verFace(face);
  }
  $("dChips").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    if (b.dataset.sec) mostrar(D.vistas.find((x) => x.k === "parede" && x.n === +b.dataset.sec));
    else if (b.dataset.face) filtrar(face === +b.dataset.face ? 0 : +b.dataset.face, andar, true);
    else filtrar(face, andar === +b.dataset.andar ? -1 : +b.dataset.andar, false);
  });
  lista.addEventListener("click", (e) => {
    const l = e.target.closest(".ln"); if (!l) return;
    const p = prod[+l.dataset.i]; selecionarPos(chave(p), p, false);
    if (v.t === "gondola") verFace(p.face);
    else if (cam.position.z - ctl.target.z < ctl.minDistance) enquadrar(true);      // câmera atrás da estrutura
  });

  // ── Abrir, trocar e fechar ────────────────────────────────────────────────
  function mostrar(nova) {
    v = nova; face = 0; andar = -1; sel = null; if (v.k === "parede") ultimaSecao = v.n;
    ficha.style.display = "none"; montar(); medir();
    const achado = prod.find(casa);
    desenharChips(); desenharLista(); lista.scrollTop = 0;
    enquadrar(false, achado && v.t === "gondola" ? (achado.face - 1) * Math.PI / 3 : null);
    if (achado) selecionarPos(chave(achado), achado, true); else pintarTudo();
    const n = irmas().length > 1; $("dAnt").disabled = $("dProx").disabled = !n;
  }
  function andarPara(passo) { const l = irmas(); mostrar(l[(l.indexOf(v) + passo + l.length) % l.length]); }
  function abrir(vista) {
    if (!vista) return;
    if (document.activeElement) document.activeElement.blur();       // recolhe o teclado do celular
    el.classList.add("aberto"); if (!R) iniciar();
    mostrar(vista); if (!raf) raf = requestAnimationFrame(quadro);
  }
  function abrirDoMapa(rot) {                           // a Estante Parede abre na seção que tem o produto buscado
    const vs = D.vistas.filter((x) => x.mapa === rot);
    abrir((vs.length > 1 && (vs.find((x) => donos(x).some(casa)) || vs.find((x) => x.n === ultimaSecao))) || vs[0]);
  }
  function fechar() {
    const mapa = v && v.mapa; el.classList.remove("aberto"); v = null; cancelAnimationFrame(raf); raf = 0; dirty = true;
    if (mapa) selecionar(mapa, false);                  // volta com a estrutura que estava aberta marcada na planta
  }
  $("dVoltar").onclick = fechar; $("dAnt").onclick = () => andarPara(-1); $("dProx").onclick = () => andarPara(1);
  $("dVista").onclick = () => (face ? verFace(face) : enquadrar(true));
  window.addEventListener("keydown", (e) => { if (!v) return; if (e.key === "Escape") fechar(); else if (e.key === "ArrowLeft") andarPara(-1); else if (e.key === "ArrowRight") andarPara(1); });

  const tv = new THREE.Vector3();
  function quadro(agora) {
    raf = requestAnimationFrame(quadro);
    if (voo) voar(agora); else ctl.update();
    if (!sujo) return; sujo = false;
    const pxPorUn = palco.clientHeight / (2 * Math.tan(THREE.MathUtils.degToRad(cam.fov) / 2));
    for (const s of etiquetas) {                        // tamanho do desenho original, mas nunca menor que ~20 px
      const d = cam.position.distanceTo(s.position), alt = Math.min(Math.max(geo.r * 2, 20 * d / pxPorUn), 46 * d / pxPorUn);
      s.scale.set(alt * s.userData.larg, alt, 1);
      if (geo.grupos && !s.userData.grupo) s.visible = s.userData.estilo !== "n" || alt * s.userData.larg <= geo.passo;
      if (s.userData.face) { tv.copy(cam.position).sub(s.position).normalize(); s.visible = (tv.x * s.position.x + tv.z * s.position.z) > 0; }
    }
    R.render(cena, cam);
  }
  return { abrir, abrirDoMapa, fechar, get aberto() { return !!v; }, tela: () => ({ v, sel, face, andar, prod, caixas, alvos, etiquetas, cam, ctl, cv }) };
})();
