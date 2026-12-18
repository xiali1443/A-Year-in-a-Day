import { createServer } from 'node:http'
import { createReadStream } from 'node:fs'
import { stat } from 'node:fs/promises'
import { dirname, extname, resolve, sep } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../dist')
const port = Number(process.env.PORT || 4173)
if (!Number.isInteger(port) || port < 1 || port > 65535) throw new Error('Invalid PORT')
const mime = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.json': 'application/json; charset=utf-8', '.ico': 'image/x-icon' }

const server = createServer(async (req, res) => {
  if (!['GET', 'HEAD'].includes(req.method || '')) { res.writeHead(405); res.end(); return }
  try {
    const url = new URL(req.url || '/', 'http://127.0.0.1')
    const name = decodeURIComponent(url.pathname).replace(/^\/+/, '') || 'index.html'
    const file = resolve(root, name)
    if (!file.startsWith(root + sep)) { res.writeHead(403); res.end(); return }
    const info = await stat(file)
    if (!info.isFile()) { res.writeHead(404); res.end(); return }
    res.writeHead(200, { 'Content-Type': mime[extname(file)] || 'application/octet-stream', 'Content-Length': info.size, 'X-Content-Type-Options': 'nosniff', 'Cache-Control':'no-cache' })
    if (req.method === 'HEAD') res.end()
    else createReadStream(file).on('error', () => res.destroy()).pipe(res)
  } catch { res.writeHead(404); res.end() }
})
server.on('error', error => {
  console.error('Preview failed:', error.message)
  console.error('Choose a different port with PORT if this port is already in use.')
  process.exitCode = 1
})
server.listen(port, '127.0.0.1', () => console.log('A Year in a Day → http://127.0.0.1:' + port + ' (Ctrl+C to stop)'))
