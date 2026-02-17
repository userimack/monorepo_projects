# Phase 4: Trading Engine

**Prerequisites**: Phase 1-3 complete, VME and Market Data services running

## Objective
Build order validation, execution, and position management system.

## Module Location
`apps/api/src/modules/trading/`

## Part 1: Order Validator

### File: `order-validator.service.ts`

Class `OrderValidatorService` — `validate()` runs ALL checks in sequence, stops at first failure.

#### CHECK 1: Market Status
- Call `MarketDataService.getCurrentSession()`
- If session is `POST_MARKET` or `CLOSED`:
  - If `order.orderType === 'AMO'`: allow (queued for next open)
  - Else: reject "Market is closed. Use AMO for after-hours orders."
- If session is `PRE_OPEN`: only LIMIT orders allowed, reject MARKET orders

#### CHECK 2: Symbol Validity
- Check symbol exists in symbols master list (Redis cache, refreshed daily from NSE)
- If F&O order: check `FnoContract` exists and `isActive=true`
- If F&O: check `isBanned=false`, if banned: reject "Stock in F&O ban period"

#### CHECK 3: Circuit Limits
- Fetch circuit limits for symbol
- For LIMIT orders: price must be between `lowerCircuit` and `upperCircuit`
- For BUY MARKET at upper circuit: warn but allow
- For SELL MARKET at lower circuit: warn but allow

#### CHECK 4: Quantity
- `quantity` must be > 0 and integer
- For F&O: quantity must be in multiples of `lotSize`
- Max order value by tier (see `02-TIER-LIMITS.md`)
- Check: `quantity * (price or LTP) <= maxOrderValue`

#### CHECK 5: Product Type
- User must have segment enabled for the product
- FREE tier: reject any `EQUITY_FNO` order
- SELL + CNC without holding: reject "You don't own this stock"
- SHORT + CNC: reject "Short selling not allowed in CNC"
- Check tier-based F&O lot limits (see `02-TIER-LIMITS.md`)

#### CHECK 6: Funds/Margin
- **CNC BUY**: required = quantity × (order.price ?? currentLTP)
  - Check `VmeLedger.availableCash >= required`
- **MIS BUY**: 
  - leverage = getLeverageForStock(symbol) (see `02-TIER-LIMITS.md`)
  - required = (quantity × LTP) / leverage
  - Check `availableCash >= required`
- **NRML F&O**:
  - required = await `RiskEngine.calculateMarginRequired()`
  - Check `availableCash >= required.total`
- **Option BUY**:
  - required = quantity × lotSize × currentPremium
  - Check `availableCash >= required`

## Part 2: Order Execution

### File: `order-execution.service.ts`

Class `OrderExecutionService`

#### executeFill(order, fillPrice, fillQty): Promise<Trade>
**SINGLE function that converts order to trade**

Steps:
1. Calculate turnover = fillPrice × fillQty
2. Calculate charges using `ChargeCalculator` (based on segment + product + side)
3. Create `Trade` record in DB (within transaction)
4. Call `VmeService.settleTrade()` (within same transaction)
5. Update order: `filledQuantity += fillQty`, `averagePrice` = weighted average
6. If `filledQuantity === quantity`: set `status=FILLED`, `filledAt=now`
7. If `filledQuantity < quantity`: set `status=PARTIALLY_FILLED`
8. Call `PositionManagerService.updatePosition(trade)` or `updateHolding(trade)`
9. Broadcast via WebSocket: `{ type: 'order_update', order }` to `orders:{userId}`
10. Return the `Trade` object

#### processMarketOrder(order): Promise<void>
- ltp = await `MarketDataService.getLTP(order.symbol, order.exchange)`
- await `this.executeFill(order, ltp, order.quantity - order.filledQuantity)`

#### checkLimitOrder(order, currentPrice): Promise<void>
- **BUY LIMIT**: if `currentPrice <= order.price` → fill at order.price
- **SELL LIMIT**: if `currentPrice >= order.price` → fill at order.price
- On match: await `this.executeFill(order, fillPrice, unfilled qty)`

#### checkSLOrder(order, currentPrice): Promise<void>
- **SL-M**: if (BUY and `currentPrice >= triggerPrice`) or (SELL and `currentPrice <= triggerPrice`)
  - Convert to market order → await `this.processMarketOrder(order)`
- **SL**: same trigger check → convert to limit order → await `this.checkLimitOrder()`

#### autoSquareoffMIS(): Promise<void>
- Called by BullMQ cron at 3:15 PM IST every weekday
- Query: all open Positions where `product=MIS` and `isOpen=true`
- For each position:
  - side = position.side === LONG ? SELL : BUY
  - Create new Order with: `isAutoSquareoff=true`, `orderType=MARKET`, `product=MIS`
  - Process immediately via `processMarketOrder()`
  - Send WebSocket notification

#### cancelOrder(orderId, userId): Promise<void>
- Fetch order, verify userId matches
- If status not in [OPEN, PENDING, PARTIALLY_FILLED]: throw error
- await `VmeService.releaseFunds(userId, orderId)`
- Update order `status = CANCELLED`

## Part 3: Position Manager

### File: `position-manager.service.ts`

Class `PositionManagerService`

#### updatePosition(trade): Promise<void>
For MIS and NRML trades:
- Find existing open position for same `userId+symbol+product`
- If no existing position: create new Position (side=LONG for BUY, SHORT for SELL)
- If existing LONG + new BUY: increase quantity, recalculate `averagePrice`
  - `new averagePrice = (existingQty * existingAvg + fillQty * fillPrice) / newTotalQty`
- If existing LONG + new SELL (square-off):
  - Reduce quantity. If quantity reaches 0: mark `isOpen=false`, `closedAt=now`
  - If sell quantity > existing quantity (reversal): close existing fully, open new SHORT position

#### updateHolding(trade): Promise<void>
For CNC trades:
- **BUY**: find existing Holding or create new one
  - Update quantity and recalculate `averagePrice`
  - Mark `isBtst=true` if purchased today
- **SELL**: reduce holding quantity, if reaches 0 delete the holding
  - Calculate realised P&L = (sellPrice - avgBuyPrice) × sellQty

#### refreshAllPositionPnL(userId): Promise<void>
- For each open position: fetch LTP → calculate `unrealisedPnl = (ltp - avgPrice) * qty` for LONG
- Update `Position.lastPrice` and `Position.pnl`
- Update `Holding.currentPrice`, `currentValue`, `pnl`, `pnlPercent` for each holding
- Broadcast via WebSocket to `portfolio:{userId}`

## Part 4: REST Endpoints

### File: `trading.routes.ts`

All require authentication:

```
POST   /api/trading/orders              → place order (Zod validation)
GET    /api/trading/orders              → list orders (query: status, symbol, segment, date, page, limit)
GET    /api/trading/orders/:id          → get single order
DELETE /api/trading/orders/:id          → cancel order
GET    /api/trading/positions           → all open positions
GET    /api/trading/holdings            → all CNC holdings
POST   /api/trading/positions/:id/exit  → square off entire position
POST   /api/trading/convert             → convert MIS to CNC (body: orderId)
```

## Part 5: BullMQ Jobs

### Jobs to Create

```typescript
'mis-squareoff' → cron '15 9 * * 1-5' + '15 15 * * 1-5' IST
'eod-mtm' → cron '0 16 * * 1-5' IST (end-of-day MTM settlement)
'position-pnl-refresh' → repeat every 5000ms (only for users with active WS)
'cancel-expired-orders' → cron '0 9 * * 1-5' IST (cancel GTC orders past validTillDate)
```

## Testing Checklist
- [ ] All validation checks work correctly
- [ ] Market orders execute at LTP
- [ ] Limit orders trigger correctly
- [ ] SL orders convert and execute
- [ ] Position averaging calculates correctly
- [ ] MIS auto-squareoff works at 3:15 PM
- [ ] WebSocket notifications sent
- [ ] All operations are atomic
