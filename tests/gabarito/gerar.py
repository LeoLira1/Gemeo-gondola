"""Gera tests/gabarito/gondolas.json rodando o CÓDIGO REAL do LeoLira1/Gondolas (não uma cópia).

    python tests/gabarito/gerar.py /caminho/do/Gondolas /caminho/do/dart

Extrai de lib/*.dart as funções de models.dart e as classes de geometria das cenas (tudo que vem antes do Painter),
troca o Flutter por meia dúzia de stubs e grava rótulos, prateleiras e caixas de cada estrutura. Rode de novo quando a
planta ou uma cena mudar no Gondolas; os testes comparam loja.py e loja_geometria.js com este arquivo.
"""

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

STUBS = """
class Color { final int v; const Color(this.v);
  static Color? lerp(Color? a, Color? b, double t) => a; 
  Color withValues({double? alpha}) => this; }
class Offset { final double dx, dy; const Offset(this.dx, this.dy); }
class Size { final double width, height; const Size(this.width, this.height); }
"""

CAIXA = """ faces.add(FaceCaixa([x0, x1, y0, y1, z0, z1], color)); }"""

PRINCIPAL = """
String cor(Color c) => '#' + (c.v & 0xffffff).toRadixString(16).padLeft(6, '0');
double r(num v) => double.parse(v.toStringAsFixed(5));
List<dynamic> faces(List<Face> fs) => [for (final f in fs)
  f is FaceCaixa ? [...f.lim.map(r), cor(f.color)]
  : f is FacePrisma ? ['prisma', ...f.p.map(r), cor(f.color)]
  : [[for (final v in f.verts) [r(v.x), r(v.y), r(v.z)]], cor(f.color)]];
const P = Color(0xff123456);
List<dynamic> um(void Function(List<Face>) f) { final l = <Face>[]; f(l); return faces(l); }

void main() {
  final nums = [for (var n = 1; n <= 20; n++) n, 24, 101, 137];
  final out = <String, dynamic>{
    'rotulos': {for (final n in nums) '$n': {
      'niveis': niveisProdutoPara(n), 'colunas': numColunasPara(n),
      'pos': [for (var v = 0; v < niveisProdutoPara(n); v++) for (var c = 0; c < numColunasPara(n); c++)
        [c, v, letraEstanteCelula(n, c, v)]]}},
    'ordem': ordemNavegacaoBase,
    'faces': [for (var i = 0; i < 72; i++) [r(math.cos(i * math.pi / 36 + .01)), r(math.sin(i * math.pi / 36 + .01)),
      faceFromPos(math.cos(i * math.pi / 36 + .01), math.sin(i * math.pi / 36 + .01))]],
    'clamp': [for (var a = 0; a < 3; a++) for (var i = 0; i < 12; i++) () {
      final x = 3.3 * math.cos(i * math.pi / 6 + .2), z = 3.3 * math.sin(i * math.pi / 6 + .2);
      final p = GondolaGeometry.clampAoAndar(a, x, z); return [a, r(x), r(z), r(p.x), r(p.z)]; }()],
  };
  final cenas = <String, dynamic>{};
  cenas['gondola'] = {'estrutura': faces(GondolaGeometry.buildFaces()), 'caixas': [
    for (var a = 0; a < 3; a++) [0, a, 0, um((l) => GondolaGeometry.addBox(l, cx: 0.3, cy: GondolaGeometry.andares[a].yTop, cz: 0.4, color: P))]]};
  cenas['estante'] = {'estrutura': faces(EstanteGeometry.buildFaces(1)), 'caixas': [
    for (final c in EstanteGeometry.celulasPara(1)) for (var s = 0; s < EstanteGeometry.slotsPorCelula(c); s++)
      [c.coluna, c.nivel, s, um((l) => EstanteGeometry.addBoxProduto(l, celula: c, slot: s, color: P))]]};
  cenas['parede'] = {'estrutura': faces(EstanteParedeGeometry.buildFaces()), 'caixas': [
    for (final c in EstanteParedeGeometry.celulas()) for (var s = 0; s < EstanteParedeGeometry.maxSlots; s++)
      [c.coluna, c.nivel, s, um((l) => EstanteParedeGeometry.addBoxProduto(l, celula: c, slot: s, color: P))]]};
  for (final e in [(8, 'edr300'), (6, 'edr300x3')]) {
    final g = Edr300Geometry(showFloor: false, colunas: numColunasPara(e.$1));
    cenas[e.$2] = {'estrutura': faces(g.buildFaces()), 'caixas': [
      for (final c in g.cells) for (var s = 0; s < Edr300Geometry.slotsPorCelula(c); s++)
        [c.coluna, c.nivel, s, um((l) => Edr300Geometry.addBoxProduto(l, celula: c, slot: s, color: P))]]};
  }
  const mj = ExpositorMagnojetGeometry(showFloor: false);
  cenas['magnojet'] = {'estrutura': faces(mj.buildFaces()), 'caixas': [for (final c in mj.cells)
    [c.coluna, c.linha, 0, um((l) => c.ehBase ? ExpositorMagnojetGeometry.addCaixaProduto(l, celula: c, color: P)
      : ExpositorMagnojetGeometry.addPacoteProduto(l, celula: c, color: P))]]};
  const ne = ExpositorNelloreGeometry(showFloor: false);
  cenas['nellore'] = {'estrutura': faces(ne.buildFaces()), 'caixas': [for (final c in ne.cells)
    [c.coluna, c.nivel, 0, um((l) => c.tipo == NelloreTipoNivel.gancho
      ? ExpositorNelloreGeometry.addPacoteProduto(l, celula: c, color: P)
      : ExpositorNelloreGeometry.addCaixaProduto(l, celula: c, color: P))]]};
  const mo = ExpositorMonitorGeometry(showFloor: false);
  cenas['monitor'] = {'estrutura': faces(mo.buildFaces()), 'caixas': [for (final c in mo.cells)
    [c.coluna, c.nivel, 0, um((l) => mo.addCaixaProduto(l, celula: c, color: P))]]};
  const ma = ExpositorMadeiraGeometry(showFloor: false);
  cenas['madeira'] = {'estrutura': faces(ma.buildFaces()), 'caixas': [for (final c in ma.cells)
    [c.coluna, c.nivel, 0, um((l) => ma.addCaixaProduto(l, celula: c, color: P))]]};
  cenas['palete'] = {'estrutura': faces(PaleteGeometry.buildFaces()), 'caixas': [for (final c in PaleteGeometry.celulas())
    [c.coluna, c.nivel, 0, um((l) => PaleteGeometry.addBoxProduto(l, celula: c, color: P))]]};
  out['cenas'] = cenas;
  print(jsonEncode(out));
}
"""

CENAS = ["gondola", "estante", "estante_parede", "estante_edr300", "expositor_magnojet", "expositor_nellore",
         "expositor_monitor", "expositor_madeira", "palete"]


def geometria(texto: str) -> str:
    """A cena até o Painter, sem imports, com _box e _prism anotando os parâmetros em vez de só as faces."""
    texto = re.split(r"\n// ─+\n// \w*Painter\n", re.sub(r"// ─+", lambda m: "// ─", texto).replace("// ──", "// ─"))[0]
    texto = re.sub(r"^import[^;]*;", "", texto, flags=re.M)
    texto, n = re.subn(r"(static void _box\((?:[^{]*)\{[^}]*\}\) \{).*?\n  \}", lambda m: m.group(1) + CAIXA, texto, flags=re.S)
    if "class GondolaGeometry" in texto:
        texto = texto.replace("static void addBox(", "static void _addBoxOriginal(")
        w = [re.search(r"const w = ([\d.]+), h = ([\d.]+), d = ([\d.]+);", texto)]
        l, a, p = w[0].groups()
        texto = texto.replace("class GondolaGeometry {", f"""class GondolaGeometry {{
  static void addBox(List<Face> faces, {{required double cx, required double cy, required double cz, required Color color}}) =>
    faces.add(FaceCaixa([cx - {l} / 2, cx + {l} / 2, cy, cy + {a}, cz - {p} / 2, cz + {p} / 2], color));""", 1)
        texto = re.sub(r"(  static void _prism\(.*?\}\) \{)", r"""\1
    faces.add(FacePrisma([cx, cz, y0, y1, r], color)); if (sides > 0) return;""", texto, count=1, flags=re.S)
    elif n != 1:
        raise SystemExit("não achei o _box de uma cena: o Gondolas mudou, ajuste gerar.py")
    return texto


def main() -> None:
    lib, dart = Path(sys.argv[1]) / "lib", sys.argv[2]
    modelos = re.sub(r"^import[^;]*;", "", (lib / "models.dart").read_text(encoding="utf-8"), flags=re.M)
    partes = ["import 'dart:math' as math;\nimport 'dart:convert';\nimport 'dart:typed_data' show Float32List;\n", STUBS,
              "class PaleteStub { int num = 0; }\nclass PaleteRegistry { List<PaleteStub> get ativos => []; }\n", modelos]
    partes += [geometria((lib / f"{c}_scene.dart").read_text(encoding="utf-8")) for c in CENAS]
    partes.append("class FaceCaixa extends Face { final List<double> lim; FaceCaixa(this.lim, Color c) : super(const [], c); }\n"
                  "class FacePrisma extends Face { final List<double> p; FacePrisma(this.p, Color c) : super(const [], c); }\n")
    partes.append(PRINCIPAL)
    with tempfile.TemporaryDirectory() as t:
        alvo = Path(t) / "gabarito.dart"
        alvo.write_text("\n".join(partes), encoding="utf-8")
        saida = subprocess.run([dart, "run", str(alvo)], capture_output=True, text=True)
    if saida.returncode:
        raise SystemExit(saida.stderr[:4000])
    dados = json.loads(saida.stdout)
    linhas = json.dumps(dados, ensure_ascii=False, separators=(",", ":"))
    Path(__file__).with_name("gondolas.json").write_text(linhas + "\n", encoding="utf-8")
    print({k: (len(v["estrutura"]), len(v["caixas"])) for k, v in dados["cenas"].items()})


if __name__ == "__main__":
    main()
