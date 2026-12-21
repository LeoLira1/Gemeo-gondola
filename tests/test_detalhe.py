"""Tela de detalhe da loja: posições e geometria comparadas com o gabarito tirado do código Dart do Gondolas
(tests/gabarito/gerar.py) e a regra de uma linha por posição."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

import dados as dd
import loja as lj

RAIZ = Path(__file__).resolve().parents[1]
GAB = json.loads((RAIZ / "tests/gabarito/gondolas.json").read_text(encoding="utf-8"))


# ── Posições ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("num", [int(n) for n in GAB["rotulos"]])
def test_rotulos_iguais_aos_do_gondolas(num):
    g = GAB["rotulos"][str(num)]
    assert (lj.niveis_produto(num), lj.num_colunas(num)) == (g["niveis"], g["colunas"])
    assert [[c, v, lj.rotulo_posicao(num, c, v)] for c, v, _ in g["pos"]] == g["pos"]


def test_casos_especiais_por_extenso():
    r = lj.rotulo_posicao
    assert [r(6, c, 5) for c in range(3)] == ["A", "G", "M"] and r(6, 2, 0) == "R"      # E6: por módulo
    assert (r(8, 0, 5), r(8, 0, 0)) == ("A", "F")
    assert (r(9, 0, 5), r(9, 4, 5), r(9, 5, 5), r(9, 0, 6), r(9, 4, 6)) == ("A", "A1", "B1", "1", "5")
    assert (r(19, 0, 5), r(19, 0, 3), r(19, 4, 1)) == ("A", "K", "X")
    assert (r(20, 0, 3), r(20, 4, 0)) == ("A", "5") and (r(24, 0, 2), r(24, 5, 0)) == ("A", "R")
    assert (r(13, 0, 5), r(14, 0, 5), r(18, 1, 0)) == ("1", "13", "72")
    assert (r(102, 0, 0), r(102, 4, 2)) == ("1", "15")
    assert r(lj.ILHA, 1, 2) == "3-2" and r(lj.MOSTRUARIO, 0, 6) == "7"                  # só do Gêmeo


@pytest.mark.parametrize("num", [*lj.ORDEM_NAVEGACAO, 102])
def test_etiquetas_sem_repetir(num):
    rot = [p[2] for p in lj.posicoes(num)]
    assert len(rot) == len(set(rot)) == {9: 47, 19: 24, 20: 20, 24: 18, 6: 18, 8: 6, 22: 60, 23: 20, 102: 15}.get(num, 12)


def test_ordem_de_navegacao_do_gondolas():
    assert list(lj.ORDEM_NAVEGACAO[:-2]) == GAB["ordem"]


# ── Uma linha por posição ───────────────────────────────────────────────────


def _est(cod, num, col, niv, slot=0, cor="#112233"):
    return {"produto_codigo": cod, "produto_nome": f"PROD {cod}", "estante_num": num, "coluna": col, "nivel": niv, "slot": slot, "cor_hex": cor}


def _qtd(cod, num, col, niv, q, tipo="estante"):
    return {"produto_codigo": cod, "local_tipo": tipo, "local_num": num, "face_ou_coluna": col, "andar_ou_nivel": niv, "quantidade": q}


def _item(out, n):
    return next(i for i in out["itens"] if i["tipo"] == "estante" and i["n"] == n)


def test_mesmo_produto_em_duas_colunas_nao_soma():
    out = lj.montar([], [_est("A", 1, 0, 3), _est("A", 1, 2, 3)], [_qtd("A", 1, 0, 3, 7), _qtd("A", 1, 2, 3, 5)])
    e1 = _item(out, 1)
    assert [(p["pos"], p["col"], p["niv"], p["q"]) for p in e1["prod"]] == [("A", 0, 3, 7), ("C", 2, 3, 5)]
    assert sum(p["q"] for p in e1["prod"]) == 12 and e1["ocupadas"] == 1      # total e capacidade não mudam


def test_varias_caixas_na_mesma_posicao_sao_uma_linha():
    out = lj.montar([], [_est("A", 7, 1, 0, 3), _est("A", 7, 1, 0, 1)], [_qtd("A", 7, 1, 0, 9)])
    (p,) = _item(out, 7)["prod"]
    assert (p["pos"], p["slots"], p["q"], p["cor"]) == ("K", [1, 3], 9, "#112233")


def test_parede_soma_por_secao_e_coluna():
    out = lj.montar([], [_est("A", 14, 0, 5), _est("A", 14, 1, 5), _est("A", 15, 0, 5)],
                    [_qtd("A", 14, 0, 5, 1), _qtd("A", 14, 1, 5, 2), _qtd("A", 15, 0, 5, 4)])
    assert [(p["e"], p["pos"], p["q"]) for p in _item(out, 13)["prod"]] == [(14, "13", 1), (14, "19", 2), (15, "25", 4)]


def test_posicao_sem_contagem_fica_sem_quantidade():
    out = lj.montar([], [_est("A", 1, 0, 0), _est("A", 1, 1, 0)], [_qtd("A", 1, 0, 0, 3)])
    assert [p["q"] for p in _item(out, 1)["prod"]] == [3, None]               # não repete a quantidade da outra coluna


def test_gondola_leva_face_andar_e_as_caixas():
    g = [{"produto_codigo": "A", "produto_nome": "A", "gondola_num": 3, "andar": 1, "pos_x": x, "pos_z": 1.5, "cor_hex": "xx"} for x in (0.1, 0.4)]
    out = lj.montar(g, [], [_qtd("A", 3, 1, 1, 6, "gondola")])
    (p,) = next(i for i in out["itens"] if i["rot"] == "G3")["prod"]
    assert (p["face"], p["andar"], p["xz"], p["q"], p["cor"]) == (1, 1, [[0.1, 1.5], [0.4, 1.5]], 6, "#888888")


# ── Fora do mapa ────────────────────────────────────────────────────────────


def test_fora_do_mapa_so_com_produto_e_palete_ativo():
    est = [_est("A", 5, 0, 3), _est("B", 12, 2, 0), _est("C", 102, 4, 0), _est("D", 101, 0, 0), _est("E", 3, 0, 1)]
    paletes = [{"num": 101, "apelido": "", "ativo": 0}, {"num": 102, "apelido": "BALCAO", "ativo": 1}, {"num": 103, "apelido": "vazio", "ativo": 1}]
    out = lj.montar([], est, [_qtd("C", 102, 4, 0, 20)], paletes)
    assert [(f["rot"], f["kind"]) for f in out["fora"]] == [("E5", "estante"), ("E12", "estante"), ("P102", "palete")]
    assert (out["fora"][2]["prod"][0]["pos"], out["fora"][2]["prod"][0]["q"]) == ("5", 20)
    assert all("x" not in f and "z" not in f for f in out["fora"])            # sem posição inventada na planta
    assert {c["c"] for c in out["catalogo"]} == {"A", "B", "C"}               # entram na busca; inativo e removida não
    assert [v["rot"] for v in out["vistas"] if v["mapa"] is None] == ["E5", "E12", "P102"]
    assert len(out["itens"]) == 25


def test_sem_a_tabela_de_paletes_eles_nao_somem():
    out = lj.montar([], [_est("C", 102, 4, 0)], [], None)
    assert [f["rot"] for f in out["fora"]] == ["P102"]


def test_busca_global_inclui_fora_do_mapa():
    t = dd.tudo_exemplo()
    ix = dd.indice_global(t["galpao"], t["loja"], t["barracao"])
    assert {"E5", "P101"} <= {i["w"] for i in ix if i["a"] == "loja"}


def test_cor_pela_categoria():
    import categorias as ct
    assert ct.familia("LONAS") == ct.familia("Lonas ") == "Lonas" and ct.familia("ÓLEOS") == "Lubrificantes"
    assert ct.familia("ADUBOS QUÍMICOS") == "Defensivos e adubos"
    assert ct.familia("MANUAIS") == "Pulverização e irrigação"
    assert ct.familia(None) == ct.familia("OUTROS") == ct.familia("CATEGORIA NOVA") == "Outros"
    cores = [ct.cor(f) for f in ct._FAMILIAS]
    assert len(set(cores)) == len(cores) and all(lj.cor_valida(c) == c for c in cores)
    assert not {"#2e9e4f", "#e87722", lj.COR_DESCONHECIDA} & set(cores)      # busca, seleção e "Outros"
    out = lj.montar([], [_est("A", 1, 0, 3), _est("B", 1, 1, 3), _est("C", 1, 2, 3, cor="#888888")], [], None, {"A": "LONAS", "C": "OUTROS"})
    prod = {p["c"]: (p["cor"], p["fam"]) for i in out["itens"] for p in i["prod"]}
    # sem categoria ou "OUTROS": vale o cor_hex do banco
    assert prod == {"A": (ct.cor("Lonas"), "Lonas"), "B": ("#112233", "Outros"), "C": ("#888888", "Outros")}


def test_lista_do_gemeo_so_vale_para_outros():
    import categorias as ct
    assert len(ct.LISTA) > 400 and all(ct.familia(c) != "Outros" for c in ct.LISTA.values())   # nenhuma categoria digitada errado
    est = [_est("274864", 2, 0, 3, cor="#888888")]                                              # botina N39
    fam = lambda cat: next(p["fam"] for i in lj.montar([], est, [], None, {"274864": cat})["itens"] for p in i["prod"])
    assert fam("OUTROS") == "EPI, calçados e chapéus"
    assert fam("LONAS") == "Lonas"                                                              # corrigido no cadastro: ele ganha


def test_consultas_da_loja_sao_so_leitura():
    for sql in (dd.SQL_GONDOLAS, dd.SQL_ESTANTES, dd.SQL_QTD_LOJA, dd.SQL_PALETES, dd.SQL_CATEGORIAS):
        assert sql.startswith("SELECT ") and ";" not in sql


# ── Geometria (loja_geometria.js × cenas do Gondolas) ───────────────────────


@pytest.fixture(scope="module")
def geo():
    node = shutil.which("node")
    if not node:
        pytest.skip("node não instalado")
    codigo = """
const G = require(process.argv[1]), gab = JSON.parse(require("fs").readFileSync(process.argv[2]));
const out = { cenas: {}, faces: gab.faces.map(([x, z]) => G.faceDe(x, z)), clamp: gab.clamp.map(([a, x, z]) => G.clampAoAndar(a, x, z)) };
for (const k of [...Object.keys(gab.cenas), "ilha", "mostruario"]) {
  const g = G.geometriaDe(k), caixas = [];
  if (k === "gondola") for (const a of [0, 1, 2]) caixas.push([0, a, 0, G.caixaGondola(a, 0.3, 0.4)]);
  for (const c of g.cel) for (let s = 0; s < c.slots; s++) caixas.push([c.c, c.v, s, c.caixa(s)]);
  out.cenas[k] = { sol: g.sol, pri: g.pri, pol: g.pol, caixas };
}
console.log(JSON.stringify(out));"""
    r = subprocess.run([node, "-e", codigo, str(RAIZ / "loja_geometria.js"), str(RAIZ / "tests/gabarito/gondolas.json")],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _cor(c):
    return "#123456" if c is None else c if isinstance(c, str) else f"#{c:06x}"


def _n(v):
    return round(v, 3) + 0.0


def _lim(b):
    x0, x1, y0, y1, z0, z1, c = b
    return (*map(_n, (min(x0, x1), max(x0, x1), y0, y1, min(z0, z1), max(z0, z1))), _cor(c))


def _pol(vs, c):
    return (tuple(sorted(tuple(map(_n, v)) for v in vs)), _cor(c))


def _perto(a, b):
    """Mesmo conjunto de peças, com folga de 1,5 mm para arredondamento."""
    def plano(x):
        for i in x:
            if isinstance(i, tuple):
                yield from plano(i)
            else:
                yield i
    assert len(a) == len(b)
    for p, q in zip(sorted(a), sorted(b)):
        for u, v in zip(plano(p), plano(q), strict=True):
            assert u == v or abs(u - v) < 1.5e-3, (p, q)


@pytest.mark.parametrize("kind", list(GAB["cenas"]))
def test_estrutura_igual_a_do_gondolas(geo, kind):
    d, j = GAB["cenas"][kind]["estrutura"], geo["cenas"][kind]
    _perto({_lim(f) for f in d if len(f) == 7 and f[0] != "prisma"}, {_lim(b) for b in j["sol"]})
    _perto({(*map(_n, f[1:6]), f[6]) for f in d if f[0] == "prisma"}, {(*map(_n, p[:5]), _cor(p[5])) for p in j["pri"]})
    _perto({_pol(*f) for f in d if len(f) == 2}, {_pol(*p) for p in j["pol"]})


@pytest.mark.parametrize("kind", list(GAB["cenas"]))
def test_caixa_de_cada_posicao_igual_a_do_gondolas(geo, kind):
    def mapa(cx):
        return {(c, v, s): sorted(_lim(f) for f in fs if len(f) == 7) for c, v, s, fs in cx}
    d, j = mapa(GAB["cenas"][kind]["caixas"]), mapa(geo["cenas"][kind]["caixas"])
    assert d.keys() == j.keys()
    for k in d:
        _perto(d[k], j[k])


def test_face_e_clamp_da_gondola(geo):
    assert geo["faces"] == [f for *_, f in GAB["faces"]]
    for (x, z), (*_, dx, dz) in zip(geo["clamp"], GAB["clamp"]):
        assert abs(x - dx) < 1e-4 and abs(z - dz) < 1e-4


@pytest.mark.parametrize("num", [*lj.ORDEM_NAVEGACAO, 102])
def test_toda_posicao_tem_lugar_na_cena(geo, num):
    cel = {(c, v) for c, v, *_ in geo["cenas"][lj._kind(num)]["caixas"]}
    assert {(c, v) for c, v, _ in lj.posicoes(num)} == cel
