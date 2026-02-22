# Phase 11: Gamification & Competitions

**Prerequisites**: Phase 1-10 complete

## Objective
Build leaderboards, competitions, and badge system for user engagement.

## Module Location
`apps/api/src/modules/gamification/`

## Part 1: Leaderboard

### File: `leaderboard.routes.ts` and `leaderboard.service.ts`

#### GET /api/leaderboard?period=ALL_TIME&limit=100
**Period options**: `ALL_TIME`, `THIS_MONTH`, `THIS_WEEK`, `TODAY`

**Return**:
```typescript
Array<{
  rank: number
  userId: string
  displayName: string
  portfolioValue: number
  returnPct: number
  xirr: number
  winRate: number
  totalTrades: number
}>
```

**Logic**:
- Exclude users who have reset their account in the current period
- Show note on profile instead: "Reset on [date]"
- Cache in Redis for 5 minutes: `leaderboard:{period}`

**Implementation**:
```typescript
async function getLeaderboard(period: string, limit: number) {
  const cacheKey = `leaderboard:${period}`
  const cached = await redis.get(cacheKey)
  if (cached) return JSON.parse(cached)
  
  // Calculate date range based on period
  const { startDate, endDate } = getPeriodRange(period)
  
  // Get users who haven't reset in this period
  const users = await prisma.user.findMany({
    where: {
      isActive: true,
      OR: [
        { lastResetAt: null },
        { lastResetAt: { lt: startDate } }
      ]
    },
    include: {
      vmeLedger: true
    }
  })
  
  // Calculate metrics for each user
  const leaderboard = await Promise.all(
    users.map(async (user) => {
      const portfolio = await calculatePortfolioValue(user.id)
      const metrics = await calculateMetrics(user.id, startDate, endDate)
      
      return {
        rank: 0, // Will be set after sorting
        userId: user.id,
        displayName: user.displayName,
        portfolioValue: portfolio.total,
        returnPct: portfolio.returnPct,
        xirr: metrics.xirr,
        winRate: metrics.winRate,
        totalTrades: metrics.totalTrades
      }
    })
  )
  
  // Sort by returnPct descending
  leaderboard.sort((a, b) => b.returnPct - a.returnPct)
  
  // Assign ranks
  leaderboard.forEach((entry, index) => {
    entry.rank = index + 1
  })
  
  // Take top N
  const result = leaderboard.slice(0, limit)
  
  // Cache for 5 minutes
  await redis.set(cacheKey, JSON.stringify(result), 'EX', 300)
  
  return result
}
```

#### GET /api/leaderboard/my-rank
- Return current user's rank + 2 users above + 2 below (context window)

## Part 2: Competitions

### File: `competition.routes.ts` and `competition.service.ts`

#### POST /api/competitions (requires PRO or INSTITUTION tier)
**Body**:
```typescript
{
  name: string
  description: string
  startAt: DateTime
  endAt: DateTime
  startingBalance: number
  allowedSegments: string[]
  maxParticipants?: number
  resultMetric: 'PORTFOLIO_RETURN' | 'ABSOLUTE_PNL' | 'SHARPE_RATIO' | 'WIN_RATE'
  isPublic: boolean
}
```

**Validation**:
- `startAt` must be a future market opening time
- `endAt > startAt`
- User must have PRO or INSTITUTION tier

#### GET /api/competitions?status=ACTIVE
- List competitions (filter by status)

#### GET /api/competitions/:id
- Competition details + participant count

#### GET /api/competitions/:id/leaderboard
- Competition-specific leaderboard
- Sorted by `resultMetric` specified in competition

#### POST /api/competitions/:id/join
**Actions**:
1. Check competition hasn't reached `maxParticipants`
2. Check competition status is ACTIVE
3. Create `CompetitionParticipant` record
4. Create a SEPARATE VmeLedger entry for this competition
   - **IMPORTANT**: Personal portfolio is completely unaffected by competition trades
5. Initialize participant with `startingBalance` from competition

**Implementation**:
```typescript
async function joinCompetition(competitionId: string, userId: string) {
  const competition = await prisma.competition.findUnique({
    where: { id: competitionId },
    include: { _count: { select: { participants: true } } }
  })
  
  if (competition.status !== 'ACTIVE') {
    throw new Error('Competition is not active')
  }
  
  if (competition.maxParticipants && 
      competition._count.participants >= competition.maxParticipants) {
    throw new Error('Competition is full')
  }
  
  // Create participant
  await prisma.competitionParticipant.create({
    data: {
      competitionId,
      userId,
      startingBalance: competition.startingBalance,
      currentBalance: competition.startingBalance
    }
  })
  
  // Create separate VME ledger for competition
  await prisma.vmeLedger.create({
    data: {
      userId,
      competitionId,
      availableCash: competition.startingBalance
    }
  })
}
```

## Part 3: Badge System

### Database Model
```prisma
model Badge {
  id          String   @id @default(cuid())
  code        String   @unique
  name        String
  description String
  iconUrl     String?
  createdAt   DateTime @default(now())
}

model UserBadge {
  id        String   @id @default(cuid())
  userId    String
  badgeCode String
  earnedAt  DateTime @default(now())
  
  user  User  @relation(fields: [userId], references: [id])
  badge Badge @relation(fields: [badgeCode], references: [code])
  
  @@unique([userId, badgeCode])
}
```

### Badge Definitions

#### FIRST_TRADE
- **Trigger**: `user.totalTrades === 1`
- **Name**: "First Trade"
- **Description**: "Placed your first trade"

#### DAY_TRADER
- **Trigger**: Today's trade count >= 10
- **Name**: "Day Trader"
- **Description**: "Executed 10+ trades in a single day"

#### OPTION_BUYER
- **Trigger**: First trade with `segment=EQUITY_FNO` and side=BUY
- **Name**: "Option Buyer"
- **Description**: "Bought your first option contract"

#### OPTION_WRITER
- **Trigger**: First trade with `segment=EQUITY_FNO` and side=SELL (writing)
- **Name**: "Option Writer"
- **Description**: "Wrote your first option contract"

#### PROFITABLE_WEEK
- **Trigger**: Checked every Sunday 11 PM — if weekly P&L > 0
- **Name**: "Profitable Week"
- **Description**: "Ended the week with positive returns"

#### CONSISTENT_WINNER
- **Trigger**: 4 consecutive profitable weeks
- **Name**: "Consistent Winner"
- **Description**: "4 weeks of consecutive profits"

#### MULTIBAGGER
- **Trigger**: Any Holding where `pnlPercent >= 100`
- **Name**: "Multibagger"
- **Description**: "Achieved 100%+ returns on a holding"

#### IRON_HANDS
- **Trigger**: Any Holding held for >= 90 days with positive P&L (checked daily)
- **Name**: "Iron Hands"
- **Description**: "Held a profitable position for 90+ days"

#### FNO_GRADUATE
- **Trigger**: User completes 10 F&O trades
- **Name**: "F&O Graduate"
- **Description**: "Completed 10 derivatives trades"

#### COMPETITION_CHAMPION
- **Trigger**: Competition ends, user is in top 3
- **Name**: "Competition Champion"
- **Description**: "Finished in top 3 of a competition"

### Badge Evaluator Worker

#### BullMQ Event-Driven System

```typescript
// Emit event after every trade
eventEmitter.emit('trade.executed', {
  userId,
  trade,
  userStats
})

// Badge Evaluator Worker
badgeQueue.process('evaluate-badges', async (job) => {
  const { userId, trade, userStats } = job.data
  
  // Check FIRST_TRADE
  if (userStats.totalTrades === 1) {
    await awardBadge(userId, 'FIRST_TRADE')
  }
  
  // Check DAY_TRADER
  const todayTrades = await countTradesToday(userId)
  if (todayTrades >= 10) {
    await awardBadge(userId, 'DAY_TRADER')
  }
  
  // Check OPTION_BUYER
  if (trade.segment === 'EQUITY_FNO' && trade.side === 'BUY') {
    const hasBadge = await checkBadge(userId, 'OPTION_BUYER')
    if (!hasBadge) {
      await awardBadge(userId, 'OPTION_BUYER')
    }
  }
  
  // Check OPTION_WRITER
  if (trade.segment === 'EQUITY_FNO' && trade.side === 'SELL') {
    const hasBadge = await checkBadge(userId, 'OPTION_WRITER')
    if (!hasBadge) {
      await awardBadge(userId, 'OPTION_WRITER')
    }
  }
  
  // Check FNO_GRADUATE
  const fnoTrades = await countFNOTrades(userId)
  if (fnoTrades >= 10) {
    await awardBadge(userId, 'FNO_GRADUATE')
  }
})

async function awardBadge(userId: string, badgeCode: string) {
  // Check if already awarded
  const existing = await prisma.userBadge.findUnique({
    where: {
      userId_badgeCode: { userId, badgeCode }
    }
  })
  
  if (existing) return
  
  // Award badge
  await prisma.userBadge.create({
    data: { userId, badgeCode }
  })
  
  // Create notification
  await prisma.notification.create({
    data: {
      userId,
      type: 'badge_earned',
      title: 'New Badge Earned!',
      message: `You've earned the ${badgeCode} badge!`
    }
  })
  
  // WebSocket broadcast
  wsManager.broadcastToUser(userId, {
    type: 'badge_earned',
    badgeCode
  })
}
```

#### Scheduled Badge Checks

**PROFITABLE_WEEK** — Every Sunday 11 PM:
```typescript
async function checkProfitableWeek() {
  const users = await prisma.user.findMany({ where: { isActive: true } })
  
  for (const user of users) {
    const weekPnL = await calculateWeeklyPnL(user.id)
    if (weekPnL > 0) {
      await awardBadge(user.id, 'PROFITABLE_WEEK')
    }
  }
}
```

**CONSISTENT_WINNER** — Every Sunday 11 PM:
```typescript
async function checkConsistentWinner() {
  const users = await prisma.user.findMany({ where: { isActive: true } })
  
  for (const user of users) {
    const last4Weeks = await getLast4WeeksPnL(user.id)
    if (last4Weeks.every(week => week.pnl > 0)) {
      await awardBadge(user.id, 'CONSISTENT_WINNER')
    }
  }
}
```

**IRON_HANDS & MULTIBAGGER** — Daily at midnight:
```typescript
async function checkHoldingBadges() {
  const holdings = await prisma.holding.findMany({
    where: { quantity: { gt: 0 } }
  })
  
  for (const holding of holdings) {
    // Check MULTIBAGGER
    if (holding.pnlPercent >= 100) {
      await awardBadge(holding.userId, 'MULTIBAGGER')
    }
    
    // Check IRON_HANDS
    const daysHeld = Math.floor(
      (Date.now() - holding.firstBoughtAt.getTime()) / (1000 * 60 * 60 * 24)
    )
    if (daysHeld >= 90 && holding.pnl > 0) {
      await awardBadge(holding.userId, 'IRON_HANDS')
    }
  }
}
```

## Part 4: Endpoints

#### GET /api/badges/my-badges
- Return all badges earned by current user with `earnedAt` dates

#### GET /api/badges/all
- Return all available badges with descriptions

## Testing Checklist
- [ ] Leaderboard calculates correctly
- [ ] Leaderboard excludes recent resets
- [ ] Leaderboard caching works
- [ ] My rank shows context window
- [ ] Competition creation restricted to PRO+
- [ ] Competition join works
- [ ] Separate VME ledger for competitions
- [ ] Competition leaderboard accurate
- [ ] All badges trigger correctly
- [ ] Badge notifications sent
- [ ] Duplicate badges prevented
