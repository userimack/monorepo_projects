# Phase 9: News & Fundamentals

**Prerequisites**: Phase 1-8 complete, RSS parser library installed

## Objective
Build news ingestion, fundamentals data management, and corporate calendar.

## Module Location
`apps/api/src/modules/news/`

## Part 1: News Endpoints

### File: `news.routes.ts` and `news.service.ts`

#### GET /api/news/feed?category=&symbol=&page=1&limit=20
**Categories**: `ALL`, `RESULTS`, `ECONOMY`, `ANNOUNCEMENTS`, `GLOBAL`, `CORPORATE`
- If symbol specified: filter to news tagged with that symbol

#### GET /api/news/symbol/:symbol
- News for a specific stock (last 50 items)

#### GET /api/news/announcements
- BSE/NSE exchange filings (last 100)

#### GET /api/fundamentals/:symbol
- Complete fundamentals (from cache)

#### GET /api/fundamentals/:symbol/peers
- 5 closest sector peers with comparative ratios

#### GET /api/calendar/results
- Upcoming quarterly results (next 30 days)

#### GET /api/calendar/dividends
- Upcoming ex-dividend dates (next 30 days)

## Part 2: News Ingestion Service

### BullMQ Job: News Fetcher
**Schedule**: Repeating job every 60 seconds

```typescript
async function fetchNews() {
  // STEP 1: Fetch RSS feeds from configured sources
  const feedUrls = process.env.NEWS_FEED_URLS.split(',')
  
  for (const feedUrl of feedUrls) {
    // STEP 2: Parse RSS with fast-xml-parser or rss-parser
    const feed = await parser.parseURL(feedUrl)
    
    for (const item of feed.items) {
      // STEP 3: Check if already in DB (by guid/link)
      const exists = await prisma.newsItem.findUnique({
        where: { guid: item.guid }
      })
      
      if (!exists) {
        // a. Extract stock symbols: regex match against NSE symbol master list
        const symbols = extractSymbols(item.title + ' ' + item.content)
        
        // b. Determine category from keywords
        const category = categorizeNews(item.title, item.content)
        
        // c. Store in DB
        const newsItem = await prisma.newsItem.create({
          data: {
            guid: item.guid,
            title: item.title,
            content: item.content,
            source: item.source,
            publishedAt: item.pubDate,
            category,
            symbols
          }
        })
        
        // d. Redis PUBLISH news:feed JSON(item)
        await redis.publish('news:feed', JSON.stringify(newsItem))
        
        // e. For each tagged symbol: Redis PUBLISH news:symbol:{sym}
        for (const symbol of symbols) {
          await redis.publish(`news:symbol:${symbol}`, JSON.stringify(newsItem))
        }
      }
    }
  }
}
```

### Symbol Extraction Logic
```typescript
function extractSymbols(text: string): string[] {
  const symbols = await redis.smembers('symbols:nse:equity')
  const found: string[] = []
  
  for (const symbol of symbols) {
    // Check if symbol appears as whole word
    const regex = new RegExp(`\\b${symbol}\\b`, 'i')
    if (regex.test(text)) {
      found.push(symbol)
    }
  }
  
  return found
}
```

### News Categorization
```typescript
function categorizeNews(title: string, content: string): string {
  const text = (title + ' ' + content).toLowerCase()
  
  if (text.includes('result') || text.includes('earnings') || text.includes('quarterly')) {
    return 'RESULTS'
  }
  if (text.includes('rbi') || text.includes('gdp') || text.includes('inflation')) {
    return 'ECONOMY'
  }
  if (text.includes('announcement') || text.includes('filing') || text.includes('disclosure')) {
    return 'ANNOUNCEMENTS'
  }
  if (text.includes('global') || text.includes('international') || text.includes('fed')) {
    return 'GLOBAL'
  }
  
  return 'CORPORATE'
}
```

## Part 3: WebSocket Broadcasting

### Integration with WebSocketManager
```typescript
// In WebSocketManager, subscribe to Redis channels
redisSubscriber.subscribe('news:feed')
redisSubscriber.psubscribe('news:symbol:*')

redisSubscriber.on('message', (channel, message) => {
  if (channel === 'news:feed') {
    wsManager.broadcast('news:feed', JSON.parse(message))
  }
})

redisSubscriber.on('pmessage', (pattern, channel, message) => {
  if (channel.startsWith('news:symbol:')) {
    const symbol = channel.split(':')[2]
    wsManager.broadcast(`news:symbol:${symbol}`, JSON.parse(message))
  }
})
```

## Part 4: Fundamentals Data

### Database Model
```prisma
model FundamentalsData {
  id                String   @id @default(cuid())
  symbol            String   @unique
  pe                Float?
  pb                Float?
  roe               Float?
  roce              Float?
  debtEquity        Float?
  eps               Float?
  revenueGrowth     Float?
  marketCapCr       Float?
  sector            String?
  industry          String?
  promoterHolding   Float?
  fiiHolding        Float?
  dividendYield     Float?
  bookValue         Float?
  lastResultDate    DateTime?
  nextResultDate    DateTime?
  updatedAt         DateTime @updatedAt
}
```

### BullMQ Job: Fundamentals Refresh
**Schedule**: Every night at 11 PM

```typescript
async function refreshFundamentals() {
  const symbols = await redis.smembers('symbols:nse:equity')
  
  for (const symbol of symbols) {
    try {
      // Fetch from configured fundamentals API
      const response = await fetch(
        `${process.env.FUNDAMENTALS_API_URL}/stock/${symbol}`,
        { 
          headers: { 
            'X-API-Key': process.env.FUNDAMENTALS_API_KEY 
          } 
        }
      )
      
      const data = await response.json()
      
      // Store in Redis with 24 hour TTL
      await redis.set(
        `fundamentals:${symbol}`, 
        JSON.stringify(data), 
        'EX', 
        86400
      )
      
      // Also update database for persistence
      await prisma.fundamentalsData.upsert({
        where: { symbol },
        update: data,
        create: { symbol, ...data }
      })
    } catch (error) {
      console.error(`Failed to fetch fundamentals for ${symbol}:`, error)
    }
  }
}
```

## Part 5: Corporate Calendar

### Results Calendar
```typescript
async function getUpcomingResults(days = 30): Promise<ResultsCalendar[]> {
  const endDate = new Date()
  endDate.setDate(endDate.getDate() + days)
  
  return await prisma.fundamentalsData.findMany({
    where: {
      nextResultDate: {
        gte: new Date(),
        lte: endDate
      }
    },
    orderBy: { nextResultDate: 'asc' }
  })
}
```

### Dividend Calendar
```typescript
async function getUpcomingDividends(days = 30): Promise<DividendCalendar[]> {
  const endDate = new Date()
  endDate.setDate(endDate.getDate() + days)
  
  return await prisma.dividendAnnouncement.findMany({
    where: {
      exDate: {
        gte: new Date(),
        lte: endDate
      }
    },
    orderBy: { exDate: 'asc' }
  })
}
```

## Environment Variables

Add to `.env`:
```
NEWS_FEED_URLS=https://economictimes.indiatimes.com/markets/rss.cms,https://www.moneycontrol.com/rss/marketreports.xml
FUNDAMENTALS_API_URL=https://api.example.com
FUNDAMENTALS_API_KEY=your_api_key_here
```

## Testing Checklist
- [ ] News feeds parse correctly
- [ ] Symbol extraction works
- [ ] News categorization accurate
- [ ] WebSocket broadcasts news
- [ ] Fundamentals refresh nightly
- [ ] Fundamentals cache works
- [ ] Peer comparison accurate
- [ ] Results calendar shows upcoming events
- [ ] Dividend calendar shows upcoming ex-dates
