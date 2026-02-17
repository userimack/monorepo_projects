# Phase 2: Virtual Money Engine (VME)

**Prerequisites**: Phase 1 complete, read `01-CODING-RULES.md` and `03-CHARGE-RATES.md`

## Objective
Build the Virtual Money Engine and Charge Calculator — the core financial system.

## Module Locations
- `packages/charges/src/charge-calculator.ts`
- `apps/api/src/modules/vme/`

## Part 1: Charge Calculator

### File: `packages/charges/src/charge-calculator.ts`

Export class `ChargeCalculator` with methods (all use Decimal.js):

#### Methods to Implement

1. **calculateEquityMIS(turnover, side, exchange): ChargeBreakdown**
   - See `03-CHARGE-RATES.md` for exact rates

2. **calculateEquityCNC(turnover, side, exchange): ChargeBreakdown**
   - See `03-CHARGE-RATES.md` for exact rates

3. **calculateFutures(turnover, side): ChargeBreakdown**
   - See `03-CHARGE-RATES.md` for exact rates

4. **calculateOptionsBuy(premium): ChargeBreakdown**
   - See `03-CHARGE-RATES.md` for exact rates

5. **calculateOptionsSell(premium): ChargeBreakdown**
   - See `03-CHARGE-RATES.md` for exact rates

6. **calculateITMExerciseSTT(strikePrice, lotSize, lots): Decimal**
   - **CRITICAL**: STT = strikePrice × lotSize × lots × 0.00125
   - This is on CONTRACT VALUE, not premium

### Interface
```typescript
interface ChargeBreakdown {
  brokerage: Decimal
  stt: Decimal
  exchangeCharge: Decimal
  gst: Decimal
  sebiCharge: Decimal
  stampDuty: Decimal
  total: Decimal
}
```

### Unit Tests Required
- CNC buy 100 shares @ ₹2800: total ≈ ₹332
- ITM exercise NIFTY 22000 CE, 1 lot (50): STT = ₹1375
- Verify all test cases from `03-CHARGE-RATES.md`

## Part 2: VME Errors

### File: `apps/api/src/modules/vme/vme.errors.ts`

```typescript
export class InsufficientFundsError extends Error {
  constructor(public available: Decimal, public required: Decimal) {
    super(`Insufficient funds. Available: ₹V${available.toFixed(2)}, Required: ₹V${required.toFixed(2)}`)
    this.name = 'InsufficientFundsError'
  }
}

export class InsufficientMarginError extends Error { /* same pattern */ }
export class VmeLedgerNotFoundError extends Error { /* same pattern */ }
export class AccountFrozenError extends Error { /* same pattern */ }
```

## Part 3: VME Service

### File: `apps/api/src/modules/vme/vme.service.ts`

**Every method MUST:**
- Use `prisma.$transaction()` for all DB writes
- Write a `VmeTransaction` record
- Write an `AuditLog` record
- Never allow `availableCash` to go below 0

### Methods to Implement

#### 1. blockFunds(input: { userId, amount, orderId, description })
- Check `availableCash >= amount` → throw `InsufficientFundsError` if not
- Deduct from `availableCash`, add to `blockedForOrders`
- Create `VmeTransaction` type=`MARGIN_BLOCK`

#### 2. releaseFunds(userId, orderId)
- Find original block amount from `VmeTransaction` where `referenceId=orderId` and `type=MARGIN_BLOCK`
- Move amount back from `blockedForOrders` to `availableCash`
- Create `VmeTransaction` type=`MARGIN_RELEASE`

#### 3. blockMargin(input: { userId, spanMargin, exposureMargin, orderId, symbol })
- Total margin = spanMargin + exposureMargin
- Check `availableCash >= total` → throw `InsufficientMarginError` if not
- Deduct from `availableCash`, add to `marginUtilised`

#### 4. releaseMargin(userId, orderId)
- Reverse the `marginUtilised`, return to `availableCash`

#### 5. settleTrade(input: SettleTradeInput)
- **CNC BUY**: funds already blocked → move from `blockedForOrders` to `chargesDebited`
- **CNC SELL**: credit (quantity × sellPrice) to `availableCash`, debit charges
- **MIS/NRML close**: calculate net P&L, credit/debit to `availableCash`, debit charges
- Always: add charges to `chargesDebited`, update `realisedPnl`

#### 6. settleExpiry(input: { userId, symbol, contractType, strikePrice, fsp, quantity, lotSize, side })
- **Futures**: pnl = (fsp - avgPrice) × quantity × lotSize for LONG; reverse for SHORT
- **Options LONG ITM**: 
  - intrinsic = (fsp - strikePrice) × quantity × lotSize for CE; reverse for PE
  - Apply ITM exercise STT via `ChargeCalculator.calculateITMExerciseSTT()`
  - Net credit = intrinsic - stt
- **Options LONG OTM**: pnl = 0 (expires worthless)
- **Options SHORT**: debit intrinsic value to writer if ITM

#### 7. creditDividend(userId, symbol, dividendPerShare, quantity)
- Credit = dividendPerShare × quantity to `availableCash` and `dividendCredit`
- Create `VmeTransaction` type=`DIVIDEND`

#### 8. getBalance(userId): VmeBalanceSummary
- Return all ledger fields plus `totalPortfolioValue`

#### 9. getTransactions(userId, page, limit, filter?): PaginatedResult

#### 10. resetAccount(userId)
- **STEP 1**: Check reset frequency limit (see `02-TIER-LIMITS.md`)
- **STEP 2**: Get starting balance from user tier
- **STEP 3**: Set ALL ledger fields to 0 except `availableCash = startingBalance`
- **STEP 4**: Increment `user.accountResetCount`, set `lastResetAt = now`
- **STEP 5**: Create `VmeTransaction` type=`RESET` with metadata
- **STEP 6**: Log in `AuditLog`

## Part 4: VME Routes

### File: `apps/api/src/modules/vme/vme.routes.ts`

```
GET  /api/vme/balance          → getBalance
GET  /api/vme/transactions     → getTransactions (paginated)
POST /api/vme/reset            → resetAccount (rate-limited)
```

All routes require authentication.

## Testing Checklist
- [ ] All charge calculations match `03-CHARGE-RATES.md` test cases
- [ ] VME never allows negative balance
- [ ] All transactions are atomic
- [ ] Audit logs created for all operations
- [ ] Reset respects tier limits
