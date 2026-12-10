# Mimo & Friends — Datos Educativos Abiertos (ShareAlike · CC BY-SA 4.0 / CC BY-SA 3.0)

Este paquete reúne exclusivamente los bancos de datos educativos adaptados y las herramientas
de compilación que **Mimo & Friends** distribuye bajo licencias Creative Commons
Attribution-ShareAlike (**CC BY-SA 4.0** y **CC BY-SA 3.0**), en cumplimiento de `ADR-P04`.

> **Delimitación de licencia / License boundary:**
> El código del juego Godot, personajes originales (Mimo, Sasa, Rex), interfaz, música propia,
> historias mnemotécnicas (`kanji_stories.gd`, `kanji_beginner_stories.gd`) e ilustraciones
> (`assets/art/learn/kanji/*.webp`) **NO** forman parte de este paquete y conservan copyright
> de **jpGames**.

---

## Fuentes originales y revisiones fijadas (ES / EN)

1. **Trazos vectoriales (`strokes/`):**
   - **KanjiVG** (`Copyright (C) 2009/2010/2011 Ulrich Apel`, https://kanjivg.tagaini.net/)
   - Revisión fijada: `r20250816` · commit `bd13ffbcc9d85cb86ae98bbbf001d9069220b901`
   - Licencia: **CC BY-SA 3.0 Unported** (`LICENSES/CC-BY-SA-3.0.txt`)
   - Modificación realizada: aplanado de curvas Bézier a polilíneas (`218×218`, `FLATNESS = 0.22`) mediante `strokes/build_lesson_strokes.py` para trazado offline en Godot.

2. **Diccionario de kanji y lecturas (`kanji-lessons/`):**
   - **KANJIDIC2** © James William Breen & Electronic Dictionary Research and Development Group (**EDRDG**), https://www.edrdg.org/wiki/KANJIDIC_Project.html
   - JSON consultado: `scriptin/jmdict-simplified` `3.6.2+20261201004531`
   - Furigana y alineación: `Doublevil/JmdictFurigana` & `JmnedictFurigana` `2.3.1+2026-11-25` (basados en JMdict/JMnedict · EDRDG)
   - Currículo base: 文部科学省 (MEXT) `学年別漢字配当表` (`20230901-mxt_syoto01-000013115_73.csv`)
   - Licencias: **CC BY-SA 4.0 International** (`LICENSES/CC-BY-SA-4.0.txt`), declaración EDRDG (`LICENSES/EDRDG-LICENCE.txt`) y documentación KANJIDIC (`LICENSES/KANJIDIC-DOCUMENTATION.txt`).
   - Modificación realizada: selección de los 1.026 kanji de primaria, orden curricular (con 人 al inicio), palabras de ejemplo infantil, distractores y glosas adaptadas en `ES/EN/JA/PT/FR/DE` mediante `kanji-lessons/build.py`.

---

## Summary (English)

This bundle publishes the adapted ShareAlike educational datasets and generator scripts used by
the **Mimo & Friends** Classroom (`https://jokken79.github.io/mimo/open-data/`):

- **Stroke order (`strokes/`)** derived from KanjiVG (`r20250816`) under **CC BY-SA 3.0**.
- **Kanji dictionary, readings & multilingual glosses (`kanji-lessons/`)** derived from KANJIDIC2 /
  JMdict / JmdictFurigana (EDRDG) and MEXT primary grade table under **CC BY-SA 4.0**.
- Proprietary game code, artwork, mnemonics and stories are excluded and remain copyright of jpGames.
- Integrity checksums for all files are listed in `MANIFEST.sha256`.
