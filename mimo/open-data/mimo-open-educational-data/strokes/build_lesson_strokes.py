"""Genera los recursos offline de CharacterDrawing desde el ZIP de la revisión fijada.

    python -m pip install fonttools==4.69.1
    python tools/build_lesson_strokes.py /ruta/al/kanjivg.zip

URL del ZIP: https://codeload.github.com/KanjiVG/kanjivg/zip/bd13ffbcc9d85cb86ae98bbbf001d9069220b901
"""

import argparse
import base64
from collections import Counter, defaultdict, deque
import csv
import hashlib
import json
from pathlib import Path
import re
from xml.etree import ElementTree
import zipfile

from fontTools.pens.recordingPen import RecordingPen
from fontTools.svgLib.path import parse_path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets/learn/strokes"
COMMIT = "bd13ffbcc9d85cb86ae98bbbf001d9069220b901"
ZIP_SHA256 = "7fb0c87a5ff28aa08e830506ee348999c9338f307c0b8d467dc55e15ccee2fc1"
PREFIX = f"kanjivg-{COMMIT}/"
SOURCE = f"https://github.com/KanjiVG/kanjivg/tree/{COMMIT}/kanji"
GRADE_COUNTS = [80, 160, 200, 202, 193, 191]
FLATNESS = 0.22  # unidades del viewBox de 109 × 109
RESOURCE = '[gd_resource type="Resource" format=3]\n\n[resource]\n'
KVG = "{http://kanjivg.tagaini.net}"
# Sólo estas variantes tienen una glosa compatible con el original señalado.
# Otras parejas (p. ej. elemento 月 con original 肉) quedan fuera del glosario.
VARIANT_ORIGINS = {
    "亻": "人", "氵": "水", "扌": "手", "艹": "艸", "忄": "心", "灬": "火", "刂": "刀",
    "⻌": "辶", "⻖": "阜", "⻏": "邑", "礻": "示", "衤": "衣", "飠": "食", "冫": "氷", "氺": "水",
}
# Entre grupos verificados, preferir la forma que ya señala el cuento dibujado.
STORY_FORMS = {"星": "生", "岩": "山", "橋": "木", "鏡": "金", "枝": "木", "窓": "心"}


def lesson_symbols():
    catalog = (ROOT / "data/learn/KanjiData.gd").read_text(encoding="utf-8")
    grades = re.split(r"\[\s*# [1-6]\.º de primaria[^\n]*", catalog)[1:]
    targets = [re.findall(r"\],\s*# ([\u3400-\u9fff])\s*$", grade, re.M) for grade in grades]
    if list(map(len, targets)) != GRADE_COUNTS:
        raise ValueError("Las filas de KanjiData.gd ya no coinciden con los seis cursos")
    kanji = [c for grade in targets for c in grade]
    if len(set(kanji)) != 1026:
        raise ValueError("Se esperaban 1026 kanji distintos")
    return kanji + list(map(chr, range(0x3041, 0x3097))) + list(map(chr, range(0x30A1, 0x30FB))) + ["ー"]


def distance_to_segment(p, start, end):
    edge = end - start
    if not edge:
        return abs(p - start)
    t = max(0.0, min(1.0, ((p - start) / edge).real))
    return abs(p - (start + t * edge))


def flatten(start, a, b, end, out):
    # Subdivisión de De Casteljau. Medir contra el segmento también conserva
    # ganchos que vuelven hacia atrás sobre la misma recta.
    if max(distance_to_segment(p, start, end) for p in (a, b)) <= FLATNESS:
        out.append(end)
        return
    ab, bc, cd = (start + a) / 2, (a + b) / 2, (b + end) / 2
    left, right = (ab + bc) / 2, (bc + cd) / 2
    middle = (left + right) / 2
    flatten(start, ab, left, middle, out)
    flatten(middle, right, cd, end, out)


def coordinate(value):
    if not 0 <= value <= 109:
        raise ValueError(f"Coordenada fuera del viewBox: {value}")
    return round(value * 2)


def stroke_points(path):
    pen = RecordingPen()
    parse_path(path, pen)
    points = []
    for op, args in pen.value:
        if (op == "moveTo" and not points) or op == "lineTo":
            points.append(complex(*args[0]))
        elif op == "curveTo":
            a, b, end = (complex(*p) for p in args)
            flatten(points[-1], a, b, end, points)
        elif op != "endPath":
            raise ValueError(f"Operación inesperada en un trazo: {op}")
    quantized = []
    for point in points:
        pair = (coordinate(point.real), coordinate(point.imag))
        if not quantized or pair != quantized[-1]:
            quantized.append(pair)
    if not 2 <= len(quantized) <= 255:
        raise ValueError(f"Longitud de polilínea inválida: {len(quantized)}")
    return quantized


def glossary_sizes(archive):
    with (ROOT / "translations/strokes.csv").open(encoding="utf-8", newline="") as f:
        forms = [row["keys"].removeprefix("STROKES_FORM_") for row in csv.DictReader(f)
                 if row["keys"].startswith("STROKES_FORM_")]
    sizes = {}
    for code in forms:
        char = chr(int(code, 16))
        svg = ElementTree.fromstring(archive.read(f"{PREFIX}kanji/{ord(char):05x}.svg"))
        sizes[char] = len(svg.findall(".//{*}path"))
    return sizes


def select_part(root, char, paths, sizes):
    # position es relativa al padre. Sólo se publica una ubicación si ese padre
    # abarca el signo entero. Para una parte anidada basta su forma y su nombre.
    indices = {p: i for i, p in enumerate(paths.iterfind(".//{*}path"))}
    queue = deque([(root, 0)])
    candidates = []
    while queue:
        parent, depth = queue.popleft()
        whole = len(parent.findall(".//{*}path")) == len(indices)
        fragments = defaultdict(list)
        groups = []
        for g in parent.findall("{*}g"):
            if g.get(KVG + "partial") == "true":
                continue
            if g.get(KVG + "part") is not None:
                # Un mismo elemento puede aparecer dos veces en un signo.
                fragments[g.get(KVG + "element"), g.get(KVG + "number")].append(g)
            else:
                groups.append([g])
                queue.append((g, depth + 1))
        for pieces in fragments.values():
            parts = sorted(int(g.get(KVG + "part")) for g in pieces)
            if len(parts) > 1 and parts == list(range(1, len(parts) + 1)):
                groups.append(pieces)
        for pieces in groups:
            first = pieces[0]
            form = first.get(KVG + "element")
            if form not in sizes or form == char:
                continue
            if any(g.get(KVG + "original") not in (None, form, VARIANT_ORIGINS.get(form)) for g in pieces):
                continue
            strokes = [indices[p] for g in pieces for p in g.iterfind(".//{*}path")]
            if len(strokes) != sizes[form] or not 1 < len(strokes) < len(indices):
                continue
            position = first.get(KVG + "position", "")
            if not whole or any(g.get(KVG + "position", "") != position for g in pieces):
                position = ""
            if position == "kamae" and form in ("囗", "門"):
                position = "outer"
            elif (position, form) == ("nyo", "⻌"):
                position = "lower_left"
            elif (position, form) == ("tare", "广"):
                position = "upper_left"
            elif position not in ("left", "right", "top", "bottom"):
                position = ""
            rank = (form != STORY_FORMS.get(char), depth, not position,
                    first.get(KVG + "radical") != "general", min(strokes))
            mask = sum(1 << i for i in strokes)
            candidates.append((rank, [form, position, mask]))
    return min(candidates)[1] if candidates else None


def encode_svg(svg, code, sizes):
    root = ElementTree.fromstring(svg)
    if root.get("viewBox") != "0 0 109 109":
        raise ValueError("viewBox desconocido")
    paths = root.find(f".//*[@id='kvg:StrokePaths_{code}']")
    numbers = root.find(f".//*[@id='kvg:StrokeNumbers_{code}']")
    if any("transform" in el.attrib for el in paths.iter()):
        raise ValueError("Transformación SVG sin aplicar")
    payload = bytearray()
    count = 0
    for count, (path, label) in enumerate(zip(paths.iterfind(".//{*}path"),
                                              numbers.iterfind(".//{*}text"), strict=True), 1):
        if path.get("id") != f"kvg:{code}-s{count}" or label.text != str(count):
            raise ValueError(f"Orden de trazos incoherente en U+{code}")
        matrix = re.fullmatch(r"matrix\(1 0 0 1 ([\d.]+) ([\d.]+)\)", label.attrib["transform"])
        if not matrix:
            raise ValueError(f"Posición de número desconocida en U+{code}")
        points = stroke_points(path.attrib["d"])
        # Por trazo: número de puntos, posición de la etiqueta, coordenadas x/y.
        payload.extend((len(points), *(coordinate(float(v)) for v in matrix.groups())))
        for pair in points:
            payload.extend(pair)
    if not count:
        raise ValueError(f"Faltan los trazos de U+{code}")
    char = chr(int(code, 16))
    hint = None
    if ord(char) >= 0x4e00:
        main = paths.find(f"./{{*}}g[@id='kvg:{code}']")
        if main is None or main.get(KVG + "element") != char:
            raise ValueError(f"Raíz de componentes incorrecta en U+{code}")
        hint = select_part(main, char, paths, sizes)
    return count, base64.b64encode(payload).decode("ascii"), hint


def build(archive):
    with archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != ZIP_SHA256:
            raise ValueError("El ZIP no corresponde al archivo fijado de KanjiVG")
    entries = []
    hints = {}
    counts = Counter()
    with zipfile.ZipFile(archive) as z:
        sizes = glossary_sizes(z)
        for char in sorted(lesson_symbols()):
            code = f"{ord(char):05x}"
            count, encoded, hint = encode_svg(z.read(f"{PREFIX}kanji/{code}.svg"), code, sizes)
            if hint:
                hints[char] = hint
            counts[char] = count
            entries.append(f'"{char}": PackedByteArray("{encoded}")')
        license_text = z.read(PREFIX + "COPYING").decode("utf-8").strip()
    if any(counts[c] != n for c, n in {"人": 2, "一": 1, "あ": 3, "ぽ": 5, "ッ": 3}.items()):
        raise ValueError("Revisar los recuentos de control")
    # 河: tres trazos contiguos; 国: el cerco se cierra con el octavo trazo.
    # En 窓, 心 pertenece a un grupo interior sin posición global documentada.
    checks = {"河": ["氵", "left", 0b111], "国": ["囗", "outer", 0b10000011],
              "窓": ["心", "", 0b11110000000], "人": None, "あ": None}
    if any(hints.get(char) != expected for char, expected in checks.items()):
        raise ValueError("Revisar la forma, ubicación o selección de trazos de las pistas de control")
    credit = {
        "footer": "KanjiVG · CC BY-SA 3.0",
        "notice": "Kanji Vector Graphics (KanjiVG)\nCopyright (C) 2009/2010/2011 Ulrich Apel.\nhttps://kanjivg.tagaini.net/",
        "revision": "r20250816",
        "source": SOURCE,
        "structure_url": "https://kanjivg.tagaini.net/svg-format.html",
        "license_name": "Creative Commons Attribution-ShareAlike 3.0 Unported",
        "license_url": "https://creativecommons.org/licenses/by-sa/3.0/",
        "license_text": license_text,
    }
    OUTPUT.mkdir(parents=True, exist_ok=True)
    atlas = RESOURCE + "metadata/strokes = {\n" + ",\n".join(entries) + "\n}\n"
    rows = [f'"{c}": {json.dumps(hint, ensure_ascii=False)}' for c, hint in hints.items()]
    atlas += "metadata/parts = {\n" + ",\n".join(rows) + "\n}\n"
    (OUTPUT / "lesson_strokes.tres").write_text(atlas, encoding="utf-8", newline="\n")
    credits = RESOURCE
    for key, value in credit.items():
        quoted = json.dumps(value, ensure_ascii=False).replace("\\n", "\n")
        credits += f"metadata/{key} = {quoted}\n"
    (OUTPUT / "credits.tres").write_text(credits, encoding="utf-8", newline="\n")
    print(f"{len(entries)} signos, {sum(counts.values())} trazos, {len(atlas.encode())} bytes")
    print(f"Pista documentada en {len(hints)}/1026 kanji; {len({v[0] for v in hints.values()})} formas usadas")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="ZIP del commit de KanjiVG")
    build(parser.parse_args().archive)
