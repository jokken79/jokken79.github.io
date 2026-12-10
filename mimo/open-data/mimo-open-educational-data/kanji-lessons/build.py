"""Genera recursos Godot autocontenidos a partir del banco de ejercicios y las glosas."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LEARN = ROOT / "data/learn"
OUTPUT = LEARN / "kanji_lesson_bank.gd"
SIZES = (80, 160, 200, 202, 193, 191)
# El diccionario de furigana agrupa estos compuestos bajo un solo ruby.
WHOLE_WORD = {"昨日", "部屋", "果物", "時計", "天皇"}
ROW = re.compile(r'^\s*\[("[^"]+"), ("[^"]+"), "[^"]+", "[^"]+"\], # (.)$')
HIRAGANA = re.compile(r"[ぁ-ゖ]+")
KANA = dict(zip(
    "あいうえおかきくけこがぎぐげござじずぜぞさしすせそただちぢつづてでとど"
    "なにぬねのはひふへほばびぶべぼぱぴぷぺぽまみむめもやゆよらりるれろわをん",
    ("a i u e o ka ki ku ke ko ga gi gu ge go za ji zu ze zo sa shi su se so "
     "ta da chi ji tsu zu te de to do na ni nu ne no ha hi fu he ho ba bi bu be bo "
     "pa pi pu pe po ma mi mu me mo ya yu yo ra ri ru re ro wa o n").split(), strict=True))


def romanize(kana, following=""):
    """Hepburn con vocales largas escritas según los kana (ou, uu)."""
    parts = []
    i = 0
    while i < len(kana):
        k = kana[i]
        i += 1
        if k == "っ":
            after = (kana[i:] or following)
            if not after:
                raise ValueError(f"っ final sin contexto: {kana}")
            next_sound = KANA[after[0]]
            parts.append("t" if next_sound.startswith("ch") else next_sound[0])
            continue
        syllable = KANA[k]
        if i < len(kana) and kana[i] in "ゃゅょ":
            vowel = {"ゃ": "a", "ゅ": "u", "ょ": "o"}[kana[i]]
            base = syllable[:-1]
            syllable = base + ("" if base in ("sh", "ch", "j") else "y") + vowel
            i += 1
        if syllable == "n" and i < len(kana) and kana[i] in "あいうえおやゆよ":
            syllable = "n'"
        parts.append(syllable)
    return "".join(parts)


def exercises():
    grades = []
    for line in (LEARN / "KanjiData.gd").read_text(encoding="utf-8-sig").splitlines():
        if re.search(r"\[ # [1-6]\.º de primaria", line):
            grades.append([])
        elif m := ROW.fullmatch(line):
            grades[-1].append((m[3], json.loads(m[1]), json.loads(m[2])))
    if tuple(map(len, grades)) != SIZES or len({s for g in grades for s, _, _ in g}) != sum(SIZES):
        raise ValueError("El formato, los cursos o los caracteres de EXERCISES han cambiado")
    return grades


def contextual(symbol, word, kana, chosen):
    before, after = word.split(symbol)
    if chosen:
        if chosen not in kana or (chosen == kana and len(word) > 1 and word not in WHOLE_WORD):
            raise ValueError(f"Revisar lectura explícita: {symbol}, {word}, {kana}, {chosen}")
        return chosen
    if not re.fullmatch("[ぁ-ゖ]*", before + after):
        raise ValueError(f"Se necesita lectura editorial del compuesto {word} ({symbol})")
    if not kana.startswith(before) or not kana.endswith(after):
        raise ValueError(f"Los kana de {word} no coinciden con {kana}")
    return kana[len(before):len(kana) - len(after)]


def build_grade(number, bank):
    lines = (HERE / f"grade{number}.psv").read_text(encoding="utf-8").splitlines()
    rows = []
    for line, (symbol, word, kana) in zip(lines, bank, strict=True):
        entry, *gloss = line.split("|")
        if entry[0] != symbol or len(gloss) not in (3, 6) or not all(t.strip() for t in gloss):
            raise ValueError(f"Revisar glosas de {symbol}: {line}")
        short = contextual(symbol, word, kana, entry[1:])
        if not HIRAGANA.fullmatch(short) or not HIRAGANA.fullmatch(kana):
            raise ValueError(f"Se esperaba hiragana: {word} {short} {kana}")
        roman = romanize(short, kana.partition(short)[2])
        rows.append([symbol, short, roman, word, kana, *gloss])
    if number == 1:
        person = next(i for i, row in enumerate(rows) if row[0] == "人")
        rows.insert(0, rows.pop(person))
    return rows


def check_sources(folder, grades, lessons):
    """Archivos publicados y SHA-256 de la edición usada (ver FUENTES.md)."""
    def verified(filename, digest):
        data = (folder / filename).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Edición inesperada de {filename}")
        return data

    data = verified("mext.csv", "6d9a6dadf1593e15bad7c4e480eeea8dd91866600be2a94965582c8c774d3d7f")
    official = [[] for _ in SIZES]
    for row in csv.reader(data.decode("utf-8-sig").splitlines()):
        if len(row) == 4 and row[3].startswith("82100") and re.fullmatch("[一-龯]", row[2]):
            official[int(row[3][5]) - 1].append(row[2])
    if official != [[s for s, _, _ in bank] for bank in grades]:
        raise ValueError("La tabla oficial y EXERCISES difieren")
    verified("kd.zip", "d90987e77140692dd21c2e69cf155c8a998f94aaa12da6dffb2c9ee1f9ec15ae")
    with zipfile.ZipFile(folder / "kd.zip") as archive:
        dictionary = json.loads(archive.read(archive.namelist()[0]))
    by_symbol = {entry["literal"]: entry for entry in dictionary["characters"]}
    for grade in grades:
        for symbol, _, _ in grade:
            groups = by_symbol[symbol]["readingMeaning"]["groups"]
            if not any(any(m["lang"] == "en" for m in g["meanings"]) and
                       any(r["type"] in ("ja_on", "ja_kun") for r in g["readings"]) for g in groups):
                raise ValueError(f"Falta ficha léxica de {symbol}")

    # El banco da la palabra y la lectura entera; una segunda fuente comprueba la alineación.
    pending = {}
    for grade in lessons:
        for symbol, short, _, word, reading, *_ in grade:
            pending.setdefault((word, reading), []).append((symbol, short))
    for name, digest in (
        ("JmdictFurigana", "6d35f54965f66c6a27bdea4b75ce1edd0fc4f9f7e6f773403fb297377ea315e8"),
        ("JmnedictFurigana", "c96fe3275130d3862261a7b4203b848e6017fc52afd4d4e748973e7a88782e21"),
    ):
        filename = name + ".zip"
        verified(filename, digest)
        with zipfile.ZipFile(folder / filename) as archive:
            for entry in json.loads(archive.read(name + ".json")):
                key = (entry["text"], entry["reading"])
                if key not in pending:
                    continue
                for symbol, short in pending.pop(key):
                    chunk = next(c for c in entry["furigana"] if symbol in c["ruby"])
                    if chunk["rt"] != short or chunk["ruby"] not in (symbol, key[0]):
                        raise ValueError(f"Revisar {key}, {symbol}: {short} / {chunk}")
    if pending:
        raise ValueError(f"Faltan referencias de lectura: {list(pending)}")


def render(grades):
    out = ["extends RefCounted", "## Generado con tools/kanji_lessons/build.py. Datos adaptados bajo CC BY-SA 4.0.",
           "## Índices: símbolo, lectura, roman, palabra, lectura completa, glosas del kanji ES/EN/JA,",
           "## y glosas de la palabra ES/EN/JA cuando difieren.", "", "const GRADES: Array = ["]
    for grade in grades:
        out.append("\t[")
        out.extend("\t\t" + json.dumps(row, ensure_ascii=False) + "," for row in grade)
        out.append("\t],")
    return "\n".join(out + ["]", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verificar que el recurso está al día")
    parser.add_argument("--references", type=Path, help="Carpeta con las cuatro fuentes de FUENTES.md")
    parser.add_argument("--through", type=int, choices=range(1, 7), default=6,
                        help="Último curso a incluir en una vista previa")
    args = parser.parse_args()
    bank = exercises()
    lessons = [build_grade(i, bank[i - 1]) for i in range(1, args.through + 1)]
    if args.references:
        check_sources(args.references, bank, lessons)
    result = render(lessons)
    if args.check:
        if result != OUTPUT.read_text(encoding="utf-8"):
            raise SystemExit("El recurso generado está desactualizado")
    elif not OUTPUT.exists() or result != OUTPUT.read_text(encoding="utf-8"):
        # El editor puede estar importando el catálogo mientras se regenera.
        with tempfile.NamedTemporaryFile(dir=OUTPUT.parent, delete=False) as temp:
            temporary = Path(temp.name)
        try:
            temporary.write_text(result, encoding="utf-8", newline="\n")
            temporary.replace(OUTPUT)
        finally:
            temporary.unlink(missing_ok=True)
    print(f"{args.through} cursos, {sum(SIZES[:args.through])} tarjetas")
