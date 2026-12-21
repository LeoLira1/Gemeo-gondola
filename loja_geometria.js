// Geometria da tela de detalhe da loja: porte das cenas do LeoLira1/Gondolas (gondola_scene, estante_scene,
// estante_parede_scene, estante_edr300_scene, expositor_*_scene e palete_scene). Só números, sem Three.js nem DOM,
// para o teste comparar cada caixa com o gabarito tirado do código Dart (tests/gabarito). Injetado por app.py.
//
// geometriaDe(kind) devolve:
//   sol  caixas da estrutura        [x0, x1, y0, y1, z0, z1, cor]
//   pri  prismas hexagonais         [cx, cz, y0, y1, raio, cor, rot?]
//   pol  polígonos soltos           [[[x, y, z]…], cor]
//   cel  posições: {c: coluna, v: nível, alvo: caixa do toque, et: ponto da etiqueta, slots, caixa(slot)}
//        caixa(slot) → [[x0, x1, y0, y1, z0, z1, cor | null]…]   (null = a cor do produto)
//   cam  [rotY, rotX] inicial · luz direção · fundo cor · r raio da etiqueta
const GeoLoja = (function () {
  "use strict";
  const seq = (n) => Array.from({ length: n }, (_, i) => i);
  const FUNDO_ACO = 0x0e1116, LUZ = [4, 10, 5];

  // ── Gôndola ───────────────────────────────────────────────────────────────
  const ANDARES = [{ yTop: 0.675 + 0.35 / 2 + 0.06, r: 3.4 }, { yTop: 2.15 + 0.30 / 2 + 0.06, r: 2.4 }, { yTop: 3.43 + 0.26 / 2 + 0.06, r: 1.5 }];
  const anguloFace = (k) => Math.PI / 2 - (k - 1) * Math.PI / 3;
  const roundDart = (v) => (v >= 0 ? Math.floor(v + 0.5) : -Math.floor(-v + 0.5));
  const faceDe = (x, z) => (((roundDart((90 - Math.atan2(z, x) * 180 / Math.PI) / 60) % 6) + 6) % 6) + 1;
  // Caixas gravadas na era do octógono podem cair fora do hexágono: o clamp corrige só a exibição.
  function clampAoAndar(andar, x, z) {
    const apotema = ANDARES[andar].r * Math.cos(Math.PI / 6) - 0.2;
    for (let i = 0; i < 6; i++) {
      const a = Math.PI / 6 + i * Math.PI / 3, nx = Math.cos(a), nz = Math.sin(a), d = x * nx + z * nz;
      if (d > apotema) { x -= nx * (d - apotema); z -= nz * (d - apotema); }
    }
    return [x, z];
  }
  const caixaGondola = (andar, x, z) => [[x - 0.2, x + 0.2, ANDARES[andar].yTop, ANDARES[andar].yTop + 0.52, z - 0.2, z + 0.2, null]];
  function gondola() {
    const CORPO = 0x2e6b46, COLUNA = 0x1f4a30, BORDA = 0x4a9d6a, pri = [];
    for (const i of seq(6)) pri.push([2.8 * Math.cos(i * Math.PI / 3), 2.8 * Math.sin(i * Math.PI / 3), 0, 0.5, 0.12, COLUNA]);
    const prateleira = (r, yc, h) => {
      pri.push([0, 0, yc - h / 2, yc + h / 2, r, CORPO], [0, 0, yc + h / 2, yc + h / 2 + 0.06, r + 0.13, BORDA]);
    };
    prateleira(3.4, 0.675, 0.35); pri.push([0, 0, 0.85, 2.0, 0.28, COLUNA]);
    prateleira(2.4, 2.15, 0.30); pri.push([0, 0, 2.30, 3.30, 0.28, COLUNA]);
    prateleira(1.5, 3.43, 0.26);
    const dist = 3.4 + 0.13 + 0.55;
    const faces = seq(6).map((i) => ({ f: i + 1, et: [dist * Math.cos(anguloFace(i + 1)), 0.825, dist * Math.sin(anguloFace(i + 1))] }));
    return { sol: [], pri, pol: [], cel: [], faces, cam: [0, 0.42], luz: [5, 10, 7], fundo: 0x0e1014, r: 0.26,
      lim: [-3.6, 3.6, 0, 4.2, -3.6, 3.6] };
  }

  // ── Estante de madeira (E1, E2, E5, E7, E10–E12) ──────────────────────────
  function estante() {
    const L = 6.0, A = 4.2, P = 1.0, E = 0.08, NC = 3, NN = 4, w = 0.42, h = 0.50, d = 0.42, gap = 0.04;
    const MAD = 0x8a5a2e, ESC = 0x5e3d1f, hl = L / 2, hd = P / 2, col = (L - E * (NC + 1)) / NC, an = A / NN, sol = [], cel = [];
    for (let n = 0; n <= NN; n++) sol.push([-hl, hl, E + an * n, 2 * E + an * n, -hd, hd, MAD]);
    sol.push([-hl, -hl + E, 0, A, -hd, hd, ESC], [hl - E, hl, 0, A, -hd, hd, ESC]);
    for (let c = 1; c < NC; c++) { const x = -hl + E * c + col * c; sol.push([x, x + E, 0, A, -hd, hd, ESC]); }
    for (const c of seq(NC)) for (const v of seq(NN)) {
      const x0 = -hl + E * (c + 1) + col * c, y = 2 * E + an * v;
      cel.push({ c, v, slots: Math.floor(col / (w + gap)), alvo: [x0, x0 + col, y, y + an - E, -hd, hd], et: [x0 + col / 2, y - E / 2, hd + 0.02],
        caixa: (s) => { const xc = x0 + w / 2 + s * (w + gap); return [[xc - w / 2, xc + w / 2, y, y + h, -d / 2, d / 2, null]]; } });
    }
    return { sol, pri: [], pol: [], cel, cam: [0.35, 0.2], luz: [5, 10, 7], fundo: 0x14110d, r: 0.17 };
  }

  // ── Estante Parede (uma seção, 13–18) ─────────────────────────────────────
  function parede() {
    const YS = [0, 0.46, 0.94, 1.42, 1.90, 2.38], E = 0.08, P = 0.58, LC = 1.3, NC = 2, NS = 6, gap = 0.03, margem = 0.02;
    const w = (LC - 2 * margem - (NS - 1) * gap) / NS, hl = LC * NC / 2, zF = P / 2, zP = -P / 2, sol = [], pol = [], cel = [];
    const TOPO = 0x406c54, LADO = 0x284838, FERRO = 0x18221d, MAO = 0x1c2822;
    for (const y of YS) sol.push([-hl, hl, y, y + E, zP, zF, LADO], [-hl, hl, y + E, y + E + 0.004, zP, zF, TOPO]);
    for (const px of [-hl, hl]) {
      sol.push([px - 0.05, px + 0.05, 0, YS[5] + E + 0.12, zP - 0.03, zP + 0.05, FERRO]);
      for (let k = 1; k < YS.length; k++) {
        const q = Math.min(0.34, (YS[k] - YS[k - 1]) * 0.75);
        pol.push([[[px - 0.028, YS[k] - q, zP + 0.05], [px + 0.028, YS[k] - q, zP + 0.05], [px + 0.028, YS[k] - 0.005, zF - 0.10], [px - 0.028, YS[k] - 0.005, zF - 0.10]], MAO]);
      }
    }
    for (const c of seq(NC)) for (const v of seq(6)) {
      const xc0 = -hl + LC * c, x0 = xc0 + (LC - (NS * w + (NS - 1) * gap)) / 2, y = YS[v] + E;
      const vao = v < 5 ? YS[v + 1] - YS[v] - E : 0.42;
      cel.push({ c, v, slots: NS, alvo: [xc0, xc0 + LC, y, y + vao, zP, zF], et: [xc0 + LC / 2, y - E / 2, zF + 0.01],
        caixa: (s) => { const x = x0 + s * (w + gap); return [[x, x + w, y, y + vao * 0.74, zP + 0.10, zF - 0.08, null]]; } });
    }
    return { sol, pri: [], pol, cel, cam: [0.3, 0.12], luz: [-3, 10, 6], fundo: 0x0e1310, r: 0.075 };
  }

  // ── EDR-300 de aço: 1 módulo (E8) ou 3 encostados (E6) ────────────────────
  function edr300(modulos) {
    const N = 6, A = 1.98, L = 0.92, P = 0.30, PW = 0.035, T = 0.018, w = 0.15, h = 0.20, d = 0.13, gap = 0.016;
    const ACO = 0xb8bcc2, ESC = 0x9a9ea6, tot = L * modulos, sol = [], cel = [], Y = (i) => (A - T) * i / (N - 1);
    for (const m of seq(modulos)) {
      const cx = -tot / 2 + L * (m + 0.5), hx = L / 2 - PW / 2, hz = P / 2 - PW / 2;
      for (const [dx, pz] of [[hx, hz], [-hx, hz], [hx, -hz], [-hx, -hz]]) {
        const px = cx + dx, lado = px + (dx > 0 ? -PW / 2 : PW / 2);
        sol.push([px - PW / 2, px + PW / 2, 0, A, pz - 0.003, pz + 0.003, ACO], [lado - 0.003, lado + 0.003, 0, A, pz - PW / 2, pz + PW / 2, ACO]);
      }
      for (const i of seq(N)) {
        const y = Y(i), x0 = cx - (L - 0.01) / 2, x1 = cx + (L - 0.01) / 2;
        sol.push([x0, x1, y, y + T, -P / 2 + 0.005, P / 2 - 0.005, ACO], [x0, x1, y - 0.03, y, P / 2 - 0.015, P / 2 - 0.005, ESC],
          [x0, x1, y - 0.03, y, -(P / 2 - 0.005), -(P / 2 - 0.015), ESC]);
        const c0 = -tot / 2 + L * m + 0.005, c1 = c0 + L - 0.013, yt = y + T;
        cel.push({ c: m, v: i, slots: Math.max(1, Math.floor((c1 - c0) / (w + gap))), alvo: [c0, c1, yt, yt + (i < N - 1 ? Y(1) - T - 0.03 : 0.3), -P / 2, P / 2],
          et: [cx, y - 0.006, P / 2 + 0.01],
          caixa: (s) => { const xc = c0 + w / 2 + s * (w + gap); return [[xc - w / 2, xc + w / 2, yt, yt + h, -d / 2, d / 2, null]]; } });
      }
    }
    return { sol, pri: [], pol: [], cel, cam: [0.35, 0.2], luz: LUZ, fundo: FUNDO_ACO, r: 0.045 };
  }

  // Peças comuns dos painéis canaletados
  function ranhuras(pol, x0, x1, y, yMax, passo, alt, z, cor) {
    for (; y < yMax; y += passo) pol.push([[[x0, y, z], [x1, y, z], [x1, y + alt, z], [x0, y + alt, z]], cor]);
  }
  function gancho(sol, x, y, z0, comp, ponta, cor) {
    const r = 0.005;
    sol.push([x - r, x + r, y - r, y + r, z0, z0 + comp, cor], [x - r, x + r, y, y + ponta, z0 + comp - r * 2, z0 + comp, cor]);
  }
  // Pacote pendurado: aba da marca no topo (onde o pino atravessa) + corpo na cor do produto
  function pacote(x, y, zFrente, aba) {
    const w = 0.115, h = 0.195, hAba = 0.045, z0 = zFrente + 0.16 - 0.035 - 0.01, z1 = z0 + 0.035, t = y + 0.008;
    return [[x - w / 2, x + w / 2, t - hAba, t, z0, z1, aba], [x - w / 2, x + w / 2, t - h, t - hAba, z0, z1, null]];
  }

  // ── Expositor MagnoJet (E9) ───────────────────────────────────────────────
  function magnojet() {
    const L = 1.05, A = 1.70, NC = 4, NL = 6, PT = 0.035, MW = 0.030, BH = 0.10, BD = 0.42, hw = L / 2, zF = PT / 2, sol = [], pol = [], cel = [];
    const PAINEL = 0xeef0ea, RANH = 0x9aa098, MOLD = 0x23262b, ARAME = 0xe4e6e0;
    for (const i of seq(5)) for (const j of seq(4))
      sol.push([-hw + L * i / 5, -hw + L * (i + 1) / 5, 0, BH, -zF + (BD + zF) * j / 4, -zF + (BD + zF) * (j + 1) / 4, PAINEL]);
    sol.push([-hw + MW, hw - MW, BH, A, -zF, zF, PAINEL]);
    for (const s of [-1, 1]) sol.push([s * hw - (s > 0 ? MW : 0), s * hw + (s > 0 ? 0 : MW), BH, A, -zF - 0.004, zF + 0.004, MOLD]);
    ranhuras(pol, -hw + MW, hw - MW, BH + 0.075, A - 0.04, 0.075, 0.010, zF + 0.002, RANH);
    // testeira inclinada: placa branca, faixa azul, borda laranja, verso e topo
    const y0 = A, y1 = A + 0.42 * Math.cos(0.30), z0 = zF, z1 = zF + 0.42 * Math.sin(0.30), fy = y0 + (y1 - y0) * 0.8, fz = z1 + (z0 - z1) * 0.8;
    pol.push([[[-hw, y0, z1], [hw, y0, z1], [hw, y1, z0], [-hw, y1, z0]], 0xf7f8fa],
      [[[-hw, fy, fz + 0.002], [hw, fy, fz + 0.002], [hw, y1, z0 + 0.002], [-hw, y1, z0 + 0.002]], 0x2f6db5],
      [[[-hw, y0 - 0.035, z1 + 0.004], [hw, y0 - 0.035, z1 + 0.004], [hw, y0 + 0.015, z1 + 0.004], [-hw, y0 + 0.015, z1 + 0.004]], 0xd9985e],
      [[[hw, y0, -zF], [-hw, y0, -zF], [-hw, y1, z0 - 0.02], [hw, y1, z0 - 0.02]], PAINEL],
      [[[-hw, y1, z0 - 0.02], [-hw, y1, z0], [hw, y1, z0], [hw, y1, z0 - 0.02]], MOLD]);
    const Y = (i) => { const a = BH + 0.195 + 0.06, b = A - 0.10; return a + (b - a) * i / (NL - 1); };
    const X = (c) => { const u = L - MW * 2 - 0.115, f = c < NC ? c * 2 : (c - NC) * 2 + 1; return -u / 2 + u * f / (NC * 2 - 2); };
    for (const v of seq(NL)) for (const c of seq(NC * 2 - 1)) {
      const x = X(c), y = Y(v);
      gancho(sol, x, y, zF, 0.16, 0.018, 0xd9dbd5);
      cel.push({ c, v, slots: 1, alvo: [x - 0.0725, x + 0.0725, y - 0.20, y + 0.05, zF, zF + 0.16], et: [x, y + 0.028, zF + 0.17], caixa: () => pacote(x, y, zF, 0x1f4e9c) });
    }
    for (const c of seq(5)) {
      const u = L - 0.12 - 0.16, x = -u / 2 + u * c / 4;
      cel.push({ c, v: NL, slots: 1, alvo: [x - 0.1, x + 0.1, BH, BH + 0.2, zF + 0.1, BD], et: [x, BH / 2, BD + 0.01],
        caixa: () => [[x - 0.08, x + 0.08, BH, BH + 0.16, BD - 0.19, BD - 0.03, null]] });
    }
    // cestinho aramado
    const cw = L * 0.55, cd = 0.16, ch = 0.24, t = 0.006, cx = hw - MW - cw, cy = BH + 0.15, cz = zF + 0.01;
    sol.push([cx, cx + cw, cy + ch - t, cy + ch, cz, cz + t, ARAME], [cx, cx + cw, cy + ch - t, cy + ch, cz + cd - t, cz + cd, ARAME],
      [cx, cx + t, cy + ch - t, cy + ch, cz, cz + cd, ARAME], [cx + cw - t, cx + cw, cy + ch - t, cy + ch, cz, cz + cd, ARAME]);
    for (const i of seq(7)) { const x = cx + cw * i / 6; sol.push([x - t / 2, x + t / 2, cy, cy + ch, cz + cd - t, cz + cd, ARAME]); }
    sol.push([cx, cx + cw, cy, cy + t, cz, cz + cd, ARAME]);
    return { sol, pri: [], pol, cel, cam: [0.25, 0.14], luz: LUZ, fundo: FUNDO_ACO, r: 0.027 };
  }

  // ── Expositor Nellore (E19) ───────────────────────────────────────────────
  function nellore() {
    const L = 1.10, A = 2.05, PT = 0.035, MW = 0.045, BH = 0.10, SD = 0.32, BIN = 0.26, BINH = 0.155, TH = 0.32, TD = 0.12;
    const AM = 0xf2b41d, AME = 0xcd9410, PAINEL = 0xe6e0cf, CREME = 0xede8d8, hw = L / 2, zF = PT / 2, sol = [], pol = [], cel = [];
    const Y = [BH + 0.03, A * 0.10, A * 0.36, A * 0.60, A * 0.78, A * 0.93];
    const X = (c, v) => { const n = v === 0 || v === 3 ? 4 : 5, u = L - MW * 2 - 0.21; return -u / 2 + u * c / (n - 1); };
    sol.push([-hw, hw, 0, BH, -zF, zF + 0.10, AM], [-hw + MW, hw - MW, BH, A, -zF, zF, PAINEL]);
    for (const s of [-1, 1]) sol.push([s * hw - (s > 0 ? MW : 0), s * hw + (s > 0 ? 0 : MW), BH, A, -zF - 0.004, zF + 0.02, AME]);
    ranhuras(pol, -hw + MW, hw - MW, BH + 0.075, A - 0.04, 0.075, 0.010, zF + 0.002, 0xb4ac93);
    sol.push([-hw, hw, A, A + TH, -zF, zF + TD, AM], [-hw, hw, A + TH - 0.015, A + TH, -zF - 0.002, zF + TD + 0.002, AME]);
    for (const v of [1, 2]) sol.push([-hw + MW, hw - MW, Y[v] - 0.025, Y[v], -zF, SD, CREME], [-hw + MW, hw - MW, Y[v] - 0.045, Y[v] + 0.005, SD, SD + 0.012, AM]);
    sol.push([-hw + MW, hw - MW, Y[3] - 0.02, Y[3], -zF, zF + BIN + 0.02, AM]);
    for (const c of seq(4)) {
      const x = X(c, 3);
      sol.push([x - 0.115, x + 0.115, Y[3], Y[3] + BINH - 0.025, zF - 0.01, zF + BIN - 0.02, 0x1c1d1f], [x - 0.12, x + 0.12, Y[3], Y[3] + BINH, zF + BIN - 0.02, zF + BIN, AM]);
    }
    for (const v of [1, 2, 3, 4, 5]) for (const c of seq(v === 3 ? 4 : 5)) {
      const x = X(c, v), y = Y[v];
      if (v > 3) {
        gancho(sol, x, y, zF, 0.16, 0.020, AM);
        cel.push({ c, v, slots: 1, alvo: [x - 0.09, x + 0.09, y - 0.20, y + 0.05, zF, zF + 0.16], et: [x, y + 0.032, zF + 0.17], caixa: () => pacote(x, y, zF, AM) });
      } else if (v === 3) {
        cel.push({ c, v, slots: 1, alvo: [x - 0.12, x + 0.12, y, y + 0.17, zF, zF + BIN], et: [x, y + BINH / 2, zF + BIN + 0.012],
          caixa: () => [[x - 0.08, x + 0.08, y + 0.02, y + 0.15, zF + 0.02, zF + BIN - 0.05, null]] });
      } else {
        cel.push({ c, v, slots: 1, alvo: [x - 0.1, x + 0.1, y, y + 0.22, zF, SD], et: [x, y - 0.02, SD + 0.022],
          caixa: () => [[x - 0.085, x + 0.085, y, y + 0.17, zF + 0.015, zF + 0.185, null]] });
      }
    }
    return { sol, pri: [], pol, cel, cam: [0.25, 0.14], luz: LUZ, fundo: FUNDO_ACO, r: 0.036 };
  }

  // ── Expositor Monitor (E20) ───────────────────────────────────────────────
  function monitor() {
    const L = 1.14, A = 1.52, BH = 0.12, DT = 0.022, BZ0 = -0.23, BZ1 = 0.39, LW = 0.04, PZ = -0.19, PT = 0.025, SZ0 = -0.18, TH = 0.28, TT = 0.03;
    const AM = 0xf5b90a, AME = 0xcf9a06, BR = 0xf2f0ec, hw = L / 2, sol = [], pol = [], cel = [], w = 0.16, h = 0.16, d = 0.15, vao = 0.02;
    const Y = [BH + DT, A * 0.33, A * 0.58, A * 0.83], ZF = [0.36, 0.24, 0.14, 0.04];
    sol.push([-hw, hw, 0, BH, BZ0, BZ1, AM], [-hw + LW, hw - LW, BH, BH + DT, BZ0 + 0.03, BZ1 - 0.03, BR]);
    for (const s of [-1, 1]) {                       // laterais: prismas com a frente inclinada
      const a = Math.min(s * (hw - LW), s * hw), b = Math.max(s * (hw - LW), s * hw);
      const q = [[a, BH, 0.36], [b, BH, 0.36], [b, A, -0.08], [a, A, -0.08], [a, BH, -0.22], [b, BH, -0.22], [b, A, -0.22], [a, A, -0.22]];
      for (const f of [[0, 1, 2, 3], [5, 4, 7, 6], [4, 0, 3, 7], [1, 5, 6, 2], [3, 2, 6, 7]]) pol.push([f.map((i) => q[i]), AM]);
    }
    sol.push([-hw + LW, hw - LW, BH, A, PZ - PT / 2, PZ + PT / 2, BR]);
    ranhuras(pol, -hw + LW, hw - LW, BH + DT + 0.10, A - 0.05, 0.10, 0.009, PZ + PT / 2 + 0.002, 0xc4c1ba);
    for (const v of [1, 2, 3]) sol.push([-hw + LW + 0.03, hw - LW - 0.03, Y[v] - 0.02, Y[v], SZ0, ZF[v], BR], [-hw + LW + 0.03, hw - LW - 0.03, Y[v] - 0.045, Y[v] + 0.005, ZF[v], ZF[v] + 0.014, AM]);
    sol.push([-hw + LW, hw - LW, A, A + TH, -0.20, -0.04, BR], [-hw + 0.02, hw - 0.02, A + TH, A + TH + TT, -0.21, -0.03, AM]);
    for (const s of [-1, 1]) { const a = s * (hw - 0.005), b = s * (hw - LW - 0.005); sol.push([Math.min(a, b), Math.max(a, b), A - 0.02, A + TH + TT, -0.21, -0.03, AME]); }
    for (const v of seq(4)) for (const c of seq(5)) {
      const u = L - (LW + 0.03) * 2 - w, x = -u / 2 + u * c / 4, z = ZF[v] - 0.01, fundo = v === 0 ? BZ0 + 0.03 : SZ0;
      const filas = Math.max(1, Math.floor((ZF[v] - fundo + vao) / (d + vao)));   // caixas em profundidade
      cel.push({ c, v, slots: 1, alvo: [x - 0.1, x + 0.1, Y[v], Y[v] + 0.24, fundo, ZF[v]], et: v ? [x, Y[v] - 0.02, ZF[v] + 0.025] : [x, BH / 2, BZ1 + 0.01],
        caixa: () => seq(filas).map((f) => { const z1 = z - f * (d + vao); return [x - w / 2, x + w / 2, Y[v], Y[v] + h, z1 - d, z1, null]; }) });
    }
    return { sol, pri: [], pol, cel, cam: [0.25, 0.2], luz: LUZ, fundo: FUNDO_ACO, r: 0.036 };
  }

  // ── Expositor de Madeira (E24) ────────────────────────────────────────────
  function madeira() {
    const L = 1.0, A = 1.0, P = 0.40, N = 3, NC = 6, T = 0.02, w = 0.13, h = 0.15, sol = [], cel = [], hw = L / 2, piso = P / N;
    const Y = (v) => A / N * (v + 1), ZF = (v) => P / 2 - piso * v, d = Math.min(0.11, piso - 0.03);
    for (const v of seq(N)) {
      sol.push([-hw, hw, v ? Y(v - 1) : 0, Y(v) - T, -P / 2, ZF(v), 0x9c6b3c], [-hw - 0.005, hw + 0.005, Y(v) - T, Y(v), -P / 2, ZF(v) + 0.012, 0xc8965e]);
      for (const c of seq(NC)) {
        const u = L - 0.06 - w, x = -u / 2 + u * c / (NC - 1), z1 = ZF(v) - 0.015;
        cel.push({ c, v, slots: 1, alvo: [x - u / 10, x + u / 10, Y(v), Y(v) + 0.2, ZF(v) - piso, ZF(v)], et: [x, Y(v) - 0.07, ZF(v) + 0.012],
          caixa: () => [[x - w / 2, x + w / 2, Y(v), Y(v) + h, z1 - d, z1, null]] });
      }
    }
    return { sol, pri: [], pol: [], cel, cam: [0.35, 0.32], luz: LUZ, fundo: FUNDO_ACO, r: 0.034 };
  }

  // ── Palete de madeira (101+): grade horizontal 5 × 3 ──────────────────────
  function deck(sol, x, z, larg, prof) {              // PBR: tábuas de base, 9 blocos, 3 travessas e deck de 5 tábuas
    const TOPO = 0xc08a4e, LADO = 0x8a5c30, B = 0.10, T = 0.022, xs = [0, (larg - B) / 2, larg - B], zs = [0, (prof - B) / 2, prof - B];
    const tabua = (x0, x1, y0, y1, z0, z1) => sol.push([x + x0, x + x1, y0, y1, z + z0, z + z1, LADO], [x + x0, x + x1, y1, y1 + 0.004, z + z0, z + z1, TOPO]);
    for (const b of zs) tabua(0, larg, 0, T, b, b + B);
    for (const a of xs) for (const b of zs) sol.push([x + a, x + a + B, T, T + B, z + b, z + b + B, 0x6e4622]);
    for (const a of xs) sol.push([x + a, x + a + B, B, T + B, z, z + prof, 0x7a5029]);
    const ws = [0.16, 0.11, 0.16, 0.11, 0.16], vao = (prof - 0.70) / 4;
    let b = 0; for (const wt of ws) { tabua(0, larg, T + B, 0.144, b, b + wt); b += wt + vao; }
  }
  function caixaPapelao(x0, x1, y0, y1, z0, z1) { return [[x0, x1, y0, y1, z0, z1, null]]; }
  function palete() {
    const sol = [], cel = [], w = 0.22, h = 0.30, d = 0.27, y = 0.144;
    deck(sol, 0, 0, 1.2, 1.0);
    for (const c of seq(5)) for (const v of seq(3)) {
      const x = 0.24 * (c + 0.5), z = (v + 0.5) / 3;
      cel.push({ c, v, slots: 1, alvo: [x - 0.12, x + 0.12, y, y + h, z - 1 / 6, z + 1 / 6], et: [x, y + h + 0.045, z], etVazia: [x, y + 0.045, z],
        caixa: () => caixaPapelao(x - w / 2, x + w / 2, y, y + h, z - d / 2, z + d / 2) });
    }
    return { sol, pri: [], pol: [], cel, cam: [0.35, 0.75], luz: [-3, 10, 6], fundo: FUNDO_ACO, r: 0.042 };
  }

  // ── Ilha e mostruário: só existem no Gêmeo. Desenho esquemático ───────────
  // Ilha: 12 paletes (2 × 6, do caixa para a entrada) com os 5 produtos lado a lado em cada um.
  function ilha() {
    const sol = [], cel = [], grupos = [], W = 1.2, P = 1.0, h = 0.34, y = 0.16;
    for (const e of seq(12)) {
      const x0 = (e % 2) * W - W, z0 = Math.floor(e / 2) * P - 3 * P, f = 0.03;
      sol.push([x0 + f, x0 + W - f, 0, y, z0 + f, z0 + P - f, 0x2fbf5f]);
      grupos.push({ txt: String(e + 1), et: [x0 + W / 2, y, z0 + P - f] });
      for (const c of seq(5)) {
        const x = x0 + 0.06 + (W - 0.12) * (c + 0.5) / 5;
        cel.push({ c, v: e, slots: 1, alvo: [x - 0.108, x + 0.108, y, y + h, z0 + 0.06, z0 + P - 0.06], et: [x, y + h + 0.05, z0 + P / 2], etVazia: [x, y + 0.05, z0 + P / 2],
          caixa: () => caixaPapelao(x - 0.095, x + 0.095, y, y + h, z0 + 0.14, z0 + P - 0.14) });
      }
    }
    return { sol, pri: [], pol: [], cel, grupos, passo: (W - 0.12) / 5, cam: [0, 0.95], luz: [-3, 10, 6], fundo: FUNDO_ACO, r: 0.085 };
  }
  // Mostruário: 20 posições em 4 × 5. O banco só guarda o número da posição, não o lugar dela no tampo.
  function mostruario() {
    const sol = [], cel = [], y = 0.148;
    deck(sol, -0.5, -0.6, 1.0, 1.2);
    for (const v of seq(20)) {
      const x = -0.5 + (v % 4 + 0.5) * 0.25, z = -0.6 + (Math.floor(v / 4) + 0.5) * 0.24;
      cel.push({ c: 0, v, slots: 1, alvo: [x - 0.12, x + 0.12, y, y + 0.14, z - 0.115, z + 0.115], et: [x, y + 0.16, z], etVazia: [x, y + 0.03, z],
        caixa: () => caixaPapelao(x - 0.095, x + 0.095, y, y + 0.13, z - 0.085, z + 0.085) });
    }
    return { sol, pri: [], pol: [], cel, cam: [0.25, 0.85], luz: [-3, 10, 6], fundo: FUNDO_ACO, r: 0.034 };
  }

  const FABRICA = { gondola, estante, parede, edr300: () => edr300(1), edr300x3: () => edr300(3), magnojet, nellore, monitor, madeira, palete, ilha, mostruario };
  return { geometriaDe: (k) => (FABRICA[k] || estante)(), ANDARES, anguloFace, faceDe, clampAoAndar, caixaGondola };
})();
if (typeof module !== "undefined") module.exports = GeoLoja;
