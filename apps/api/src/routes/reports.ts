import { Router } from 'express'
import { requireAuth, requireLabAccess, requireRole } from '../middleware/auth.js'
import { Computer } from '../models/computer.js'
import { Lab } from '../models/lab.js'

export const reportsRouter = Router()

reportsRouter.get('/:labId/computers/condition', requireAuth, requireLabAccess, requireRole('SUPER_ADMIN', 'FACULTY'), async (request, response, next) => {
  try {
    const lab = await Lab.findOne({ labId: request.params.labId }).lean()
    if (!lab) return response.status(404).json({ error: { code: 'LAB_NOT_FOUND', message: 'Laboratory was not found.' } })

    const computers = await Computer.find({ labId: request.params.labId, active: true }).sort({ computerId: 1 }).lean()
    const summary = {
      total: computers.length,
      available: computers.filter(c => c.status === 'AVAILABLE').length,
      occupied: computers.filter(c => c.status === 'OCCUPIED').length,
      maintenance: computers.filter(c => c.status === 'MAINTENANCE').length,
      offline: computers.filter(c => c.status === 'OFFLINE').length,
      locked: computers.filter(c => c.status === 'LOCKED').length
    }

    const format = String(request.query.format ?? 'json')
    if (format === 'csv') {
      const header = 'computerId,name,status,lastHeartbeatAt,labId'
      const rows = computers.map(c => [c.computerId, c.name, c.status, c.lastHeartbeatAt?.toISOString() ?? '', c.labId].map(v => `"${String(v).replace(/"/g, '""')}"`).join(','))
      const csv = [header, ...rows].join('\n')
      response.setHeader('Content-Type', 'text/csv; charset=utf-8')
      response.setHeader('Content-Disposition', `attachment; filename="${lab.labId}-pc-condition.csv"`)
      return response.send(csv)
    }

    if (format === 'html') {
      const rows = computers.map(c => `<tr><td>${c.computerId}</td><td>${c.name}</td><td>${c.status}</td><td>${c.lastHeartbeatAt?.toISOString() ?? '-'}</td></tr>`).join('')
      const html = `<!doctype html><html><head><meta charset="utf-8"><title>${lab.name} PC Condition</title>
      <style>body{font-family:Arial,sans-serif;padding:24px;color:#10233f}h1{margin:0 0 8px}table{width:100%;border-collapse:collapse;margin-top:16px}th,td{border:1px solid #ccd8ea;padding:8px;text-align:left}th{background:#f2f6fc}</style></head>
      <body><h1>KARE ULM System - PC Condition Report</h1><p><strong>Lab:</strong> ${lab.name} (${lab.labId})</p><p><strong>Generated:</strong> ${new Date().toISOString()}</p>
      <p><strong>Summary:</strong> Total ${summary.total} | Available ${summary.available} | Occupied ${summary.occupied} | Maintenance ${summary.maintenance} | Offline ${summary.offline} | Locked ${summary.locked}</p>
      <table><thead><tr><th>Computer ID</th><th>Name</th><th>Status</th><th>Last Heartbeat</th></tr></thead><tbody>${rows}</tbody></table>
      <script>window.print()</script></body></html>`
      response.setHeader('Content-Type', 'text/html; charset=utf-8')
      return response.send(html)
    }

    return response.json({ lab: { labId: lab.labId, name: lab.name }, generatedAt: new Date().toISOString(), summary, computers })
  } catch (error) { return next(error) }
})
