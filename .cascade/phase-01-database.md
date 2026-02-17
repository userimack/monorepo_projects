# Phase 1: Database Schema

**Prerequisites**: Read `00-SYSTEM-CONTEXT.md` and `01-CODING-RULES.md` first.

## Objective
Create complete Prisma schema with all models for TradeMock India.

## File Location
`prisma/schema.prisma`

## Models to Create

### User Model
```prisma
- id (cuid), email (unique), passwordHash, displayName
- mobileNumber?, mobileVerified bool default false
- tier: enum UserTier { FREE, STANDARD, PRO, INSTITUTION }
- tradingExperience: enum { BEGINNER, INTERMEDIATE, ADVANCED }
- riskProfile: enum { CONSERVATIVE, MODERATE, AGGRESSIVE }
- segmentsEnabled String[] — values: EQUITY_CASH, EQUITY_FNO, CURRENCY
- preferredExchange: enum { NSE, BSE, BOTH } default NSE
- emailVerified bool, emailVerificationToken?, tokenExpiry?
- refreshTokenHash?, refreshTokenExpiry?
- createdAt, updatedAt, lastLoginAt?
- isActive bool default true, isBanned bool default false
- accountResetCount Int default 0, lastResetAt?
```

### VmeLedger Model
```prisma
- id (cuid), userId (unique FK → User)
- availableCash Decimal(20,2)
- blockedForOrders Decimal(20,2) default 0
- marginUtilised Decimal(20,2) default 0
- premiumBlocked Decimal(20,2) default 0
- realisedPnl Decimal(20,2) default 0
- chargesDebited Decimal(20,2) default 0
- dividendCredit Decimal(20,2) default 0
- updatedAt
```

### VmeTransaction Model
```prisma
- id (cuid), userId (FK → User)
- type: enum VmeTxType { TRADE_DEBIT, TRADE_CREDIT, CHARGE_DEBIT, MARGIN_BLOCK, MARGIN_RELEASE, DIVIDEND, RESET, COMPETITION_INIT }
- amount Decimal(20,2), balanceBefore Decimal(20,2), balanceAfter Decimal(20,2)
- description String, referenceId String (orderId or tradeId)
- metadata Json
- createdAt
- @@index([userId, createdAt])
```

### Order Model
```prisma
- id (cuid), userId (FK), symbol, exchange: enum { NSE, BSE }
- segment: enum { EQUITY_CASH, EQUITY_FNO, CURRENCY }
- product: enum { CNC, MIS, NRML }
- orderType: enum { MARKET, LIMIT, SL, SL_M, IOC, GTC, GTD, AMO, CO, BO }
- side: enum { BUY, SELL }
- quantity Int, filledQuantity Int default 0
- price Decimal(12,2)? (null = market order)
- triggerPrice Decimal(12,2)? (SL orders)
- status: enum { PENDING, OPEN, PARTIALLY_FILLED, FILLED, CANCELLED, REJECTED }
- rejectionReason String?
- validityType: enum { DAY, GTC, GTD, IOC }
- validTillDate DateTime?
- blockedAmount Decimal(20,2) default 0
- averagePrice Decimal(12,2)?
- parentOrderId String? (BO/CO child orders)
- isAutoSquareoff bool default false
- competitionId String?
- createdAt, updatedAt, filledAt?
- @@index([userId, status, createdAt])
- @@index([symbol, status])
```

### Trade Model
```prisma
- id (cuid), orderId (FK → Order), userId (FK → User)
- symbol, exchange, segment, product
- side: enum { BUY, SELL }
- quantity Int, price Decimal(12,2)
- turnover Decimal(20,2)
- charges Json { brokerage, stt, exchangeCharge, gst, sebiCharge, stampDuty, total }
- netAmount Decimal(20,2)
- tradeDate DateTime, settledAt DateTime?
- competitionId String?
- @@index([userId, tradeDate])
- @@index([symbol, tradeDate])
```

### Position Model
```prisma
- id (cuid), userId (FK), symbol, exchange, segment, product
- side: enum { LONG, SHORT }
- quantity Int, averagePrice Decimal(12,2)
- lastPrice Decimal(12,2), pnl Decimal(20,2)
- charges Decimal(20,2)
- marginBlocked Decimal(20,2)
- isOpen bool default true
- openedAt DateTime, closedAt DateTime?, updatedAt
- competitionId String?
- @@index([userId, isOpen])
```

### Holding Model
```prisma
- id (cuid), userId (FK), symbol, exchange
- quantity Int, averagePrice Decimal(12,2)
- currentPrice Decimal(12,2)
- investedValue Decimal(20,2), currentValue Decimal(20,2)
- pnl Decimal(20,2), pnlPercent Decimal(8,4), dayPnl Decimal(20,2)
- isBtst bool default false
- firstBoughtAt DateTime, lastUpdatedAt DateTime
- @@index([userId])
```

### Watchlist & WatchlistSymbol Models
```prisma
Watchlist:
- id (cuid), userId (FK), name String
- isDefault bool default false, position Int
- createdAt
- symbols WatchlistSymbol[]

WatchlistSymbol:
- id (cuid), watchlistId (FK → Watchlist)
- symbol, exchange, segment
- position Int, addedAt DateTime
```

### PriceAlert Model
```prisma
- id (cuid), userId (FK)
- symbol, exchange
- alertType: enum { ABOVE, BELOW, PCT_UP, PCT_DOWN, W52_HIGH, W52_LOW }
- targetValue Decimal(12,2)
- isTriggered bool default false, triggeredAt DateTime?
- isActive bool default true
- channels String[] — values: IN_APP, EMAIL, PUSH
- createdAt
- @@index([symbol, isActive])
```

### F&O Models

#### FnoContract
```prisma
- id (cuid), symbol, exchange default NSE
- contractType: enum { FUTURE, CALL, PUT }
- underlyingSymbol, expiryDate DateTime
- strikePrice Decimal(10,2)? (null for futures)
- lotSize Int, tickSize Decimal(6,2)
- isActive bool default true, isBanned bool default false
- lastUpdatedAt DateTime
- @@unique([symbol, expiryDate, strikePrice, contractType])
- @@index([expiryDate, isActive])
```

#### FnoMarginRequirement
```prisma
- id (cuid), symbol, expiryDate DateTime
- spanMargin Decimal(20,2), exposureMargin Decimal(20,2)
- effectiveDate DateTime, source String
- @@index([symbol, effectiveDate])
```

### Competition Models

#### Competition
```prisma
- id (cuid), name, description
- createdByUserId (FK → User)
- startAt DateTime, endAt DateTime
- startingBalance Decimal(20,2)
- allowedSegments String[]
- maxParticipants Int?
- resultMetric: enum { PORTFOLIO_RETURN, ABSOLUTE_PNL, SHARPE_RATIO, WIN_RATE }
- isPublic bool default true
- status: enum { DRAFT, ACTIVE, ENDED }
- createdAt
```

#### CompetitionParticipant
```prisma
- id (cuid), competitionId (FK), userId (FK)
- startingBalance Decimal(20,2), currentBalance Decimal(20,2)
- rank Int?, returnPct Decimal(10,4) default 0
- joinedAt DateTime, lastUpdatedAt DateTime
- @@unique([competitionId, userId])
```

### AuditLog Model (Append-Only)
```prisma
- id (cuid), userId String
- action String, module String
- payload Json, ipAddress String?
- createdAt DateTime
- @@index([userId, createdAt])
- @@index([module, createdAt])
```

## Execution Steps

1. **Create schema file**: `prisma/schema.prisma`
2. **Run migration**: `npx prisma migrate dev --name init`
3. **Generate client**: `npx prisma generate`
4. **Create seed file**: `prisma/seed.ts` with:
   - 5 test users (one per tier)
   - NIFTY + BANKNIFTY F&O contracts (current + next weekly expiry)
   - Sample SPAN margin data
5. **Run seed**: `npx prisma db seed`
6. **Verify**: Check all migrations pass and TypeScript types generate

## Notes
- Use `@default(cuid())` for all id fields
- Use `@default(now())` for timestamp fields
- Add `@@map("table_name")` if you want custom table names
- All Decimal fields for money use `Decimal(20,2)`
- All Decimal fields for prices use `Decimal(12,2)`
