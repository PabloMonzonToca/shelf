# next-book

## 1. My rule

En la conversación simulada, la lectora explicó que lee varios libros
a la vez y quiere empezar uno nuevo. Puede seguir con *Kindred* a su ritmo.
También aclaró que *A Wizard of Earthsea* y *Piranesi* quedaron pendientes
por error al copiar su lista.

Elijo entre los pendientes (`to-read`) y excluyo los que coincidan en
título y autor con un libro en curso o terminado. Recomiendo el que lleve
más tiempo esperando según `added_at`. Si varios entraron a la vez, la
lectora prefiere seguir el orden de su lista. En su estantería, eso equivale
a elegir el de menor ID. Si no queda ninguno, se lo digo sin cambiar la lista.

## 2. The alternative I rejected

Consideré respetar cada entrada pendiente como una petición de lectura.
Así podría volver a apuntar un libro para releerlo. Pero el primero sería
*A Wizard of Earthsea* (#5), que terminó en julio (#3). Como la lectora
quiere descubrir algo que aún no ha leído, descarto esa opción aunque
suponga dejar fuera las relecturas intencionadas.

## 3. What it should answer (written before building)

1. Hoy espero `#6 [to-read] I, Robot by Isaac Asimov`.
2. Tras terminar el #6 espero `#7 [to-read] A Psalm for the Wild-Built by Becky Chambers`.
3. Tras terminar también el #7 espero `#9 [to-read] The Fifth Season by N. K. Jemisin`.

Los cinco pendientes del 11 de mayo entraron en el mismo segundo. Descarto
el #5 y el #8 porque repiten el título y el autor del #3 y el #4, ya leídos.
Los otros tres van por ID y tienen prioridad sobre los de agosto y noviembre.

## 4. What came out

Las tres recomendaciones coinciden con la sección 3. Solo cambié la copia temporal.

```text
$ export SHELF_PATH=$(mktemp /tmp/next-book.XXXXXX)
$ cp issues/next-book/reader-shelf.json "$SHELF_PATH"
$ python3 -m shelf next
#6 [to-read] I, Robot by Isaac Asimov
$ python3 -m shelf finish 6
Finished #6 [done] I, Robot by Isaac Asimov
$ python3 -m shelf next
#7 [to-read] A Psalm for the Wild-Built by Becky Chambers
$ python3 -m shelf finish 7
Finished #7 [done] A Psalm for the Wild-Built by Becky Chambers
$ python3 -m shelf next
#9 [to-read] The Fifth Season by N. K. Jemisin
```

Antes y después de implementar el comando

```text
$ python3 -m unittest tests.test_next
Ran 4 tests in 0.232s

FAILED (failures=4)

$ python3 -m unittest
Ran 91 tests in 6.118s

OK
```
