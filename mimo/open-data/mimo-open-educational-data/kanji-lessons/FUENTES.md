# Banco de kanji de primaria

Edición del 7 de diciembre de 2026. El recurso distribuido contiene 1.026 caracteres únicos, con 80, 160, 200, 202, 193 y 191 fichas en los cursos 1 a 6. El orden procede de la tabla curricular japonesa. La primera ficha de primero es 人 y las demás mantienen su orden relativo.

## Contrato para el visor

`KanjiLessons.cards(grade, ui)` devuelve un array independiente, indexado desde cero. El curso se numera desde uno. Un curso inexistente devuelve un array vacío. `grade_count()` devuelve seis. `card_count(grade)` cuenta las fichas del curso y `card_count()` devuelve el total. Las variantes regionales de los seis idiomas usan las glosas de su idioma. Para un idioma desconocido se usa inglés.

| Campo | Contenido | Ejemplo |
| --- | --- | --- |
| `symbol`, `meaning` | Carácter y una acepción accesible del carácter en el idioma de la interfaz | 火 · fuego |
| `reading`, `roman` | Lectura contextual en hiragana y su romanización | か · ka |
| `reading_scope` | `symbol` si la lectura corresponde al carácter. `word` si la fuente anota el compuesto completo en bloque | 昨 en 昨日 → word, きのう |
| `word`, `word_reading` | Grafía y lectura completas del ejercicio, con su okurigana | 火山 · かざん |
| `word_meaning` | Acepción escogida para la palabra completa | volcán |
| `spoken` | Cadena japonesa para solicitar el audio, idéntica a `word_reading` | かざん |
| `story`, `picture` | Mnemotecnia y ruta de textura en las fichas ilustradas. Las demás devuelven dos cadenas vacías | 人 · `res://assets/art/learn/kanji/person.webp` |

En 人 la palabra es 人, ambas lecturas son ひと y la romanización es `hito`. En 学ぶ se conservan まな para 学 y まなぶ para la palabra. La romanización conserva las vocales escritas en kana, por ejemplo `ou` y `uu`. Un っ final de una lectura parcial toma su consonante de la sílaba siguiente del ejemplo.

La lectura corta representa este ejemplo concreto. Las formas agrupadas por la fuente se enseñan completas en 時計, 部屋, 果物, 昨日 y 天皇. Las definiciones son glosas de aprendizaje. En topónimos como 山梨 se muestra el significado de 梨 y se identifica la prefectura en la glosa del ejemplo. Las glosas japonesas usan sobre todo kana. Las escenas de memoria combinan asociaciones imaginadas para los seis cursos con pistas pictográficas adicionales de primero. El visor consulta los bancos kanji_stories y kanji_beginner_stories.

## Procedencia y atribución

- **Cursos y caracteres.** 文部科学省 (MEXT), 小学校学習指導要領（平成29年告示）, 学年別漢字配当表. Se usaron las filas de caracteres 82100… de la tabla, se conservaron los seis cursos y se adelantó 人. [CSV oficial](https://www.mext.go.jp/content/20230901-mxt_syoto01-000013115_73.csv) · [Condiciones de reutilización de MEXT](https://www.mext.go.jp/b_menu/1351168.htm)
- **Palabras y lecturas completas.** Proceden de `data/learn/KanjiData.gd`, matriz `EXERCISES`. Cada comentario identifica el carácter objetivo. Se conservan las grafías originales, incluidos kana y okurigana. Por ejemplo, 下がる se mantiene como 下がる.
- **Referencia por carácter.** KANJIDIC2, © James William Breen y Electronic Dictionary Research and Development Group (EDRDG). Se consultó la versión JSON de scriptin/jmdict-simplified 3.6.2+20261201004531, edición del diccionario 2026-334 del 30-11-2026. Cada carácter se puede consultar por su literal. La selección y redacción pedagógica de las glosas ES/EN/JA es propia de esta adaptación. Se utilizaron los campos japoneses y la referencia inglesa. [Documentación de KANJIDIC](https://www.edrdg.org/wiki/KANJIDIC_Project.html) · [Edición JSON utilizada](https://github.com/scriptin/jmdict-simplified/releases/tag/3.6.2%2B20261201004531) · [Licencia EDRDG](https://www.edrdg.org/edrdg/licence.html)
- **Alineación de las lecturas.** Doublevil, JmdictFurigana y JmnedictFurigana 2.3.1+2026-11-25, basados en JMdict/JMnedict de EDRDG. Se compara exactamente la pareja grafía/lectura y el segmento furigana que abarca el carácter. JmdictFurigana cubre 1.024 palabras del banco. El diccionario de nombres cubre 茨城（いばらき） y 愛媛（えひめ）. [Fuentes y licencia](https://github.com/Doublevil/JmdictFurigana#licence) · [Edición utilizada](https://github.com/Doublevil/JmdictFurigana/releases/tag/2.3.1%2B2026-11-25)
- **Adaptación y redistribución.** El banco léxico adaptado y sus fuentes editoriales por curso se distribuyen bajo CC BY-SA 4.0. Las glosas españolas y japonesas se redactaron para esta edición. Las mnemotecnias y sus ilustraciones son originales de Mimo. La colección incluye las escenas del banco general y la serie pictográfica de primero aportada por Carver. La atribución breve del visor está en `KanjiLessons.CREDITS`. El recurso exportable `data/learn/kanji_licenses.tres` reúne el texto de la licencia, la declaración de EDRDG y la documentación del diccionario para su consulta offline. [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) · [Texto legal](https://creativecommons.org/licenses/by-sa/4.0/legalcode.en)

## Reproducir y comprobar

Se requiere Python 3.10 o posterior para generar. El juego lee los recursos incluidos y funciona offline. Desde la raíz del repositorio:

```powershell
py tools/kanji_lessons/build.py --check
py tools/kanji_lessons/build.py
```

Los seis ficheros UTF-8 `gradeN.psv` contienen, en el orden del banco, símbolo con lectura editorial opcional, glosa ES, EN y JA, y tres glosas de la palabra cuando corresponde. Para las entradas con una sola grafía kanji se obtiene la lectura del carácter retirando de la lectura completa los kana escritos a ambos lados. Los compuestos llevan lectura editorial explícita. Si las tres glosas sirven también para la palabra, se almacenan una vez. El diccionario `kanji_glosses.gd` contiene las equivalencias de las glosas en portugués de Brasil, francés y alemán. La API siempre entrega ambos campos. El generador comprueba claves, orden, tamaño y que las lecturas sean hiragana antes de reemplazar el recurso.

Para repetir el cotejo externo, guardar estos archivos con los nombres indicados en una carpeta externa al proyecto y pasar su ruta a `--references`. Los cuatro SHA-256 están fijados en `build.py`.

| Nombre local | Archivo publicado |
| --- | --- |
| `mext.csv` | [Tabla MEXT](https://www.mext.go.jp/content/20230901-mxt_syoto01-000013115_73.csv) |
| `kd.zip` | [KANJIDIC2 JSON](https://github.com/scriptin/jmdict-simplified/releases/download/3.6.2%2B20261201004531/kanjidic2-all-3.6.2%2B20261201004531.json.zip) |
| `JmdictFurigana.zip` | [Furigana de vocabulario](https://github.com/Doublevil/JmdictFurigana/releases/download/2.3.1%2B2026-11-25/JmdictFurigana.json.zip) |
| `JmnedictFurigana.zip` | [Furigana de nombres](https://github.com/Doublevil/JmdictFurigana/releases/download/2.3.1%2B2026-11-25/JmnedictFurigana.json.zip) |

```powershell
py tools/kanji_lessons/build.py --check --references C:/ruta/a/las/fuentes
py tools/kanji_lessons/verify_export.py --godot (Get-Command 'Godot*_console.exe').Source
```

La segunda comprobación usa Godot 4.7 y sus plantillas Web. Copia las fichas, los ejercicios, las imágenes y las licencias a un proyecto temporal. Comprueba los seis idiomas, las variantes regionales y el idioma de respaldo y las 1.026 fichas primero en ese proyecto y luego en el PCK de una exportación Web. La ejecución del PCK usa el motor de escritorio en modo headless.

Para una nueva edición, actualizar los enlaces y hashes de las fuentes en conjunto, revisar las diferencias de las entradas afectadas, ajustar las glosas y volver a ejecutar ambas comprobaciones antes de distribuir el paquete.
