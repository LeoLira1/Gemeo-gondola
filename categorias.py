"""Cor das caixas da loja pela categoria do produto (estoque_mestre.categoria).

O Gondolas grava #888888 em todo `cor_hex`, porque compara "Lonas" com "LONAS". Aqui a cor sai da categoria, na leitura:
nada é gravado no banco. As ~75 categorias viram 10 famílias, para dar para distinguir. Verde e laranja vivos ficam de
fora: na tela são "achado na busca" e "selecionado".
"""
from __future__ import annotations

import csv
import unicodedata
from pathlib import Path
from typing import Any

OUTROS = "Outros"

# família: (cor, categorias como estão no banco, que corta em 30 letras)
_FAMILIAS: dict[str, tuple[str, str]] = {
    "Veterinária": ("#2fb3c4", """ANTIBIOTICOS/ANTI-INFLAMATORIO; MOSQUICIDA/CARRAPATICIDA/BERNI; VERMIFUGOS; TONICO MINERAL/VITAMINAS;
        SUPLEMENTO MINERAL; MATA BICHEIRA; INSTRUMENTOS VETERINARIOS; UNGUENTOS/POMADAS; AGULHAS/SERINGAS/LUVAS DESCART;
        REPRODUCAO ANIMAL; ANESTESICO/ANALGESICO/DIURETIC; ANTITOXICOS; HORMONIOS LEITEIROS; RACAO"""),
    "Defensivos e adubos": ("#c23b3b", """DEFENSIVOS; HERBICIDAS; INSETICIDAS; FUNGICIDAS; FORMICIDAS; MATURADORES; ADUBOS FOLIARES;
        ADUBOS QUIMICOS; ADUBOS CORRETIVOS; FERTILIZANTES; ADJUVANTES; ADJUVANTES/ESPALHANTES ADESIVO;
        BIOLOGICOS E INOCULANTES; INOCULANTES P/ SILAGEM"""),
    "Sementes": ("#8b8f2a", "SEMENTES; SEMENTES DE SOJA; SEMENTES DE MILHO; SEMENTES DE SORGO"),
    # MANUAIS: no cadastro, são só os pulverizadores manuais e costais
    "Pulverização e irrigação": ("#e58abf", "BICOS DE PULVERIZACAO; MANUAIS; PECAS/ACESSORIOS DE PULV; IRRIGACAO"),
    "Lubrificantes": ("#8a5a33", "LUBRIFICANTES; OLEOS; GRAXAS; ACESSORIOS DE LUBRIFICACAO"),
    "Cerca e arame": ("#9a6be0", """ACESSORIOS DE CERCA ELETRICA; ELETRIFICADOR; CATRACAS E ESTICADORES; LISO; FARPADO; CORDOALHAS;
        GRAMPOS; TELA"""),
    "Ferramentas e ferragens": ("#f2d13c", """FERRAMENTAS; CHAVES/KITS; ALICATES; ENXADAS/CAVADEIRAS/RASTELOS/PA; FACAS/FACOES/MACHADOS;
        MARTELOS/MARRETAS; CANIVETES; CORTADORES; MACACOS; SOPRADORES; CARRINHO DE MAO; PORCA/PARAFUSO/BARRA/ARRUELAS;
        PREGOS; DOBRADICAS/CATRACAS/FECHADURAS; SEMENTEIRAS/PLANTADEIRAS; MISTURADORES; ACESSORIOS MAQUIN E IMPLEMENTO"""),
    "EPI, calçados e chapéus": ("#4a7fe6", "EPI; CALCADOS; CHAPEUS; VESTUARIO"),
    "Fazenda e selaria": ("#d3a878", "ACESSORIOS DE FAZENDA; ACESSORIOS DE SELARIA; SELAS; FREIOS; LACOS; MANTAS"),
    "Lonas": ("#f4f0e4", "LONAS"),
}


def _chave(categoria: Any) -> str:
    sem_acento = unicodedata.normalize("NFD", str(categoria or ""))
    return " ".join("".join(c for c in sem_acento if not unicodedata.combining(c)).upper().split())


_FAMILIA_DE = {_chave(c): nome for nome, (_, lista) in _FAMILIAS.items() for c in lista.split(";")}


def _ler_lista() -> dict[str, str]:
    """{código: categoria} de categorias_outros.csv. Sem o arquivo, os produtos em OUTROS só ficam cinza."""
    try:
        with Path(__file__).with_name("categorias_outros.csv").open(encoding="utf-8", newline="") as f:
            return {r["codigo"].strip(): r["categoria"] for r in csv.DictReader(f, delimiter=";")}
    except OSError:
        return {}


LISTA = _ler_lista()


def categoria_do_produto(codigo: Any, categoria: Any) -> Any:
    """A do cadastro; só quando ela é OUTROS (ou vazia) vale a lista guardada aqui no Gêmeo."""
    if _chave(categoria) in ("", "OUTROS"):
        return LISTA.get(str(codigo or "").strip(), categoria)
    return categoria


def familia(categoria: Any) -> str:
    """"LONAS", "Lonas" e "lonas " são a mesma; categoria nova, vazia ou OUTROS → "Outros"."""
    return _FAMILIA_DE.get(_chave(categoria), OUTROS)


def cor(nome_familia: str) -> str | None:
    """None para "Outros": vale o cor_hex do banco (hoje, cinza)."""
    return _FAMILIAS[nome_familia][0] if nome_familia in _FAMILIAS else None
