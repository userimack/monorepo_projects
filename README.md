# TradeMock India

A virtual stock market simulator for Indian markets (NSE + BSE) with real-time market data and virtual currency (₹V).

## 🚀 Quick Start

### Prerequisites
- Node.js v20+
- pnpm v10+
- Docker & Docker Compose

### Setup

1. **Clone and install dependencies**
```bash
pnpm install
```

2. **Start databases**
```bash
docker-compose up -d
```

3. **Setup environment variables**
```bash
cd apps/api
cp .env.example .env
# Edit .env with your configuration
```

4. **Run database migrations**
```bash
pnpm db:migrate
```

5. **Seed database**
```bash
pnpm db:seed
```

6. **Start development server**
```bash
pnpm dev
```

## 📁 Project Structure

```
trademock-india/
├── apps/
│   ├── api/          # Fastify backend
│   └── web/          # Next.js frontend (coming soon)
├── packages/
│   ├── types/        # Shared TypeScript types
│   └── charges/      # Charge calculator library
├── .cascade/         # Agent-friendly documentation
└── docker-compose.yml
```

## 🧪 Test Users

After seeding, you can login with:

| Email | Password | Tier | Starting Balance |
|-------|----------|------|------------------|
| free@test.com | Test@1234 | FREE | ₹V 5,00,000 |
| standard@test.com | Test@1234 | STANDARD | ₹V 20,00,000 |
| pro@test.com | Test@1234 | PRO | ₹V 1,00,00,000 |
| institution@test.com | Test@1234 | INSTITUTION | ₹V 5,00,00,000 |

## 📚 Documentation

See `.cascade/` directory for detailed phase-by-phase implementation guides.

- **Core References**: System context, coding rules, tier limits, charge rates
- **Phase Guides**: Step-by-step implementation for each module
- **Testing**: Integration and testing guidelines

## 🛠️ Tech Stack

- **Backend**: Fastify 4.x, TypeScript, Node.js v20
- **Database**: PostgreSQL 16 (TimescaleDB), Redis 7
- **ORM**: Prisma
- **Real-time**: Socket.IO + Redis Adapter
- **Queue**: BullMQ
- **Frontend**: Next.js 14 (coming soon)

## 📝 Available Scripts

```bash
pnpm dev              # Start all apps in dev mode
pnpm build            # Build all apps
pnpm test             # Run tests
pnpm db:migrate       # Run database migrations
pnpm db:seed          # Seed database
pnpm db:studio        # Open Prisma Studio
```

## 🔒 Security

- All passwords hashed with bcrypt
- JWT-based authentication
- Rate limiting enabled
- SQL injection protection via Prisma
- XSS protection via Fastify Helmet

## 📄 License

MIT
