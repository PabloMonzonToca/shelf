# Prompt de arranque: pista A (S4 #7 y S5 #8)

Trabajas en `shelf`, una CLI de lista de lectura en Python 3.10+, solo con la biblioteca estándar. Antes de empezar, lee `AGENTS.md`, `kb/ACTIVE.md` y `kb/decisions/`. Este prompt no los sustituye.

Hay otras dos sesiones trabajando a la vez en `shelf`: B (C1 #10, etiquetas) y C (C2 #11, versión del archivo). Más abajo explico cómo coordinarte con ellas.

## Objetivo

Implementar dos issues, una detrás de otra, con una rama y un PR para cada una:

1. **S4 [#7](https://github.com/PabloMonzonToca/shelf/issues/7): `shelf export --format csv|markdown`.** Rama `s4-export`.
2. **S5 [#8](https://github.com/PabloMonzonToca/shelf/issues/8): `shelf remove ID [--yes]`.** Rama `s5-remove`.

Los criterios de aceptación son los de cada issue. Léelas enteras con `gh issue view 7` y `gh issue view 8`. No dividas ninguna issue en fases ni juntes las dos en un mismo PR.

## Lo que ya he comprobado

Comprobado el 2026-11-30 sobre `origin/main` en `57936a9`. El código de `shelf/` y `tests/` no ha cambiado desde `e4efe32`.

Estado de partida:

- La suite pasa: 34 tests con Python 3.13.18 y también con 3.10.22.
- `scripts/min_tests.txt` vale `34`.
- `export` y `remove` no existen. `python3 -m shelf export` y `python3 -m shelf remove 1` terminan con `invalid choice: 'export'` o `'remove'` (código 2).

Cómo funciona la CLI:

- `shelf/commands/__init__.py:18-21` importa **todos** los módulos de `shelf/commands/` y llama a `module.register(subparsers)` en cada uno. Un comando nuevo es un archivo nuevo; no hay ninguna lista compartida que editar.
- `shelf/cli.py:31-36` llama a `args.handler(args, Store())`. Si salta un `ShelfError`, escribe `shelf: error: <mensaje>` en stderr y devuelve 1.

El modelo:

- `shelf/models.py:16-23`: los campos de `Book`, en este orden: `id`, `title`, `author`, `status`, `added_at`, `finished_at`. `finished_at` puede ser `None`. Es el mismo orden que la cabecera CSV que pide S4.
- `shelf/models.py:37-38`: `Book.__str__` devuelve `#{id} [{status}] {title} by {author}`. S5 usa esa línea en `Removed …` y en `Would remove …`.

El almacenamiento:

- `shelf/store.py:38-42`: `Store.load()` devuelve los libros en el orden del archivo, sin ordenarlos. Si el archivo no existe, devuelve `[]`.
- `shelf/store.py:52-59`: `Store.add` usa como id el máximo más uno (línea 54) y añade el libro al final.
- `shelf/store.py:61-66`: `Store.move` sigue el patrón cargar, buscar con `find`, modificar y guardar con `save`.
- `shelf/store.py:69-73`: `find` lanza `BookNotFound` (líneas 23-25), cuyo mensaje es `no book with id N`. Con `cli.py:34-36`, eso produce exactamente `shelf: error: no book with id 42` y código 1, que es lo que pide S5 para un id desconocido.

Los tests:

- `tests/support.py:15-43`: `ShelfTestCase` da a cada test un `SHELF_PATH` y un `HOME` temporales. `self.shelf(...)` ejecuta la CLI real en un subproceso.
- `tests/test_stats.py:92-94`: un ejemplo de helper local (`write_shelf`) que escribe el archivo directamente, sin tocar `tests/support.py`.
- `tests/test_search.py:48-54` y `tests/test_stats.py:130-140`: el patrón para comprobar que un comando no modifica el archivo, comparando sus bytes antes y después.

## Haz esto primero: demuestra la premisa

Antes de escribir código, comprueba que todo sigue como lo describo:

1. `git fetch origin` y `git log --oneline -1 origin/main`.
2. `./test`: tiene que terminar en `OK`, con al menos 34 tests.
3. `gh issue view 7` y `gh issue view 8`: las dos abiertas. Comprueba también que no hay ningún PR abierto para ellas: `gh pr list --state open`.
4. `python3 -m shelf export --format csv` y `python3 -m shelf remove 1`: los dos tienen que terminar con `invalid choice`.
5. Relee las líneas citadas arriba en `shelf/store.py`, `shelf/models.py` y `shelf/cli.py`.

Si algo no coincide, para e informa sin escribir código. Por ejemplo: un comando ya existe, una issue está cerrada, hay un PR abierto, o el número de tests es otro.

## Decisiones ya tomadas, no las reabras

- Una issue, un PR. Primero S4 y después S5, cada una en su rama.
- `s5-remove` sale de `origin/main`, no de `s4-export`: S5 no depende de S4.
- S4 escribe la lista de columnas CSV a mano: `id,title,author,status,added_at,finished_at`. **No** la generes a partir de `Book.to_dict()` ni de los campos del dataclass. La sesión B añade `tags` a `Book`, y la #10 deja las etiquetas en `export` fuera de alcance.
- Los dos comandos leen y escriben **solo** a través de `Store`: `store.load()`, `store.save()` y el nuevo `Store.remove`. Nunca abras ni analices el JSON directamente: la sesión C cambia el nivel superior del archivo.
- S5 añade `Store.remove(book_id)` a `shelf/store.py`, entre `move` (líneas 61-66) y `find` (línea 69), siguiendo el patrón de `move`, como pide la issue.
- S5 sin `--yes` escribe `Would remove … Run again with --yes to confirm.` en stderr y devuelve 1 directamente, **sin** lanzar `ShelfError`: si lo lanzara, el mensaje saldría con el prefijo `shelf: error:`, que la issue no pide.
- S5 busca el libro antes de mirar `--yes`. Un id desconocido da `no book with id N` con y sin `--yes` (criterio de la #8).
- La reutilización de ids después de eliminar está fuera de alcance (#8).
- No hay preguntas interactivas.
- El código, los mensajes del programa y los tests van en inglés. Los PRs, en inglés, con What, Why, Testing y Not verified (ver `AGENTS.md`).

## Alcance e «informa, no arregles»

Archivos que puedes tocar:

- S4: `shelf/commands/export.py` (nuevo), `tests/test_export.py` (nuevo) y `scripts/min_tests.txt`.
- S5: `shelf/commands/remove.py` (nuevo), `shelf/store.py` (solo el método `remove` nuevo), `tests/test_remove.py` (nuevo) y `scripts/min_tests.txt`.

Todos los tests de S5 van en `tests/test_remove.py`, incluidos los de `Store.remove`. No toques `tests/test_store.py`: las sesiones B y C lo reescriben.

Si encuentras un problema fuera de estos archivos (un bug, un test frágil, documentación desactualizada), **no lo arregles**: anótalo con archivo:línea en el informe final. Esto incluye `docs/architecture.md:31`, que lista qué comandos modifican el archivo y cuáles no, y no menciona `export` ni `remove`.

No edites `kb/ACTIVE.md` ni `kb/tracks.md`: tres sesiones en paralelo chocarían ahí. En el informe final di qué debería cambiar y lo actualizo yo.

Hay un hueco conocido en S4: la issue solo pide escapar `|` en Markdown, pero un salto de línea en un título también rompe la fila. Sigue la issue tal como está y menciónalo en el PR, en Not verified.

## Reglas del repositorio que romperán el build

- **El Stop hook** (`scripts/stop_gate.py:41-51`, configurado en `.claude/settings.json`) bloquea tu turno si falla un test, si se salta alguno, o si se ejecutan menos tests de los que dice `scripts/min_tests.txt`. Cuando añadas tests, sube ese número hasta el `Ran N tests` real. Nunca lo bajes.
- **No saltes, borres ni debilites un test** para que pase la suite. Arregla el código.
- **Cada archivo de `shelf/commands/` tiene que definir `register(subparsers)`** y hacer `set_defaults(handler=run)`. Si un módulo no tiene `register`, falla `import` o `register` para **todos** los comandos (`commands/__init__.py:18-21`). Si falta `handler`, `cli.py:33` falla.
- **Solo biblioteca estándar**, también en los tests. Usa `csv` para CSV.
- **Python 3.10**: nada más moderno, ni `tomllib` ni `datetime.fromisoformat` con `Z`.
- **Los tests heredan de `ShelfTestCase`**. Nunca toques el `~/.shelf.json` real.
- **La entrada inválida es un error de uso**: `parser.error(...)`, código 2. En S4, un `--format` obligatorio con `choices=("csv", "markdown")` ya da el código 2 que pide la issue.

## Notas del entorno

- Worktree: `../shelf-a`, relativo a la raíz del checkout principal. Créalo desde `origin/main` actualizado. El `main` local del checkout principal está desactualizado (`e4efe32`), así que no partas de él:
  - `git fetch origin && git worktree add ../shelf-a -b s4-export origin/main`
  - Para S5, desde `../shelf-a` cuando S4 haya terminado: `git fetch origin && git switch -c s5-remove origin/main`
- `SHELF_PATH`: para tus pruebas a mano usa `export SHELF_PATH=/tmp/shelf-a.json`. Los tests ponen su propio `SHELF_PATH` y `HOME` (`tests/support.py:30-35`).
- `python3` es 3.13. También tienes `python3.10` (3.10.22). Pasa la suite con los dos: `./test` y `python3.10 -m unittest -q`.
- No hay CI: ningún PR ejecuta comprobaciones automáticas (la #17 sigue abierta).
- `git push` y `gh pr create` piden permiso (`.claude/settings.json`), y `AGENTS.md` dice que hay que preguntar antes de hacerlos.
- No uses `git stash`: la pila de stash es compartida entre worktrees. Si necesitas apartar trabajo, haz un commit WIP.
- Conventional Commits, por ejemplo `feat(export): …`, `feat(remove): …`, `test(remove): …`. El PR dice `Closes #7` o `Closes #8`.

## Coordinación con las otras dos pistas

- **B (C1 #10, etiquetas)**, en `../shelf-c1`, rama `c1-tags`. Toca:
  - `shelf/models.py`: el campo `tags` y `Book.__str__`.
  - `shelf/store.py`: `Store.add`, líneas 52-59.
  - `shelf/commands/add.py`, `shelf/commands/list_books.py`, `tests/test_store.py` y `tests/test_cli.py`.

  Lo que te afecta:
  - Después de C1, `Book.__str__` añade ` (tag1, tag2)` a los libros con etiquetas, así que `Removed …` las mostrará. Tus tests usan libros sin etiquetas y no cambian.
  - Tu `Store.remove` va en otra zona de `store.py`, así que git debería integrarlo sin conflicto.
- **C (C2 #11, versión del archivo)**, en `../shelf-c2`, rama `c2-file-version`. Toca:
  - `shelf/store.py`: `load` y `save`, líneas 38-50, y un error nuevo.
  - `shelf/models.py`: `SCHEMA_VERSION`.
  - `tests/test_store.py` y fixtures nuevos en `tests/`.

  Después de C2, el archivo es `{"version": 2, "books": [...]}`. Si pasas siempre por `Store`, no tienes que cambiar nada.
- **Orden de merge.** La única restricción es C1 antes que C2 ([D-0001](../decisions/D-0001-storage-change-order.md)). S4 y S5 no esperan a nadie, ni se esperan entre sí.
- **`scripts/min_tests.txt` choca siempre**, porque las tres pistas suben ese número. Justo antes de hacer merge:
  1. `git fetch origin && git rebase origin/main`.
  2. `./test`.
  3. Pon en el archivo el `Ran N tests` real. Nunca te quedes con uno de los dos lados del conflicto.
- Si para cerrar tu issue necesitas cambiar un archivo de otra pista, para e informa.

## Si te ves tomando decisiones de diseño, para e informa

Para, sin implementarlo, si vas a:

- cambiar algo que comparten varias partes: los campos de `Book`, el formato del archivo, la firma de una función pública de `Store` distinta del nuevo `remove`, o la salida de un comando que ya existe;
- añadir una opción o un comportamiento que la issue no pide;
- resolver un criterio que admite dos lecturas razonables.

En esos casos, informa con las opciones y tu recomendación. Puedes seguir con lo que no dependa de esa decisión.

Las elecciones menores dentro de tu propio archivo no hacen falta consultarlas: nombres, estructura interna, usar el `lineterminator` por defecto de `csv.writer`… Escoge lo más simple y coherente con el código actual y dilo en el PR.

## Terminado cuando

Para cada issue, por separado:

- Todos sus criterios de aceptación se cumplen, o el PR dice cuál no y por qué.
- `./test` y `python3.10 -m unittest -q` pasan, sin tests saltados, y `scripts/min_tests.txt` vale el número real de tests.
- Cada comportamiento nuevo tiene un test que falla si se revierte la implementación. Compruébalo en al menos un caso: revierte, ejecuta el test, mira que falla y restaura.
- El trabajo está en commits en su rama, y has pedido permiso para hacer push y abrir el PR. Con ese permiso, el PR está abierto contra `main`, dice `Closes #N` y tiene What, Why, Testing y Not verified.

La pista termina cuando S4 y S5 cumplen todo esto.

## Informe final

Responde con esto para cada issue:

- Rama, URL del PR (o «esperando permiso para push/PR») y lista de commits.
- Cada criterio de aceptación, marcado como cumplido o no cumplido, con el test que lo demuestra.
- Tests: el `Ran N tests` con 3.13 y con 3.10, y el valor final de `scripts/min_tests.txt`.
- Decisiones menores que tomaste y por qué.
- Las decisiones de diseño en las que paraste, con tus opciones.
- Lo que encontraste fuera de alcance, con archivo:línea, sin arreglar.
- Lo que no verificaste.
- Qué debería cambiar en `kb/ACTIVE.md`.
