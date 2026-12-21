"""Roda tests/toque.cjs (loja) e tests/toque_mapas.cjs (galpão e barracão), com toque de verdade em 384 × 720, nas
cenas montadas com os dados de exemplo.

Precisa de node + playwright com Chromium; sem eles o teste é pulado. O three.js vem do CDN da própria cena, ou de uma
pasta local em THREE_DIR (three.min.js e OrbitControls.js).
"""
import json
import os
import pathlib
import re
import shutil
import subprocess

import pytest

import dados as dd

RAIZ = pathlib.Path(__file__).resolve().parent.parent


def montar_cena(dados, indice, mapa="loja", arquivo="cena_loja.html"):
    """Como app.py: cena_html, com os marcadores lidos do próprio app.py (ele não se importa sem o Streamlit)."""
    html = (RAIZ / arquivo).read_text(encoding="utf-8")
    partes = dict(re.findall(r'\("(/\*__\w+__\*/)", "([\w.]+)"\)', (RAIZ / "app.py").read_text(encoding="utf-8")))
    assert len(partes) == 3
    for marcador, arquivo in {"/*__UI_CSS__*/": "ui.css", "/*__UI_JS__*/": "ui.js", **partes}.items():
        assert html.count(marcador) == (1 if mapa == "loja" or "UI" in marcador else 0)
        html = html.replace(marcador, (RAIZ / arquivo).read_text(encoding="utf-8"))
    payload = json.dumps({**dados, "global": indice, "area": mapa, "estocados": {"ok": True, "itens": [], "cor": "#8B5CF6"}}, ensure_ascii=False)
    return html.replace("/*__DADOS__*/null", payload.replace("</", "<\\/"), 1)


MAPAS = {"loja": ("cena_loja.html", "toque.cjs"), "galpao": ("cena.html", "toque_mapas.cjs"), "barracao": ("cena_barracao.html", "toque_mapas.cjs")}


@pytest.mark.parametrize("mapa", MAPAS)
def test_toque(mapa, tmp_path):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], cwd=RAIZ, capture_output=True).returncode:
        pytest.skip("sem node + playwright")
    arquivo, roteiro = MAPAS[mapa]
    t = dd.tudo_exemplo()
    cena = tmp_path / "cena.html"
    cena.write_text(montar_cena(t[mapa], dd.indice_global(t["galpao"], t["loja"], t["barracao"]), mapa, arquivo), encoding="utf-8")
    r = subprocess.run([node, str(RAIZ / "tests" / roteiro), str(cena), *filter(None, [os.environ.get("THREE_DIR")])],
                       capture_output=True, text=True, timeout=150)
    assert r.returncode == 0, r.stdout + r.stderr
