# Phase 7: Portfolio & P&L Engine

**Prerequisites**: Phase 1-6 complete, trades being executed

## Objective
Build portfolio analytics, P&L tracking, and performance metrics.

## Module Location
`apps/api/src/modules/portfolio/`

## Part 1: Portfolio Endpoints

### File: `portfolio.routes.ts` and `portfolio.service.ts`

All require authentication.

#### GET /api/portfolio/summary
**Return**:
```typescript
{
  totalPortfolioValue: VmeLedger.availableCash + sum(holding.currentValue) + unrealisedPnLFromPositions
  totalInvested: sum(holding.investedValue)
  totalPnL: totalPortfolioValue - originalStartingBalance
  totalPnLPct: totalPnL / originalStartingBalance * 100
  dayPnL: sum of all day P&L across holdings and positions
  realisedPnL: VmeLedger.realisedPnl
  unrealisedPnL: sum of position.pnl for open positions
  xirr: calculateXIRR(cashFlows)  // see below
}
```

#### GET /api/portfolio/holdings
- Return all Holding records for user
- For each: add `currentPrice` from Redis (live price)
- Sort by `currentValue` DESC

#### GET /api/portfolio/positions
- Return all open Position records
- For each: add `currentPrice` from Redis, recalculate `unrealisedPnl` in real time
- For F&O positions: add Greeks from `GreeksCalculator`

#### GET /api/portfolio/trade-book?page=1&limit=50&symbol=&segment=&from=&to=
- Return paginated Trade records with charge breakdown
- Include computed field: `netPnL` for square-off trades

#### GET /api/portfolio/pnl/daily?days=90
- Return daily P&L time series: `[{ date, realisedPnl, unrealisedPnl, charges, netPnl }]`
- From AuditLog + Trade data grouped by date

#### GET /api/portfolio/charges?from=&to=
**Return ChargesReport**:
```typescript
{
  brokerage, stt, exchangeCharge, gst, sebiCharge, stampDuty, total
  // Grouped by segment (equity_cash, equity_fno)
  // Daily breakdown for charts
}
```

#### GET /api/portfolio/metrics
**Return**:
```typescript
{
  winRate: tradeCount where pnl > 0 / totalTrades * 100
  averageWin: average pnl of winning trades
  averageLoss: average pnl of losing trades
  riskRewardRatio: averageWin / Math.abs(averageLoss)
  sharpeRatio: calculate on daily returns, annualised
  maxDrawdown: track running peak, max(peak - trough) / peak * 100
  consecutiveWins, consecutiveLosses: from trade sequence
}
```

## Part 2: XIRR Calculation

### File: `xirr-calculator.ts`

Use Newton-Raphson method:

```typescript
function calculateXIRR(cashFlows: Array<{ date: Date, amount: number }>): number {
  // cashFlows = all CNC buy trades (negative values) 
  //           + current holdings value (positive, today's date)
  
  // XIRR solves for r where: sum(cf_i / (1+r)^(t_i/365)) = 0
  
  // Newton-Raphson iteration:
  // - Initial guess: r = 0.1 (10%)
  // - Max 100 iterations
  // - Tolerance: 0.0001
  
  // Return annualised return rate
}
```

## Part 3: Performance Metrics

### Sharpe Ratio Calculation
```typescript
function calculateSharpeRatio(dailyReturns: number[]): number {
  const avgReturn = mean(dailyReturns)
  const stdDev = standardDeviation(dailyReturns)
  const riskFreeRate = 0.07 / 252  // 7% annual / 252 trading days
  
  const sharpe = (avgReturn - riskFreeRate) / stdDev
  return sharpe * Math.sqrt(252)  // Annualised
}
```

### Max Drawdown Calculation
```typescript
function calculateMaxDrawdown(portfolioValues: number[]): number {
  let peak = portfolioValues[0]
  let maxDD = 0
  
  for (const value of portfolioValues) {
    if (value > peak) peak = value
    const drawdown = (peak - value) / peak * 100
    if (drawdown > maxDD) maxDD = drawdown
  }
  
  return maxDD
}
```

## Part 4: Real-time Updates

### WebSocket Integration
- Subscribe to `portfolio:{userId}` room
- Broadcast updates when:
  - Trade executed
  - Position P&L changes (every 5 seconds)
  - Holding value changes
  - VME balance changes

## Testing Checklist
- [ ] Portfolio summary calculates correctly
- [ ] Holdings show live prices
- [ ] Positions show unrealised P&L
- [ ] Trade book pagination works
- [ ] Daily P&L time series accurate
- [ ] Charges report matches actual charges
- [ ] Win rate calculation correct
- [ ] Sharpe ratio calculation accurate
- [ ] Max drawdown tracks correctly
- [ ] XIRR calculation works for various scenarios
