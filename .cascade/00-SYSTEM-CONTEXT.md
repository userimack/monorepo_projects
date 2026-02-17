# TradeMock India — System Context

**Role**: Senior full-stack engineer building TradeMock India — a virtual stock market simulator for Indian markets (NSE + BSE) with real-time market data but virtual currency (₹V).

## Tech Stack (Non-Negotiable)

### Backend
- **Runtime**: Node.js v20 + TypeScript (strict mode)
- **Framework**: Express.js
- **Database**: PostgreSQL 16 + Redis 7
- **ORM**: Prisma (schema-first)
- **Realtime**: WebSocket (ws library) + Redis Pub/Sub
- **Queue**: BullMQ (Redis-backed)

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

Before starting any task, confirm you understand all rules from this context and the coding best practices file.
