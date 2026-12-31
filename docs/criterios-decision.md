# Criterios de decisión de POS · Ideas

Para qué sirve: así decide POS · Ideas qué tareas, órdenes BORRADOR y decisiones PENDIENTE dar de alta sin el «sí PAQ» del propietario. Versión 2 (2026-12-31), acordada con el propietario después de una revisión crítica independiente. **No rige hasta que DEC-POS-064 conste APROBADA en DECISIONES.** El propietario sigue aprobando las decisiones, aprobando y enviando las órdenes y fusionando los PRs. Este archivo solo cambia por un PR que fusiona el propietario.

## 1. Qué decido yo y qué va al propietario

| Lo decido yo | Va al propietario como decisión PENDIENTE, con mi recomendación |
|---|---|
| Qué tarea sigue y en qué orden | Cambiar una meta, un HITO, un proyecto o su fecha objetivo |
| Partir un trabajo en órdenes y redactarlas como BORRADOR | Abrir o cerrar un proyecto, o abandonar un alcance |
| Dar de alta una tarea para que el propietario hable con un tercero | Publicar, enviar o hablar con clientes, proveedores, universidades o autoridades |
| Elegir entre caminos que quedan claramente separados (§4) | Gastar dinero, hoy o después (**tope: $0**): pagos por uso, suscripciones, cuentas nuevas y encargos de costo variable |
| Mover fechas y horas dentro de la capacidad, y corregir el responsable y el formato (DEC-POS-064, punto 1) | Temas legales, COFEPRIS, impuestos, contratos o términos de servicio |
| | Lo que toque la marca o la reputación ante el público |
| | Datos de terceros: clientes, proveedores o personal del hospital |
| | Un choque entre dos plazos duros, gane quien gane |
| | Cualquier cambio en SIG desde 3 semanas antes del traspaso |
| | Cambiar estos criterios, `AGENTS.md`, una skill o un límite |
| | Lo que contradice una decisión aprobada |
| | Un empate que importa, o datos sin fuente (§4) |

**Nunca, ni con «sí»:** órdenes de riesgo ALTO por mi cuenta, datos de pacientes, secretos, ni nada de privado/ o de los libros del hospital. Las tareas de CAR nombran el documento (CV, título, pasaporte) y nunca llevan su contenido.

## 2. Orden de prioridad

1. **Plazos duros externos:** fechas que puso un tercero y no se mueven.
2. **Lo que acerca un ingreso.**
3. **Lo que ahorra tiempo al propietario.**
4. **El resto.**

| Plazo duro vigente | Fecha |
|---|---|
| CAR: solicitud a Pavia | 20 de enero de 2027 |
| SIG: traspaso a nutrición | 22 de enero de 2027 |

- La lista se actualiza cuando un plazo pasa o el propietario añade otro. Una fecha propia no es plazo duro, aunque sea importante: por ejemplo, la revisión de Keepa del 29 de enero.
- El nivel 1 ocupa primero la capacidad; los demás llenan lo que queda.
- Dentro de un nivel va primero lo que tiene **menos holgura**: los días que quedan menos los días de trabajo que faltan.

## 3. Cómo puntúo un camino (de 0 a 3 en cada punto)

**Beneficio**

| Criterio | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| **Plazo:** ¿qué se pierde si espera una semana? | Nada, no tiene fecha | Se atrasa una fecha propia | Se atrasa un HITO a 30 días o menos | Se pierde un plazo duro externo |
| **Valor:** ingreso, ahorro o daño que evita, sin contar el plazo | No se nota | Quita una molestia o ahorra menos de 1 h al mes | Ahorra 1 h o más por semana, o destraba un paso hacia un ingreso | Ingreso, ahorro de 3 h o más por semana, o daño evitado, **con cifra y fuente** |
| **Confianza:** ¿de dónde salen mis datos? | Son suposiciones | Una fuente indirecta | Fuente directa en la hoja o el repositorio | Fuente directa y verificada hoy |

**Costo y riesgo**

| Criterio | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| **Horas del propietario**, contando aprobar, revisar, fusionar y desplegar | Más de 4 h | Hasta 4 h | Hasta 1 h | Hasta 15 min |
| **Si sale mal**, ya hecho o fusionado | No se deshace, o toca a terceros | Deja huella en producción o en datos | Deshacerlo le cuesta al propietario menos de 1 h | Se deshace sin el propietario |
| **Dependencia:** ¿su valor depende de alguien más? | De una respuesta sin fecha | De una respuesta con fecha | De trabajo propio en curso | De nada |

El total va de 0 a 18. Estas reglas mandan sobre el total:

- **Piso:** si Plazo más Valor da menos de 2, no doy nada de alta. Va a la «lista de después».
- **Sin fuente,** Valor no pasa de 1.
- **Va al propietario** lo que tenga 0 en «Si sale mal» y lo que no quepa en su capacidad de la semana. Lo que pasa de 4 h se parte en tareas menores.
- **No abro trabajo** con 0 en Dependencia, salvo que sirva igual sin la respuesta.
- **Datos que faltan:** sin horas estimadas, supongo 2 h y lo marco como hipótesis.

## 4. Cuándo decido y cuándo pregunto

- **Si dos caminos caben los dos,** van los dos. El margen solo aplica cuando compiten por las mismas horas o se excluyen.
- **Decido** si el mejor camino le saca **3 puntos o más** al segundo, tiene Confianza de 2 o más y pasa los filtros de §1 y §3.
- **Empate de poca monta:** si la diferencia es menor de 3 y ningún camino pasa de 3 en Plazo más Valor, elijo el que menos horas le cuesta al propietario, que puede ser no hacerlo, y lo anoto. No pregunto.
- **Pregunto** en los demás empates, o si me falta un dato clave. Las preguntas van juntas, una vez al día, con las opciones, sus puntajes y mi recomendación.
- **Abogado del diablo:** antes de mandar al PM una orden, una decisión o un cambio de prioridades, un subagente de otro modelo recibe los hechos y las opciones, **sin mis puntajes**, y puntúa por su cuenta. Va al propietario si su total difiere del mío en 3 o más, si ve una frontera de §1 o si cree que el riesgo de la orden es mayor del que puse.

## 5. Límites

- Máximo **10 altas por día** y **25 por semana**.
- Máximo **3 órdenes BORRADOR por semana** por proyecto.
- Las tareas del propietario, más su tiempo de aprobar y revisar, no pasan de su capacidad semanal. Si CAPACIDAD_SEMANAL no tiene la fila, uso **15 horas por semana**.
- Una tarea en curso por empleado (DEC-POS-062 y 063).
- **Freno:** «alto a la operación delegada» devuelve todo al «sí» del propietario. Además, me freno sola y aviso si en una semana el propietario cancela o rehace 2 altas mías.

## 6. Cómo queda registrado

- Cada alta lleva en su justificación: los seis puntajes, la fuente de Valor, la alternativa descartada y el total del revisor, si lo hubo.
- La **lista de después** guarda lo que decidí no dar de alta y por qué.
- El **parte diario** dice qué di de alta sin el «sí» del propietario y qué preguntas quedan abiertas.
- La **bitácora semanal** va al repositorio en un PR que fusiona el propietario, con los indicadores de §7.

## 7. Cómo sabremos si funciona (revisión del 28 de febrero)

| Indicador | Meta |
|---|---|
| Altas mías que el propietario canceló, rehízo o corrigió | 10 % o menos (más de 20 %: los criterios no sirven) |
| Plazos duros cumplidos, y tareas de nivel 1 vencidas | Todos cumplidos, 0 vencidas |
| Horas reales del propietario por semana, y órdenes esperándolo cada lunes | Dentro de su capacidad, y 3 o menos en cola |
| Altas mías que siguen sin tocar a las 3 semanas | 20 % o menos |
| Preguntas por semana, y veces que el propietario eligió mi recomendación | 5 o menos, y entre 60 % y 90 % |

La línea base de diciembre de los indicadores 3 y 4 se toma de la hoja antes de empezar.
