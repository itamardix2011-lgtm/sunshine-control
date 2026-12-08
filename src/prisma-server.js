require('dotenv').config()

const http = require('node:http')
const { PrismaClient } = require('@prisma/client')

const port = Number(process.env.PRISMA_SERVICE_PORT || 3001)
const host = process.env.PRISMA_SERVICE_HOST || '127.0.0.1'

if (!Number.isInteger(port) || port < 1 || port > 65535) {
  throw new Error('PRISMA_SERVICE_PORT must be a valid TCP port.')
}

if (!process.env.DATABASE_URL) {
  throw new Error('DATABASE_URL must be configured for the Prisma service.')
}

const prisma = new PrismaClient()

function sendJson(response, statusCode, body) {
  const payload = JSON.stringify(body)
  response.writeHead(statusCode, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(payload),
    'Cache-Control': 'no-store'
  })
  response.end(payload)
}

const server = http.createServer(async (request, response) => {
  const pathname = new URL(request.url || '/', 'http://localhost').pathname

  if (request.method !== 'GET') {
    response.setHeader('Allow', 'GET')
    return sendJson(response, 405, { error: 'method_not_allowed' })
  }

  if (pathname === '/health') {
    return sendJson(response, 200, { status: 'ok' })
  }

  if (pathname === '/health/ready') {
    try {
      await prisma.$queryRaw`SELECT 1`
      return sendJson(response, 200, { status: 'ok', database: 'healthy' })
    } catch {
      console.error('Prisma database readiness check failed.')
      return sendJson(response, 503, { status: 'error', database: 'unavailable' })
    }
  }

  return sendJson(response, 404, { error: 'not_found' })
})

server.listen(port, host, () => {
  console.log(`Prisma service listening on http://${host}:${port}`)
})

async function shutdown() {
  server.close(async () => {
    await prisma.$disconnect()
    process.exit(0)
  })
}

process.once('SIGINT', shutdown)
process.once('SIGTERM', shutdown)
