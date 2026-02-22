# Integration & Testing Guide

**Run after all 14 phases are complete**

## Part 1: Manual Charge Verification

### Test A: Equity CNC Buy
**Scenario**: Buy 100 shares of RELIANCE at ₹2800

**Expected charges**:
```
Turnover: ₹2,80,000
Brokerage: ₹0 (CNC is free)
STT: 2800 × 100 × 0.001 = ₹280.00
Exchange Charge (NSE): 280000 × 0.0000297 = ₹8.316
GST: 8.316 × 0.18 = ₹1.497
SEBI Charge: 280000 × 0.000001 = ₹0.28
Stamp Duty: 280000 × 0.00015 = ₹42.00
TOTAL: ₹332.09
```

**Verification**:
```typescript
const result = ChargeCalculator.calculateEquityCNC(
  new Decimal(280000), 
  'BUY', 
  'NSE'
)
assert(result.total.toFixed(2) === '332.09')
```

### Test B: Options ITM Exercise
**Scenario**: NIFTY 22000 CE, 1 lot (50 qty), NIFTY closes at 22500

**Expected**:
```
Intrinsic value: (22500 - 22000) × 50 = ₹25,000
ITM exercise STT: 22000 × 50 × 0.00125 = ₹1,375
Net credit to buyer: 25000 - 1375 = ₹23,625
```

**Verification**:
```typescript
const stt = ChargeCalculator.calculateITMExerciseSTT(
  new Decimal(22000),
  50,
  1
)
assert(stt.toFixed(2) === '1375.00')

// Verify VME credits correct amount
const finalBalance = await VmeService.settleExpiry({
  userId,
  symbol: 'NIFTY22000CE',
  contractType: 'CALL',
  strikePrice: 22000,
  fsp: 22500,
  quantity: 1,
  lotSize: 50,
  side: 'LONG'
})
```

### Test C: Futures Buy
**Scenario**: BUY 1 lot NIFTY at 22000 (lot size 50)

**Expected charges**:
```
Turnover: 22000 × 50 = ₹11,00,000
Brokerage: ₹20
STT: 0 (BUY side)
Exchange Charge: 1100000 × 0.000019 = ₹20.90
GST: (20 + 20.90) × 0.18 = ₹7.362
SEBI Charge: 1100000 × 0.000001 = ₹1.10
Stamp Duty: 1100000 × 0.00002 = ₹22.00
TOTAL: ₹71.362
```

## Part 2: End-to-End Flow Test

Execute this complete sequence:

### Step 1: User Registration
```bash
curl -X POST http://localhost:3001/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "Test@1234",
    "displayName": "Test User"
  }'
```

**Verify**:
- [ ] User created in database
- [ ] VmeLedger created with ₹V 5,00,000
- [ ] Email verification token generated

### Step 2: Login
```bash
curl -X POST http://localhost:3001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "Test@1234"
  }'
```

**Verify**:
- [ ] JWT token returned
- [ ] Refresh token set in cookie
- [ ] lastLoginAt updated

### Step 3: WebSocket Connect
```javascript
const ws = new WebSocket('ws://localhost:3001/ws?token=<JWT>')
ws.onopen = () => {
  ws.send(JSON.stringify({
    type: 'subscribe',
    rooms: ['tick:RELIANCE', 'portfolio:<userId>']
  }))
}
```

**Verify**:
- [ ] Connection established
- [ ] Subscriptions confirmed

### Step 4: Place MIS BUY Order
```bash
curl -X POST http://localhost:3001/api/trading/orders \
  -H "Authorization: Bearer <JWT>" \
  -H "Content-Type: application/json" \
  -d '{
    "symbol": "RELIANCE",
    "exchange": "NSE",
    "segment": "EQUITY_CASH",
    "product": "MIS",
    "orderType": "MARKET",
    "side": "BUY",
    "quantity": 10
  }'
```

**Verify**:
- [ ] Order created with status PENDING
- [ ] Order executed at LTP
- [ ] Position created (LONG, qty=10)
- [ ] VmeLedger.blockedForOrders updated
- [ ] Charges deducted
- [ ] WebSocket notification received
- [ ] Trade record created

### Step 5: Monitor Real-time P&L
**Verify**:
- [ ] Position P&L updates as ticks arrive
- [ ] WebSocket broadcasts position updates every 5 seconds

### Step 6: Place SELL Order (Square-off)
```bash
curl -X POST http://localhost:3001/api/trading/orders \
  -H "Authorization: Bearer <JWT>" \
  -H "Content-Type: application/json" \
  -d '{
    "symbol": "RELIANCE",
    "exchange": "NSE",
    "segment": "EQUITY_CASH",
    "product": "MIS",
    "orderType": "MARKET",
    "side": "SELL",
    "quantity": 10
  }'
```

**Verify**:
- [ ] Order executed
- [ ] Position closed (isOpen=false)
- [ ] P&L calculated correctly
- [ ] VmeLedger updated with realised P&L
- [ ] Charges deducted
- [ ] WebSocket notification received

### Step 7: Check Trade Book
```bash
curl http://localhost:3001/api/portfolio/trade-book \
  -H "Authorization: Bearer <JWT>"
```

**Verify**:
- [ ] Both trades visible (BUY and SELL)
- [ ] Charge breakdown correct for each trade
- [ ] Net P&L calculated

## Part 3: Security Checks

### Test 1: Unauthorized Access
```bash
curl http://localhost:3001/api/trading/orders
# Expected: 401 Unauthorized
```

### Test 2: Access Another User's Data
```bash
curl http://localhost:3001/api/trading/orders?userId=<other_user_id> \
  -H "Authorization: Bearer <JWT>"
# Expected: 403 Forbidden or filtered results
```

### Test 3: Expired JWT
```bash
# Create JWT with exp=1 second, wait, then use it
# Expected: 401 with error: 'TOKEN_EXPIRED'
```

### Test 4: SQL Injection
```bash
curl -X POST http://localhost:3001/api/trading/orders \
  -H "Authorization: Bearer <JWT>" \
  -H "Content-Type: application/json" \
  -d '{
    "symbol": "RELIANCE'; DROP TABLE orders; --",
    "quantity": 10
  }'
# Expected: 400 Bad Request (Zod validation error)
```

### Test 5: Rate Limiting
```bash
# Send 200 requests in 10 seconds
for i in {1..200}; do
  curl http://localhost:3001/api/market/quote/RELIANCE &
done
# Expected: 429 Too Many Requests after limit
```

### Test 6: Tier Restrictions
```bash
# As FREE tier user, attempt F&O order
curl -X POST http://localhost:3001/api/trading/orders \
  -H "Authorization: Bearer <JWT>" \
  -H "Content-Type: application/json" \
  -d '{
    "symbol": "NIFTY24JAN22000CE",
    "segment": "EQUITY_FNO",
    "quantity": 1
  }'
# Expected: 403 with message about segment not enabled
```

## Part 4: Performance Tests

### Test 1: WebSocket Load
- Connect 100 concurrent WebSocket clients
- Subscribe each to 10 symbols
- Verify all receive ticks
- Check memory usage stays stable

### Test 2: Order Processing
- Place 100 orders simultaneously
- Verify all execute correctly
- Check for race conditions in VME

### Test 3: Database Load
- Run 1000 concurrent read queries
- Verify response times < 100ms
- Check connection pool doesn't exhaust

## Part 5: BullMQ Jobs

### Verify All Jobs Running

```bash
# Check Redis for job queues
redis-cli KEYS "bull:*"

# Expected queues:
# - bull:mis-squareoff
# - bull:eod-mtm
# - bull:position-pnl-refresh
# - bull:cancel-expired-orders
# - bull:fundamentals-refresh
# - bull:news-fetch
# - bull:margin-monitor
# - bull:badge-evaluator
```

### Test MIS Auto-Squareoff
1. Create MIS position
2. Set system time to 3:14 PM (or trigger job manually)
3. Verify position squared off at 3:15 PM
4. Verify notification sent

### Test F&O Expiry Settlement
1. Create F&O position with expiry today
2. Trigger expiry settlement job
3. Verify position settled correctly
4. Verify ITM exercise STT applied
5. Verify margin released

## Part 6: Frontend Tests (Playwright)

### Test 1: Login Flow
```typescript
test('user can login', async ({ page }) => {
  await page.goto('http://localhost:3000/login')
  await page.fill('[name="email"]', 'test@example.com')
  await page.fill('[name="password"]', 'Test@1234')
  await page.click('button[type="submit"]')
  await expect(page).toHaveURL('/dashboard')
})
```

### Test 2: Place Order
```typescript
test('user can place market order', async ({ page }) => {
  await page.goto('http://localhost:3000/dashboard')
  await page.fill('[name="symbol"]', 'RELIANCE')
  await page.fill('[name="quantity"]', '10')
  await page.click('button:has-text("BUY")')
  await expect(page.locator('.toast')).toContainText('Order placed')
})
```

### Test 3: Real-time Updates
```typescript
test('chart updates with live data', async ({ page }) => {
  await page.goto('http://localhost:3000/dashboard')
  const initialPrice = await page.locator('.ltp').textContent()
  await page.waitForTimeout(2000) // Wait for tick
  const updatedPrice = await page.locator('.ltp').textContent()
  expect(initialPrice).not.toBe(updatedPrice)
})
```

## Part 7: Deployment Checklist

### Environment Variables
- [ ] All secrets set in production
- [ ] JWT_SECRET is 64+ char random string
- [ ] Database credentials secure
- [ ] API keys for external services set

### Database
- [ ] Migrations run successfully
- [ ] Indexes created
- [ ] Backup strategy in place

### Redis
- [ ] Persistence enabled
- [ ] Memory limit configured
- [ ] Eviction policy set

### Monitoring
- [ ] Error tracking (Sentry)
- [ ] Performance monitoring (New Relic)
- [ ] Log aggregation (CloudWatch)
- [ ] Uptime monitoring

### Security
- [ ] HTTPS enabled
- [ ] CORS configured correctly
- [ ] Rate limiting active
- [ ] SQL injection protection verified
- [ ] XSS protection enabled
- [ ] CSRF tokens implemented

## Part 8: Documentation

### API Documentation
- [ ] OpenAPI/Swagger spec generated
- [ ] All endpoints documented
- [ ] Example requests/responses provided

### User Documentation
- [ ] Getting started guide
- [ ] Feature documentation
- [ ] FAQ section
- [ ] Video tutorials

### Developer Documentation
- [ ] Architecture overview
- [ ] Module descriptions
- [ ] Deployment guide
- [ ] Contributing guidelines
