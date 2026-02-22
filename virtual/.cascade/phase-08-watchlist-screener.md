# Phase 8: Watchlist & Screener

**Prerequisites**: Phase 1-7 complete, market data flowing

## Objective
Build watchlist management and stock screener with fundamental + technical filters.

## Module Location
`apps/api/src/modules/screener/`

## Part 1: Watchlist Endpoints

### File: `watchlist.routes.ts` and `watchlist.service.ts`

#### GET /api/watchlists
- List all watchlists for user (name + symbol count)

#### POST /api/watchlists
**Body**: `{ name }`
- Create watchlist

#### PUT /api/watchlists/:id
**Body**: `{ name }`
- Rename watchlist

#### DELETE /api/watchlists/:id
- Delete watchlist (not if `isDefault`)

#### POST /api/watchlists/:id/symbols
**Body**: `{ symbol, exchange, segment }`
- Add symbol to watchlist

#### DELETE /api/watchlists/:id/symbols/:sym
- Remove symbol from watchlist

#### PUT /api/watchlists/:id/reorder
**Body**: `{ symbols: [{symbol, position}] }`
- Update symbol positions

#### GET /api/watchlists/:id/live
- Watchlist with live quotes for all symbols
- For each symbol: fetch from Redis, return full `TickData` + 52w high/low + PE from fundamentals cache

## Part 2: Screener

### File: `screener.routes.ts` and `screener.service.ts`

#### POST /api/screener/run
**Body**:
```typescript
{
  filters: Array<{ 
    field: string, 
    operator: 'gt'|'lt'|'gte'|'lte'|'eq'|'between', 
    value: number | [number,number] 
  }>,
  sortBy: string, 
  sortOrder: 'asc'|'desc',
  page: number, 
  limit: number
}
```

### Supported Filter Fields

#### FUNDAMENTAL (from nightly-refreshed fundamentals cache in Redis)
- `pe` — Price to Earnings ratio
- `pb` — Price to Book ratio
- `roe` — Return on Equity
- `roce` — Return on Capital Employed
- `debtEquity` — Debt to Equity ratio
- `dividendYield` — Dividend Yield %
- `marketCapCr` — Market Cap in Crores
- `revenueGrowthYoY` — Revenue Growth YoY %
- `epsGrowthYoY` — EPS Growth YoY %
- `promoterHoldingPct` — Promoter Holding %
- `fiiHoldingPct` — FII Holding %

#### TECHNICAL (calculated on-the-fly)
- `pctChange1d` — % change in 1 day
- `pctChange1w` — % change in 1 week
- `pctChange1m` — % change in 1 month
- `rsi14` — 14-period RSI from daily OHLCV
- `volumeRatio20d` — today's volume / 20-day avg volume
- `pctFrom52wHigh` — % distance from 52-week high
- `pctFrom52wLow` — % distance from 52-week low

### Implementation Logic

```typescript
async function runScreener(filters, sortBy, sortOrder, page, limit) {
  // STEP 1: Get universe of all NSE equity symbols from master list (Redis)
  let universe = await redis.smembers('symbols:nse:equity')
  
  // STEP 2: Apply fundamental filters from cache → reduces universe
  for (const filter of filters.filter(f => isFundamentalField(f.field))) {
    universe = universe.filter(symbol => {
      const fundamentals = await redis.get(`fundamentals:${symbol}`)
      return applyFilter(fundamentals[filter.field], filter.operator, filter.value)
    })
  }
  
  // STEP 3: Apply technical filters → requires fetching OHLCV
  // Do in parallel batches of 20 to avoid overwhelming the system
  const technicalFilters = filters.filter(f => isTechnicalField(f.field))
  if (technicalFilters.length > 0) {
    universe = await filterByTechnicals(universe, technicalFilters)
  }
  
  // STEP 4: Sort, paginate, return
  const sorted = sortResults(universe, sortBy, sortOrder)
  const paginated = paginate(sorted, page, limit)
  
  return paginated
}
```

### Technical Indicator Calculations

#### RSI (14-period)
```typescript
function calculateRSI(prices: number[], period = 14): number {
  const gains: number[] = []
  const losses: number[] = []
  
  for (let i = 1; i < prices.length; i++) {
    const change = prices[i] - prices[i-1]
    gains.push(change > 0 ? change : 0)
    losses.push(change < 0 ? Math.abs(change) : 0)
  }
  
  const avgGain = average(gains.slice(-period))
  const avgLoss = average(losses.slice(-period))
  
  if (avgLoss === 0) return 100
  const rs = avgGain / avgLoss
  return 100 - (100 / (1 + rs))
}
```

## Part 3: Saved Screeners

#### GET /api/screener/saved
- List user's saved screeners

#### POST /api/screener/saved
**Body**: `{ name, filters }`
- Save screener configuration

#### DELETE /api/screener/saved/:id
- Delete saved screener

## Part 4: Fundamentals Cache

### BullMQ Job: Fundamentals Refresh
**Schedule**: Every night at 11 PM

```typescript
async function refreshFundamentals() {
  const symbols = await redis.smembers('symbols:nse:equity')
  
  for (const symbol of symbols) {
    // Fetch from configured fundamentals API
    const data = await fetch(
      `${process.env.FUNDAMENTALS_API_URL}/stock/${symbol}`,
      { headers: { 'X-API-Key': process.env.FUNDAMENTALS_API_KEY } }
    )
    
    // Store in Redis with 24 hour TTL
    await redis.set(
      `fundamentals:${symbol}`, 
      JSON.stringify(data), 
      'EX', 
      86400
    )
  }
}
```

**Fundamentals object structure**:
```typescript
{
  pe, pb, roe, roce, debtEquity, eps, revenueGrowth, 
  marketCapCr, sector, industry, promoterHolding, 
  fiiHolding, dividendYield, bookValue, 
  lastResultDate, nextResultDate
}
```

## Testing Checklist
- [ ] Watchlist CRUD operations work
- [ ] Live quotes update in watchlist
- [ ] Screener filters apply correctly
- [ ] Fundamental filters work
- [ ] Technical filters calculate correctly
- [ ] RSI calculation accurate
- [ ] Sorting and pagination work
- [ ] Saved screeners persist
- [ ] Fundamentals cache refreshes nightly
