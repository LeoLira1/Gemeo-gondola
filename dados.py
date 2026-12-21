"""Leitura do Turso (somente leitura) e montagem do JSON que vai para a cena 3D.

O token só existe aqui, no servidor Python: a cena recebe um JSON de dados já
prontos e nada mais.
"""

from __future__ import annotations

import math
import random
from typing import Any

import requests

import galpao as g
import barracao as br
import loja as lj
import estocados as es

TIMEOUT_S = 20

SQL_RACKS = (
    "SELECT posicao, ordem, produto_codigo, produto_nome, quantidade "
    "FROM galpao_racks ORDER BY posicao, ordem"
)
# Rack misto (até 5 produtos no mesmo palete, no Gondolas): os produtos ALÉM do primeiro, com a posição
# e o nível do rack que os leva. Consulta à parte: num banco sem a tabela ela volta None e o galpão
# segue só com os racks.
SQL_ITENS = (
    "SELECT r.posicao, r.ordem, i.produto_codigo, i.produto_nome, i.quantidade "
    "FROM galpao_rack_itens i JOIN galpao_racks r ON r.rack_uuid = i.rack_uuid "
    "ORDER BY r.posicao, r.ordem, i.id"
)
SQL_POSICOES = "SELECT numero, pos_x, pos_z FROM galpao_posicoes"
SQL_MESTRE = "SELECT codigo, produto, qtd_sistema FROM estoque_mestre LIMIT 5000"
SQL_MAPA = "SELECT produto_id, codigo FROM mapa_produtos WHERE codigo IS NOT NULL"
SQL_MAPA_COD = "SELECT produto_id, codigo FROM mapa_produtos_codigos WHERE codigo IS NOT NULL"
SQL_ENDERECADO = (
    "SELECT produto_codigo, SUM(quantidade) AS enderecado "
    "FROM estoque_localizado GROUP BY produto_codigo"
)


class TursoErro(Exception):
    pass


def _valor(celula: dict[str, Any]) -> Any:
    tipo = celula.get("type")
    if tipo == "null":
        return None
    v = celula.get("value")
    if tipo == "integer":
        return int(v)
    if tipo == "float":
        return float(v)
    return v  # text (blob não é usado)


def consultar(url: str, token: str, sqls: list[str]) -> list[list[dict[str, Any]] | None]:
    """Executa várias consultas numa ida só (Hrana sobre HTTP, /v2/pipeline).

    Devolve, para cada SQL, a lista de linhas como dicts — ou None se aquela
    consulta falhou (ex.: tabela do mapa que nunca foi criada). Falha de
    conexão ou de autenticação levanta TursoErro.
    """
    base = url.strip().replace("libsql://", "https://", 1).rstrip("/")
    corpo = {
        "requests": [{"type": "execute", "stmt": {"sql": s}} for s in sqls]
        + [{"type": "close"}]
    }
    try:
        resp = requests.post(
            f"{base}/v2/pipeline",
            json=corpo,
            headers={"Authorization": f"Bearer {token.strip()}"},
            timeout=TIMEOUT_S,
        )
    except requests.RequestException as e:
        raise TursoErro(f"sem conexão com o Turso ({type(e).__name__})") from None
    if resp.status_code in (401, 403):
        raise TursoErro("Turso recusou o token (TURSO_TOKEN inválido ou expirado)")
    if resp.status_code != 200:
        raise TursoErro(f"Turso respondeu HTTP {resp.status_code}")

    saida: list[list[dict[str, Any]] | None] = []
    for item in resp.json().get("results", [])[: len(sqls)]:
        if item.get("type") != "ok":
            saida.append(None)
            continue
        res = item["response"]["result"]
        cols = [c["name"] for c in res["cols"]]
        saida.append([dict(zip(cols, map(_valor, row))) for row in res["rows"]])
    while len(saida) < len(sqls):
        saida.append(None)
    return saida


# ── Montagem ────────────────────────────────────────────────────────────────


def _num(v: Any) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def montar(
    racks: list[dict[str, Any]],
    mestre: list[dict[str, Any]],
    vinculos: dict[str, str],
    enderecado_rows: list[dict[str, Any]],
    itens: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Cruza as leituras e devolve o JSON da cena (sem segredo nenhum).

    `itens` são os produtos extras dos racks mistos: entram no rack como `it` (lista de
    {c, nome, q}), e contam para saldo, nome e busca como qualquer produto de rack.
    """
    pilhas: dict[int, list[dict[str, Any]]] = {}
    for r in racks:
        pos = r.get("posicao")
        if pos not in g.POSICAO_POR_NUMERO:  # linha órfã: fora da planta
            continue
        pilhas.setdefault(pos, []).append(
            {
                "o": int(r.get("ordem") or 1),
                "c": r.get("produto_codigo") or "",
                "nome": r.get("produto_nome") or "",
                "q": _num(r.get("quantidade")),
                "e": es.codigo_eh_estocado(r.get("produto_codigo")),
            }
        )

    por_nivel = {(pos, r["o"]): r for pos, pilha in pilhas.items() for r in pilha}
    for i in itens or []:
        rack = por_nivel.get((i.get("posicao"), int(i.get("ordem") or 1)))
        if rack is None:  # item de rack que não está na leitura (órfão, fora da planta)
            continue
        rack.setdefault("it", []).append(
            {"c": i.get("produto_codigo") or "", "nome": i.get("produto_nome") or "", "q": _num(i.get("quantidade"))}
        )

    sistema: dict[str, float] = {}
    nome_mestre: dict[str, str] = {}
    for m in mestre:
        c = g.normalizar_codigo(m.get("codigo"))
        if c is None:
            continue
        sistema[c] = _num(m.get("qtd_sistema"))
        nome_mestre[c] = m.get("produto") or ""

    enderecado: dict[str, float] = {}
    for e in enderecado_rows:
        c = g.normalizar_codigo(e.get("produto_codigo"))
        if c is not None:
            enderecado[c] = _num(e.get("enderecado"))

    # "EST:" (material de cooperado) fica FORA do saldo: não entra em grupos, saldos nem divergência.
    codigos_com_rack = {r["c"] for pilha in pilhas.values() for r in pilha if r["c"].strip() and not r["e"]}
    codigos_com_rack |= {i["c"] for r in _racks(pilhas) for i in r.get("it", []) if i["c"].strip()}
    grupos = g.grupos_de_codigos(codigos_com_rack, vinculos, nome_mestre)
    saldos = g.montar_saldos(codigos_com_rack, grupos, sistema, enderecado)

    # Nome: o do estoque_mestre quando existe, senão o gravado no rack. Estocado (EST:) NUNCA é renomeado:
    # dois cooperados com o mesmo produto têm o mesmo código, e o nome é o que liga o palete ao item.
    catalogo: dict[str, str] = {}
    catalogo_est: set[tuple[str, str]] = set()
    for pilha in pilhas.values():
        for r in pilha:
            if not r["c"].strip():
                continue
            if r["e"]:
                catalogo_est.add((r["c"], r["nome"]))
                continue
            nome = nome_mestre.get(g.normalizar_codigo(r["c"]) or "") or r["nome"]
            catalogo.setdefault(r["c"], nome)
            if not r["nome"]:
                r["nome"] = nome
    for i in (i for r in _racks(pilhas) for i in r.get("it", [])):
        if i["c"].strip():
            catalogo.setdefault(i["c"], nome_mestre.get(g.normalizar_codigo(i["c"]) or "") or i["nome"])
    for pilha in pilhas.values():
        for r in pilha:
            if not r["e"]:
                r["nome"] = catalogo.get(r["c"], r["nome"])
            for i in r.get("it", []):
                i["nome"] = catalogo.get(i["c"], i["nome"])

    divergencia = {
        cod: {
            "t": "falta" if s.falta else "sobra",
            "sis": s.qtd_sistema,
            "end": s.enderecado,
            "cods": list(s.codigos_somados) if len(s.codigos_somados) > 1 else [],
        }
        for cod, s in saldos.items()
        if s.falta or s.sobra
    }

    return {
        "posicoes": [
            {
                "n": p.numero,
                "r": p.rua.numero,
                "p": p.parte,
                "x": round(p.x, 4),
                "z": round(p.z, 4),
                "sx": p.tamanho_x,
                "sz": p.tamanho_z,
            }
            for p in g.POSICOES
        ],
        "ruas": [
            {"n": r.numero, "p": r.parte, "eixo": r.eixo, "de": r.primeiro_numero, "ate": r.ultimo_numero, "lado": r.lado_corredor,
             "gaiola": r.rack_atravessado, "centro": r.centro}
            for r in g.RUAS
        ],
        "geo": {
            "comp": g.COMPRIMENTO_RACK,
            "larg": g.LARGURA_RACK,
            "alt": g.ALTURA_NIVEL,
            "passoNivel": g.PASSO_NIVEL,
            "niveisMax": g.NIVEIS_MAX,
        },
        "pilhas": {str(n): sorted(p, key=lambda r: r["o"]) for n, p in pilhas.items()},
        "divergencia": divergencia,
        "catalogo": es.catalogo_da_cena(catalogo, catalogo_est),
        "escada": g.escada(),
        "lavaolhos": g.lava_olhos(),
        "mesa": g.mesa(),
        # Empilhadeiras retiradas da cena: os modelos 3D (.glb) travavam o PC da loja. Para voltar:
        # [g.empilhadeira(), g.contrabalancada()] e o <script> do GLTFLoader em cena.html.
        "empilhadeiras": [],
        "corredor": g.corredor(),
    }


def saldos_das_caixas(
    estantes: list[dict[str, Any]],
    mestre: list[dict[str, Any]] | None,
    vinculos: dict[str, str],
    enderecado_rows: list[dict[str, Any]] | None,
) -> dict[str, str]:
    """Saldo ("falta" | "sobra" | "ok") dos produtos das caixas mistas da loja — a mesma conta do galpão
    (todos os endereços × qtd_sistema, códigos vinculados somados). Sem estoque_mestre ou sem o endereçado,
    vazio: a fatia fica neutra em vez de afirmar um saldo."""
    if mestre is None or enderecado_rows is None:
        return {}
    codigos = {c for cx in lj.caixas_mistas(estantes).values() for c in cx["codigos"]
               if not es.codigo_eh_estocado(c)}
    if not codigos:
        return {}
    sistema: dict[str, float] = {}
    nome_mestre: dict[str, str] = {}
    for m in mestre:
        c = g.normalizar_codigo(m.get("codigo"))
        if c is not None:
            sistema[c] = _num(m.get("qtd_sistema"))
            nome_mestre[c] = m.get("produto") or ""
    enderecado: dict[str, float] = {}
    for e in enderecado_rows:
        c = g.normalizar_codigo(e.get("produto_codigo"))
        if c is not None:
            enderecado[c] = _num(e.get("enderecado"))
    grupos = g.grupos_de_codigos(codigos, vinculos, nome_mestre)
    return {
        cod: "falta" if s.falta else "sobra" if s.sobra else "ok"
        for cod, s in g.montar_saldos(codigos, grupos, sistema, enderecado).items()
    }


def _vinculos(mapa, mapa_cod) -> dict[str, str]:
    vinculos: dict[str, str] = {}
    for tabela in (mapa, mapa_cod):  # tabela ausente: segue só com o nome
        for row in tabela or []:
            c = g.normalizar_codigo(row.get("codigo"))
            pid = str(row.get("produto_id") if row.get("produto_id") is not None else "").strip()
            if c and pid:
                vinculos[c] = pid
    return vinculos


def _racks(pilhas: dict[Any, list[dict[str, Any]]]):
    return (r for pilha in pilhas.values() for r in pilha)


def _montar_galpao_de(racks, posicoes, mestre, mapa, mapa_cod, end, itens=None) -> dict[str, Any]:
    if racks is None or mestre is None or end is None:
        raise TursoErro("não consegui ler galpao_racks / estoque_mestre / estoque_localizado")

    dados = montar(racks, mestre, _vinculos(mapa, mapa_cod), end, itens)
    dados["avisos"] = _avisos_planta(posicoes)
    return dados


def ler_turso(url: str, token: str) -> dict[str, Any]:
    return _montar_galpao_de(
        *consultar(url, token, [SQL_RACKS, SQL_POSICOES, SQL_MESTRE, SQL_MAPA, SQL_MAPA_COD, SQL_ENDERECADO, SQL_ITENS])
    )


def _avisos_planta(linhas: list[dict[str, Any]] | None) -> list[str]:
    """A planta é a do código (como no Gondolas); a tabela é só o espelho que o app Gondolas regrava ao abrir o
    galpão. Contagem ou coordenadas diferentes ali (ex.: 129 linhas antes de algum aparelho rodar o APK com as
    gaiolas) não mudam nada no mapa, então não viram aviso; só avisa quando a tabela nem pôde ser lida."""
    if linhas is None:
        return ["galpao_posicoes não pôde ser lida; usando a planta do código."]
    return []


# ── Dados de exemplo (sem Turso) ────────────────────────────────────────────

_PRODUTOS_DEMO = [
    ("254185", "HERBICIDA BORAL 500 SC 20L"),
    ("US254185", "HERBICIDA BORAL 500 SC 20L"),
    ("100237191", "HERBICIDA ULTIMATO 5L"),
    ("300112", "FUNGICIDA OPERA ULTRA 5L"),
    ("300245", "INSETICIDA ENGEO PLENO S 1L"),
    ("410077", "ADUBO FOLIAR NUTRI-K 20L"),
    ("410078", "ADUBO FOLIAR NUTRI-ZN 20L"),
    ("520310", "OLEO MINERAL ASSIST 20L"),
    ("520311", "ESPALHANTE ADESIVO LI 700 5L"),
    ("610001", "HERBICIDA GLIFOSATO ATANOR 20L"),
    ("610002", "HERBICIDA 2,4-D AMINA 20L"),
    ("720450", "FUNGICIDA PRIORI XTRA 5L"),
    ("720451", "FUNGICIDA AMISTAR TOP 5L"),
    ("830900", "INSETICIDA CRUISER 350 FS 5L"),
    ("830901", "INSETICIDA FASTAC DUO 5L"),
    ("940020", "SAL MINERAL BOVINO 25KG"),
]


_TERCEIROS_DEMO = [
    {"razao_social": "MARIA SOUZA", "descricao": "ADUBO FOLIAR NUTRI-K 20L", "codigo": "410077", "armazem": "01", "saldo": "12"},
    {"razao_social": "JOAO SILVA", "descricao": "HERBICIDA BORAL 500 SC 20L", "codigo": "254185", "armazem": "01", "saldo": "30"},
    {"razao_social": "JOÃO SILVA", "descricao": "FUNGICIDA OPERA ULTRA 5L", "codigo": "300112", "armazem": "02", "saldo": "8"},
    {"razao_social": "FAZENDA BOA VISTA", "descricao": "SAL MINERAL BOVINO 25KG", "codigo": "", "armazem": "01", "saldo": "40"},
]


def _estocados_demo_racks(racks: list[dict[str, Any]]) -> None:
    """Dois paletes de estocado em vagas livres do galpão de exemplo (um com 2 níveis)."""
    ocupadas = {r["posicao"] for r in racks}
    livres = [p.numero for p in g.POSICOES if p.numero not in ocupadas][:2]
    for pos, linha in zip(livres, _TERCEIROS_DEMO[:2]):
        i = es.item_de_linha(linha)
        racks.append({"posicao": pos, "ordem": 1, "produto_codigo": i.codigo_do_palete,
                      "produto_nome": i.nome_do_palete, "quantidade": i.saldo})


def dados_exemplo() -> dict[str, Any]:
    """Galpão fictício, determinístico, só para ver o mapa sem o banco."""
    rnd = random.Random(129)
    racks: list[dict[str, Any]] = []
    for p in g.POSICOES:
        if rnd.random() < 0.22:
            continue  # vaga livre
        for ordem in range(1, rnd.choice([1, 1, 2, 2, 3, 4]) + 1):
            cod, nome = rnd.choice(_PRODUTOS_DEMO)
            racks.append(
                {"posicao": p.numero, "ordem": ordem, "produto_codigo": cod,
                 "produto_nome": nome, "quantidade": rnd.choice([20, 24, 30, 40, 48, 60, 90])}
            )
    _estocados_demo_racks(racks)
    # Um rack misto: o primeiro rack de loja ganha mais dois produtos no mesmo palete.
    base = next(r for r in racks if not es.codigo_eh_estocado(r["produto_codigo"]))
    outros = [c for c in _PRODUTOS_DEMO if c[0] in ("300245", "410078") and c[0] != base["produto_codigo"]][:2]
    itens = [{"posicao": base["posicao"], "ordem": base["ordem"], "produto_codigo": c, "produto_nome": n,
              "quantidade": q} for (c, n), q in zip(outros, (6, 4))]
    totais: dict[str, float] = {}
    for r in [*racks, *itens]:
        if es.codigo_eh_estocado(r["produto_codigo"]):
            continue  # fora do saldo
        totais[r["produto_codigo"]] = totais.get(r["produto_codigo"], 0) + r["quantidade"]
    mestre = []
    for cod, nome in _PRODUTOS_DEMO:
        end = totais.get(cod, 0)
        # alguns fecham, alguns faltam, alguns sobram
        fator = {"254185": 1.0, "300112": 1.4, "410077": 0.7}.get(cod, 1.0)
        if cod == "254185":  # irmão US254185 soma junto
            end = totais.get("254185", 0) + totais.get("US254185", 0)
            mestre.append({"codigo": cod, "produto": nome, "qtd_sistema": end})
            continue
        if cod == "US254185":
            mestre.append({"codigo": cod, "produto": nome, "qtd_sistema": 0})
            continue
        mestre.append({"codigo": cod, "produto": nome, "qtd_sistema": round(end * fator)})
    enderecado = [{"produto_codigo": c, "enderecado": q} for c, q in totais.items()]
    dados = montar(racks, mestre, {}, enderecado, itens)
    dados["avisos"] = []
    return dados


# ── Loja (gôndolas e estantes) ──────────────────────────────────────────────

SQL_GONDOLAS = (
    "SELECT DISTINCT produto_codigo, produto_nome, gondola_num, andar, pos_x, pos_z, cor_hex "
    "FROM gondola_layout ORDER BY produto_nome"
)
# SELECT * e não a lista de colunas: estante_layout.caixa_nome (nome da caixa mista) só existe depois que o app
# novo abre no banco, e uma coluna que falta derrubaria a leitura da loja inteira. Ordem do id: dentro de uma caixa
# mista é a ordem dos produtos (a fatia de cima é a do primeiro). Cada linha é uma caixa na prateleira (ou um
# produto de uma caixa mista), então não há DISTINCT.
SQL_ESTANTES = (
    "SELECT * FROM estante_layout "
    f"WHERE estante_num NOT IN ({', '.join(map(str, lj.ESTANTES_REMOVIDAS))}) "
    f"AND NOT (estante_num = {lj.NELLORE} AND nivel = 0) ORDER BY id"
)
SQL_QTD_LOJA = (
    "SELECT produto_codigo, local_tipo, local_num, face_ou_coluna, andar_ou_nivel, quantidade "
    "FROM estoque_localizado WHERE local_tipo IN ('gondola', 'estante')"
)
SQL_PALETES = "SELECT num, apelido, ativo FROM paletes ORDER BY num"
SQL_CATEGORIAS = "SELECT codigo, categoria FROM estoque_mestre LIMIT 5000"   # à parte: se falhar, só a cor some


def _montar_loja_de(gond, est, qtd, paletes, categorias=None, saldos=None) -> dict[str, Any]:
    if gond is None or est is None:
        raise TursoErro("não consegui ler gondola_layout / estante_layout")
    dados = lj.montar(gond, est, qtd or [], paletes, {r["codigo"]: r.get("categoria") or "" for r in categorias or []},
                      saldos)
    dados["avisos"] = []
    if qtd is None:
        dados["avisos"].append("estoque_localizado não pôde ser lida; as quantidades da loja não aparecem.")
    if paletes is None:
        dados["avisos"].append("paletes não pôde ser lida; a lista Fora do mapa pode trazer palete que já saiu da loja.")
    return dados


def ler_loja(url: str, token: str) -> dict[str, Any]:
    return _montar_loja_de(*consultar(url, token, [SQL_GONDOLAS, SQL_ESTANTES, SQL_QTD_LOJA, SQL_PALETES, SQL_CATEGORIAS]))


def loja_exemplo() -> dict[str, Any]:
    """Loja fictícia, determinística, só para ver o mapa sem o banco."""
    rnd = random.Random(21)
    cats = {"HERBICIDA": "HERBICIDAS", "FUNGICIDA": "FUNGICIDAS", "INSETICIDA": "INSETICIDAS", "ADUBO": "ADUBOS FOLIARES",
            "OLEO": "ÓLEOS", "SEMENTE": "SEMENTES"}
    categorias = {cod: cats.get(nome.split()[0], "OUTROS") for cod, nome in _PRODUTOS_DEMO}
    gond, est, qtd = [], [], []

    def por_na_estante(num: int, col: int, nivel: int, slot: int, caixas: int = 1) -> None:
        cod, nome = rnd.choice(_PRODUTOS_DEMO)
        est.extend({"produto_codigo": cod, "produto_nome": nome, "estante_num": num, "nivel": nivel, "coluna": col,
                    "slot": slot + i, "cor_hex": "#888888"} for i in range(caixas))
        qtd.append({"produto_codigo": cod, "local_tipo": "estante", "local_num": num,
                    "face_ou_coluna": col, "andar_ou_nivel": nivel, "quantidade": rnd.choice([6, 10, 12, 20, 24, 36])})

    for it in lj.ITENS:
        if it["tipo"] != "gondola":
            continue
        for _ in range(rnd.randint(6, 14)):
            cod, nome = rnd.choice(_PRODUTOS_DEMO)
            face, andar = rnd.randint(1, 6), rnd.randint(0, 2)
            ang, raio = math.radians(90 - 60 * (face - 1) + rnd.uniform(-18, 18)), (2.4, 1.6, 0.8)[andar]
            gond.append({"produto_codigo": cod, "produto_nome": nome, "gondola_num": it["n"], "andar": andar,
                         "pos_x": raio * math.cos(ang), "pos_z": raio * math.sin(ang), "cor_hex": "#888888"})
            qtd.append({"produto_codigo": cod, "local_tipo": "gondola", "local_num": it["n"],
                        "face_ou_coluna": face, "andar_ou_nivel": andar, "quantidade": rnd.choice([6, 10, 12, 20, 24, 36])})
    um_por_posicao = (lj.MAGNOJET, lj.NELLORE, lj.MONITOR, lj.MADEIRA, lj.ILHA, lj.MOSTRUARIO, 101)
    for num in (*lj.ORDEM_NAVEGACAO, 101):
        if num in (10, 11, 12):
            continue
        for col, nivel, _ in lj.posicoes(num):
            if rnd.random() < 0.45:
                continue                                              # posição vazia
            if num in um_por_posicao:
                por_na_estante(num, col, nivel, 0)
            else:
                por_na_estante(num, col, nivel, 0, rnd.choice([1, 2]))
                if rnd.random() < 0.4:
                    por_na_estante(num, col, nivel, 2)
    # Uma caixa mista de exemplo na Estante Parede (E13·4: coluna 0, nível 2), como no Gondolas.
    for cod, nome, q in _CAIXA_MISTA_DEMO:
        categorias[cod] = "PECAS/ACESSORIOS DE PULV"
        est.append({"produto_codigo": cod, "produto_nome": nome, "estante_num": lj.PAREDE_MIN, "nivel": 2,
                    "coluna": 0, "slot": 5, "cor_hex": "#95a5a6", "caixa_nome": "Peças Hoppner"})
        qtd.append({"produto_codigo": cod, "local_tipo": "estante", "local_num": lj.PAREDE_MIN,
                    "face_ou_coluna": 0, "andar_ou_nivel": 2, "quantidade": q})
    dados = lj.montar(gond, est, qtd, [{"num": 101, "apelido": "exemplo", "ativo": 1}], categorias,
                      {"900105": "sobra", "900108": "falta", "900106": "ok"})
    dados["avisos"] = []
    return dados


_CAIXA_MISTA_DEMO = [
    ("900105", "DIAFRAGMA BOMBA HOPPNER", 6),
    ("900106", "VALVULA ANTIGOTEJO", 12),
    ("900108", "FILTRO DE BICO 80 MESH", 20),
]


# ── Barracão ────────────────────────────────────────────────────────────────

SQL_BARRACAO = (
    "SELECT id, rotulo, pos_x, pos_z, produto_codigo, produto_nome, quantidade "
    "FROM barracao_enderecos ORDER BY id"
)
# As gaiolas empilhadas (níveis 2 a 4). Consulta à parte: num banco de antes da pilha a tabela
# não existe, e aí só ela falha (None) — o barracão continua com a gaiola do chão.
SQL_BARRACAO_GAIOLAS = (
    "SELECT endereco_id, nivel, produto_codigo, produto_nome, quantidade "
    "FROM barracao_gaiolas ORDER BY endereco_id, nivel"
)


def ler_barracao(url: str, token: str) -> dict[str, Any]:
    """Barracão: um palete por linha de barracao_enderecos, com a pilha de gaiolas em cima.
    Tabela ausente/vazia → layout padrão."""
    linhas, gaiolas = consultar(url, token, [SQL_BARRACAO, SQL_BARRACAO_GAIOLAS])
    return br.montar(linhas, gaiolas)


def barracao_exemplo() -> dict[str, Any]:
    """Barracão fictício, determinístico, só para ver o mapa sem o banco."""
    rnd = random.Random(35)
    linhas, gaiolas = [], []
    for i, p in enumerate(br.posicoes_padrao()):
        cod, nome = ("", "") if rnd.random() < 0.3 else rnd.choice(_PRODUTOS_DEMO)
        linhas.append({"id": i + 1, "rotulo": p["rot"], "pos_x": p["x"], "pos_z": p["z"],
                       "produto_codigo": cod, "produto_nome": nome, "quantidade": rnd.choice([1, 1, 2, 4]) if cod else 0})
        if cod:  # pilhas de 1 a 3 gaiolas
            for nv in range(2, 2 + rnd.choice([0, 0, 1, 2])):
                c2, n2 = rnd.choice(_PRODUTOS_DEMO)
                gaiolas.append({"endereco_id": i + 1, "nivel": nv, "produto_codigo": c2,
                                "produto_nome": n2, "quantidade": rnd.choice([1, 2, 4])})
    i = es.item_de_linha(_TERCEIROS_DEMO[2])  # um estocado no primeiro palete livre
    for l in linhas:
        if not l["produto_codigo"]:
            l.update(produto_codigo=i.codigo_do_palete, produto_nome=i.nome_do_palete, quantidade=i.saldo)
            break
    return br.montar(linhas, gaiolas)


# ── Busca global: um índice com o produto de cada local, nos três mapas ─────


def indice_global(galpao: dict[str, Any], loja: dict[str, Any], barracao: dict[str, Any]) -> list[dict[str, Any]]:
    """Uma linha por produto em cada local: {c: código, n: nome, a: mapa, w: local}.

    É o que deixa a busca de qualquer aba achar o produto em TODOS os mapas.
    """
    out: list[dict[str, Any]] = []
    for pos, pilha in galpao["pilhas"].items():
        for r in pilha:
            for p in [r, *r.get("it", [])]:
                if p["c"].strip():
                    out.append({"c": p["c"], "n": p["nome"], "a": "galpao", "w": pos})
    for it in [*loja["itens"], *loja.get("fora", [])]:
        for p in it["prod"]:
            if p["c"].strip():
                out.append({"c": p["c"], "n": p["n"], "a": "loja", "w": it["rot"]})
    for p in barracao["pal"]:
        for g in br.gaiolas_do(p):
            out.append({"c": g["c"], "n": g["n"], "a": "barracao", "w": br.rotulo_gaiola(p["rot"], g["nv"])})
    return out


def estocados_da_cena(linhas, galpao: dict[str, Any], barracao: dict[str, Any]) -> dict[str, Any]:
    """Lista de materiais_terceiros + endereço de cada item (liga o palete pelo nome "PRODUTO · COOPERADO")."""
    racks = [(int(n), r) for n, pilha in galpao["pilhas"].items() for r in pilha]
    gaiolas = [{"rot": br.rotulo_gaiola(p["rot"], g["nv"]), "c": g["c"], "n": g["n"]}
               for p in barracao["pal"] for g in br.gaiolas_do(p)]
    return es.para_cena(linhas, racks, gaiolas)


def resumo_galpao(galpao: dict[str, Any]) -> str:
    """"38 livres · 30 estocados · 61 loja"; vagas = posições × níveis (138 × 4 = 552)."""
    total = len(galpao["posicoes"]) * galpao["geo"]["niveisMax"]
    return es.resumo_ocupacao(total, (r["c"] for pilha in galpao["pilhas"].values() for r in pilha))


def ler_tudo(url: str, token: str) -> dict[str, Any]:
    """Galpão, loja e barracão numa ida só ao Turso. Um mapa que falha vira dados de exemplo
    (anotado em `erros`), sem derrubar os outros."""
    res = consultar(url, token, [SQL_RACKS, SQL_POSICOES, SQL_MESTRE, SQL_MAPA, SQL_MAPA_COD, SQL_ENDERECADO,
                                 SQL_GONDOLAS, SQL_ESTANTES, SQL_QTD_LOJA, SQL_BARRACAO, es.SQL_ESTOCADOS, SQL_ITENS,
                                 SQL_BARRACAO_GAIOLAS, SQL_PALETES, SQL_CATEGORIAS])
    # Estocado entregue (saldo zerado em materiais_terceiros) sai do mapa já na leitura: baixa automática.
    gaiolas = res[12]
    res[0], res[11], res[9], gaiolas, baixados = es.tirar_entregues(res[0], res[11], res[9], res[10], gaiolas)
    erros: dict[str, str] = {}
    try:
        galpao = _montar_galpao_de(*res[:6], itens=res[11])
    except TursoErro as e:
        galpao, erros["galpao"] = dados_exemplo(), str(e)
    gond, est, qtd, barr, terc = res[6:11]
    try:
        saldos = saldos_das_caixas(est or [], res[2], _vinculos(res[3], res[4]), res[5])
        loja = _montar_loja_de(gond, est, qtd, res[13], res[14], saldos)
    except TursoErro as e:
        loja, erros["loja"] = loja_exemplo(), str(e)
    barracao = br.montar(barr, gaiolas)
    return {"galpao": galpao, "loja": loja, "barracao": barracao, "erros": erros,
            "estocados": estocados_da_cena(terc, galpao, barracao), "baixados": baixados}


def tudo_exemplo() -> dict[str, Any]:
    galpao, barracao = dados_exemplo(), barracao_exemplo()
    return {"galpao": galpao, "loja": loja_exemplo(), "barracao": barracao, "erros": {},
            "estocados": estocados_da_cena(_TERCEIROS_DEMO, galpao, barracao), "baixados": []}


# ── Ocupação em porcentagem (indicadores do topo da página) ─────────────────


def percentual(parte: float, todo: float) -> int:
    """Porcentagem inteira (arredonda metade para cima); 0 quando não há total."""
    return int(100 * parte / todo + 0.5) if todo else 0


def ocupacao_galpao(g_: dict[str, Any]) -> dict[int, dict[str, int]]:
    """Capacidade usada de CADA parte do galpão, separadas: racks ÷ (posições da parte × níveis).

    Devolve {parte: {"racks", "capacidade" (em racks), "pct"}}.
    """
    niveis = g_["geo"]["niveisMax"]
    parte_de = {p["n"]: p["p"] for p in g_["posicoes"]}
    posicoes: dict[int, int] = {}
    for parte in parte_de.values():
        posicoes[parte] = posicoes.get(parte, 0) + 1
    racks: dict[int, int] = {parte: 0 for parte in posicoes}
    for n, pilha in g_["pilhas"].items():
        parte = parte_de.get(int(n))
        if parte is not None:
            racks[parte] += len(pilha)
    return {
        parte: {"racks": racks[parte], "capacidade": posicoes[parte] * niveis,
                "pct": percentual(racks[parte], posicoes[parte] * niveis)}
        for parte in sorted(posicoes)
    }


def gaiolas_no_barracao(b_: dict[str, Any]) -> int:
    return sum(len(br.gaiolas_do(p)) for p in b_["pal"])


def ocupacao_barracao(b_: dict[str, Any]) -> int:
    """Gaiolas ÷ (paletes × gaiolas por pilha) — a mesma conta dos racks do galpão."""
    return percentual(gaiolas_no_barracao(b_), len(b_["pal"]) * br.GAIOLAS_MAX)


def ocupacao_loja(l_: dict[str, Any]) -> dict[str, int]:
    """Faixas de endereço da loja (face × andar da gôndola, nível da estante) com ao menos um produto."""
    total = sum(i["faixas"] for i in l_["itens"])
    ocupadas = sum(i["ocupadas"] for i in l_["itens"])
    return {"ocupadas": ocupadas, "total": total, "pct": percentual(ocupadas, total)}


def capacidades(tudo: dict[str, Any]) -> list[dict[str, Any]]:
    """A capacidade de cada área, independente das outras e em relação às SUAS vagas:
    Galpão 1, Galpão 2, Barracão e Loja. Cada item: {nome, pct, dica, cor}."""
    out = []
    for parte, o in ocupacao_galpao(tudo["galpao"]).items():
        out.append({"nome": f"Galpão {parte}", "pct": o["pct"], "cor": "#d8d4ca",
                    "dica": f"Galpão {parte}: {o['racks']} racks de {o['capacidade']} (posições × {tudo['galpao']['geo']['niveisMax']} níveis)"})
    b = tudo["barracao"]
    gaiolas, capacidade = gaiolas_no_barracao(b), len(b["pal"]) * br.GAIOLAS_MAX
    out.append({"nome": "Barracão", "pct": ocupacao_barracao(b), "cor": "#c99d66",
                "dica": f"Barracão: {gaiolas} gaiolas de {capacidade} (paletes × {br.GAIOLAS_MAX} na pilha)"})
    lj_ = ocupacao_loja(tudo["loja"])
    out.append({"nome": "Loja", "pct": lj_["pct"], "cor": "#4caf50",
                "dica": f"Loja: {lj_['ocupadas']} de {lj_['total']} faixas de endereço (gôndola: face × andar; estante: nível)"})
    return out
