# TradeMock India — AI Vibe Code Prompts
# Copy each block ONE AT A TIME into Cursor / Windsurf / Copilot

---

## ════════════════════════════════════════════════
## SYSTEM CONTEXT — PASTE FIRST IN EVERY SESSION
## ════════════════════════════════════════════════

You are a senior full-stack engineer building TradeMock India — a virtual stock market simulator for Indian markets (NSE + BSE) with real-time market data but virtual currency (₹V).

TECH STACK (non-negotiable):
- Backend: Node.js v20 + TypeScript (strict mode) + Express.js
- Database: PostgreSQL 16 + Redis 7
- ORM: Prisma (schema-first)
- Realtime: WebSocket (ws library) + Redis Pub/Sub
- Queue: BullMQ (Redis-backed)
- Frontend: Next.js 14 App Router + TypeScript + Tailwind CSS
- Charts: TradingView Lightweight Charts (open source)
- Auth: JWT access token (15min) + Refresh token (30 days, httpOnly cookie)
- Monorepo: Turborepo with pnpm workspaces
- Testing: Jest + Supertest + Playwright

ABSOLUTE RULES — never break these:
1. VME (Virtual Money Engine) is the ONLY module allowed to touch user balances. No other service may UPDATE vme_ledger directly. All money operations call VME service functions.
2. All market prices come from real data feeds. NEVER generate, interpolate, or fake prices.
3. All charges (STT, brokerage, GST, stamp duty) use the ChargeCalculator service. Never hardcode rates inline.
4. Every database write involving money uses prisma.$transaction(). No partial writes.
5. TypeScript strict mode ON. No 'any' types. No ts-ignore.
6. Every API endpoint validates request body with Zod.
7. Every financial operation is logged to the audit_log table.

FOLDER STRUCTURE:
trademock-india/
├── apps/
│   ├── api/src/
│   │   ├── modules/
│   │   │   ├── vme/
│   │   │   ├── market-data/
│   │   │   ├── trading/
│   │   │   ├── fno/
│   │   │   ├── portfolio/
│   │   │   ├── risk/
│   │   │   ├── screener/
│   │   │   ├── news/
│   │   │   ├── alerts/
│   │   │   ├── gamification/
│   │   │   └── auth/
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
│   └── charges/
├── prisma/
└── docker-compose.yml

Confirm you understand all rules before starting any task.

---

## ════════════════════════════════════════════════
## PHASE 1 — DATABASE SCHEMA
## ════════════════════════════════════════════════

Using the system context already confirmed, build the complete Prisma schema. Create file: prisma/schema.prisma

Include ALL these models with exact field types:

MODEL: User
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

MODEL: VmeLedger
- id (cuid), userId (unique FK → User)
- availableCash Decimal(20,2)
- blockedForOrders Decimal(20,2) default 0
- marginUtilised Decimal(20,2) default 0
- premiumBlocked Decimal(20,2) default 0
- realisedPnl Decimal(20,2) default 0
- chargesDebited Decimal(20,2) default 0
- dividendCredit Decimal(20,2) default 0
- updatedAt

MODEL: VmeTransaction
- id (cuid), userId (FK → User)
- type: enum VmeTxType { TRADE_DEBIT, TRADE_CREDIT, CHARGE_DEBIT, MARGIN_BLOCK, MARGIN_RELEASE, DIVIDEND, RESET, COMPETITION_INIT }
- amount Decimal(20,2), balanceBefore Decimal(20,2), balanceAfter Decimal(20,2)
- description String, referenceId String (orderId or tradeId)
- metadata Json
- createdAt
- @@index([userId, createdAt])

MODEL: Order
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

MODEL: Trade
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

MODEL: Position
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

MODEL: Holding
- id (cuid), userId (FK), symbol, exchange
- quantity Int, averagePrice Decimal(12,2)
- currentPrice Decimal(12,2)
- investedValue Decimal(20,2), currentValue Decimal(20,2)
- pnl Decimal(20,2), pnlPercent Decimal(8,4), dayPnl Decimal(20,2)
- isBtst bool default false
- firstBoughtAt DateTime, lastUpdatedAt DateTime
- @@index([userId])

MODEL: Watchlist
- id (cuid), userId (FK), name String
- isDefault bool default false, position Int
- createdAt
- symbols WatchlistSymbol[]

MODEL: WatchlistSymbol
- id (cuid), watchlistId (FK → Watchlist)
- symbol, exchange, segment
- position Int, addedAt DateTime

MODEL: PriceAlert
- id (cuid), userId (FK)
- symbol, exchange
- alertType: enum { ABOVE, BELOW, PCT_UP, PCT_DOWN, W52_HIGH, W52_LOW }
- targetValue Decimal(12,2)
- isTriggered bool default false, triggeredAt DateTime?
- isActive bool default true
- channels String[] — values: IN_APP, EMAIL, PUSH
- createdAt
- @@index([symbol, isActive])

MODEL: FnoContract
- id (cuid), symbol, exchange default NSE
- contractType: enum { FUTURE, CALL, PUT }
- underlyingSymbol, expiryDate DateTime
- strikePrice Decimal(10,2)? (null for futures)
- lotSize Int, tickSize Decimal(6,2)
- isActive bool default true, isBanned bool default false
- lastUpdatedAt DateTime
- @@unique([symbol, expiryDate, strikePrice, contractType])
- @@index([expiryDate, isActive])

MODEL: FnoMarginRequirement
- id (cuid), symbol, expiryDate DateTime
- spanMargin Decimal(20,2), exposureMargin Decimal(20,2)
- effectiveDate DateTime, source String
- @@index([symbol, effectiveDate])

MODEL: Competition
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

MODEL: CompetitionParticipant
- id (cuid), competitionId (FK), userId (FK)
- startingBalance Decimal(20,2), currentBalance Decimal(20,2)
- rank Int?, returnPct Decimal(10,4) default 0
- joinedAt DateTime, lastUpdatedAt DateTime
- @@unique([competitionId, userId])

MODEL: AuditLog (append-only, NO updatedAt)
- id (cuid), userId String
- action String, module String
- payload Json, ipAddress String?
- createdAt DateTime
- @@index([userId, createdAt])
- @@index([module, createdAt])

After creating schema:
1. Run: npx prisma migrate dev --name init
2. Run: npx prisma generate
3. Create prisma/seed.ts with 5 test users (one per tier), NIFTY + BANKNIFTY F&O contracts for current and next weekly expiry, sample SPAN margin data
4. Run: npx prisma db seed
5. Confirm all migrations pass and TypeScript types generate correctly

---

## ════════════════════════════════════════════════
## PHASE 2 — VIRTUAL MONEY ENGINE (VME)
## ════════════════════════════════════════════════

Build the VME module at: apps/api/src/modules/vme/
Also build the ChargeCalculator at: packages/charges/src/

FILE 1: packages/charges/src/charge-calculator.ts

Export a class ChargeCalculator with these methods. All inputs/outputs use Decimal.js. All rates are exact:

calculateEquityMIS(turnover: Decimal, side: 'BUY' | 'SELL', exchange: 'NSE' | 'BSE'): ChargeBreakdown
  brokerage = min(20, turnover * 0.0003)
  stt = side === 'SELL' ? turnover * 0.00025 : 0
  exchangeCharge = exchange === 'NSE' ? turnover * 0.0000297 : turnover * 0.0000375
  gst = (brokerage + exchangeCharge) * 0.18
  sebiCharge = turnover * 0.000001
  stampDuty = side === 'BUY' ? turnover * 0.00003 : 0
  total = sum of all above

calculateEquityCNC(turnover: Decimal, side: 'BUY' | 'SELL', exchange: 'NSE' | 'BSE'): ChargeBreakdown
  brokerage = 0
  stt = turnover * 0.001  (BOTH sides)
  exchangeCharge = exchange === 'NSE' ? turnover * 0.0000297 : turnover * 0.0000375
  gst = exchangeCharge * 0.18  (no brokerage since it's zero)
  sebiCharge = turnover * 0.000001
  stampDuty = side === 'BUY' ? turnover * 0.00015 : 0
  total = sum of all above

calculateFutures(turnover: Decimal, side: 'BUY' | 'SELL'): ChargeBreakdown
  brokerage = 20
  stt = side === 'SELL' ? turnover * 0.0002 : 0
  exchangeCharge = turnover * 0.000019
  gst = (brokerage + exchangeCharge) * 0.18
  sebiCharge = turnover * 0.000001
  stampDuty = side === 'BUY' ? turnover * 0.00002 : 0
  total = sum of all above

calculateOptionsBuy(premium: Decimal): ChargeBreakdown
  brokerage = 20
  stt = 0  (no STT on option buy)
  exchangeCharge = premium * 0.00053
  gst = (brokerage + exchangeCharge) * 0.18
  sebiCharge = premium * 0.000001
  stampDuty = premium * 0.00003
  total = sum of all above

calculateOptionsSell(premium: Decimal): ChargeBreakdown
  brokerage = 20
  stt = premium * 0.0005
  exchangeCharge = premium * 0.00053
  gst = (brokerage + exchangeCharge) * 0.18
  sebiCharge = premium * 0.000001
  stampDuty = 0
  total = sum of all above

calculateITMExerciseSTT(strikePrice: Decimal, lotSize: number, lots: number): Decimal
  CRITICAL RULE: STT = strikePrice * lotSize * lots * 0.00125
  NOTE: This is on CONTRACT VALUE (strike * lots), NOT on premium. This is the rule that surprises most traders.

Export interface ChargeBreakdown { brokerage, stt, exchangeCharge, gst, sebiCharge, stampDuty, total — all Decimal }

Write unit tests verifying:
- CNC buy 100 shares at ₹2800: STT = ₹280, stamp = ₹42, total ≈ ₹332
- ITM exercise NIFTY 22000 CE, 1 lot (50): STT = 22000 * 50 * 0.00125 = ₹1375

---

FILE 2: apps/api/src/modules/vme/vme.errors.ts

export class InsufficientFundsError extends Error {
  constructor(public available: Decimal, public required: Decimal) {
    super(`Insufficient funds. Available: ₹V${available.toFixed(2)}, Required: ₹V${required.toFixed(2)}`)
    this.name = 'InsufficientFundsError'
  }
}
export class InsufficientMarginError extends Error { same pattern }
export class VmeLedgerNotFoundError extends Error { same pattern }
export class AccountFrozenError extends Error { same pattern }

---

FILE 3: apps/api/src/modules/vme/vme.service.ts

class VmeService — implement ALL these methods. Every method MUST:
a) Use prisma.$transaction() for all DB writes
b) Write a VmeTransaction record
c) Write an AuditLog record
d) Never allow availableCash to go below 0 (throw InsufficientFundsError)

async blockFunds(input: { userId, amount, orderId, description }): Promise<void>
  Check availableCash >= amount → throw InsufficientFundsError if not
  Deduct from availableCash, add to blockedForOrders
  Create VmeTransaction type=MARGIN_BLOCK

async releaseFunds(userId: string, orderId: string): Promise<void>
  Find original block amount from VmeTransaction where referenceId=orderId and type=MARGIN_BLOCK
  Move that amount back from blockedForOrders to availableCash
  Create VmeTransaction type=MARGIN_RELEASE

async blockMargin(input: { userId, spanMargin, exposureMargin, orderId, symbol }): Promise<void>
  Total margin = spanMargin + exposureMargin
  Check availableCash >= total → throw InsufficientMarginError if not
  Deduct from availableCash, add to marginUtilised

async releaseMargin(userId: string, orderId: string): Promise<void>
  Reverse the marginUtilised, return to availableCash

async settleTrade(input: SettleTradeInput): Promise<void>
  For CNC BUY: funds were already blocked → move from blockedForOrders to chargesDebited (for charges portion)
  For CNC SELL: credit (quantity * sellPrice) to availableCash, debit charges
  For MIS/NRML close: calculate net P&L, credit or debit to availableCash, debit charges
  Always: add charges amount to chargesDebited total, update realisedPnl

async settleExpiry(input: { userId, symbol, contractType, strikePrice, fsp, quantity, lotSize, side }): Promise<void>
  Futures: pnl = (fsp - avgPrice) * quantity * lotSize for LONG; reverse for SHORT
  Options LONG ITM: intrinsic = (fsp - strikePrice) * quantity * lotSize for CE; reverse for PE
    Apply ITM exercise STT via ChargeCalculator.calculateITMExerciseSTT()
    Net credit = intrinsic - stt
  Options LONG OTM: pnl = 0 (expires worthless, premium already paid)
  Options SHORT: debit intrinsic value to the writer
  Call VME internally, create settlement transaction

async creditDividend(userId, symbol, dividendPerShare, quantity): Promise<void>
  Credit = dividendPerShare * quantity to availableCash and dividendCredit
  Create VmeTransaction type=DIVIDEND

async getBalance(userId): Promise<VmeBalanceSummary>
  Return all ledger fields plus totalPortfolioValue (availableCash + marketValueOfHoldings + unrealisedPnL from positions)

async getTransactions(userId, page, limit, filter?): Promise<PaginatedResult<VmeTransaction>>

async resetAccount(userId): Promise<void>
  STEP 1: Check reset frequency limit (FREE: 30 days, STANDARD: 7 days, PRO: anytime)
  STEP 2: Get starting balance from user tier (FREE=500000, STANDARD=2000000, PRO=10000000)
  STEP 3: Set ALL ledger fields to 0 except availableCash = startingBalance
  STEP 4: Increment user.accountResetCount, set lastResetAt = now
  STEP 5: Create VmeTransaction type=RESET with metadata showing previous balance
  STEP 6: Log in AuditLog

---

FILE 4: apps/api/src/modules/vme/vme.routes.ts (internal routes, auth-protected)

GET  /api/vme/balance          → getBalance
GET  /api/vme/transactions     → getTransactions (paginated)
POST /api/vme/reset            → resetAccount (rate-limited)

---

## ════════════════════════════════════════════════
## PHASE 3 — MARKET DATA SERVICE
## ════════════════════════════════════════════════

Build: apps/api/src/modules/market-data/
Build: apps/api/src/shared/websocket/

FILE 1: market-data.types.ts

interface TickData {
  symbol: string
  exchange: 'NSE' | 'BSE'
  ltp: number
  open: number; high: number; low: number; close: number
  change: number; changePct: number
  volume: number; oi?: number; oiChange?: number
  bidPrice: number; askPrice: number; bidQty: number; askQty: number
  timestamp: number  // Unix ms from exchange
}

interface MarketDepth {
  symbol: string
  bids: Array<{ price: number; quantity: number; orders: number }>
  asks: Array<{ price: number; quantity: number; orders: number }>
  timestamp: number
}

interface OHLCVBar {
  symbol: string; exchange: string; timestamp: number
  open: number; high: number; low: number; close: number
  volume: number; oi?: number
}

type Timeframe = '1m'|'3m'|'5m'|'10m'|'15m'|'30m'|'1h'|'2h'|'4h'|'1d'|'1w'|'1mo'

---

FILE 2: market-data-vendor.adapter.ts

Abstract class MarketDataVendorAdapter:
  abstract connect(): Promise<void>
  abstract subscribe(symbols: string[]): void
  abstract unsubscribe(symbols: string[]): void
  abstract onTick(cb: (tick: TickData) => void): void
  abstract onDepth(cb: (depth: MarketDepth) => void): void
  abstract onIndexUpdate(cb: (index: IndexData) => void): void
  abstract isConnected(): boolean
  abstract getSnapshot(symbol: string): Promise<TickData>
  abstract getHistoricalOHLCV(symbol, exchange, tf, from, to): Promise<OHLCVBar[]>

Implement class MockMarketDataAdapter extends MarketDataVendorAdapter:
  Replays tick data from a JSON fixture file at apps/api/src/fixtures/mock-ticks.json
  Emits ticks every 1 second using setInterval
  For subscribe(): start emitting ticks for that symbol
  Include fixture data for: RELIANCE, NIFTY 50 index, NIFTY22400CE (one options contract)

Implement class UpstoxMarketDataAdapter extends MarketDataVendorAdapter:
  Use Upstox WebSocket Market Data API v3
  Auth token from env: UPSTOX_ACCESS_TOKEN
  On disconnect: exponential backoff reconnect (1s → 2s → 4s → max 30s)
  After 5 failed reconnects: emit 'feed_interrupted' event → set system status

---

FILE 3: market-data.service.ts

class MarketDataService:
  On each tick received:
    1. Store in Redis: SET tick:{EXCHANGE}:{symbol} JSON.stringify(tick) EX 60
    2. Publish to Redis: PUBLISH market:ticks:{symbol} JSON.stringify(tick)
    3. Pass to order trigger checker (SL orders)
    4. Pass to price alert checker

  async getLTP(symbol, exchange): Promise<number>
    Try Redis GET tick:{exchange}:{symbol} → parse → return ltp
    If not found or > 5s old: call vendor.getSnapshot()

  async getMarketDepth(symbol): Promise<MarketDepth>
  async getOHLCV(symbol, exchange, tf, from, to): Promise<OHLCVBar[]>
  async getAllIndices(): Promise<IndexData[]>
  async getCircuitLimits(symbol): Promise<{ upper: number; lower: number }>
  isMarketOpen(): boolean
  getCurrentSession(): 'PRE_OPEN'|'NORMAL'|'CLOSING'|'POST_MARKET'|'CLOSED'

---

FILE 4: websocket/websocket.manager.ts

class WebSocketManager:
  Maintain: Map<string, Set<WebSocket>> (room → set of clients)
  Maintain: Map<WebSocket, { userId, rooms: Set<string> }>

  handleConnection(ws: WebSocket, userId: string): void
  handleMessage(ws: WebSocket, message: string): void
    Parse JSON: { type: 'subscribe'|'unsubscribe', rooms: string[] }
    Valid room formats: 'tick:RELIANCE', 'depth:NIFTY', 'index', 'portfolio:{userId}', 'orders:{userId}', 'alerts:{userId}'
    Security: portfolio:{X} and orders:{X} and alerts:{X} — verify X === authenticated userId
  subscribe(ws, rooms): void
  unsubscribe(ws, rooms): void
  broadcast(room, data): void → JSON.stringify and send to all clients in room
  broadcastToUser(userId, data): void → send to all ws connections of that user
  handleDisconnect(ws): void → cleanup all rooms

  Redis subscriber setup:
    PSUBSCRIBE market:ticks:*
    On message: extract symbol, broadcast(tick:{symbol}, tick)
    PSUBSCRIBE market:depth:*
    On message: broadcast(depth:{symbol}, depth)
    SUBSCRIBE market:indices
    On message: broadcast('index', indices)

---

REST ENDPOINTS: market-data.routes.ts

GET /api/market/quote/:symbol?exchange=NSE
GET /api/market/depth/:symbol?exchange=NSE
GET /api/market/ohlcv/:symbol?exchange=NSE&tf=1d&from=2024-01-01&to=2024-12-31
GET /api/market/indices
GET /api/market/search?q=relian&limit=10  (fuzzy symbol + company name search)
GET /api/market/circuit/:symbol
GET /api/market/status
GET /api/market/holidays

WebSocket endpoint: /ws (upgrade from HTTP, require Bearer token in query param: /ws?token=xxx)

---

## ════════════════════════════════════════════════
## PHASE 4 — TRADING ENGINE
## ════════════════════════════════════════════════

Build: apps/api/src/modules/trading/

FILE 1: order-validator.service.ts

class OrderValidatorService — validate() runs ALL checks in sequence, stops at first failure:

CHECK 1 — Market Status:
  Call MarketDataService.getCurrentSession()
  If session is POST_MARKET or CLOSED:
    If order.orderType === 'AMO': allow it (queued for next open)
    Else: reject "Market is closed. Use AMO for after-hours orders."
  If session is PRE_OPEN: only LIMIT orders allowed, reject MARKET orders

CHECK 2 — Symbol validity:
  Check symbol exists in a symbols master list (Redis cache, refreshed daily from NSE)
  If F&O order: check FnoContract exists and isActive=true
  If F&O: check isBanned=false (F&O ban period), if banned: reject "Stock in F&O ban period. Only position reduction allowed."

CHECK 3 — Circuit limits:
  Fetch circuit limits for symbol
  For LIMIT orders: price must be between lowerCircuit and upperCircuit
  For BUY MARKET orders when stock is at upper circuit: warn but allow (seller simulation)
  For SELL MARKET orders when stock is at lower circuit: warn but allow

CHECK 4 — Quantity:
  quantity must be > 0 and integer
  For F&O: quantity must be in multiples of lotSize
  Max order value by tier: FREE=500000, STANDARD=5000000, PRO=50000000
  Check: quantity * (price or LTP) <= maxOrderValue

CHECK 5 — Product type:
  User must have segment enabled for the product
  FREE tier: reject any EQUITY_FNO order
  SELL + CNC without holding: reject "You don't own this stock. Use MIS for intraday short selling."
  SHORT + CNC: reject "Short selling not allowed in CNC. Switch to MIS."
  Check tier-based F&O lot limits: STANDARD max 1 lot/order, PRO max 10 lots/order

CHECK 6 — Funds/Margin:
  For CNC BUY:
    required = quantity * (order.price ?? currentLTP)
    Check VmeLedger.availableCash >= required
  For MIS BUY:
    leverage = getLeverageForStock(symbol)  (LARGE_CAP=5x, MID_CAP=3x, SMALL_CAP=2x)
    required = (quantity * LTP) / leverage
    Check availableCash >= required
  For NRML F&O:
    required = await RiskEngine.calculateMarginRequired(symbol, quantity, side, contractType)
    Check availableCash >= required.total
  For Option BUY:
    required = quantity * lotSize * currentPremium
    Check availableCash >= required

---

FILE 2: order-execution.service.ts

class OrderExecutionService:

async executeFill(order: Order, fillPrice: number, fillQty: number): Promise<Trade>
  This is the SINGLE function that converts an order into a trade.
  Steps:
  1. Calculate turnover = fillPrice * fillQty
  2. Calculate charges based on segment + product + side using ChargeCalculator
  3. Create Trade record in DB (within transaction)
  4. Call VmeService.settleTrade() (within same transaction)
  5. Update order: filledQuantity += fillQty, averagePrice = weighted average
  6. If filledQuantity === quantity: set status=FILLED, filledAt=now
  7. If filledQuantity < quantity: set status=PARTIALLY_FILLED
  8. Call PositionManagerService.updatePosition(trade) or updateHolding(trade)
  9. Broadcast via WebSocket: { type: 'order_update', order } to orders:{userId}
  10. Return the Trade object

async processMarketOrder(order: Order): Promise<void>
  ltp = await MarketDataService.getLTP(order.symbol, order.exchange)
  await this.executeFill(order, ltp, order.quantity - order.filledQuantity)

async checkLimitOrder(order: Order, currentPrice: number): Promise<void>
  BUY LIMIT: if currentPrice <= order.price → fill at order.price (price improvement to currentPrice if better)
  SELL LIMIT: if currentPrice >= order.price → fill at order.price
  On match: await this.executeFill(order, fillPrice, unfilled qty)

async checkSLOrder(order: Order, currentPrice: number): Promise<void>
  SL-M: if (BUY and currentPrice >= triggerPrice) or (SELL and currentPrice <= triggerPrice)
    → convert to market order → await this.processMarketOrder(order)
  SL: same trigger check → convert to limit order at order.price → await this.checkLimitOrder()

async autoSquareoffMIS(): Promise<void>
  Called by BullMQ cron at 3:15 PM IST every weekday
  Query: all open Positions where product=MIS and isOpen=true
  For each position:
    side = position.side === LONG ? SELL : BUY
    Create a new Order with: isAutoSquareoff=true, orderType=MARKET, product=MIS
    Process immediately via processMarketOrder()
    Send WebSocket notification: "Your MIS position in {symbol} was auto squared off at ₹{price}"

async cancelOrder(orderId, userId): Promise<void>
  Fetch order, verify userId matches
  If status not in [OPEN, PENDING, PARTIALLY_FILLED]: throw "Cannot cancel order in current status"
  await VmeService.releaseFunds(userId, orderId)
  Update order status = CANCELLED

---

FILE 3: position-manager.service.ts

class PositionManagerService:

async updatePosition(trade: Trade): Promise<void>
  For MIS and NRML trades:
  Find existing open position for same userId+symbol+product
  If no existing position: create new Position (side=LONG for BUY, SHORT for SELL)
  If existing LONG position and new BUY: increase quantity, recalculate averagePrice
    new averagePrice = (existingQty * existingAvg + fillQty * fillPrice) / newTotalQty
  If existing LONG position and new SELL (square-off):
    Reduce quantity. If quantity reaches 0: mark isOpen=false, closedAt=now
    If sell quantity > existing quantity (reversal): close existing fully, open new SHORT position

async updateHolding(trade: Trade): Promise<void>
  For CNC trades:
  BUY: find existing Holding for userId+symbol or create new one
    Update quantity and recalculate averagePrice (same formula as above)
    Mark isBtst=true if purchased today (for delivery settlement info)
  SELL: reduce holding quantity, if reaches 0 delete the holding
    Calculate realised P&L = (sellPrice - avgBuyPrice) * sellQty

async refreshAllPositionPnL(userId: string): Promise<void>
  For each open position: fetch LTP → calculate unrealisedPnl = (ltp - avgPrice) * qty for LONG
  Update Position.lastPrice and Position.pnl
  Update Holding.currentPrice, currentValue, pnl, pnlPercent for each holding
  Broadcast via WebSocket to portfolio:{userId}

---

REST ENDPOINTS: trading.routes.ts (all require authentication)

POST   /api/trading/orders              → place order (full Zod validation)
GET    /api/trading/orders              → list orders (query: status, symbol, segment, date, page, limit)
GET    /api/trading/orders/:id          → get single order
DELETE /api/trading/orders/:id          → cancel order
GET    /api/trading/positions           → all open positions
GET    /api/trading/holdings            → all CNC holdings
POST   /api/trading/positions/:id/exit  → square off entire position
POST   /api/trading/convert             → convert MIS to CNC (body: orderId)

BULLMQ JOBS:
'mis-squareoff' → cron '15 9 * * 1-5' + '15 15 * * 1-5' IST (pre-open + MIS close)
'eod-mtm' → cron '0 16 * * 1-5' IST (end-of-day MTM settlement for futures)
'position-pnl-refresh' → repeat every 5000ms (only for users with active WebSocket connections)
'cancel-expired-orders' → cron '0 9 * * 1-5' IST (cancel GTC orders past validTillDate)

---

## ════════════════════════════════════════════════
## PHASE 5 — F&O ENGINE
## ════════════════════════════════════════════════

Build: apps/api/src/modules/fno/

FILE 1: greeks-calculator.service.ts

Implement Black-Scholes for European options (Indian equity options are European style):

private normalCDF(x: number): number
  Use Abramowitz & Stegun approximation for speed
  const a = [0.319381530, -0.356563782, 1.781477937, -1.821255978, 1.330274429]
  Implement the standard approximation formula

private normalPDF(x: number): number
  return (1/Math.sqrt(2*Math.PI)) * Math.exp(-0.5 * x * x)

calculateGreeks(input: GreeksInput): GreeksOutput
  Where GreeksInput = { underlyingPrice, strikePrice, timeToExpiry (years), riskFreeRate, iv, optionType }
  
  d1 = (ln(S/K) + (r + σ²/2) * T) / (σ * √T)
  d2 = d1 - σ * √T

  For CALL:
    delta = N(d1)
    theoreticalPrice = S * N(d1) - K * e^(-rT) * N(d2)
    theta = (-(S * N'(d1) * σ) / (2 * √T) - r * K * e^(-rT) * N(d2)) / 365

  For PUT:
    delta = N(d1) - 1
    theoreticalPrice = K * e^(-rT) * N(-d2) - S * N(-d1)
    theta = (-(S * N'(d1) * σ) / (2 * √T) + r * K * e^(-rT) * N(-d2)) / 365

  For both:
    gamma = N'(d1) / (S * σ * √T)
    vega = S * N'(d1) * √T / 100  (divided by 100 = per 1% IV move)

calculateIV(marketPrice, underlyingPrice, strikePrice, timeToExpiry, riskFreeRate, optionType): number
  Newton-Raphson iteration:
    initialGuess = 0.2
    maxIterations = 100
    tolerance = 0.0001
    Each iteration: iv = iv - (BSPrice(iv) - marketPrice) / vega(iv)
    If vega is near zero: return NaN
    Clamp result between 0.01 and 20.0 (1% to 2000% IV)

---

FILE 2: span-margin.service.ts

class SpanMarginService:

async getMarginForOrder(symbol, quantity, side, product): Promise<MarginResult>
  Fetch latest FnoMarginRequirement for symbol from DB
  If NRML: return full span + exposure
  If MIS: return span * 0.5 + exposure * 0.5 (50% of NRML)
  Return: { span, exposure, total, perLot }

async getPortfolioMarginSummary(userId): Promise<MarginSummary>
  Sum all marginBlocked from open positions for this user
  Compare against VmeLedger.marginUtilised
  Calculate usage percentage
  Return: { totalRequired, utilized, available, usagePct, status }

checkMarginStatus(usagePct: number): MarginStatus
  usagePct < 75: return 'OK'
  75 <= usagePct < 90: return 'WARNING'
  90 <= usagePct < 100: return 'MARGIN_CALL'
  usagePct >= 100: return 'FORCE_SQUAREOFF'

async monitorAllActiveUsers(): Promise<void>
  Called by BullMQ every 60 seconds during market hours
  For each user with open F&O positions:
    summary = await getPortfolioMarginSummary(userId)
    prevStatus = await Redis.get(margin:status:{userId})
    if summary.status !== prevStatus:
      await Redis.set(margin:status:{userId}, summary.status)
      Send notification based on new status
      if status === FORCE_SQUAREOFF:
        Find position with highest unrealised loss (most negative pnl)
        Create auto square-off market order for that position
        Execute immediately
        Log to AuditLog with reason='MARGIN_FORCE_SQUAREOFF'

---

FILE 3: options-chain.service.ts

class OptionsChainService:

async getChain(underlying, expiryDate): Promise<OptionsChainRow[]>
  1. Fetch all FnoContract records for underlying+expiry (both CE and PE)
  2. Get current underlying price from MarketDataService
  3. Calculate timeToExpiry = (expiryDate - now) / (365 * 24 * 3600 * 1000)
  4. For each strike:
     - Get call LTP, OI, volume from Redis (tick data for that contract symbol)
     - Get put LTP, OI, volume from Redis
     - Calculate callIV using calculateIV()
     - Calculate putIV using calculateIV()
     - Calculate all Greeks for call and put
     - isATM = Math.abs(strike - underlyingPrice) is minimum across all strikes
  5. Sort by strikePrice ascending
  6. Return array of OptionsChainRow

async getAvailableExpiries(underlying): Promise<ExpiryInfo[]>
  Query distinct expiryDate from FnoContract where underlyingSymbol=underlying and isActive=true
  For each: determine if WEEKLY or MONTHLY, calculate DTE (days to expiry)
  Sort by date ascending

async getPCR(underlying, expiryDate): Promise<{ byOI: number; byVolume: number }>
  totalPutOI = sum of oi for all PUT contracts
  totalCallOI = sum of oi for all CALL contracts
  Return { byOI: totalPutOI/totalCallOI, byVolume: totalPutVol/totalCallVol }

async getMaxPain(underlying, expiryDate): Promise<number>
  For each possible settlement price S (every strike price):
    totalWriterPayout = 0
    For each call contract: if S > strikePrice: totalWriterPayout += (S - strikePrice) * callOI * lotSize
    For each put contract: if S < strikePrice: totalWriterPayout += (strikePrice - S) * putOI * lotSize
  MaxPain = strike where totalWriterPayout is MINIMUM
  Return that strikePrice

---

FILE 4: expiry-settlement.service.ts

async settleExpiringContracts(expiryDate: Date): Promise<void>
  Called by BullMQ cron at 3:30 PM on expiry days (every Thursday, or Wednesday if Thursday is holiday)
  
  STEP 1: Get all open NRML positions where symbol contains the expiryDate's contracts
  STEP 2: For each underlying, get FSP (Final Settlement Price) = closing LTP at 3:30 PM
  
  STEP 3: Settle FUTURES positions:
    LONG: pnl = (fsp - avgPrice) * qty * lotSize
    SHORT: pnl = (avgPrice - fsp) * qty * lotSize
    Call VmeService.settleExpiry() with pnl
    Mark position isOpen=false

  STEP 4: Settle OPTIONS (buyer positions — positive qty means long):
    Determine if ITM:
      CALL ITM: fsp > strikePrice
      PUT ITM: fsp < strikePrice
    If ITM:
      intrinsic = Math.abs(fsp - strikePrice) * qty * lotSize
      stt = ChargeCalculator.calculateITMExerciseSTT(strikePrice, lotSize, qty)
      netCredit = intrinsic - stt
      Call VmeService.settleExpiry() with netCredit
    If OTM:
      pnl = 0 (premium was already paid when buying, nothing more happens)
    Mark position isOpen=false

  STEP 5: Settle OPTIONS (writer positions — these are SELL positions, negative in system):
    If ITM: debit intrinsic value from writer
    If OTM: writer keeps premium (already credited at write time)
    Mark position isOpen=false

  STEP 6: Release all margin blocked for these positions via VmeService.releaseMargin()
  STEP 7: Send settlement summary notification to each affected user
  STEP 8: Log entire batch to AuditLog

---

REST ENDPOINTS: fno.routes.ts

GET  /api/fno/chain/:underlying?expiry=2025-01-30
GET  /api/fno/expiries/:underlying
GET  /api/fno/pcr/:underlying?expiry=2025-01-30
GET  /api/fno/maxpain/:underlying?expiry=2025-01-30
POST /api/fno/margin/calculate    body: { symbol, qty, side, product, contractType }
GET  /api/fno/margin/portfolio    → current user's margin summary
POST /api/fno/strategy/analyse    body: { legs: Array<{symbol, expiry, strike, type, side, qty}> }
  Returns: { maxProfit, maxLoss, breakevens, payoffData: Array<{price, pnl}> }

---

## ════════════════════════════════════════════════
## PHASE 6 — AUTH & USER MANAGEMENT
## ════════════════════════════════════════════════

Build: apps/api/src/modules/auth/

ENDPOINTS:

POST /api/auth/register
  Body: { email, password (min 8 chars, 1 uppercase, 1 number), displayName }
  Actions:
    1. Check email not already registered
    2. Hash password with bcrypt (cost 12)
    3. Create User with tier=FREE, segmentsEnabled=['EQUITY_CASH']
    4. Create VmeLedger with availableCash=500000 (₹V 5 lakhs for FREE tier)
    5. Generate emailVerificationToken (crypto.randomBytes(32).toString('hex'))
    6. Set tokenExpiry = now + 24 hours
    7. Send verification email (queue a BullMQ job, don't await inline)
    8. Return: { message: 'Verification email sent', userId }
  Starting balances by tier: FREE=500000, STANDARD=2000000, PRO=10000000

POST /api/auth/verify-email
  Body: { token }
  Set emailVerified=true, clear token fields

POST /api/auth/login
  Body: { email, password }
  1. Find user, verify password with bcrypt.compare()
  2. Check isActive=true and isBanned=false
  3. Generate accessToken: JWT with { userId, email, tier } signed with JWT_SECRET, exp 15min
  4. Generate refreshToken: crypto.randomBytes(64).toString('hex')
  5. Hash refreshToken with bcrypt(10), store as refreshTokenHash, set refreshTokenExpiry = 30 days
  6. Set cookie: refreshToken (httpOnly, secure, sameSite=strict, maxAge=30days)
  7. Update lastLoginAt
  8. Return: { accessToken, user: { id, email, displayName, tier, segmentsEnabled } }

POST /api/auth/refresh
  Read refreshToken from httpOnly cookie
  Find user where refreshTokenExpiry > now
  Verify bcrypt.compare(cookieToken, storedHash)
  Rotate: generate new refreshToken, update hash and expiry
  Issue new accessToken
  Return: { accessToken }

POST /api/auth/logout
  Clear refreshTokenHash and refreshTokenExpiry in DB
  Clear cookie
  Return 200

GET /api/auth/me (requires auth)
  Return user profile + VmeLedger summary

PUT /api/auth/profile (requires auth)
  Updatable: displayName, tradingExperience, riskProfile, segmentsEnabled, preferredExchange

MIDDLEWARE: authenticate.middleware.ts
  Read Authorization: Bearer {token} header
  Verify JWT with JWT_SECRET
  Attach decoded user to req.user
  If expired: return 401 { error: 'TOKEN_EXPIRED' }
  If invalid: return 401 { error: 'INVALID_TOKEN' }

MIDDLEWARE: auditLog.middleware.ts
  For all POST, PUT, PATCH, DELETE requests:
  After response is sent: write to AuditLog with action=`${req.method} ${req.path}`, payload=req.body (sanitized — remove password fields)

---

## ════════════════════════════════════════════════
## PHASE 7 — PORTFOLIO & P&L ENGINE
## ════════════════════════════════════════════════

Build: apps/api/src/modules/portfolio/

ENDPOINTS (all require authentication):

GET /api/portfolio/summary
  Return:
    totalPortfolioValue: VmeLedger.availableCash + sum(holding.currentValue) + unrealisedPnLFromPositions
    totalInvested: sum(holding.investedValue)
    totalPnL: totalPortfolioValue - originalStartingBalance
    totalPnLPct: totalPnL / originalStartingBalance * 100
    dayPnL: sum of all day P&L across holdings and positions
    realisedPnL: VmeLedger.realisedPnl
    unrealisedPnL: sum of position.pnl for open positions
    xirr: calculateXIRR(cashFlows)  (see below)

GET /api/portfolio/holdings
  Return all Holding records for user
  For each: add currentPrice from Redis (live price)
  Sort by currentValue DESC

GET /api/portfolio/positions
  Return all open Position records
  For each: add currentPrice from Redis, recalculate unrealisedPnl in real time
  For F&O positions: add Greeks from GreeksCalculator

GET /api/portfolio/trade-book?page=1&limit=50&symbol=&segment=&from=&to=
  Return paginated Trade records with charge breakdown
  Include computed field: netPnL for square-off trades

GET /api/portfolio/pnl/daily?days=90
  Return daily P&L time series: [{ date, realisedPnl, unrealisedPnl, charges, netPnl }]
  From AuditLog + Trade data grouped by date

GET /api/portfolio/charges?from=&to=
  Return ChargesReport:
    { brokerage, stt, exchangeCharge, gst, sebiCharge, stampDuty, total }
    Grouped by segment (equity_cash, equity_fno)
    Daily breakdown for charts

GET /api/portfolio/metrics
  winRate: tradeCount where pnl > 0 / totalTrades * 100
  averageWin: average pnl of winning trades
  averageLoss: average pnl of losing trades
  riskRewardRatio: averageWin / Math.abs(averageLoss)
  sharpeRatio: calculate on daily returns, annualised
  maxDrawdown: track running peak, max(peak - trough) / peak * 100
  consecutiveWins, consecutiveLosses: from trade sequence

XIRR calculation (use Newton-Raphson):
  cashFlows = all CNC buy trades (negative values) + current holdings value (positive, today's date)
  XIRR solves for r where: sum(cf_i / (1+r)^(t_i/365)) = 0
  Newton-Raphson iteration, max 100 tries, tolerance 0.0001

---

## ════════════════════════════════════════════════
## PHASE 8 — WATCHLIST & SCREENER
## ════════════════════════════════════════════════

Build: apps/api/src/modules/screener/

WATCHLIST ENDPOINTS:

GET    /api/watchlists                   → list all watchlists for user (name + symbol count)
POST   /api/watchlists                   → create watchlist { name }
PUT    /api/watchlists/:id               → rename watchlist
DELETE /api/watchlists/:id               → delete watchlist (not if isDefault)
POST   /api/watchlists/:id/symbols       → add { symbol, exchange, segment }
DELETE /api/watchlists/:id/symbols/:sym  → remove symbol
PUT    /api/watchlists/:id/reorder       → update symbol positions { symbols: [{symbol, position}] }
GET    /api/watchlists/:id/live          → watchlist with live quotes for all symbols
  For each symbol: fetch from Redis, return full TickData + 52w high/low + PE from fundamentals cache

SCREENER ENDPOINT:

POST /api/screener/run
Body: {
  filters: Array<{ field: string, operator: 'gt'|'lt'|'gte'|'lte'|'eq'|'between', value: number | [number,number] }>,
  sortBy: string, sortOrder: 'asc'|'desc',
  page: number, limit: number
}

Supported filter fields:
  FUNDAMENTAL (from nightly-refreshed fundamentals cache in Redis):
    pe, pb, roe, roce, debtEquity, dividendYield, marketCapCr, revenueGrowthYoY, epsGrowthYoY, promoterHoldingPct, fiiholdingPct
  TECHNICAL (calculated on-the-fly):
    pctChange1d, pctChange1w, pctChange1m (from OHLCV)
    rsi14 (14-period RSI from daily OHLCV)
    volumeRatio20d (today's volume / 20-day avg volume)
    pctFrom52wHigh, pctFrom52wLow

Implementation:
  1. Get universe of all NSE equity symbols from master list (Redis)
  2. Apply fundamental filters from cache → reduces universe
  3. Apply technical filters → requires fetching OHLCV, do in parallel batches of 20
  4. Sort, paginate, return

GET /api/screener/saved          → list user's saved screeners
POST /api/screener/saved         → save screener { name, filters }
DELETE /api/screener/saved/:id   → delete saved screener

---

## ════════════════════════════════════════════════
## PHASE 9 — NEWS & FUNDAMENTALS
## ════════════════════════════════════════════════

Build: apps/api/src/modules/news/

ENDPOINTS:

GET /api/news/feed?category=&symbol=&page=1&limit=20
  Categories: ALL, RESULTS, ECONOMY, ANNOUNCEMENTS, GLOBAL, CORPORATE
  If symbol specified: filter to news tagged with that symbol

GET /api/news/symbol/:symbol     → news for a specific stock (last 50 items)
GET /api/news/announcements      → BSE/NSE exchange filings (last 100)
GET /api/fundamentals/:symbol    → complete fundamentals (from cache, see below)
GET /api/fundamentals/:symbol/peers → 5 closest sector peers with comparative ratios
GET /api/calendar/results        → upcoming quarterly results (next 30 days)
GET /api/calendar/dividends      → upcoming ex-dividend dates (next 30 days)

NEWS INGESTION SERVICE (BullMQ repeating job every 60 seconds):
1. Fetch RSS feeds from configured sources (store URLs in env: NEWS_FEED_URLS comma-separated)
2. Parse RSS with fast-xml-parser or rss-parser npm package
3. For each new item (check by guid/link not already in DB):
   a. Extract stock symbols: regex match against NSE symbol master list
   b. Determine category from keywords
   c. Store in DB
   d. Redis PUBLISH news:feed JSON(item)
   e. For each tagged symbol: Redis PUBLISH news:symbol:{sym} JSON(item)
4. WebSocketManager broadcasts new items to subscribed clients

FUNDAMENTALS REFRESH SERVICE (BullMQ cron every night at 11 PM):
  For each symbol in NSE master list:
    Fetch from configured fundamentals API (env: FUNDAMENTALS_API_URL, FUNDAMENTALS_API_KEY)
    Store in Redis: SET fundamentals:{symbol} JSON(...) EX 86400 (24 hour TTL)
  Fundamentals object: { pe, pb, roe, roce, debtEquity, eps, revenueGrowth, marketCapCr, sector, industry, promoterHolding, fiiHolding, dividendYield, bookValue, lastResultDate, nextResultDate }

---

## ════════════════════════════════════════════════
## PHASE 10 — NOTIFICATIONS & ALERTS
## ════════════════════════════════════════════════

Build: apps/api/src/modules/alerts/

ENDPOINTS:

POST /api/alerts/price
  Body: { symbol, exchange, alertType, targetValue, channels }
  Validate: user hasn't exceeded alert limit (FREE=10, STANDARD=50, PRO=200)
  Save PriceAlert, cache in Redis: SADD alerts:active:{symbol} JSON(alert)

GET    /api/alerts/price               → list user's active alerts
DELETE /api/alerts/price/:id           → delete alert, remove from Redis set

GET    /api/notifications?page=1&limit=20&unreadOnly=false
POST   /api/notifications/read         → body: { ids: string[] } or { all: true }
GET    /api/notifications/unread-count → for badge in UI

ALERT TRIGGER SERVICE (called from MarketDataService on EVERY tick):

async checkPriceAlerts(symbol, currentPrice, openPrice): Promise<void>
  Get alert list: SMEMBERS alerts:active:{symbol}
  For each alert:
    ABOVE: trigger if currentPrice >= targetValue
    BELOW: trigger if currentPrice <= targetValue
    PCT_UP: trigger if (currentPrice - openPrice) / openPrice * 100 >= targetValue
    PCT_DOWN: trigger if (openPrice - currentPrice) / openPrice * 100 >= targetValue
  On trigger:
    Update PriceAlert: isTriggered=true, triggeredAt=now
    Remove from Redis set: SREM alerts:active:{symbol} alertJson
    Create Notification record in DB
    WebSocketManager.broadcastToUser(userId, { type: 'price_alert', alert, currentPrice })
    If channels includes EMAIL: add to BullMQ notification queue

NOTIFICATION TYPES (create Notification records for all of these):
  price_alert, order_filled, order_rejected, order_cancelled, margin_warning,
  margin_call, force_squareoff, fno_expiry_reminder, mis_squareoff_reminder,
  competition_start, competition_end, market_holiday, dividend_credited, account_reset

SCHEDULED NOTIFICATIONS (BullMQ crons):
  MIS reminder: '0 15 * * 1-5' IST → notify all users with open MIS positions "MIS auto square-off in 15 minutes"
  MIS final: '10 15 * * 1-5' IST → "MIS square-off in 5 minutes"
  F&O expiry reminder: daily at 9 AM → if any contract expires in 3 days or tomorrow or today → notify holders
  Market holiday: daily at 9 PM → check if tomorrow is holiday → send notice to all active users

---

## ════════════════════════════════════════════════
## PHASE 11 — GAMIFICATION & COMPETITIONS
## ════════════════════════════════════════════════

Build: apps/api/src/modules/gamification/

ENDPOINTS:

GET /api/leaderboard?period=ALL_TIME&limit=100
  period options: ALL_TIME, THIS_MONTH, THIS_WEEK, TODAY
  Each entry: { rank, userId, displayName, portfolioValue, returnPct, xirr, winRate, totalTrades }
  Exclude users who have reset their account in the current period (show note on profile instead)
  Cache in Redis for 5 minutes

GET /api/leaderboard/my-rank → current user's rank + 2 users above + 2 below (context window)

POST /api/competitions (requires PRO or INSTITUTION tier)
  Body: { name, description, startAt, endAt, startingBalance, allowedSegments, maxParticipants, resultMetric, isPublic }
  Validate: startAt is a future market opening time, endAt > startAt

GET  /api/competitions?status=ACTIVE         → list competitions
GET  /api/competitions/:id                   → competition details
GET  /api/competitions/:id/leaderboard       → competition-specific leaderboard

POST /api/competitions/:id/join
  Create CompetitionParticipant
  Create a SEPARATE VmeLedger entry for this competition (do NOT use personal account)
  Personal portfolio is completely unaffected by competition trades

GET /api/badges/my-badges → all badges earned by current user

BADGE ENGINE (event-driven via BullMQ):
Emit 'trade.executed' event with full trade context after every trade.
BadgeEvaluatorWorker processes each event and checks:

FIRST_TRADE: user.totalTrades === 1 → award
DAY_TRADER: today's trade count for this user >= 10 → award
OPTION_BUYER: first trade with segment=EQUITY_FNO and side=BUY → award
OPTION_WRITER: first trade with segment=EQUITY_FNO and side=SELL (writing) → award
PROFITABLE_WEEK: checked every Sunday 11 PM — if weekly P&L > 0 → award
CONSISTENT_WINNER: 4 consecutive profitable weeks → award
MULTIBAGGER: any Holding where pnlPercent >= 100 → award
IRON_HANDS: any Holding held for >= 90 days with positive P&L → award (checked daily)
FNO_GRADUATE: user completes 10 F&O trades → award
COMPETITION_CHAMPION: competition ends, user is in top 3 → award

Award process:
  Check UserBadge table to ensure badge not already awarded
  Create UserBadge record
  Create Notification of type 'badge_earned'
  WebSocket broadcast to user

---

## ════════════════════════════════════════════════
## PHASE 12 — FRONTEND: TRADING DASHBOARD
## ════════════════════════════════════════════════

Build: apps/web/src/

DESIGN SYSTEM:
  Dark theme only. Background: #0F172A (slate-900). Surface: #1E293B (slate-800). Border: #334155 (slate-700).
  Green for positive P&L: #22C55E. Red for negative P&L: #EF4444.
  Primary accent: #3B82F6 (blue-500). Text primary: #F1F5F9. Text secondary: #94A3B8.
  Font: Inter for UI. Mono: JetBrains Mono for prices.
  All monetary values: use Indian number format (₹V 1,23,456.78) — write a formatCurrency(value) utility.
  Price changes: prefix with ▲ for positive, ▼ for negative, colored green/red.

GLOBAL STATE (Zustand stores):
  stores/market.store.ts: Map<symbol, TickData>, updateTick(tick), getLTP(symbol)
  stores/portfolio.store.ts: holdings[], positions[], openOrders[], balance: VmeBalanceSummary
  stores/ui.store.ts: selectedSymbol, selectedExpiry, activeWatchlistId, orderFormState
  stores/ws.store.ts: connectionStatus, subscribe(rooms), unsubscribe(rooms)

WEBSOCKET HOOK: hooks/useWebSocket.ts
  Singleton connection: only one WS instance for the whole app
  Auto-connect on mount, auto-reconnect with exponential backoff
  Parse incoming messages and dispatch to appropriate Zustand store actions
  Expose: { status, subscribe, unsubscribe, send }

MAIN LAYOUT: app/dashboard/layout.tsx
  Top bar (fixed, 48px):
    Left: Logo | Search bar (cmd+K shortcut)
    Center: Scrolling indices ticker (NIFTY, BANKNIFTY, SENSEX, INDIA VIX — live)
    Right: Market status badge | VME balance | User avatar dropdown
  
  Main content: 3-column grid (when desktop):
    Left panel (280px): Watchlist component
    Center panel (flex-grow): Chart + Order book tabs
    Right panel (320px): Order form + Market depth

COMPONENT: components/trading/OrderForm.tsx
  Tabs: Equity | F&O | Currency
  Sub-tabs: CNC | MIS (for Equity), NRML | MIS (for F&O)
  Order type: segmented control (Market | Limit | SL | SL-M)
  Fields:
    Symbol: auto-filled from selected symbol, editable with search
    Qty: number input with +/- stepper. For F&O: show "(X lots)" label
    Price: disabled for Market orders, required for Limit
    Trigger Price: shown only for SL and SL-M
    Validity: DAY (default) | GTC | IOC
  Live preview section (updates as user types):
    "Approx. charges: ₹V 32.50" — call /api/fno/margin/calculate or estimate locally
    "Margin required: ₹V 12,500" — for F&O only
    "Available: ₹V 4,50,000"
  BUY button (green, full width) and SELL button (red, full width)
  On submit: call POST /api/trading/orders, show toast on success/error

COMPONENT: components/trading/MarketDepth.tsx
  5-level bid/ask table
  Each row: Price | Qty | Orders
  Bid prices in green, Ask prices in red
  Bar behind each row showing size relative to max in the table
  Total bid qty vs total ask qty shown at bottom with ratio bar
  Updates every 2 seconds via WebSocket depth room

COMPONENT: components/watchlist/Watchlist.tsx
  Tabs for each watchlist (max 5 visible, rest in dropdown)
  Each row: Symbol | LTP | Change% | Sparkline (mini 5-day chart)
  Row background: very subtle green tint if positive, red tint if negative
  Right-click context menu: Buy | Sell | Add to other watchlist | Remove | Set Alert
  Click row: select symbol → update chart and order form
  Add symbol button at bottom → search modal

COMPONENT: components/charts/TradingChart.tsx
  Use lightweight-charts v4 npm package
  Initialize dark theme chart as per design system colors
  Candlestick series as primary
  Volume histogram in separate pane (30% height)
  Timeframe bar: 1m 3m 5m 15m 30m 1h 4h 1D 1W — keyboard shortcut per button
  Indicator panel: button to add indicators → modal showing available list
  Active indicators shown as chips below timeframe bar with X to remove
  Real-time: on WS tick → if candle for current bar exists: update it; else create new bar
  Trade markers: overlay buy/sell markers from portfolio.positions and recent trades
  Loading skeleton while data fetches

BOTTOM TABS: Positions | Orders | Holdings | P&L
  Positions: table with symbol, product, qty, avg, LTP, unrealised P&L, Exit button
    MIS positions: show badge "MIS — expires 3:15 PM" with countdown timer
    P&L cells: flash animation when value changes (green flash for improvement, red for decline)
  Orders: today's orders, status badges colored, Cancel button for open orders
  Holdings: CNC holdings with invested value, current value, P&L
  P&L: day's summary — total realised, unrealised, charges, net

---

## ════════════════════════════════════════════════
## PHASE 13 — FRONTEND: F&O OPTIONS CHAIN
## ════════════════════════════════════════════════

Build: apps/web/src/app/fno/

PAGE LAYOUT: app/fno/page.tsx
  Top section: Underlying selector (NIFTY, BANKNIFTY, FINNIFTY, or stock symbol)
  Expiry selector: weekly vs monthly tabs, then specific dates with DTE badge
  Live underlying price + change displayed prominently
  PCR badge: "PCR 0.85 ▲" colored bull/bear
  India VIX display

COMPONENT: components/fno/OptionsChain.tsx
  3-column layout: CALLS | STRIKE | PUTS
  CALL columns (left side): OI | OI Chg | Volume | IV | LTP | Bid | Ask | Delta | Theta
  STRIKE column (center): strike price, ATM row highlighted with ring border
  PUT columns (right side): Ask | Bid | LTP | IV | Volume | OI Chg | OI | Delta | Theta
  
  Color coding:
    Deep ITM calls (strike much lower than spot): blue tint background
    Deep OTM calls (strike much higher than spot): no tint
    ATM row: subtle gold border or ring
    Deep ITM puts (strike much higher than spot): blue tint
  
  OI bars: small horizontal bar chart beside OI numbers showing concentration visually
  
  Click any row: prefill the OrderForm right panel with that contract
  
  Max Pain: show dotted horizontal line across the chain at the max pain strike
  
  Updates: chain refreshes every 3 seconds via a polling call or WebSocket (chain room)

COMPONENT: components/fno/GreeksPanel.tsx
  Shown when user has F&O positions in the selected underlying
  Net Greeks: Δ Net Delta | Γ Net Gamma | Θ Daily Theta | V Net Vega
  Explanation: "Your portfolio gains ₹{delta} for every ₹1 rise in NIFTY"
  Individual breakdown: table of each position with its Greeks contribution

COMPONENT: components/fno/StrategyBuilder.tsx
  Add up to 4 legs
  Each leg row: Expiry | Strike | CE/PE | BUY/SELL | Qty | LTP | Est. Cost
  Pre-built templates (click to auto-fill all legs):
    Bull Call Spread | Bear Put Spread | Iron Condor | Iron Butterfly | Straddle | Strangle
  
  Payoff chart (SVG or lightweight-charts):
    X-axis: underlying price range (current spot ± 15%)
    Y-axis: profit/loss in ₹V
    Horizontal zero line
    Vertical current price line
    Green area above zero, red area below zero
    Labels at breakeven points, max profit, max loss
  
  Summary box: Max Profit | Max Loss | Breakeven(s) | Net Premium (Cost or Credit)
  
  "Place Strategy" button → POST /api/fno/strategy/execute (calls trading engine with all legs atomically)

COMPONENT: components/fno/MarginMeter.tsx
  Radial gauge SVG (0% to 100%)
  Color segments: 0-75% green, 75-90% yellow, 90-100%+ red
  Center text: usage% with "Margin Used" label
  Below: "Used: ₹V X | Available: ₹V Y"
  Pulsing red animation when status is MARGIN_CALL or FORCE_SQUAREOFF
  Click → opens margin details drawer

---

## ════════════════════════════════════════════════
## PHASE 14 — FRONTEND: CHARTS, SCREENER, NEWS
## ════════════════════════════════════════════════

CHARTING ENHANCEMENTS: apps/web/src/components/charts/

Add to TradingChart.tsx:

Indicator overlay system:
  IndicatorMenu component: searchable list of all available indicators
  When added: create new series on chart
  SMA/EMA: LineSeries overlaid on candlestick pane, color configurable
  RSI: separate pane (25% of chart height), horizontal bands at 30 and 70
  MACD: separate pane, histogram + signal line + MACD line
  Volume: already in base chart, but allow MA overlay on volume
  Bollinger Bands: 3 LineSeries on main pane (upper, middle=SMA20, lower)
  VWAP: single LineSeries on main pane, only visible on intraday timeframes
  
Drawing tools toolbar (left side of chart):
  Cursor | Trendline | Horizontal Ray | Fib Retracement | Rectangle | Text | Measure
  Active tool highlighted, click chart to place
  Right-click placed drawing: edit / delete
  Save drawings to localStorage keyed by symbol+timeframe

News markers on chart:
  When news arrives for the symbol being viewed:
    Add a flag marker at the current candle timestamp
    Hovering shows news headline in tooltip

---

SCREENER: apps/web/src/app/screener/

app/screener/page.tsx layout:
  Left sidebar (300px): FilterPanel
  Right main area: ResultsTable

FilterPanel component:
  Accordion sections with a count badge showing how many filters active
  Section: Market Cap — buttons for LARGE/MID/SMALL/MICRO (multi-select)
  Section: Valuation — range sliders for P/E (0-100), P/B (0-20)
  Section: Quality — ROE slider, Debt/Equity slider
  Section: Growth — Revenue Growth range, EPS Growth range
  Section: Technical — RSI range, Volume Ratio range, % from 52W High/Low
  Clear All button at top
  Filter count badge on each section header
  Changes auto-trigger search with 500ms debounce

ResultsTable component:
  Columns: Symbol | Company | Sector | LTP | Chg% | P/E | ROE | MktCap | Volume
  All columns sortable (click header)
  Each row: hover shows quick action bar (+ Watchlist, Buy, Sell, View Chart)
  Pagination: 25 per page with infinite scroll option
  Save screener button: opens modal to name and save current filter set
  Export CSV button (Pro tier only)

---

NEWS: apps/web/src/components/news/

NewsFeed component:
  Category filter tabs: All | Results | Economy | Announcements | Global
  Each news card:
    Headline (bold, 2 lines max with ellipsis)
    Source name + "X minutes ago" (relative time)
    Stock tags: colored pills for each tagged symbol (clickable → navigate to stock)
  
  Live update:
    WebSocket room: 'news:feed'
    On new item: prepend to list with "NEW" badge that fades after 5 seconds
    Max 100 items in memory, older ones removed

StockNews component (used on stock detail page):
  Same as NewsFeed but filtered to one symbol
  Subscribe to 'news:symbol:{symbol}' WebSocket room

---

## ════════════════════════════════════════════════
## FINAL INTEGRATION — RUN AFTER ALL 14 PHASES
## ════════════════════════════════════════════════

All 14 phases are built. Now wire everything together and verify accuracy.

STEP 1 — MANUAL CHARGE VERIFICATION
Test these exact calculations and verify the system matches:

TEST A: Equity CNC buy 100 shares of RELIANCE at ₹2800
  Expected charges:
    brokerage: ₹0 (CNC is free)
    stt: 2800 * 100 * 0.001 = ₹280.00
    exchangeCharge (NSE): 280000 * 0.0000297 = ₹8.316
    gst: 8.316 * 0.18 = ₹1.497
    sebiCharge: 280000 * 0.000001 = ₹0.28
    stampDuty: 280000 * 0.00015 = ₹42.00
    TOTAL: ₹332.09
  Verify ChargeCalculator.calculateEquityCNC(280000, 'BUY', 'NSE') returns these values

TEST B: Options ITM exercise — NIFTY 22000 CE, 1 lot (50 qty), NIFTY closes at 22500
  Intrinsic value: (22500 - 22000) * 50 = ₹25,000
  ITM exercise STT: 22000 * 50 * 0.00125 = ₹1,375
  Net credit to buyer: 25000 - 1375 = ₹23,625
  Verify VmeService.settleExpiry() credits exactly ₹23,625

TEST C: F&O Futures — BUY 1 lot NIFTY at 22000 (lot size 50, turnover = 22000*50 = ₹11,00,000)
  brokerage: ₹20
  stt: 0 (BUY side)
  exchangeCharge: 1100000 * 0.000019 = ₹20.90
  gst: (20 + 20.90) * 0.18 = ₹7.362
  sebiCharge: 1100000 * 0.000001 = ₹1.10
  stampDuty: 1100000 * 0.00002 = ₹22.00
  TOTAL: ₹71.362

STEP 2 — END-TO-END FLOW TEST
Execute this complete sequence and verify at each step:
  1. Register new user → verify VmeLedger created with ₹V 5,00,000
  2. Login → get JWT
  3. WebSocket connect → subscribe to tick:RELIANCE and portfolio:{userId}
  4. Place MIS BUY market order for 10 RELIANCE
  5. Verify: order created → executed at LTP → position created → WS notification received
  6. Verify: VmeLedger.blockedForOrders correctly reduced, charges deducted
  7. Wait for mock data tick → verify position P&L updates in real-time via WS
  8. Place SELL order for same 10 RELIANCE MIS
  9. Verify: position closed → P&L calculated correctly → VmeLedger updated → WS notification
  10. Check trade book: both trades visible with correct charge breakdown

STEP 3 — SECURITY CHECKS
  □ Attempt to fetch another user's orders (change userId in URL) → expect 403
  □ Call POST /api/trading/orders without auth header → expect 401
  □ Use expired JWT (create one with exp=1 second) → expect 401 with TOKEN_EXPIRED
  □ Pass SQL injection in symbol field: "RELIANCE'; DROP TABLE orders; --" → expect Zod validation error 400
  □ Send 200 requests in 10 seconds → expect 429 after rate limit exceeded
  □ FREE tier user attempts F&O order → expect 403 with segment not enabled message

STEP 4 — DOCKER COMPOSE

Create docker-compose.yml:

version: '3.9'
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: trademock
      POSTGRES_USER: trademock
      POSTGRES_PASSWORD: dev_password_change_in_prod
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U trademock"]
      interval: 5s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]

  api:
    build:
      context: .
      dockerfile: apps/api/Dockerfile
    environment:
      DATABASE_URL: postgresql://trademock:dev_password_change_in_prod@postgres:5432/trademock
      REDIS_URL: redis://redis:6379
      JWT_SECRET: change_this_to_64_char_hex_in_production
      JWT_ACCESS_EXPIRY: 15m
      JWT_REFRESH_EXPIRY: 30d
      MARKET_DATA_VENDOR: MOCK
      BROKERAGE_MODEL: DISCOUNT
      MIS_LEVERAGE_LARGE_CAP: 5
      MIS_LEVERAGE_MID_CAP: 3
      MIS_LEVERAGE_SMALL_CAP: 2
      ENABLE_FNO: "true"
      ENABLE_COMPETITIONS: "true"
      NODE_ENV: development
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    ports:
      - "3001:3001"

  web:
    build:
      context: .
      dockerfile: apps/web/Dockerfile
    environment:
      NEXT_PUBLIC_API_URL: http://localhost:3001
      NEXT_PUBLIC_WS_URL: ws://localhost:3001
    depends_on:
      - api
    ports:
      - "3000:3000"

volumes:
  postgres_data:

STEP 5 — CREATE .env.example

DATABASE_URL=postgresql://trademock:password@localhost:5432/trademock
REDIS_URL=redis://localhost:6379
JWT_SECRET=
JWT_ACCESS_EXPIRY=15m
JWT_REFRESH_EXPIRY=30d
MARKET_DATA_VENDOR=MOCK
UPSTOX_ACCESS_TOKEN=
UPSTOX_API_KEY=
NEWS_FEED_URLS=https://economictimes.indiatimes.com/markets/rss.cms
FUNDAMENTALS_API_URL=
FUNDAMENTALS_API_KEY=
SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASS=
FROM_EMAIL=noreply@trademock.in
BROKERAGE_MODEL=DISCOUNT
MIS_LEVERAGE_LARGE_CAP=5
MIS_LEVERAGE_MID_CAP=3
MIS_LEVERAGE_SMALL_CAP=2
ENABLE_FNO=true
ENABLE_CURRENCY_DERIVATIVES=false
ENABLE_COMPETITIONS=true
FREE_TIER_STARTING_BALANCE=500000
STANDARD_TIER_STARTING_BALANCE=2000000
PRO_TIER_STARTING_BALANCE=10000000

STEP 6 — README.md
Create a README with:
  - Project description
  - ASCII architecture diagram showing all modules
  - Prerequisites: Node 20, Docker, pnpm 8
  - Quick start: git clone → cp .env.example .env → docker-compose up
  - Manual dev setup: pnpm install → prisma migrate dev → pnpm dev
  - Switching from MOCK to real market data (set MARKET_DATA_VENDOR=UPSTOX)
  - Running tests: pnpm test
  - Module overview table matching the folder structure

---
# END OF PROMPTS