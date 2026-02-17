# TradeMock India — System Context

**Role**: Senior full-stack engineer building TradeMock India — a virtual stock market simulator for Indian markets (NSE + BSE) with real-time market data but virtual currency (₹V).

## Tech Stack (Non-Negotiable)

### Backend
- **Runtime**: Node.js v20 + TypeScript (strict mode)
- **Framework**: Fastify 4.x (high-performance, TypeScript-first)
- **Database**: PostgreSQL 16 (with TimescaleDB extension) + Redis 7
- **ORM**: Prisma (schema-first) + Raw SQL for performance-critical queries
- **Realtime**: Socket.IO 4.x + Redis Adapter
- **Queue**: BullMQ (Redis-backed)
- **Validation**: Zod + Fastify JSON Schema
- **Logging**: Pino (high-performance structured logging)

### Frontend
- **Framework**: Next.js 14 App Router + TypeScript
- **Styling**: Tailwind CSS
- **Charts**: TradingView Lightweight Charts (open source)

### Auth
- JWT access token (15min)
- Refresh token (30 days, httpOnly cookie)

### Monorepo
- **Tool**: Turborepo with pnpm workspaces

### Testing
- Jest + Supertest + Playwright

## Tech Stack Rationale

### Why Fastify over Express.js?
- **3x faster** (~45k req/s vs ~15k req/s) - critical for order processing
- Built-in schema validation (JSON Schema)
- Excellent TypeScript support
- Automatic async error handling
- Encapsulated plugin system

### Why Socket.IO over ws?
- Built-in room management (portfolio:userId, tick:SYMBOL)
- Automatic reconnection with exponential backoff
- Fallback to long-polling if WebSocket fails
- Redis adapter for horizontal scaling
- Essential reliability for production trading apps

### Why TimescaleDB Extension?
- 10-100x faster queries on time-series data (OHLCV, ticks)
- Automatic data partitioning by time
- Continuous aggregates for pre-computed metrics
- Minimal migration effort (PostgreSQL extension)

### Why Prisma + Raw SQL?
- Prisma for type-safe CRUD and migrations
- Raw SQL for complex queries (portfolio analytics, screener)
- Best of both worlds: safety + performance

## Project Structure

```
trademock-india/
├── apps/
│   ├── api/src/
│   │   ├── modules/
│   │   │   ├── vme/              # Virtual Money Engine
│   │   │   ├── market-data/      # Market data feeds
│   │   │   ├── trading/          # Order execution
│   │   │   ├── fno/              # Futures & Options
│   │   │   ├── portfolio/        # Portfolio management
│   │   │   ├── risk/             # Risk management
│   │   │   ├── screener/         # Stock screener
│   │   │   ├── news/             # News feeds
│   │   │   ├── alerts/           # Price alerts
│   │   │   ├── gamification/     # Badges & competitions
│   │   │   └── auth/             # Authentication
│   │   └── shared/
│   │       ├── prisma/
│   │       ├── redis/
│   │       ├── websocket/
│   │       └── middleware/
│   └── web/src/
│       ├── app/
│       ├── components/
│       │   ├── trading/
│       │   ├── charts/
│       │   ├── fno/
│       │   └── ui/
│       ├── hooks/
│       ├── stores/
│       └── lib/
├── packages/
│   ├── types/
│   └── charges/              # Charge calculator
├── prisma/
└── docker-compose.yml
```

## Confirm Understanding

Before starting any task, confirm you understand:
1. All rules from this context and the coding best practices file
2. Use **Fastify** for all API routes (not Express.js)
3. Use **Socket.IO** for all WebSocket connections (not ws)
4. Use **Prisma** for standard queries, **Raw SQL** for complex analytics
5. All financial calculations use **Decimal.js** for precision
