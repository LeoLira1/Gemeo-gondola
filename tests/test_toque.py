"""Roda tests/toque.cjs (toque de verdade em 384 × 720) na cena montada com os dados de exemplo.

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


def montar_cena(loja, indice):
    """Como app.py: cena_html, com os marcadores lidos do próprio app.py (ele não se importa sem o Streamlit)."""
    html = (RAIZ / "cena_loja.html").read_text(encoding="utf-8")
    partes = dict(re.findall(r'\("(/\*__\w+__\*/)", "([\w.]+)"\)', (RAIZ / "app.py").read_text(encoding="utf-8")))
    assert len(partes) == 3
    for marcador, arquivo in {"/*__UI_CSS__*/": "ui.css", "/*__UI_JS__*/": "ui.js", **partes}.items():
        assert html.count(marcador) == 1
        html = html.replace(marcador, (RAIZ / arquivo).read_text(encoding="utf-8"))
    payload = json.dumps({**loja, "global": indice, "area": "loja", "estocados": {}}, ensure_ascii=False)
    return html.replace("/*__DADOS__*/null", payload.replace("</", "<\\/"), 1)


def test_toque_na_tela_de_detalhe(tmp_path):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], cwd=RAIZ, capture_output=True).returncode:
        pytest.skip("sem node + playwright")
    t = dd.tudo_exemplo()
    cena = tmp_path / "cena.html"
    cena.write_text(montar_cena(t["loja"], dd.indice_global(t["galpao"], t["loja"], t["barracao"])), encoding="utf-8")
    r = subprocess.run([node, str(RAIZ / "tests/toque.cjs"), str(cena), *filter(None, [os.environ.get("THREE_DIR")])],
                       capture_output=True, text=True, timeout=150)
    assert r.returncode == 0, r.stdout + r.stderr
