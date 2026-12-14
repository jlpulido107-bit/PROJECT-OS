# Estudio de Producción — pasos del propietario

Qué hace el propietario, y solo él, para que Antigravity trabaje como Estudio de Producción en «taller»
(DEC-POS-054). Fuente: orden ORD-POS-206 ([issue #454](https://github.com/jlpulido107-bit/PROJECT-OS/issues/454)).
Ningún agente hace estos pasos: Antigravity no crea la llave, las carpetas, la cuota ni la automation, y ninguna sesión
de Claude los dispara. Esta guía no lleva secretos: ningún valor de llave ni token va aquí, en un issue, en un PR o en
NOTAS.

Las reglas que estos pasos habilitan están en la skill [`encargos`](../antigravity/skill-encargos.md) (gasto, llave y
corrida diaria) y en la [convención](../encargos-antigravity.md#la-convención). Si algo aquí no coincide con ellas,
mandan ellas.

## Antes de empezar

Lo pendiente según [estado actual](../estado-actual.md#siguiente): fusionar la primera orden de PAQ-2026-12-12-05 y
el PR en NOTAS que pone al día la skill de encargos, la plantilla de entrega y las skills `eco`, `investigar` y
`marketing`. Sin eso, Antigravity seguiría una skill vieja.

## 1. La entrada del llavero

La llave de Gemini del Estudio vive solo en el llavero del usuario macOS «taller», con servicio
`antigravity-estudio-gemini`. Sin esa entrada, ningún encargo de costo variable corre: sin llave no hay gasto.

1. Crea la llave en tu cuenta, solo para el Estudio: no reuses otra.
2. En «taller», en una Terminal, guárdala sin escribirla en el comando: `-w` al final hace que `security` la pida.

   ```bash
   security add-generic-password -a taller -s antigravity-estudio-gemini -w
   ```

3. Comprueba que existe sin mostrarla, sin `-w`:

   ```bash
   security find-generic-password -s antigravity-estudio-gemini
   ```

Para cortar el gasto, deshabilita o borra la llave en tu cuenta o borra esa entrada del llavero. Crearla, cambiarla,
deshabilitarla o borrarla es solo tuyo (DEC-POS-054, punto 6).

## 2. Las dos carpetas

En tu Drive, crea a mano, vacías:

- **«Estudio > Gasto»**: Antigravity deja ahí un documento nuevo por cada corrida de un encargo de costo variable, con el
  ID de la tarea, la fecha y `costo_real_usd`. La suma del mes sale solo de esa carpeta. Si no existe, todo encargo de
  costo variable es «no ejecutado».
- **«Estudio > Reportes»**: el reporte de cada corrida. **Hipótesis:** lo pide la orden ORD-POS-205
  ([issue #453](https://github.com/jlpulido107-bit/PROJECT-OS/issues/453)), que aún no está fusionada.

Antigravity no crea esas carpetas, no edita ni borra lo que hay en ellas, y nadie más escribe ahí.

## 3. La cuota de GCP

En el proyecto de GCP de la llave, pon una cuota a la API de Gemini y un presupuesto con alertas, para que el gasto no
dependa solo de Antigravity. El tope mensual de la skill es US$ 20; el de GCP lo eliges tú. Un presupuesto solo avisa,
no corta: lo que corta es la cuota o deshabilitar la llave. **Hipótesis:** no verifiqué en la consola dónde se pone
cada uno; consulta la documentación oficial de Google Cloud ese día.

## 4. La automation

DEC-POS-053: una sola automation diaria de Antigravity, que nace en pausa y enciendes tú.

1. Primero haz una corrida a mano y revisa su reporte y sus entregas.
2. Crea la automation en pausa, con la frase fija «corrida diaria de encargos», y nada más: con otra frase la skill
   la trata como corrida manual.
3. Enciéndela cuando la corrida a mano te convenza. La corrida diaria hace como máximo 5 encargos y nunca uno de costo
   variable.
