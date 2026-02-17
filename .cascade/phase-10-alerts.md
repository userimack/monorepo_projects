# Phase 10: Notifications & Alerts

**Prerequisites**: Phase 1-9 complete, WebSocket system running

## Objective
Build price alerts, notifications system, and scheduled reminders.

## Module Location
`apps/api/src/modules/alerts/`

## Part 1: Alert Endpoints

### File: `alerts.routes.ts` and `alerts.service.ts`

#### POST /api/alerts/price
**Body**: `{ symbol, exchange, alertType, targetValue, channels }`

**Validation**:
- Check user hasn't exceeded alert limit (see `02-TIER-LIMITS.md`)
  - FREE: 10 alerts
  - STANDARD: 50 alerts
  - PRO: 200 alerts

**Actions**:
1. Save `PriceAlert` to database
2. Cache in Redis: `SADD alerts:active:{symbol} JSON(alert)`

#### GET /api/alerts/price
- List user's active alerts

#### DELETE /api/alerts/price/:id
- Delete alert
- Remove from Redis set: `SREM alerts:active:{symbol} alertJson`

#### GET /api/notifications?page=1&limit=20&unreadOnly=false
- Return paginated notifications

#### POST /api/notifications/read
**Body**: `{ ids: string[] }` or `{ all: true }`
- Mark notifications as read

#### GET /api/notifications/unread-count
- Return count for badge in UI

## Part 2: Alert Trigger Service

### File: `alert-trigger.service.ts`

Called from `MarketDataService` on EVERY tick.

```typescript
async function checkPriceAlerts(symbol: string, currentPrice: number, openPrice: number): Promise<void> {
  // Get alert list
  const alerts = await redis.smembers(`alerts:active:${symbol}`)
  
  for (const alertJson of alerts) {
    const alert = JSON.parse(alertJson)
    let triggered = false
    
    switch (alert.alertType) {
      case 'ABOVE':
        triggered = currentPrice >= alert.targetValue
        break
      
      case 'BELOW':
        triggered = currentPrice <= alert.targetValue
        break
      
      case 'PCT_UP':
        const pctUp = (currentPrice - openPrice) / openPrice * 100
        triggered = pctUp >= alert.targetValue
        break
      
      case 'PCT_DOWN':
        const pctDown = (openPrice - currentPrice) / openPrice * 100
        triggered = pctDown >= alert.targetValue
        break
      
      case 'W52_HIGH':
        const high52w = await get52WeekHigh(symbol)
        triggered = currentPrice >= high52w
        break
      
      case 'W52_LOW':
        const low52w = await get52WeekLow(symbol)
        triggered = currentPrice <= low52w
        break
    }
    
    if (triggered) {
      await triggerAlert(alert, currentPrice)
    }
  }
}

async function triggerAlert(alert: PriceAlert, currentPrice: number): Promise<void> {
  // Update PriceAlert in DB
  await prisma.priceAlert.update({
    where: { id: alert.id },
    data: {
      isTriggered: true,
      triggeredAt: new Date()
    }
  })
  
  // Remove from Redis active set
  await redis.srem(`alerts:active:${alert.symbol}`, JSON.stringify(alert))
  
  // Create Notification record
  await prisma.notification.create({
    data: {
      userId: alert.userId,
      type: 'price_alert',
      title: `Price Alert: ${alert.symbol}`,
      message: `${alert.symbol} ${alert.alertType} ₹${alert.targetValue}. Current: ₹${currentPrice}`,
      metadata: { alert, currentPrice }
    }
  })
  
  // WebSocket broadcast
  wsManager.broadcastToUser(alert.userId, {
    type: 'price_alert',
    alert,
    currentPrice
  })
  
  // Email notification if channel includes EMAIL
  if (alert.channels.includes('EMAIL')) {
    await bullMQ.add('send-email', {
      userId: alert.userId,
      type: 'price_alert',
      alert,
      currentPrice
    })
  }
}
```

## Part 3: Notification Types

### Database Model
```prisma
model Notification {
  id        String   @id @default(cuid())
  userId    String
  type      String   // see types below
  title     String
  message   String
  metadata  Json?
  isRead    Boolean  @default(false)
  createdAt DateTime @default(now())
  
  user User @relation(fields: [userId], references: [id])
  
  @@index([userId, isRead, createdAt])
}
```

### Notification Types
- `price_alert` — Price alert triggered
- `order_filled` — Order fully filled
- `order_rejected` — Order rejected
- `order_cancelled` — Order cancelled
- `margin_warning` — Margin usage 75-90%
- `margin_call` — Margin usage 90-100%
- `force_squareoff` — Position force squared off
- `fno_expiry_reminder` — F&O contract expiring soon
- `mis_squareoff_reminder` — MIS auto-squareoff reminder
- `competition_start` — Competition started
- `competition_end` — Competition ended
- `market_holiday` — Market holiday tomorrow
- `dividend_credited` — Dividend credited
- `account_reset` — Account reset completed

## Part 4: Scheduled Notifications

### BullMQ Cron Jobs

#### MIS Reminder (15 minutes before)
**Schedule**: `'0 15 * * 1-5'` IST (3:00 PM)

```typescript
async function sendMISReminder15Min() {
  const usersWithMIS = await prisma.position.findMany({
    where: {
      product: 'MIS',
      isOpen: true
    },
    select: { userId: true },
    distinct: ['userId']
  })
  
  for (const { userId } of usersWithMIS) {
    await createNotification({
      userId,
      type: 'mis_squareoff_reminder',
      title: 'MIS Auto Square-off in 15 minutes',
      message: 'Your MIS positions will be automatically squared off at 3:15 PM'
    })
  }
}
```

#### MIS Final Reminder (5 minutes before)
**Schedule**: `'10 15 * * 1-5'` IST (3:10 PM)

```typescript
async function sendMISReminderFinal() {
  const usersWithMIS = await prisma.position.findMany({
    where: {
      product: 'MIS',
      isOpen: true
    },
    select: { userId: true },
    distinct: ['userId']
  })
  
  for (const { userId } of usersWithMIS) {
    await createNotification({
      userId,
      type: 'mis_squareoff_reminder',
      title: 'MIS Square-off in 5 minutes',
      message: 'Final reminder: MIS positions will be squared off at 3:15 PM'
    })
  }
}
```

#### F&O Expiry Reminder
**Schedule**: Daily at 9 AM

```typescript
async function sendFNOExpiryReminders() {
  const today = new Date()
  const threeDaysLater = new Date(today)
  threeDaysLater.setDate(today.getDate() + 3)
  
  // Find contracts expiring in 3 days, tomorrow, or today
  const expiringContracts = await prisma.fnoContract.findMany({
    where: {
      expiryDate: {
        gte: today,
        lte: threeDaysLater
      },
      isActive: true
    }
  })
  
  // Find users with positions in these contracts
  for (const contract of expiringContracts) {
    const positions = await prisma.position.findMany({
      where: {
        symbol: contract.symbol,
        isOpen: true
      }
    })
    
    for (const position of positions) {
      const daysToExpiry = Math.ceil(
        (contract.expiryDate.getTime() - today.getTime()) / (1000 * 60 * 60 * 24)
      )
      
      await createNotification({
        userId: position.userId,
        type: 'fno_expiry_reminder',
        title: `F&O Expiry Alert: ${contract.symbol}`,
        message: `Your ${contract.contractType} position in ${contract.underlyingSymbol} expires in ${daysToExpiry} day(s)`
      })
    }
  }
}
```

#### Market Holiday Reminder
**Schedule**: Daily at 9 PM

```typescript
async function sendMarketHolidayReminder() {
  const tomorrow = new Date()
  tomorrow.setDate(tomorrow.getDate() + 1)
  
  const isHoliday = await checkIfHoliday(tomorrow)
  
  if (isHoliday) {
    const activeUsers = await prisma.user.findMany({
      where: { isActive: true }
    })
    
    for (const user of activeUsers) {
      await createNotification({
        userId: user.id,
        type: 'market_holiday',
        title: 'Market Holiday Tomorrow',
        message: 'Markets will be closed tomorrow. Plan your trades accordingly.'
      })
    }
  }
}
```

## Part 5: Email Notifications

### BullMQ Worker: Email Sender

```typescript
emailQueue.process('send-email', async (job) => {
  const { userId, type, ...data } = job.data
  
  const user = await prisma.user.findUnique({
    where: { id: userId }
  })
  
  if (!user || !user.email) return
  
  const emailTemplate = getEmailTemplate(type, data)
  
  await sendEmail({
    to: user.email,
    subject: emailTemplate.subject,
    html: emailTemplate.html
  })
})

async function sendEmail({ to, subject, html }) {
  const transporter = nodemailer.createTransport({
    host: process.env.SMTP_HOST,
    port: process.env.SMTP_PORT,
    auth: {
      user: process.env.SMTP_USER,
      pass: process.env.SMTP_PASS
    }
  })
  
  await transporter.sendMail({
    from: process.env.FROM_EMAIL,
    to,
    subject,
    html
  })
}
```

## Environment Variables

Add to `.env`:
```
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASS=your_app_password
FROM_EMAIL=noreply@trademock.in
```

## Testing Checklist
- [ ] Price alerts trigger correctly for all types
- [ ] Alert limits enforced per tier
- [ ] Notifications created and stored
- [ ] WebSocket broadcasts work
- [ ] Email notifications sent
- [ ] MIS reminders sent at correct times
- [ ] F&O expiry reminders sent
- [ ] Market holiday reminders sent
- [ ] Unread count accurate
- [ ] Mark as read works
