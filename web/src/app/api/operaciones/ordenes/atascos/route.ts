import { NextResponse } from 'next/server'
import { esTokenDelPmParaAtascos, ordenesAtascadas, pmLecturaAtascosHabilitada } from '@/lib/pm-lectura-atascos'
import { getDataset } from '@/lib/data'

export const dynamic = 'force-dynamic'

const NO_STORE = { 'Cache-Control': 'private, no-store, max-age=0' }

/**
 * Órdenes atascadas para el PM (ORD-POS-241, POS-090) en JSON. SOLO LECTURA: lee ORDENES_CODEX y devuelve cuatro datos
 * por orden; no escribe en Sheets ni en AUDITORIA y no registra la lectura. Sin PM_LECTURA_ATASCOS=true responde 404 a
 * todos; con ella, solo entra el token del PM sin cookie de sesión. Solo exporta GET: otro método recibe 405.
 */
export async function GET(request: Request) {
  if (!pmLecturaAtascosHabilitada()) return NextResponse.json({ error: 'No encontrado' }, { status: 404, headers: NO_STORE })
  if (!(await esTokenDelPmParaAtascos(request.headers))) {
    return NextResponse.json({ error: 'No autenticado' }, { status: 401, headers: NO_STORE })
  }
  const result = await getDataset()
  if (!result.ok) {
    return NextResponse.json({ error: result.error.message, code: result.error.code }, { status: 503, headers: NO_STORE })
  }
  return NextResponse.json({ atascos: ordenesAtascadas(result.data.ordenes, Date.now()) }, { headers: NO_STORE })
}
