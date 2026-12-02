import { NextResponse } from 'next/server'
import { antigravityLecturaHabilitada, encargosDeAntigravity, esTokenDeAntigravity } from '@/lib/antigravity-lectura'
import { getDataset } from '@/lib/data'

export const dynamic = 'force-dynamic'

const NO_STORE = { 'Cache-Control': 'private, no-store, max-age=0' }

/**
 * Encargos de Antigravity (ORD-POS-185, DEC-POS-052) en JSON. SOLO LECTURA: lee TAREAS, filtra y devuelve once datos por
 * tarea; no guarda nada, no escribe en Sheets ni en AUDITORIA y no registra la lectura. Sin ANTIGRAVITY_LECTURA=true
 * responde 404 a todos; con ella, solo entra el token propio de Antigravity (ni la sesión ni los tokens del PM, Tiempos,
 * Marketing o finanzas). Solo exporta GET: cualquier otro método recibe 405. Nada de SIG, de otro responsable, ni tareas
 * cerradas o bloqueadas.
 */
export async function GET(request: Request) {
  if (!antigravityLecturaHabilitada()) return NextResponse.json({ error: 'No encontrado' }, { status: 404, headers: NO_STORE })
  if (!(await esTokenDeAntigravity(request.headers))) {
    return NextResponse.json({ error: 'No autenticado' }, { status: 401, headers: NO_STORE })
  }
  const result = await getDataset()
  if (!result.ok) {
    return NextResponse.json({ error: result.error.message, code: result.error.code }, { status: 503, headers: NO_STORE })
  }
  return NextResponse.json({ encargos: encargosDeAntigravity(result.data.tareas) }, { headers: NO_STORE })
}
