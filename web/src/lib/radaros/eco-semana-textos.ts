/**
 * Tabla de textos ÚNICA de «ECO esta semana» (ORD-POS-159, criterio 2): aquí, y solo aquí, cada código de RADAROS
 * (veredictos, K1 a K6, avisos, etapas, modos y estados de la bitácora) se traduce a palabras. La página nunca pinta
 * un código: lo que no está en esta tabla sale con su texto genérico, no con el código. Los ID (EC, PRD, ASIN) solo van
 * en gris pequeño.
 */

/** VEREDICTO de AMZ_DICTAMEN y AMZ_CANDIDATOS (RADAROS docs/dictamen.md §4 y §12). */
export const TEXTO_VEREDICTO: Readonly<Record<string, string>> = {
  LISTO_PARA_RFQ: 'Pasó el filtro',
  INVESTIGAR: 'Falta un dato',
  KILL: 'No pasó el filtro',
  FUERA_DE_LISTA: 'Ya no está en la lista',
}
export const VEREDICTO_DESCONOCIDO = 'Resultado sin traducir'

export const CRITERIOS = ['K1', 'K2', 'K3', 'K4', 'K5', 'K6'] as const
export type Criterio = (typeof CRITERIOS)[number]

/** Por qué se descartó (criterio en `FALLA`). K1 solo avisa: nunca descarta. */
export const TEXTO_FALLA: Readonly<Record<Criterio, string>> = {
  K1: 'El precio de venta es muy bajo para el costo',
  K2: 'No deja el 25 % de ganancia',
  K3: 'No hay espacio: los más vendidos ya tienen muchas reseñas',
  K4: 'Sus ventas son muy inestables',
  K5: 'El pedido mínimo no cabe en tu capital',
  K6: 'Categoría que no vendemos',
}

/** Qué falta medir (criterio en `SIN_DATO`). */
export const TEXTO_FALTA: Readonly<Record<Criterio, string>> = {
  K1: 'Falta el precio de venta o el costo',
  K2: 'Falta el costo por pieza puesta en México',
  K3: 'Falta saber cómo lo buscaría un cliente, para medir la competencia',
  K4: 'Falta historial de ventas',
  K5: 'Falta el costo o el pedido mínimo del proveedor',
  K6: 'Falta el título o la categoría del producto',
}
export const TEXTO_FALTA_ASIN = 'Falta el enlace de Amazon de un producto parecido'
export const TEXTO_FALTA_GENERICO = 'Falta un dato para medirlo'
export const TEXTO_FALLA_GENERICO = 'No pasó el filtro'

/** K1 en `AVISO`: no descarta, pero se dice. */
export const TEXTO_AVISO_PRECIO = 'Margen muy justo: el precio de venta apenas alcanza. Cualquier sobrecosto lo vuelve pérdida.'

/** «¿Hay espacio?» (K3) de un producto que pasó el filtro. */
export const TEXTO_ESPACIO: Readonly<Record<string, string>> = { OK: 'Sí', FALLA: 'No', SIN_DATO: 'Sin medir todavía' }

/** TIPO de AMZ_AVISOS (RADAROS docs/dictamen.md §11): qué pasa y qué hacer, sin copiar MENSAJE ni ACCION (traen códigos). */
export const TEXTO_AVISO: Readonly<Record<string, { que: string; hacer: string }>> = {
  CORRIDA: { que: 'Una revisión del sistema terminó con problemas', hacer: 'Revisa la bitácora del buscador y vuelve a correrla.' },
  SIN_CORRIDA: { que: 'Esta semana no hay una revisión completa de tus ideas', hacer: 'Corre la revisión semanal.' },
  LISTO: { que: 'Un producto nuevo pasó el filtro', hacer: 'Pide cotizaciones por debajo de lo máximo que puedes pagar.' },
  CAMBIO: { que: 'Un producto cambió de resultado respecto a la semana anterior', hacer: 'Revisa por qué cambió.' },
  FALTA_PALABRA_CLAVE: { que: 'Hay ideas sin medir su competencia', hacer: 'Dime cómo buscaría un cliente cada una.' },
  FALTA_COSTO: { que: 'Hay ideas sin costo', hacer: 'Captura el costo por pieza o registra una cotización.' },
  FALTA_ASIN: { que: 'Hay ideas sin producto de Amazon con que compararlas', hacer: 'Manda el enlace de Amazon de un producto parecido a cada una.' },
}
export const AVISO_DESCONOCIDO = { que: 'Hay un aviso del sistema', hacer: 'Revísalo en el libro de RADAROS.' }
/** Avisos que hablan de la salud del buscador (bloque 6); los demás van en «Falta medir» (bloque 4). */
export const AVISOS_DE_SALUD: readonly string[] = ['CORRIDA', 'SIN_CORRIDA']
/** Avisos que ya cuentan los bloques 2 y 1: no se repiten como pendiente. */
export const AVISOS_YA_CONTADOS: readonly string[] = ['LISTO', 'CAMBIO']

/** ETAPA de PIPE_PRODUCTOS cuando la hoja todavía no tiene FASE ni SIGUIENTE_PASO (antes de la ORD-ECO-053). */
export const TEXTO_ETAPA: Readonly<Record<string, { fase: string; siguiente: string }>> = {
  SUGERIDO: { fase: 'Idea', siguiente: 'Decide si se evalúa.' },
  EVALUANDO: { fase: 'Evaluando', siguiente: 'Espera el resultado de la semana.' },
  COTIZANDO: { fase: 'Cotizando', siguiente: 'Da seguimiento a los proveedores.' },
  MUESTRA: { fase: 'Muestra', siguiente: 'Revisa la muestra y decide la compra.' },
  EN_VENTA: { fase: 'En venta', siguiente: 'Vigila ventas y reposición.' },
}
export const ETAPA_DESCONOCIDA = { fase: 'En proceso', siguiente: 'Revisa su ficha en Compras.' }
export const ETAPA_DESCARTADO = 'DESCARTADO'

/** MODO de AMZ_BITACORA (RADAROS src/79_BitacoraAmz.js). */
export const TEXTO_MODO: Readonly<Record<string, string>> = {
  EVALUAR: 'la revisión de tus ideas',
  DESCUBRIR: 'la búsqueda de productos nuevos',
  NICHO: 'la medición de la competencia',
  DICTAMEN: 'el filtro semanal',
  BARRIDO: 'el recorrido de Amazon',
  NICHOS: 'la revisión de categorías',
}
export const MODO_DESCONOCIDO = 'una tarea del buscador'

/** ESTADO de AMZ_BITACORA que cuenta como problema, en palabras. Los demás estados no se mencionan. */
export const TEXTO_ESTADO_PROBLEMA: Readonly<Record<string, string>> = {
  ERROR: 'terminó con un error',
  PARCIAL: 'quedó a medias',
  NEEDS_REAUTH: 'necesita que vuelvas a autorizar la conexión con Amazon',
}

/**
 * Patrón de «código visible» para la prueba del criterio 2: palabras en MAYÚSCULAS con guion bajo, K1 a K6 y los
 * veredictos de una sola palabra. Los ID (EC-004, PRD-0003, ASIN) no entran: van en gris pequeño.
 */
export const PATRON_CODIGO = /\b(?:[A-Z][A-Z0-9]*_[A-Z0-9_]+|K[1-6]|KILL|INVESTIGAR|RFQ|SIN_DATO|FALLA|DESCUBRIR|SCORING|BARRIDO|DICTAMEN|COTIZANDO|EVALUANDO|SUGERIDO)\b/

/*
 * «Ficha de decisión» por idea de /eco (ORD-POS-222, ECO-052): sus textos viven aquí, con los de «ECO esta semana», para
 * que ningún código de RADAROS llegue a la pantalla.
 */

/** Las seis preguntas, en el orden en que se muestran. */
export const PREGUNTAS_FICHA = {
  vende: '¿Se vende?',
  compite: '¿Contra quién compito?',
  pagar: '¿Cuánto puedo pagar por pieza?',
  riesgo: '¿Cuánto arriesgo?',
  mal: '¿Qué puede salir mal?',
  diferencio: '¿Cómo me diferencio?',
} as const
export const TITULO_FICHA = 'Ficha de decisión'
/** Sin dato: nunca 0 (criterio 7). */
export const FICHA_SIN_DATO = 'Sin dato'
export const FICHA_SIN_INVESTIGACION = 'Sin investigación'
export const FICHA_INVESTIGACION = 'Ver la investigación'
export const FICHA_SIN_SEMANA = 'Esta idea todavía no tiene resultado del filtro semanal.'
export const FICHA_DATOS_VIEJOS = (dias: number) => `Datos de hace ${dias} días: pueden haber cambiado. Espera la siguiente revisión semanal antes de comprar.`
/** Tope del capital, al final y aparte (ORD-POS-223 criterio 4). */
export const FICHA_CAPITAL = (k: string, n: string | null) =>
  `Tope de tu capital: ${k} piezas. No es lo que debes pedir${n === null ? '; primero prueba con un lote chico.' : `; lo recomendado son las ${n} del lote de prueba.`}`
/** Fecha de los datos en días (ORD-POS-223 criterio 6). */
export const FICHA_FECHA_DATOS = (fecha: string, dias: number) =>
  `Datos del ${fecha}, ${dias === 0 ? 'de hoy' : `hace ${dias} ${dias === 1 ? 'día' : 'días'}`}`
/** Resumen del veredicto (ORD-POS-223 criterio 1): cantidad, costo máximo y tope de IVA. */
const PUESTA = 'puesta en México, con flete e impuestos'
export const FICHA_RESUMEN = {
  /** `nConIva`: piezas que caben al costo con IVA cuando no son las mismas; null si son las mismas. */
  dos: (n: number, sinIva: string, conIva: string, nConIva: number | null = null) =>
    `Pide ${n.toLocaleString('es-MX')} piezas a ${sinIva} MXN o menos cada una (${
      nConIva === null ? `${conIva} si recuperas el IVA` : `con ${conIva}, si recuperas el IVA, caben ${nConIva.toLocaleString('es-MX')}`
    }), ${PUESTA}.`,
  uno: (n: number, costo: string) => `Pide ${n.toLocaleString('es-MX')} piezas a ${costo} MXN o menos cada una, ${PUESTA}.`,
} as const
/** «¿Cuál es tu caso?» antes de la cuenta (ORD-POS-223 criterio 2). */
export const FICHA_CASO = {
  titulo: '¿Cuál es tu caso?',
  dos: 'Si no facturas o tu negocio no acredita el IVA de lo que compra, no lo recuperas: usa la primera cuenta. Si tu negocio está dado de alta y acredita el IVA de la importación, usa la segunda. Si dudas, usa la primera: es la más prudente.',
  soloCon: 'Según tus parámetros, recuperas el IVA de lo que compras: esta es tu cuenta.',
  soloSin: 'Según tus parámetros, no recuperas el IVA de lo que compras: esta es tu cuenta.',
} as const
/** «¿Cuánto arriesgo?» con sujeto y la cuenta (ORD-POS-223 criterio 3). Los montos llegan con formato. */
export const FICHA_RIESGO = {
  lote: (total: string, n: string, precio: string, conCotizacion: boolean) =>
    `El lote de prueba cuesta ${total} MXN (${n} piezas × ${precio}${conCotizacion ? ', el precio de la mejor cotización' : ', lo máximo que puedes pagar'}).`,
  pasa: (exceso: string, tope: string, m: string | null) =>
    `Son ${exceso} MXN más de lo que aceptas perder (${tope}). ${m === null ? 'Negocia el precio' : `Pide ${m} piezas o negocia el precio`}.`,
  dentro: (tope: string) => `Está dentro de lo que aceptas perder (${tope}).`,
} as const
export const FICHA_COTIZACION_APAGADA = 'Las cotizaciones no se consideran: el comparador de cotizaciones está apagado.'
export const FICHA_CUENTA_NO_CUADRA = 'La cuenta con las tarifas de la última semana no da exactamente lo mismo que el filtro; manda el resultado del filtro.'

/** «¿Se vende?»: K4 (estabilidad de ventas) en palabras. */
export const TEXTO_ESTABILIDAD: Readonly<Record<string, string>> = {
  OK: 'Sus ventas son estables.',
  FALLA: TEXTO_FALLA.K4 + '.',
  SIN_DATO: TEXTO_FALTA.K4 + '.',
}

/** «¿Cómo me diferencio?» cuando hay espacio (K3 OK). */
export const FICHA_HAY_ESPACIO = 'Hay espacio: varios de los más vendidos tienen pocas reseñas. Gana con mejores fotos, mejor descripción y reseñas tempranas.'

/** Veredicto en una frase y el dato que lo cambiaría (criterio 6). Los montos llegan ya con formato. */
export const VEREDICTO_FICHA = {
  sinDictamen: { frase: 'Todavía no se puede decidir: el filtro semanal no la ha medido.', cambia: 'Que la revisión semanal la mida.' },
  kill: (motivo: string) => ({ frase: `No conviene: ${motivo.charAt(0).toLowerCase()}${motivo.slice(1)}.`, cambia: 'Que ese criterio cambie en la siguiente revisión semanal.' }),
  sinPrecio: { frase: 'Todavía no se puede decidir: falta el precio de venta.', cambia: 'El precio de venta de un producto parecido en Amazon.' },
  sinCosto: (tope: string) => ({ frase: `Puede convenir, pero falta el costo: pide cotizaciones de hasta ${tope} MXN por pieza puesta en México.`, cambia: `Una cotización de hasta ${tope} MXN por pieza.` }),
  arriba: (diferencia: string, tope: string) => ({ frase: `No conviene con la mejor cotización: cuesta ${diferencia} MXN más de lo que puedes pagar.`, cambia: `Una cotización de hasta ${tope} MXN por pieza.` }),
  riesgo: (lote: string, tope: string, m: number | null) => ({
    frase: `Conviene por precio, pero el lote de prueba (${lote} MXN) pasa lo que aceptas perder (${tope} MXN).`,
    cambia: m !== null && m > 0 ? `Pedir ${m.toLocaleString('es-MX')} piezas o negociar un precio más bajo.` : 'Negociar un precio más bajo.',
  }),
  conviene: (holgura: string) => ({ frase: `Conviene: la mejor cotización está ${holgura} MXN debajo de lo que puedes pagar.`, cambia: `Que la cotización suba más de ${holgura} MXN por pieza.` }),
} as const

/** Etiquetas de la ficha de decisión. */
export const FICHA_ETIQUETAS = {
  veredicto: 'Veredicto',
  cambia: 'Qué cambiaría esta recomendación',
  ventasMes: 'Ventas al mes del producto de referencia, no las tuyas al empezar',
  piezas: 'piezas',
  lider: 'El que más reseñas tiene',
  resenas: 'reseñas',
  precio: 'precio',
  /** Buena señal con al menos `min` (el umbral de K3); si no, de cuidado. */
  pocas: (n: number, total: number, min: number) => n >= min
    ? `${n} de los ${total} más vendidos tienen menos de 100 reseñas: buena señal, hay espacio para un vendedor nuevo.`
    : `${n} de los ${total} más vendidos tienen menos de 100 reseñas: cuidado, para que haya espacio hacen falta al menos ${min}.`,
  sinTop: 'Todavía no se ha medido la competencia de esta idea.',
  conIva: 'Si recuperas el IVA (con IVA acreditable)',
  sinIva: 'Si no recuperas el IVA',
  costoMax: 'Puedes pagar hasta, por pieza puesta en México',
  lote: 'Lote de prueba (3 meses de ventas)',
  costoLote: 'Lo que arriesgas en ese lote',
  ganancia: 'Ganancia al mes si se vende igual',
  tope: 'Lo máximo que aceptas perder',
  nada: 'El análisis automático no encontró problemas. Ojo: no revisa calidad del proveedor, permisos ni normas.',
  renglonDiferencia: 'Diferencia con el resultado del filtro',
  renglonPrecio: 'Precio de venta',
  renglonIngreso: 'Lo que te queda sin IVA (precio ÷ 1.16)',
  renglonComision: 'Menos comisión de Amazon',
  renglonFba: 'Menos tarifa de envío de Amazon',
  renglonPpc: (p: string) => `Menos publicidad (${p} del precio)`,
  renglonDevoluciones: (p: string) => `Menos devoluciones (${p} del precio)`,
  renglonMargenPrecio: (p: string) => `Menos tu ganancia (${p} del precio)`,
  renglonMargenIngreso: (p: string) => `Menos tu ganancia (${p} de lo que te queda sin IVA)`,
} as const
