"""Planta da loja CAMDA (gôndolas, estantes, expositores, balcão) e os produtos
de cada estrutura.

Porte direto de LeoLira1/Gondolas: lib/loja_scene.dart (itensLoja, referências,
rotas dos bonecos), lib/models.dart (números das estruturas, faceFromPos,
niveisProdutoPara) e lib/turso_service.dart (consultas de gondola_layout,
estante_layout e estoque_localizado). Se a planta mudar lá, copie para cá.

Sem Streamlit e sem rede, para poder ser testado.
"""

from __future__ import annotations

import math
from typing import Any

import categorias as ct

# ── Planta (loja_scene.dart) ────────────────────────────────────────────────
LOJA_W = 10.0
LOJA_H = 14.0
PAREDE_ESP = 0.18
PAREDE_H = 0.90

# Números das estruturas (models.dart)
EDR300 = 8
EDR300_TRIPLA = 6
MAGNOJET = 9
NELLORE = 19
MONITOR = 20
BALCAO = 21
PAREDE_MIN, PAREDE_MAX = 13, 18
ESTANTES_REMOVIDAS = (3, 4)
PALETE_MIN = 101
# Ilha de paletes: 12 paletes com tapume verde no corredor central, 2 de largura × 6 de comprimento,
# 5 produtos por palete. No banco é a estante 22 com nivel = espaço (0–11) e coluna = produto (0–4).
ILHA = 22
ESPACOS_ILHA = 12
COLUNAS_ESPACOS_ILHA = 2
PRODUTOS_POR_ESPACO_ILHA = 5
# Mostruário: palete de madeira (1,20 × 1,00 m) na parede da direita, entre a E1 e a cozinha, com ~20 tipos
# de ferragem e ferramenta. No banco é a estante 23 com nivel = posição (0–19) e coluna sempre 0.
MOSTRUARIO = 23
POSICOES_MOSTRUARIO = 20
# Expositor de Madeira: escada maciça de 3 degraus (1 m × 1 m) encostada no balcão pelo lado do corredor, 6 produtos
# por degrau. No banco é a estante 24 com nivel = degrau (0 = de baixo) e coluna = produto (0–5), letras A–F no degrau
# de cima, G–L no do meio e M–R no de baixo.
MADEIRA = 24
DEGRAUS_MADEIRA = ("de baixo", "do meio", "de cima")

GONDOLA_R = 0.62
# (raio, y do centro, altura) de cada prateleira da gôndola, na escala da cena de detalhe
GONDOLA_PRATELEIRAS = ((3.4, 0.675, 0.35), (2.4, 2.15, 0.30), (1.5, 3.43, 0.26))
GONDOLA_ESCALA = GONDOLA_R / 3.4
ALTURA_GONDOLA = (3.43 + 0.26 / 2) * GONDOLA_ESCALA
ESTANTE_H = 0.85

# Caixa mista (Gondolas, lib/caixa_mista.dart): uma caixa de estante com 2 a 5 produtos. No banco é mais de uma linha
# de estante_layout no mesmo (estante_num, coluna, nivel, slot), na ordem do id; o nome opcional da caixa fica em
# estante_layout.caixa_nome (coluna que só existe depois que o app novo abre no banco — por isso o SELECT *).
PRODUTOS_MAX_POR_CAIXA = 5

# Cada item: (tipo, numero, x, z, w, d). Os 12 primeiros são gôndolas.
_G = [(12, 3, 4), (7, 5, 4), (5, 7, 4), (11, 3, 6), (4, 7, 6), (10, 3, 8),
      (3, 7, 8), (9, 3, 10), (2, 7, 10), (8, 3, 12), (6, 5, 12), (1, 7, 12)]

_BALCAO_Z = LOJA_H - PAREDE_ESP - 7.95 / 2

_ESTRUTURAS = (
    # (numero, x, z, w, d)
    (7, 1.00, 1.0, 0.7, 1.6),
    (8, 2.10, 0.55, 1.4, 0.7),
    (9, 6.45, 0.55, 1.05, 0.55),
    (6, 3.20, 1.0, 0.7, 1.6),
    (MONITOR, 4.20, 0.55, 1.14, 0.62),
    (NELLORE, 5.35, 0.55, 0.85, 0.55),
    (2, 9.45, 2.0, 0.7, 1.6),
    (1, 9.45, 4.0, 0.7, 1.6),
    (PAREDE_MIN, 0.45, 10.6, 0.55, 4.4),
    (BALCAO, 1.45, _BALCAO_Z, 0.60, 7.95),
    # Medida de mapa, não a real (2,40 × 6,00 m): na planta simplificada a ilha real encostaria nas gôndolas.
    (ILHA, 5.0, 8.0, 1.8, 5.6),
    # Medida real, com o lado de 1,20 m ao longo da parede; o corredor do cliente (x = 8,4) passa pela frente.
    (MOSTRUARIO, 9.27, 6.2, 1.0, 1.2),
    # Colado no balcão (borda em x = 1,75), no vão entre a G9 (z = 10) e a G8 (z = 12); 0,40 m de fundo × 1 m.
    (MADEIRA, 1.45 + 0.30 + 0.20, 11.0, 0.40, 1.0),
)

REFERENCIAS = (
    ("CAIXA", 5.0, 0.80, False),
    ("BALCÃO LOJA", 0.9, 8.00, False),
    ("COZINHA", 9.2, 8.00, False),
    ("ENTRADA", 7.5, 13.91, True),
    ("ENTRADA 2", 2.5, 13.91, True),
)

# Rotas dos bonecos (rotasLoja): funcionário e cliente, só pelos corredores. O funcionário
# dá a volta na ilha de paletes, entre ela e as colunas de gôndolas. O cliente desvia do Expositor de Madeira
# por x = 2,38, no vão entre a G9 e a G8.
ROTAS = (
    ((3.86, 4.91), (3.86, 12.85), (6.14, 12.85), (6.14, 4.91)),
    ((8.4, 2.80), (8.4, 13.30), (2.05, 13.30), (2.05, 11.90), (2.38, 11.50), (2.38, 10.50), (2.05, 10.10),
     (2.05, 2.80)),
)


def _kind(numero: int) -> str:
    if numero >= PALETE_MIN:
        return "palete"
    if numero == EDR300_TRIPLA:
        return "edr300x3"
    if numero == EDR300:
        return "edr300"
    if numero == MAGNOJET:
        return "magnojet"
    if numero == NELLORE:
        return "nellore"
    if numero == MONITOR:
        return "monitor"
    if numero == BALCAO:
        return "balcao"
    if numero == ILHA:
        return "ilha"
    if numero == MOSTRUARIO:
        return "mostruario"
    if numero == MADEIRA:
        return "madeira"
    if PAREDE_MIN <= numero <= PAREDE_MAX:
        return "parede"
    return "estante"


def _itens() -> list[dict[str, Any]]:
    itens: list[dict[str, Any]] = []
    for numero, x, z in _G:
        itens.append({"tipo": "gondola", "n": numero, "x": float(x), "z": float(z), "w": 0.7, "d": 1.6, "kind": "gondola"})
    for numero, x, z, w, d in _ESTRUTURAS:
        itens.append({"tipo": "estante", "n": numero, "x": x, "z": z, "w": w, "d": d, "kind": _kind(numero)})
    return itens


ITENS = _itens()


def numero_no_mapa(tipo: str, numero: int) -> int:
    """As 6 seções da Estante Parede (13–18) são um retângulo só, o da seção 13."""
    return PAREDE_MIN if tipo == "estante" and PAREDE_MIN <= numero <= PAREDE_MAX else numero


def rotulo_curto(item: dict[str, Any]) -> str:
    if item["kind"] == "balcao":
        return "Balcão"
    if item["kind"] == "parede":
        return "E13–18"
    if item["kind"] == "ilha":
        return "Ilha"
    if item["kind"] == "mostruario":
        return "Mostruário"
    return ("G" if item["tipo"] == "gondola" else "E") + str(item["n"])


def nome_estrutura(item: dict[str, Any]) -> str:
    k = item["kind"]
    if k == "balcao":
        return "Balcão de Atendimento"
    if k == "parede":
        return "Estante Parede (seções 13–18)"
    if k == "magnojet":
        return "Expositor MagnoJet (E9)"
    if k == "nellore":
        return "Expositor Nellore (E19)"
    if k == "monitor":
        return "Expositor Monitor (E20)"
    if k == "ilha":
        return "Ilha de paletes (12 espaços × 5 produtos)"
    if k == "mostruario":
        return "Mostruário de ferragens (20 posições)"
    if k == "madeira":
        return "Expositor de Madeira (E24 · 3 degraus × 6)"
    return ("Gôndola " if item["tipo"] == "gondola" else "Estante ") + str(item["n"])


# ── Endereços (models.dart) ─────────────────────────────────────────────────


def _dart_round(v: float) -> int:
    return int(math.floor(v + 0.5)) if v >= 0 else -int(math.floor(-v + 0.5))


def face_from_pos(px: float, pz: float) -> int:
    """Face 1–6 da gôndola, derivada de pos_x/pos_z (face 1 = voltada para +Z)."""
    ang = math.atan2(pz, px) * 180 / math.pi
    k = _dart_round((90 - ang) / 60) % 6
    return k + 1


def niveis_produto(numero: int) -> int:
    """niveisProdutoPara: quantos níveis a estante tem (para limitar o nível lido)."""
    if numero >= PALETE_MIN:
        return 3
    if numero == ILHA:
        return ESPACOS_ILHA
    if numero == MOSTRUARIO:
        return POSICOES_MOSTRUARIO
    if numero in (EDR300, EDR300_TRIPLA):
        return 6
    if numero == MAGNOJET:
        return 7
    if numero == NELLORE:
        return 6
    if numero == MONITOR:
        return 4
    if numero == MADEIRA:
        return len(DEGRAUS_MADEIRA)
    if PAREDE_MIN <= numero <= PAREDE_MAX:
        return 6
    if numero in (3, 4):
        return 5
    return 4


ANDARES = ("Base", "Meio", "Topo")

# Grades (models.dart). A Estante 6 são 3 módulos EDR-300; o MagnoJet tem 4 ganchos primários + 3 intercalados
# por linha e uma base de 5 (nível 6); no Nellore os cestos (nível 3) têm 4 colunas e os outros níveis 5.
COLUNAS_ESTANTE = 3
COLUNAS_MAGNOJET = 4
LINHAS_MAGNOJET = 6
COLUNAS_BASE_MAGNOJET = 5
COLUNAS_PALETE = 5
COLUNAS_PAREDE = 2


def eh_palete(numero: int) -> bool:
    return numero >= PALETE_MIN


def eh_parede(numero: int) -> bool:
    return PAREDE_MIN <= numero <= PAREDE_MAX


def num_colunas(numero: int) -> int:
    """numColunasPara: o MÁXIMO de colunas da estrutura (ilha e mostruário só existem aqui, no Gêmeo)."""
    if eh_palete(numero):
        return COLUNAS_PALETE
    if eh_parede(numero):
        return COLUNAS_PAREDE
    return {
        EDR300: 1, EDR300_TRIPLA: 3, MAGNOJET: COLUNAS_MAGNOJET * 2 - 1, NELLORE: 5, MONITOR: 5, MADEIRA: 6,
        ILHA: PRODUTOS_POR_ESPACO_ILHA, MOSTRUARIO: 1,
    }.get(numero, COLUNAS_ESTANTE)


def colunas_do_nivel(numero: int, nivel: int) -> int:
    """Colunas que existem de fato naquele nível: varia no MagnoJet (base) e no Nellore (cestos)."""
    if numero == MAGNOJET and nivel == LINHAS_MAGNOJET:
        return COLUNAS_BASE_MAGNOJET
    if numero == NELLORE and nivel in (0, 3):
        return 4
    return num_colunas(numero)


def letra_do_indice(indice: int) -> str:
    """letraDoIndice: 0 → A, 25 → Z, 26 → AA."""
    n, s = indice + 1, ""
    while n > 0:
        n -= 1
        s = chr(0x41 + n % 26) + s
        n //= 26
    return s


def rotulo_posicao(numero: int, coluna: int, nivel: int) -> str:
    """letraEstanteCelula: a etiqueta da posição, contada de cima para baixo.

    Ilha e mostruário não existem no Gondolas e mantêm a numeração do Gêmeo (3-2 = espaço 3, produto 2; 7 = posição 7).
    """
    if numero == ILHA:
        return f"{nivel + 1}-{coluna + 1}"
    if numero == MOSTRUARIO:
        return str(nivel + 1)
    if eh_palete(numero):                                # grade horizontal: 1–5 na frente, 11–15 no fundo
        return str(nivel * COLUNAS_PALETE + coluna + 1)
    niveis = niveis_produto(numero)
    linha = niveis - 1 - nivel
    if eh_parede(numero):                                # 1–72, de cima para baixo em cada coluna
        return str((numero - PAREDE_MIN) * niveis * COLUNAS_PAREDE + coluna * niveis + linha + 1)
    if numero == EDR300_TRIPLA:                          # por módulo: A–F, G–L, M–R
        return letra_do_indice(coluna * niveis + linha)
    if numero == NELLORE:
        if nivel == 0:
            return str(coluna + 1)
        return letra_do_indice(sum(colunas_do_nivel(NELLORE, n) for n in range(nivel + 1, niveis)) + coluna)
    if numero == MONITOR and nivel == 0:
        return str(coluna + 1)
    if numero == MAGNOJET:
        if nivel == LINHAS_MAGNOJET:
            return str(coluna + 1)
        linha = LINHAS_MAGNOJET - 1 - nivel
        if coluna < COLUNAS_MAGNOJET:
            return letra_do_indice(linha * COLUNAS_MAGNOJET + coluna)
        return letra_do_indice(linha * COLUNAS_MAGNOJET + coluna - COLUNAS_MAGNOJET) + "1"   # A1 à direita de A
    deslocamento = niveis_produto(3) * COLUNAS_ESTANTE if numero == 4 else 0
    return letra_do_indice(deslocamento + linha * num_colunas(numero) + coluna)


def posicoes(numero: int) -> list[list[Any]]:
    """Todas as posições da estrutura, [coluna, nível, etiqueta], na ordem de leitura das etiquetas."""
    niveis = range(niveis_produto(numero))
    if not (numero in (ILHA, MOSTRUARIO) or eh_palete(numero)):
        niveis = range(niveis_produto(numero) - 1, -1, -1)
    if numero == MAGNOJET:                               # a base (nível 6) fica embaixo, depois dos ganchos
        niveis = [*range(LINHAS_MAGNOJET - 1, -1, -1), LINHAS_MAGNOJET]
    cel = [[c, n, rotulo_posicao(numero, c, n)] for n in niveis if not (numero == NELLORE and n == 0)
           for c in range(colunas_do_nivel(numero, n))]
    if numero == EDR300_TRIPLA or eh_parede(numero):     # etiqueta corre dentro da coluna
        cel.sort(key=lambda p: (p[0], -p[1]))
    elif numero == MAGNOJET:                             # A, A1, B, B1…
        cel.sort(key=lambda p: (niveis.index(p[1]), p[0] * 2 if p[0] < COLUNAS_MAGNOJET or p[1] == LINHAS_MAGNOJET
                                else (p[0] - COLUNAS_MAGNOJET) * 2 + 1))
    return cel


def endereco(numero: int, coluna: Any, nivel: Any) -> tuple[int, int]:
    """(coluna, nível) do banco limitados à grade real da estrutura."""
    niv = _clamp(int(nivel or 0), 0, niveis_produto(numero) - 1)
    return _clamp(int(coluna or 0), 0, colunas_do_nivel(numero, niv) - 1), niv


COR_DESCONHECIDA = "#888888"


def cor_valida(cor: Any) -> str:
    """corDeHex: #rrggbb ou rrggbb; qualquer outra coisa vira o cinza do Gondolas."""
    limpo = str(cor or "").strip().removeprefix("#").lower()
    ok = len(limpo) == 6 and all(c in "0123456789abcdef" for c in limpo)
    return "#" + limpo if ok else COR_DESCONHECIDA


def faixas(item: dict[str, Any]) -> int:
    """Quantas "vagas" de endereço a estrutura tem, para a capacidade da loja.

    Gôndola: 3 andares × 6 faces = 18. Estante: um por nível (o banco guarda o nível; a coluna não entra
    na conta). Estante Parede: 6 seções × 6 níveis. Ilha de paletes: um por espaço (12). Mostruário: um por posição (20). A base do Nellore (nível 0) saiu dos endereços.
    O balcão não tem endereço.
    """
    k = item["kind"]
    if k == "balcao":
        return 0
    if k == "gondola":
        return len(ANDARES) * 6
    if k == "parede":
        return (PAREDE_MAX - PAREDE_MIN + 1) * niveis_produto(PAREDE_MIN)
    if k == "nellore":
        return niveis_produto(NELLORE) - 1
    return niveis_produto(item["n"])


def _clamp(v: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, v))


def _num(v: Any) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def _local_estante(numero: int, coluna: int, nivel: int) -> str:
    if numero == ILHA:
        return f"Espaço {nivel + 1} · produto {coluna + 1}"   # endereço espaço-produto: 3-2 é o produto 2 do espaço 3
    if numero == MOSTRUARIO:
        return f"Posição {nivel + 1}"                         # o nível é a posição 1–20 no tampo
    if numero == MADEIRA:
        return f"Degrau {DEGRAUS_MADEIRA[nivel]}"
    if eh_palete(numero):
        return f"Fileira {nivel + 1}"
    if numero == MAGNOJET and nivel == LINHAS_MAGNOJET:
        return "Base"
    if eh_parede(numero):
        return f"Seção {numero} · Nível {nivel + 1}"
    return f"Nível {nivel + 1}"


def _vista(tipo: str, numero: int, nome: str, mapa: str | None) -> dict[str, Any]:
    """Uma estrutura que abre na tela de detalhe. `mapa` é o rótulo dela na planta (None = fora do mapa)."""
    if tipo == "gondola":
        return {"t": tipo, "n": numero, "rot": f"G{numero}", "nome": nome, "k": "gondola", "mapa": mapa, "pos": []}
    rot = f"P{numero}" if eh_palete(numero) else {ILHA: "Ilha", MOSTRUARIO: "Mostruário"}.get(numero, f"E{numero}")
    return {"t": tipo, "n": numero, "rot": rot, "nome": nome, "k": _kind(numero), "mapa": mapa, "pos": posicoes(numero)}


# ordemNavegacaoBase do carrossel do Gondolas, com a ilha e o mostruário no fim.
ORDEM_NAVEGACAO = (1, 2, 13, 14, 15, 16, 17, 18, 5, 6, 7, 8, 9, 10, 11, 12, 19, 20, MADEIRA, ILHA, MOSTRUARIO)


def caixas_gondola(r: dict[str, Any], cor: str) -> dict[str, Any]:
    """Uma caixa da gôndola no mapa: andar e pos_x/pos_z como o app grava (escala da cena de detalhe, raio até 3,4)."""
    return {"c": r.get("produto_codigo") or "", "h": cor, "a": _clamp(int(r.get("andar") or 0), 0, 2),
            "x": round(_num(r.get("pos_x")), 3), "z": round(_num(r.get("pos_z")), 3)}


def caixas_estante(r: dict[str, Any], cor: str) -> dict[str, Any]:
    """Uma caixa da estante no mapa: número (seção, na Estante Parede), coluna, nível e slot como o app grava."""
    num = int(r.get("estante_num") or 0)
    return {"c": r.get("produto_codigo") or "", "h": cor, "e": num,
            "col": max(0, int(r.get("coluna") or 0)), "niv": _clamp(int(r.get("nivel") or 0), 0, niveis_produto(num) - 1),
            "s": max(0, int(r.get("slot") or 0))}


def caixas_mistas(estantes: list[dict[str, Any]]) -> dict[tuple[int, int, int, int], dict[str, Any]]:
    """As caixas com 2 ou mais produtos: (estante, coluna, nivel, slot) → {nome, codigos, nomes}.

    As linhas chegam na ordem do id; dentro da caixa é a ordem em que os produtos entraram (a fatia de cima é a
    do primeiro). O nome vale o da primeira linha que tiver um.
    """
    caixas: dict[tuple[int, int, int, int], dict[str, Any]] = {}
    for r in estantes:
        cod = (r.get("produto_codigo") or "").strip()
        if not cod:
            continue
        chave = (int(r.get("estante_num") or 0), int(r.get("coluna") or 0), int(r.get("nivel") or 0),
                 int(r.get("slot") or 0))
        cx = caixas.setdefault(chave, {"nome": None, "codigos": [], "nomes": {}})
        if cod not in cx["codigos"]:
            cx["codigos"].append(cod)
            cx["nomes"][cod] = r.get("produto_nome") or ""
        nome = (r.get("caixa_nome") or "").strip()
        if nome and not cx["nome"]:
            cx["nome"] = nome
    return {k: v for k, v in caixas.items() if len(v["codigos"]) > 1}


def _aceita_caixa_mista(num: int) -> bool:
    """Estruturas com vários slots por posição (madeira, EDR-300, Estante Parede). Expositores, ilha, mostruário e
    paletes têm um produto por endereço."""
    return not (num in ESTANTES_REMOVIDAS or num in (MAGNOJET, NELLORE, MONITOR, MADEIRA, ILHA, MOSTRUARIO)
                or num >= PALETE_MIN)


def montar(
    gondolas: list[dict[str, Any]],
    estantes: list[dict[str, Any]],
    quantidades: list[dict[str, Any]],
    paletes: list[dict[str, Any]] | None = None,
    categorias: dict[str, str] | None = None,
    saldos: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Cruza gondola_layout, estante_layout, estoque_localizado e paletes e devolve o JSON da cena.

    Cada produto é uma linha por POSIÇÃO (produto + estrutura + coluna + nível): o mesmo produto em duas colunas são
    duas linhas, cada uma com a sua quantidade. Várias caixas dele na mesma posição (slots) continuam uma linha só.
    `paletes` None = tabela não lida: os paletes com produto aparecem mesmo assim, sem saber se estão ativos.
    `categorias` = {código: categoria do estoque_mestre}, que dá a cor da caixa (ver categorias.py).
    `saldos` (código → "falta" | "sobra" | "ok") pinta as fatias das caixas mistas; sem ele, a fatia fica com a cor
    neutra (saldo desconhecido).
    """
    def _cor_e_familia(cod: str, r: dict[str, Any]) -> dict[str, str]:
        fam = ct.familia(ct.categoria_do_produto(cod, (categorias or {}).get(cod)))
        return {"cor": ct.cor(fam) or cor_valida(r.get("cor_hex")), "fam": fam}

    # Somas por endereço (o prefixo por TIPO evita misturar números iguais de tipos diferentes)
    somas: dict[tuple, float] = {}
    for r in quantidades:
        tipo = r.get("local_tipo") or ""
        cod = (r.get("produto_codigo") or "")
        num = int(r.get("local_num") or 0)
        fc = int(r.get("face_ou_coluna") or 0)
        an = int(r.get("andar_ou_nivel") or 0)
        if tipo == "gondola":
            chave = ("g", cod, num, fc, an)
        elif tipo in ("galpao", "barracao"):
            continue
        else:
            chave = ("e", cod, num, *endereco(num, fc, an))
        somas[chave] = somas.get(chave, 0.0) + _num(r.get("quantidade"))

    por_item: dict[tuple[str, int], list[dict[str, Any]]] = {}
    vistos: dict[tuple, dict[str, Any]] = {}
    # Caixas físicas do mapa, uma por linha do layout (o mesmo produto pode ter várias caixas na mesma faixa).
    caixas: dict[tuple[str, int], list[dict[str, Any]]] = {}
    for r in gondolas:
        cod = r.get("produto_codigo") or ""
        num = int(r.get("gondola_num") or 0)
        caixas.setdefault(("gondola", num), []).append(caixas_gondola(r, _cor_e_familia(cod, r)["cor"]))
        a = _clamp(int(r.get("andar") or 0), 0, 2)
        x, z = _num(r.get("pos_x")), _num(r.get("pos_z"))
        face = face_from_pos(x, z)
        p = vistos.get((cod, num, a, face))
        if p is None:
            p = vistos[(cod, num, a, face)] = {
                "c": cod, "n": r.get("produto_nome") or "", "loc": f"Face {face} · {ANDARES[a]}", "pos": f"F{face}",
                "q": somas.get(("g", cod, num, face, a)), "e": num, "face": face, "andar": a, "xz": [],
                **_cor_e_familia(cod, r), "o": a * 10 + face, "k": (a, face)}
            por_item.setdefault(("gondola", num), []).append(p)
        if [x, z] not in p["xz"]:                                 # uma caixa por pos_x/pos_z gravado
            p["xz"].append([x, z])
    vistos = {}
    ordem_pos = {n: {(c, v): i for i, (c, v, _) in enumerate(posicoes(n))}
                 for n in {int(r.get("estante_num") or 0) for r in estantes}}
    for r in estantes:
        cod = r.get("produto_codigo") or ""
        num = int(r.get("estante_num") or 0)
        if num in ESTANTES_REMOVIDAS or (num == NELLORE and int(r.get("nivel") or 0) == 0):
            continue
        caixas.setdefault(("estante", numero_no_mapa("estante", num)), []).append(
            caixas_estante(r, _cor_e_familia(cod, r)["cor"]))
        col, niv = endereco(num, r.get("coluna"), r.get("nivel"))
        p = vistos.get((cod, num, col, niv))
        if p is None:
            p = vistos[(cod, num, col, niv)] = {
                "c": cod, "n": r.get("produto_nome") or "", "loc": _local_estante(num, col, niv),
                "pos": rotulo_posicao(num, col, niv), "q": somas.get(("e", cod, num, col, niv)),
                "e": num, "col": col, "niv": niv, "slots": [], **_cor_e_familia(cod, r),
                "o": num * 1000 + ordem_pos[num][(col, niv)], "k": (num, niv)}
            por_item.setdefault(("estante", numero_no_mapa("estante", num)), []).append(p)
        slot = int(r.get("slot") or 0)
        if slot not in p["slots"]:
            p["slots"].append(slot)

    # Caixas mistas: vão para a estrutura do mapa com as fatias (código, nome, quantidade na posição, saldo).
    # A quantidade é a do produto NA POSIÇÃO (estoque_localizado não tem slot), como no app.
    mistas_por_item: dict[tuple[str, int], list[dict[str, Any]]] = {}
    for (num, col, niv_db, slot), cx in caixas_mistas(estantes).items():
        if not _aceita_caixa_mista(num):
            continue
        niv = _clamp(niv_db, 0, niveis_produto(num) - 1)
        pos = endereco(num, col, niv_db)
        mistas_por_item.setdefault(("estante", numero_no_mapa("estante", num)), []).append({
            "nome": cx["nome"],
            "loc": f"{_local_estante(num, *pos)} · slot {slot + 1}",
            "e": num, "col": max(0, col), "niv": niv, "s": max(0, slot),
            "pr": [{"c": c, "n": cx["nomes"][c], "q": somas.get(("e", c, num, *pos)),
                    "st": (saldos or {}).get(c)} for c in cx["codigos"]],
        })

    catalogo: dict[str, str] = {}

    def fechar(prods: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int]:
        """Ordena, tira as chaves internas e devolve (produtos, faixas com ao menos um produto)."""
        prods.sort(key=lambda p: (p["o"], p["n"]))
        ocupadas = len({p["k"] for p in prods})
        for p in prods:
            del p["o"], p["k"]
            if "slots" in p:
                p["slots"].sort()
            if p["c"].strip():
                catalogo.setdefault(p["c"], p["n"])
        return prods, ocupadas

    itens = []
    vistas: dict[tuple[str, int], dict[str, Any]] = {}
    for it in ITENS:
        prods, ocupadas = fechar(por_item.pop((it["tipo"], it["n"]), []))
        mistas = sorted(mistas_por_item.get((it["tipo"], it["n"]), []),
                        key=lambda c: (c["e"], c["niv"], c["col"], c["s"]))
        # Cada produto de caixa mista aponta ("mx") para a (primeira) caixa dele na posição: o cartão agrupa por ela.
        for i, cx in enumerate(mistas):
            codigos, pos = {f["c"] for f in cx["pr"]}, endereco(cx["e"], cx["col"], cx["niv"])
            for p in prods:
                if "mx" not in p and p["c"] in codigos and (p["e"], p["col"], p["niv"]) == (cx["e"], *pos):
                    p["mx"] = i
        itens.append({**it, "rot": rotulo_curto(it), "nome": nome_estrutura(it), "prod": prods,
                      "cx": caixas.get((it["tipo"], it["n"]), []), "mistas": mistas,
                      "faixas": faixas(it), "ocupadas": min(ocupadas, faixas(it))})
        if it["kind"] == "balcao":
            continue
        if it["kind"] == "parede":
            for n in range(PAREDE_MIN, PAREDE_MAX + 1):
                vistas[("estante", n)] = _vista("estante", n, f"Estante Parede · seção {n}", rotulo_curto(it))
        else:
            vistas[(it["tipo"], it["n"])] = _vista(it["tipo"], it["n"], nome_estrutura(it), rotulo_curto(it))

    # Fora do mapa: estrutura com produto que a planta não desenha (E5, E10–E12, paletes ativos). Sem x/z inventado.
    ativos = None if paletes is None else {int(p["num"]): p.get("apelido") or "" for p in paletes if _num(p.get("ativo", 1))}
    fora = []
    for tipo, num in sorted(por_item):
        nome = ("Gôndola " if tipo == "gondola" else "Estante ") + str(num)
        if tipo == "estante" and eh_palete(num):
            if ativos is not None and num not in ativos:
                continue                                          # palete que saiu da loja
            apelido = (ativos or {}).get(num, "").strip()
            nome = f"Palete {num}" + (f" · {apelido}" if apelido else "")
        prods, _ = fechar(por_item[(tipo, num)])
        v = vistas[(tipo, num)] = _vista(tipo, num, nome, None)
        fora.append({"tipo": tipo, "n": num, "rot": v["rot"], "nome": nome, "kind": v["k"], "prod": prods})

    ordem = {n: i for i, n in enumerate(ORDEM_NAVEGACAO)}
    return {
        "loja": {"w": LOJA_W, "h": LOJA_H, "parede": PAREDE_ESP, "paredeH": PAREDE_H},
        "gondola": {"r": GONDOLA_R, "prat": [list(p) for p in GONDOLA_PRATELEIRAS], "escala": GONDOLA_ESCALA},
        "estanteH": ESTANTE_H,
        "ilha": {"colunas": COLUNAS_ESPACOS_ILHA, "espacos": ESPACOS_ILHA},
        "caixaMax": PRODUTOS_MAX_POR_CAIXA,
        "alturaBoneco": ALTURA_GONDOLA,
        "itens": itens,
        "fora": fora,
        "vistas": sorted(vistas.values(), key=lambda v: (v["t"] != "gondola", ordem.get(v["n"], 100) if v["t"] != "gondola" else 0, v["n"])),
        "refs": [{"nome": n, "x": x, "z": z, "parede": p} for n, x, z, p in REFERENCIAS],
        "rotas": [[list(p) for p in r] for r in ROTAS],
        "catalogo": [{"c": c, "n": n} for c, n in sorted(catalogo.items())],
    }
