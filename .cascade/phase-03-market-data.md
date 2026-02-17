# Phase 3: Market Data Service

**Prerequisites**: Phase 1-2 complete, Redis running

## Objective
Build market data ingestion, caching, and WebSocket broadcasting system.

## Module Location
- `apps/api/src/modules/market-data/`
- `apps/api/src/shared/websocket/`

## Part 1: Type Definitions

### File: `market-data.types.ts`

```typescript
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
```

## Part 2: Vendor Adapter

### File: `market-data-vendor.adapter.ts`

#### Abstract Base Class
```typescript
abstract class MarketDataVendorAdapter {
  abstract connect(): Promise<void>
  abstract subscribe(symbols: string[]): void
  abstract unsubscribe(symbols: string[]): void
  abstract onTick(cb: (tick: TickData) => void): void
  abstract onDepth(cb: (depth: MarketDepth) => void): void
  abstract onIndexUpdate(cb: (index: IndexData) => void): void
  abstract isConnected(): boolean
  abstract getSnapshot(symbol: string): Promise<TickData>
  abstract getHistoricalOHLCV(symbol, exchange, tf, from, to): Promise<OHLCVBar[]>
}
```

#### Mock Adapter (Development)
```typescript
class MockMarketDataAdapter extends MarketDataVendorAdapter
```
- Replays tick data from `apps/api/src/fixtures/mock-ticks.json`
- Emits ticks every 1 second using `setInterval`
- For `subscribe()`: start emitting ticks for that symbol
- Include fixture data for: RELIANCE, NIFTY 50 index, NIFTY22400CE

#### Upstox Adapter (Production)
```typescript
class UpstoxMarketDataAdapter extends MarketDataVendorAdapter
```
- Use Upstox WebSocket Market Data API v3
- Auth token from env: `UPSTOX_ACCESS_TOKEN`
- On disconnect: exponential backoff reconnect (1s → 2s → 4s → max 30s)
- After 5 failed reconnects: emit 'feed_interrupted' event

## Part 3: Market Data Service

### File: `market-data.service.ts`

#### On Each Tick Received
1. Store in Redis: `SET tick:{EXCHANGE}:{symbol} JSON.stringify(tick) EX 60`
2. Publish to Redis: `PUBLISH market:ticks:{symbol} JSON.stringify(tick)`
3. Pass to order trigger checker (SL orders)
4. Pass to price alert checker

#### Methods to Implement

##### getLTP(symbol, exchange): Promise<number>
- Try Redis `GET tick:{exchange}:{symbol}` → parse → return ltp
- If not found or > 5s old: call `vendor.getSnapshot()`

##### getMarketDepth(symbol): Promise<MarketDepth>

##### getOHLCV(symbol, exchange, tf, from, to): Promise<OHLCVBar[]>

##### getAllIndices(): Promise<IndexData[]>

##### getCircuitLimits(symbol): Promise<{ upper: number; lower: number }>

##### isMarketOpen(): boolean
- Check if current time is within market hours (9:15 AM - 3:30 PM IST, Mon-Fri)
- Check against holiday calendar

##### getCurrentSession(): 'PRE_OPEN'|'NORMAL'|'CLOSING'|'POST_MARKET'|'CLOSED'
- PRE_OPEN: 9:00-9:15 AM
- NORMAL: 9:15 AM - 3:30 PM
- CLOSING: 3:30-3:40 PM
- POST_MARKET: 3:40-4:00 PM
- CLOSED: Outside market hours

## Part 4: WebSocket Manager

### File: `websocket/websocket.manager.ts`

#### State Management
```typescript
Map<string, Set<WebSocket>>  // room → set of clients
Map<WebSocket, { userId, rooms: Set<string> }>  // client metadata
```

#### Methods

##### handleConnection(ws: WebSocket, userId: string)
- Store client with userId

##### handleMessage(ws: WebSocket, message: string)
- Parse JSON: `{ type: 'subscribe'|'unsubscribe', rooms: string[] }`
- Valid room formats:
  - `tick:RELIANCE`
  - `depth:NIFTY`
  - `index`
  - `portfolio:{userId}`
  - `orders:{userId}`
  - `alerts:{userId}`
- **Security**: Verify `portfolio:{X}`, `orders:{X}`, `alerts:{X}` — X must equal authenticated userId

##### subscribe(ws, rooms)
##### unsubscribe(ws, rooms)
##### broadcast(room, data)
- JSON.stringify and send to all clients in room

##### broadcastToUser(userId, data)
- Send to all ws connections of that user

##### handleDisconnect(ws)
- Cleanup all rooms

#### Redis Subscriber Setup
```typescript
PSUBSCRIBE market:ticks:*
  → On message: extract symbol, broadcast(tick:{symbol}, tick)

PSUBSCRIBE market:depth:*
  → On message: broadcast(depth:{symbol}, depth)

SUBSCRIBE market:indices
  → On message: broadcast('index', indices)
```

## Part 5: REST Endpoints

### File: `market-data.routes.ts`

```
GET /api/market/quote/:symbol?exchange=NSE
GET /api/market/depth/:symbol?exchange=NSE
GET /api/market/ohlcv/:symbol?exchange=NSE&tf=1d&from=2024-01-01&to=2024-12-31
GET /api/market/indices
GET /api/market/search?q=relian&limit=10  (fuzzy search)
GET /api/market/circuit/:symbol
GET /api/market/status
GET /api/market/holidays
```

### WebSocket Endpoint
```
/ws (upgrade from HTTP)
Require Bearer token in query param: /ws?token=xxx
```

## Testing Checklist
- [ ] Mock adapter emits ticks correctly
- [ ] Redis caching works with TTL
- [ ] WebSocket rooms enforce security
- [ ] Circuit limits fetched correctly
- [ ] Market hours detection accurate
- [ ] Historical OHLCV returns correct data
