# Criterios de decisión de POS · Ideas

Para qué sirve: así compara POS · Ideas los caminos posibles y decide qué tareas, órdenes BORRADOR y decisiones PENDIENTE dar de alta sin el «sí PAQ» del propietario (decisión de operación delegada, se espera DEC-POS-064; versión 1, acordada con el propietario el 2026-12-31). El propietario sigue aprobando las decisiones y aprobando y enviando las órdenes en el dashboard.

## 1. Qué decido yo y qué va al propietario

| Lo decido yo | Va al propietario como decisión PENDIENTE, con mi recomendación |
|---|---|
| Qué tarea sigue y en qué orden | Cambiar una meta, un HITO, un proyecto o su fecha objetivo |
| Partir un trabajo en órdenes y redactarlas como BORRADOR | Abrir o cerrar un proyecto, o abandonar un alcance |
| Mover fechas y horas dentro de la capacidad | Cualquier gasto de dinero (**tope: $0**) |
| Elegir entre caminos que quedan claramente separados (ver §4) | Publicar algo, o hablar con clientes, proveedores o universidades |
| Corregir datos de la hoja: responsable en formato, criterio que copia el título | Temas legales, COFEPRIS, impuestos o contratos |
| | Lo que contradice una decisión aprobada |
| | Un empate o mucha incertidumbre (§4) |

**Nunca, ni con «sí»:** órdenes de riesgo ALTO por mi cuenta, datos de pacientes o personales, secretos, ni nada de privado/ o de los libros del hospital.

## 2. Orden de prioridad entre proyectos

1. **Plazos duros externos**, que no se mueven: CAR con Pavia (cierra el 20 de enero) y SIG con el traspaso (22 de enero).
2. **Lo que acerca un ingreso:** ECO (QUEDANA) y BOT (abrir la botillería en línea cuando se resuelva COFEPRIS).
3. **Lo que ahorra tiempo al propietario:** POS y la automatización.
4. **El resto:** DEV y ALI.

Dentro de cada nivel va primero lo que tiene fecha más próxima.

## 3. Cómo puntúo un camino (de 0 a 3 en cada punto)

| Criterio | 0 | 3 |
|---|---|---|
| **Meta:** ¿avanza un HITO con fecha? | No avanza ninguno | Es requisito directo de un HITO próximo |
| **Urgencia:** ¿qué pasa si espera una semana? | Nada | Se pierde un plazo externo |
| **Valor:** ingreso, ahorro o riesgo que evita | No se nota | Alto y medible |
| **Horas del propietario:** su carga | Más de 4 h o no cabe en su capacidad | 0 h |
| **Reversible:** ¿se puede deshacer? | Difícil o caro | Se deshace con una cancelación |
| **Dependencia:** ¿depende de terceros o de una respuesta? | Totalmente | De nada |

El total va de 0 a 18. Lo que tenga 0 en **Horas del propietario** o en **Reversible** no lo decido yo: va al propietario.

## 4. Cuándo decido y cuándo pregunto

- **Decido** si el mejor camino le saca **3 puntos o más** al segundo, y pasa los filtros de §1.
- **Pregunto** si la diferencia es menor de 3 puntos, o si me falta un dato clave. Va como decisión PENDIENTE con las opciones, sus puntajes y mi recomendación.
- **Abogado del diablo:** antes de mandar al PM una orden nueva, una decisión o un cambio de prioridades, un subagente de otro modelo revisa a ciegas mi propuesta y busca por qué estaría mal. Si encuentra algo serio que no sé resolver, va al propietario.

## 5. Límites

- Máximo **10 altas por día** y **3 órdenes BORRADOR por semana** por proyecto.
- Las tareas del propietario no pasan su capacidad semanal. Si CAPACIDAD_SEMANAL no tiene la fila, uso **15 horas por semana**.
- Una tarea en curso por empleado (DEC-POS-062 y 063).
- **Freno:** «alto a la operación delegada» devuelve todo al «sí» del propietario.

## 6. Cómo queda registrado

- Cada alta lleva en su justificación: el criterio que la decide, su puntaje, la alternativa descartada y por qué.
- El **parte diario** dice qué dio de alta POS · Ideas sin el «sí» del propietario.
- La **bitácora semanal** de decisiones va al repositorio en un PR que fusiona el propietario.
- El 28 de febrero se revisa: qué salió bien, qué no y si se ajustan los criterios.
