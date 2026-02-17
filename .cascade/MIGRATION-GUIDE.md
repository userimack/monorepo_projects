# Migration Guide: Express.js → Fastify & ws → Socket.IO

This guide covers migrating from the original tech stack to the optimized stack.

## Overview of Changes

| Component | Before | After | Reason |
|-----------|--------|-------|--------|
| **Framework** | Express.js | Fastify 4.x | 3x performance, built-in validation |
| **WebSocket** | ws library | Socket.IO 4.x | Reliability, auto-reconnect, rooms |
| **Database** | PostgreSQL 16 | PostgreSQL 16 + TimescaleDB | Time-series optimization |
| **Validation** | Zod only | Zod + Fastify JSON Schema | Schema validation at route level |
| **Logging** | Custom | Pino | High-performance structured logging |

---

## Part 1: Fastify Migration

### Installation

```bash
pnpm add fastify @fastify/cors @fastify/cookie @fastify/rate-limit @fastify/helmet
pnpm add -D @types/node
```

### Basic Server Setup

**Before (Express.js)**:
```typescript
import express from 'express'
import cors from 'cors'
import cookieParser from 'cookie-parser'

const app = express()
app.use(cors())
app.use(express.json())
app.use(cookieParser())

app.listen(3001, () => {
  console.log('Server running on port 3001')
})
```

**After (Fastify)**:
```typescript
import Fastify from 'fastify'
import cors from '@fastify/cors'
import cookie from '@fastify/cookie'

const fastify = Fastify({
  logger: {
    level: 'info',
    transport: {
      target: 'pino-pretty',
      options: { colorize: true }
    }
  }
})

await fastify.register(cors, { origin: true, credentials: true })
await fastify.register(cookie)

await fastify.listen({ port: 3001, host: '0.0.0.0' })
fastify.log.info('Server running on port 3001')
```

### Route Migration

**Before (Express.js)**:
```typescript
app.post('/api/trading/orders', 
  authenticate,
  validateBody(orderSchema),
  async (req, res) => {
    try {
      const order = await OrderService.create(req.user.id, req.body)
      res.json({ success: true, data: order })
    } catch (error) {
      res.status(400).json({ success: false, error: error.message })
    }
  }
)
```

**After (Fastify)**:
```typescript
fastify.post('/api/trading/orders', {
  preHandler: [authenticate],
  schema: {
    body: {
      type: 'object',
      required: ['symbol', 'quantity', 'side'],
      properties: {
        symbol: { type: 'string' },
        quantity: { type: 'integer', minimum: 1 },
        side: { type: 'string', enum: ['BUY', 'SELL'] },
        orderType: { type: 'string', enum: ['MARKET', 'LIMIT', 'SL', 'SLM'] }
      }
    },
    response: {
      200: {
        type: 'object',
        properties: {
          success: { type: 'boolean' },
          data: { type: 'object' }
        }
      }
    }
  }
}, async (request, reply) => {
  const order = await OrderService.create(request.user.id, request.body)
  return { success: true, data: order }
})
```

### Middleware → Hooks

**Before (Express.js)**:
```typescript
const authenticate = async (req, res, next) => {
  try {
    const token = req.headers.authorization?.split(' ')[1]
    if (!token) throw new Error('No token')
    const decoded = jwt.verify(token, JWT_SECRET)
    req.user = await prisma.user.findUnique({ where: { id: decoded.userId } })
    next()
  } catch (error) {
    res.status(401).json({ error: 'Unauthorized' })
  }
}
```

**After (Fastify)**:
```typescript
const authenticate = async (request: FastifyRequest, reply: FastifyReply) => {
  try {
    const token = request.headers.authorization?.split(' ')[1]
    if (!token) throw new Error('No token')
    const decoded = jwt.verify(token, JWT_SECRET)
    request.user = await prisma.user.findUnique({ where: { id: decoded.userId } })
  } catch (error) {
    reply.code(401).send({ error: 'Unauthorized' })
  }
}
```

### Error Handling

**Fastify (Automatic)**:
```typescript
// Set global error handler
fastify.setErrorHandler((error, request, reply) => {
  request.log.error(error)
  
  if (error.validation) {
    return reply.code(400).send({
      success: false,
      error: 'Validation failed',
      details: error.validation
    })
  }
  
  if (error instanceof InsufficientFundsError) {
    return reply.code(400).send({
      success: false,
      error: error.message
    })
  }
  
  reply.code(500).send({
    success: false,
    error: 'Internal server error'
  })
})

// All async errors are caught automatically
fastify.post('/api/orders', async (request, reply) => {
  // No try-catch needed! Fastify handles it
  const order = await OrderService.create(request.body)
  return { success: true, data: order }
})
```

---

## Part 2: Socket.IO Migration

### Installation

```bash
pnpm add socket.io socket.io-client ioredis
pnpm add -D @types/socket.io
```

### Server Setup

**Before (ws)**:
```typescript
import { WebSocketServer } from 'ws'
import { createServer } from 'http'

const server = createServer(app)
const wss = new WebSocketServer({ server })

wss.on('connection', (ws, req) => {
  const userId = authenticateWs(req)
  
  ws.on('message', (data) => {
    const message = JSON.parse(data.toString())
    handleMessage(ws, userId, message)
  })
  
  ws.on('close', () => {
    cleanup(userId)
  })
})

server.listen(3001)
```

**After (Socket.IO)**:
```typescript
import { Server } from 'socket.io'
import { createAdapter } from '@socket.io/redis-adapter'
import { createClient } from 'redis'

const io = new Server(fastify.server, {
  cors: { origin: true, credentials: true },
  transports: ['websocket', 'polling']
})

// Redis adapter for scaling
const pubClient = createClient({ url: REDIS_URL })
const subClient = pubClient.duplicate()
await Promise.all([pubClient.connect(), subClient.connect()])
io.adapter(createAdapter(pubClient, subClient))

// Authentication middleware
io.use(async (socket, next) => {
  try {
    const token = socket.handshake.auth.token
    const decoded = jwt.verify(token, JWT_SECRET)
    socket.data.userId = decoded.userId
    next()
  } catch (error) {
    next(new Error('Authentication failed'))
  }
})

io.on('connection', (socket) => {
  const userId = socket.data.userId
  
  // Auto-join user's personal room
  socket.join(`portfolio:${userId}`)
  
  socket.on('subscribe', (data) => {
    const { rooms } = data
    rooms.forEach(room => socket.join(room))
    socket.emit('subscribed', { rooms })
  })
  
  socket.on('unsubscribe', (data) => {
    const { rooms } = data
    rooms.forEach(room => socket.leave(room))
  })
  
  socket.on('disconnect', () => {
    console.log(`User ${userId} disconnected`)
  })
})
```

### Broadcasting Updates

**Before (ws)**:
```typescript
// Broadcast to all clients subscribed to a symbol
function broadcastTick(symbol: string, tick: TickData) {
  wss.clients.forEach(client => {
    if (client.subscriptions?.includes(`tick:${symbol}`)) {
      client.send(JSON.stringify({ type: 'tick', data: tick }))
    }
  })
}
```

**After (Socket.IO)**:
```typescript
// Broadcast to room (much simpler!)
function broadcastTick(symbol: string, tick: TickData) {
  io.to(`tick:${symbol}`).emit('tick', tick)
}

// Broadcast to specific user
function notifyUser(userId: string, notification: Notification) {
  io.to(`portfolio:${userId}`).emit('notification', notification)
}

// Broadcast to multiple rooms
function broadcastPositionUpdate(userId: string, position: Position) {
  io.to(`portfolio:${userId}`).emit('position:update', position)
}
```

### Client Setup

**Before (ws)**:
```typescript
const ws = new WebSocket('ws://localhost:3001/ws?token=' + token)

ws.onopen = () => {
  ws.send(JSON.stringify({ type: 'subscribe', rooms: ['tick:RELIANCE'] }))
}

ws.onmessage = (event) => {
  const message = JSON.parse(event.data)
  handleMessage(message)
}

ws.onerror = () => {
  // Manual reconnection logic needed
}
```

**After (Socket.IO)**:
```typescript
import { io } from 'socket.io-client'

const socket = io('http://localhost:3001', {
  auth: { token },
  transports: ['websocket', 'polling'],
  reconnection: true,
  reconnectionDelay: 1000,
  reconnectionDelayMax: 5000,
  reconnectionAttempts: Infinity
})

socket.on('connect', () => {
  socket.emit('subscribe', { rooms: ['tick:RELIANCE'] })
})

socket.on('tick', (data) => {
  handleTick(data)
})

socket.on('disconnect', (reason) => {
  console.log('Disconnected:', reason)
  // Auto-reconnects automatically!
})

socket.on('connect_error', (error) => {
  console.error('Connection error:', error)
})
```

---

## Part 3: TimescaleDB Setup

### Installation

```sql
-- Connect to your PostgreSQL database
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- Convert existing tables to hypertables
SELECT create_hypertable('tick_data', 'timestamp', if_not_exists => TRUE);
SELECT create_hypertable('ohlcv_bars', 'timestamp', if_not_exists => TRUE);

-- Create continuous aggregates for common queries
CREATE MATERIALIZED VIEW ohlcv_1min
WITH (timescaledb.continuous) AS
SELECT
  time_bucket('1 minute', timestamp) AS bucket,
  symbol,
  first(ltp, timestamp) AS open,
  max(ltp) AS high,
  min(ltp) AS low,
  last(ltp, timestamp) AS close,
  sum(volume) AS volume
FROM tick_data
GROUP BY bucket, symbol;

-- Auto-refresh policy
SELECT add_continuous_aggregate_policy('ohlcv_1min',
  start_offset => INTERVAL '1 hour',
  end_offset => INTERVAL '1 minute',
  schedule_interval => INTERVAL '1 minute');
```

### Usage in Code

```typescript
// Query optimized time-series data
const ohlcv = await prisma.$queryRaw`
  SELECT * FROM ohlcv_1min
  WHERE symbol = ${symbol}
    AND bucket >= NOW() - INTERVAL '1 day'
  ORDER BY bucket ASC
`
```

---

## Part 4: Testing Changes

### Update Test Files

**Before (Express + Supertest)**:
```typescript
import request from 'supertest'
import app from '../app'

describe('POST /api/orders', () => {
  it('should create order', async () => {
    const response = await request(app)
      .post('/api/orders')
      .set('Authorization', `Bearer ${token}`)
      .send({ symbol: 'RELIANCE', quantity: 10 })
    
    expect(response.status).toBe(200)
  })
})
```

**After (Fastify)**:
```typescript
import { build } from '../app'

describe('POST /api/orders', () => {
  let app: FastifyInstance
  
  beforeAll(async () => {
    app = await build()
  })
  
  afterAll(async () => {
    await app.close()
  })
  
  it('should create order', async () => {
    const response = await app.inject({
      method: 'POST',
      url: '/api/orders',
      headers: { authorization: `Bearer ${token}` },
      payload: { symbol: 'RELIANCE', quantity: 10 }
    })
    
    expect(response.statusCode).toBe(200)
  })
})
```

---

## Checklist

### Phase 1: Fastify Migration
- [ ] Install Fastify and plugins
- [ ] Create new server setup
- [ ] Migrate all routes
- [ ] Convert middleware to hooks
- [ ] Update error handling
- [ ] Update tests
- [ ] Verify all endpoints work

### Phase 2: Socket.IO Migration
- [ ] Install Socket.IO
- [ ] Setup Redis adapter
- [ ] Migrate authentication
- [ ] Convert broadcast logic
- [ ] Update client code
- [ ] Test reconnection
- [ ] Verify room management

### Phase 3: TimescaleDB
- [ ] Install extension
- [ ] Convert tables to hypertables
- [ ] Create continuous aggregates
- [ ] Update queries
- [ ] Verify performance improvement

### Phase 4: Validation
- [ ] Run all unit tests
- [ ] Run integration tests
- [ ] Performance benchmarks
- [ ] Load testing
- [ ] Security audit
