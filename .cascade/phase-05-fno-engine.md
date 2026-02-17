# Phase 5: F&O Engine

**Prerequisites**: Phase 1-4 complete, understand options pricing

## Objective
Build Futures & Options engine with Greeks calculation, margin management, and expiry settlement.

## Module Location
`apps/api/src/modules/fno/`

## Part 1: Greeks Calculator

### File: `greeks-calculator.service.ts`

Implement Black-Scholes for European options (Indian equity options are European style).

#### Private Helper: normalCDF(x): number
Use Abramowitz & Stegun approximation for speed:
```typescript
const a = [0.319381530, -0.356563782, 1.781477937, -1.821255978, 1.330274429]
// Implement standard approximation formula
```

#### Private Helper: normalPDF(x): number
```typescript
return (1/Math.sqrt(2*Math.PI)) * Math.exp(-0.5 * x * x)
```

#### calculateGreeks(input: GreeksInput): GreeksOutput

**GreeksInput**: `{ underlyingPrice, strikePrice, timeToExpiry (years), riskFreeRate, iv, optionType }`

**Formulas**:
```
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
  vega = S * N'(d1) * √T / 100  (per 1% IV move)
```

#### calculateIV(marketPrice, underlyingPrice, strikePrice, timeToExpiry, riskFreeRate, optionType): number

Newton-Raphson iteration:
- initialGuess = 0.2
- maxIterations = 100
- tolerance = 0.0001
- Each iteration: `iv = iv - (BSPrice(iv) - marketPrice) / vega(iv)`
- If vega is near zero: return NaN
- Clamp result between 0.01 and 20.0 (1% to 2000% IV)

## Part 2: SPAN Margin Service

### File: `span-margin.service.ts`

Class `SpanMarginService`

#### getMarginForOrder(symbol, quantity, side, product): Promise<MarginResult>
- Fetch latest `FnoMarginRequirement` for symbol from DB
- If NRML: return full span + exposure
- If MIS: return span × 0.5 + exposure × 0.5 (50% of NRML)
- Return: `{ span, exposure, total, perLot }`

#### getPortfolioMarginSummary(userId): Promise<MarginSummary>
- Sum all `marginBlocked` from open positions for this user
- Compare against `VmeLedger.marginUtilised`
- Calculate usage percentage
- Return: `{ totalRequired, utilized, available, usagePct, status }`

#### checkMarginStatus(usagePct): MarginStatus
```typescript
usagePct < 75: return 'OK'
75 <= usagePct < 90: return 'WARNING'
90 <= usagePct < 100: return 'MARGIN_CALL'
usagePct >= 100: return 'FORCE_SQUAREOFF'
```

#### monitorAllActiveUsers(): Promise<void>
Called by BullMQ every 60 seconds during market hours:
1. For each user with open F&O positions:
2. `summary = await getPortfolioMarginSummary(userId)`
3. `prevStatus = await Redis.get(margin:status:{userId})`
4. If `summary.status !== prevStatus`:
   - `await Redis.set(margin:status:{userId}, summary.status)`
   - Send notification based on new status
   - If status === `FORCE_SQUAREOFF`:
     - Find position with highest unrealised loss (most negative pnl)
     - Create auto square-off market order for that position
     - Execute immediately
     - Log to AuditLog with reason='MARGIN_FORCE_SQUAREOFF'

## Part 3: Options Chain Service

### File: `options-chain.service.ts`

Class `OptionsChainService`

#### getChain(underlying, expiryDate): Promise<OptionsChainRow[]>
1. Fetch all `FnoContract` records for underlying+expiry (both CE and PE)
2. Get current underlying price from `MarketDataService`
3. Calculate `timeToExpiry = (expiryDate - now) / (365 * 24 * 3600 * 1000)`
4. For each strike:
   - Get call LTP, OI, volume from Redis (tick data for that contract symbol)
   - Get put LTP, OI, volume from Redis
   - Calculate callIV using `calculateIV()`
   - Calculate putIV using `calculateIV()`
   - Calculate all Greeks for call and put
   - `isATM = Math.abs(strike - underlyingPrice)` is minimum across all strikes
5. Sort by strikePrice ascending
6. Return array of `OptionsChainRow`

#### getAvailableExpiries(underlying): Promise<ExpiryInfo[]>
- Query distinct `expiryDate` from `FnoContract` where `underlyingSymbol=underlying` and `isActive=true`
- For each: determine if WEEKLY or MONTHLY, calculate DTE (days to expiry)
- Sort by date ascending

#### getPCR(underlying, expiryDate): Promise<{ byOI: number; byVolume: number }>
```typescript
totalPutOI = sum of oi for all PUT contracts
totalCallOI = sum of oi for all CALL contracts
Return { byOI: totalPutOI/totalCallOI, byVolume: totalPutVol/totalCallVol }
```

#### getMaxPain(underlying, expiryDate): Promise<number>
For each possible settlement price S (every strike price):
```typescript
totalWriterPayout = 0
For each call contract: 
  if S > strikePrice: 
    totalWriterPayout += (S - strikePrice) * callOI * lotSize
For each put contract: 
  if S < strikePrice: 
    totalWriterPayout += (strikePrice - S) * putOI * lotSize

MaxPain = strike where totalWriterPayout is MINIMUM
```

## Part 4: Expiry Settlement Service

### File: `expiry-settlement.service.ts`

#### settleExpiringContracts(expiryDate): Promise<void>
Called by BullMQ cron at 3:30 PM on expiry days (every Thursday, or Wednesday if Thursday is holiday)

**STEP 1**: Get all open NRML positions where symbol contains the expiryDate's contracts

**STEP 2**: For each underlying, get FSP (Final Settlement Price) = closing LTP at 3:30 PM

**STEP 3**: Settle FUTURES positions:
```typescript
LONG: pnl = (fsp - avgPrice) * qty * lotSize
SHORT: pnl = (avgPrice - fsp) * qty * lotSize
Call VmeService.settleExpiry() with pnl
Mark position isOpen=false
```

**STEP 4**: Settle OPTIONS (buyer positions — positive qty means long):
```typescript
Determine if ITM:
  CALL ITM: fsp > strikePrice
  PUT ITM: fsp < strikePrice

If ITM:
  intrinsic = Math.abs(fsp - strikePrice) * qty * lotSize
  stt = ChargeCalculator.calculateITMExerciseSTT(strikePrice, lotSize, qty)
  netCredit = intrinsic - stt
  Call VmeService.settleExpiry() with netCredit

If OTM:
  pnl = 0 (premium was already paid when buying)

Mark position isOpen=false
```

**STEP 5**: Settle OPTIONS (writer positions — SELL positions, negative in system):
```typescript
If ITM: debit intrinsic value from writer
If OTM: writer keeps premium (already credited at write time)
Mark position isOpen=false
```

**STEP 6**: Release all margin blocked for these positions via `VmeService.releaseMargin()`

**STEP 7**: Send settlement summary notification to each affected user

**STEP 8**: Log entire batch to AuditLog

## Part 5: REST Endpoints

### File: `fno.routes.ts`

```
GET  /api/fno/chain/:underlying?expiry=2025-01-30
GET  /api/fno/expiries/:underlying
GET  /api/fno/pcr/:underlying?expiry=2025-01-30
GET  /api/fno/maxpain/:underlying?expiry=2025-01-30
POST /api/fno/margin/calculate    body: { symbol, qty, side, product, contractType }
GET  /api/fno/margin/portfolio    → current user's margin summary
POST /api/fno/strategy/analyse    body: { legs: Array<{symbol, expiry, strike, type, side, qty}> }
  Returns: { maxProfit, maxLoss, breakevens, payoffData: Array<{price, pnl}> }
```

## Testing Checklist
- [ ] Greeks calculations accurate (compare with known values)
- [ ] IV calculation converges correctly
- [ ] Margin requirements match NSE SPAN files
- [ ] Options chain displays correctly
- [ ] PCR calculation accurate
- [ ] Max pain calculation correct
- [ ] Expiry settlement handles all cases (ITM/OTM, long/short)
- [ ] ITM exercise STT calculated correctly
