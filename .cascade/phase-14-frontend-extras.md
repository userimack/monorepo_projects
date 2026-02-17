# Phase 14: Frontend — Charts, Screener, News

**Prerequisites**: Phase 12-13 complete

## Objective
Add charting indicators, stock screener UI, and news feed components.

## Part 1: Chart Indicators

### File: `components/charts/IndicatorMenu.tsx`

```tsx
const AVAILABLE_INDICATORS = [
  { id: 'sma', name: 'SMA', category: 'Moving Averages' },
  { id: 'ema', name: 'EMA', category: 'Moving Averages' },
  { id: 'rsi', name: 'RSI', category: 'Momentum' },
  { id: 'macd', name: 'MACD', category: 'Momentum' },
  { id: 'bb', name: 'Bollinger Bands', category: 'Volatility' },
  { id: 'vwap', name: 'VWAP', category: 'Volume' }
]

export function IndicatorMenu({ onAdd }) {
  const [search, setSearch] = useState('')
  
  const filtered = AVAILABLE_INDICATORS.filter(ind =>
    ind.name.toLowerCase().includes(search.toLowerCase())
  )
  
  return (
    <div className="p-4 space-y-3">
      <input
        type="text"
        placeholder="Search indicators..."
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        className="w-full px-3 py-2 bg-slate-700 rounded"
      />
      
      {Object.entries(groupBy(filtered, 'category')).map(([category, indicators]) => (
        <div key={category}>
          <div className="text-xs text-slate-400 mb-2">{category}</div>
          <div className="space-y-1">
            {indicators.map(ind => (
              <button
                key={ind.id}
                className="w-full text-left px-3 py-2 hover:bg-slate-700 rounded"
                onClick={() => onAdd(ind.id)}
              >
                {ind.name}
              </button>
            ))}
          </div>
        </div>
      ))}
    </div>
  )
}
```

### Enhanced TradingChart with Indicators

```tsx
export function TradingChart() {
  const [activeIndicators, setActiveIndicators] = useState<string[]>([])
  const [indicatorSeries, setIndicatorSeries] = useState<Map<string, ISeriesApi>>(new Map())
  
  const addIndicator = (indicatorId: string) => {
    if (activeIndicators.includes(indicatorId)) return
    
    setActiveIndicators([...activeIndicators, indicatorId])
    
    // Create series based on indicator type
    switch (indicatorId) {
      case 'sma':
        const smaSeries = chart.addLineSeries({
          color: '#3B82F6',
          lineWidth: 2,
          title: 'SMA(20)'
        })
        // Calculate and set SMA data
        break
      
      case 'rsi':
        // Create separate pane for RSI
        const rsiPane = chart.addPane({ height: 25 })
        const rsiSeries = rsiPane.addLineSeries({
          color: '#8B5CF6',
          lineWidth: 2
        })
        // Add horizontal lines at 30 and 70
        break
      
      // ... other indicators
    }
  }
  
  const removeIndicator = (indicatorId: string) => {
    setActiveIndicators(activeIndicators.filter(id => id !== indicatorId))
    const series = indicatorSeries.get(indicatorId)
    if (series) {
      chart.removeSeries(series)
      indicatorSeries.delete(indicatorId)
    }
  }
  
  return (
    <div className="h-full flex flex-col">
      {/* Toolbar */}
      <div className="h-10 border-b border-slate-700 flex items-center px-4 gap-2">
        {/* Timeframe buttons */}
        {/* ... */}
        
        {/* Indicator button */}
        <button onClick={() => setShowIndicatorMenu(true)}>
          + Indicator
        </button>
        
        {/* Active indicators chips */}
        <div className="flex gap-2">
          {activeIndicators.map(id => (
            <div key={id} className="px-2 py-1 bg-slate-700 rounded flex items-center gap-2">
              <span className="text-sm">{id.toUpperCase()}</span>
              <button onClick={() => removeIndicator(id)}>×</button>
            </div>
          ))}
        </div>
      </div>
      
      {/* Chart */}
      <div ref={chartContainerRef} className="flex-1" />
      
      {/* Indicator Menu Modal */}
      {showIndicatorMenu && (
        <Modal onClose={() => setShowIndicatorMenu(false)}>
          <IndicatorMenu onAdd={addIndicator} />
        </Modal>
      )}
    </div>
  )
}
```

### Drawing Tools

```tsx
export function DrawingTools({ chart }) {
  const [activeTool, setActiveTool] = useState<string | null>(null)
  const [drawings, setDrawings] = useState<Drawing[]>([])
  
  const tools = [
    { id: 'cursor', icon: '↖', name: 'Cursor' },
    { id: 'trendline', icon: '/', name: 'Trendline' },
    { id: 'horizontal', icon: '—', name: 'Horizontal Line' },
    { id: 'fib', icon: 'φ', name: 'Fibonacci' },
    { id: 'rectangle', icon: '▭', name: 'Rectangle' },
    { id: 'text', icon: 'T', name: 'Text' }
  ]
  
  useEffect(() => {
    if (!activeTool || activeTool === 'cursor') return
    
    // Add click handlers to chart for drawing
    const handleClick = (param) => {
      // Start or complete drawing based on tool
    }
    
    chart.subscribeClick(handleClick)
    return () => chart.unsubscribeClick(handleClick)
  }, [activeTool])
  
  // Save drawings to localStorage
  useEffect(() => {
    const key = `drawings:${symbol}:${timeframe}`
    localStorage.setItem(key, JSON.stringify(drawings))
  }, [drawings, symbol, timeframe])
  
  return (
    <div className="absolute left-4 top-16 bg-slate-800 rounded shadow-lg p-2 space-y-1">
      {tools.map(tool => (
        <button
          key={tool.id}
          className={cn(
            'w-10 h-10 flex items-center justify-center rounded hover:bg-slate-700',
            activeTool === tool.id && 'bg-blue-600'
          )}
          onClick={() => setActiveTool(tool.id)}
          title={tool.name}
        >
          {tool.icon}
        </button>
      ))}
    </div>
  )
}
```

## Part 2: Stock Screener

### File: `app/screener/page.tsx`

```tsx
export default function ScreenerPage() {
  const [filters, setFilters] = useState<Filter[]>([])
  const [results, setResults] = useState<ScreenerResult[]>([])
  const [loading, setLoading] = useState(false)
  
  const runScreener = async () => {
    setLoading(true)
    const response = await fetch('/api/screener/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filters })
    })
    const data = await response.json()
    setResults(data.results)
    setLoading(false)
  }
  
  // Auto-run with debounce
  useEffect(() => {
    const timer = setTimeout(runScreener, 500)
    return () => clearTimeout(timer)
  }, [filters])
  
  return (
    <div className="h-screen flex bg-slate-900">
      {/* Left Sidebar: Filters */}
      <aside className="w-80 border-r border-slate-700 overflow-y-auto">
        <FilterPanel filters={filters} onChange={setFilters} />
      </aside>
      
      {/* Main Area: Results */}
      <main className="flex-1 flex flex-col">
        <ResultsTable results={results} loading={loading} />
      </main>
    </div>
  )
}
```

### Filter Panel Component

```tsx
export function FilterPanel({ filters, onChange }) {
  const addFilter = (field: string) => {
    onChange([...filters, {
      id: crypto.randomUUID(),
      field,
      operator: 'gte',
      value: 0
    }])
  }
  
  const updateFilter = (id: string, updates: Partial<Filter>) => {
    onChange(filters.map(f => f.id === id ? { ...f, ...updates } : f))
  }
  
  const removeFilter = (id: string) => {
    onChange(filters.filter(f => f.id !== id))
  }
  
  return (
    <div className="p-4 space-y-4">
      {/* Header */}
      <div className="flex justify-between items-center">
        <h2 className="font-semibold">Filters</h2>
        <button 
          className="text-sm text-blue-500"
          onClick={() => onChange([])}
        >
          Clear All
        </button>
      </div>
      
      {/* Market Cap */}
      <Accordion title="Market Cap" count={filters.filter(f => f.field === 'marketCapCr').length}>
        <div className="space-y-2">
          <button onClick={() => addFilter('marketCapCr')}>
            + Add Market Cap Filter
          </button>
        </div>
      </Accordion>
      
      {/* Valuation */}
      <Accordion title="Valuation" count={filters.filter(f => ['pe', 'pb'].includes(f.field)).length}>
        <div className="space-y-3">
          <RangeSlider
            label="P/E Ratio"
            min={0}
            max={100}
            value={[0, 100]}
            onChange={(value) => addFilter('pe')}
          />
          <RangeSlider
            label="P/B Ratio"
            min={0}
            max={20}
            value={[0, 20]}
            onChange={(value) => addFilter('pb')}
          />
        </div>
      </Accordion>
      
      {/* Quality */}
      <Accordion title="Quality" count={filters.filter(f => ['roe', 'roce', 'debtEquity'].includes(f.field)).length}>
        <div className="space-y-3">
          <RangeSlider label="ROE %" min={0} max={50} />
          <RangeSlider label="ROCE %" min={0} max={50} />
          <RangeSlider label="Debt/Equity" min={0} max={5} />
        </div>
      </Accordion>
      
      {/* Growth */}
      <Accordion title="Growth" count={filters.filter(f => ['revenueGrowthYoY', 'epsGrowthYoY'].includes(f.field)).length}>
        <div className="space-y-3">
          <RangeSlider label="Revenue Growth %" min={-50} max={100} />
          <RangeSlider label="EPS Growth %" min={-50} max={100} />
        </div>
      </Accordion>
      
      {/* Technical */}
      <Accordion title="Technical" count={filters.filter(f => ['rsi14', 'volumeRatio20d'].includes(f.field)).length}>
        <div className="space-y-3">
          <RangeSlider label="RSI (14)" min={0} max={100} />
          <RangeSlider label="Volume Ratio" min={0} max={5} />
          <RangeSlider label="% from 52W High" min={-100} max={0} />
        </div>
      </Accordion>
      
      {/* Active Filters */}
      {filters.length > 0 && (
        <div className="pt-4 border-t border-slate-700">
          <div className="text-sm font-semibold mb-2">Active Filters</div>
          <div className="space-y-2">
            {filters.map(filter => (
              <FilterChip
                key={filter.id}
                filter={filter}
                onUpdate={(updates) => updateFilter(filter.id, updates)}
                onRemove={() => removeFilter(filter.id)}
              />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
```

### Results Table Component

```tsx
export function ResultsTable({ results, loading }) {
  const [sortBy, setSortBy] = useState<string>('marketCapCr')
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc')
  
  const sorted = useMemo(() => {
    return [...results].sort((a, b) => {
      const aVal = a[sortBy]
      const bVal = b[sortBy]
      return sortOrder === 'asc' ? aVal - bVal : bVal - aVal
    })
  }, [results, sortBy, sortOrder])
  
  return (
    <div className="flex-1 overflow-auto">
      {loading && <LoadingSpinner />}
      
      <table className="w-full">
        <thead className="sticky top-0 bg-slate-800 z-10">
          <tr>
            <SortableHeader field="symbol" label="Symbol" />
            <SortableHeader field="companyName" label="Company" />
            <SortableHeader field="sector" label="Sector" />
            <SortableHeader field="ltp" label="LTP" />
            <SortableHeader field="changePct" label="Change %" />
            <SortableHeader field="pe" label="P/E" />
            <SortableHeader field="roe" label="ROE %" />
            <SortableHeader field="marketCapCr" label="Mkt Cap (Cr)" />
            <SortableHeader field="volume" label="Volume" />
          </tr>
        </thead>
        <tbody>
          {sorted.map(result => (
            <tr 
              key={result.symbol}
              className="border-b border-slate-800 hover:bg-slate-800/50"
            >
              <td className="py-3 px-4 font-semibold">{result.symbol}</td>
              <td className="py-3 px-4">{result.companyName}</td>
              <td className="py-3 px-4 text-sm text-slate-400">{result.sector}</td>
              <td className="py-3 px-4 font-mono">{result.ltp.toFixed(2)}</td>
              <td className={cn(
                'py-3 px-4 font-mono',
                result.changePct >= 0 ? 'text-green-500' : 'text-red-500'
              )}>
                {formatPriceChange(result.changePct)}%
              </td>
              <td className="py-3 px-4">{result.pe?.toFixed(2) ?? '-'}</td>
              <td className="py-3 px-4">{result.roe?.toFixed(2) ?? '-'}</td>
              <td className="py-3 px-4">{formatNumber(result.marketCapCr)}</td>
              <td className="py-3 px-4">{formatNumber(result.volume)}</td>
              <td className="py-3 px-4">
                <QuickActions symbol={result.symbol} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      
      {/* Pagination */}
      <div className="p-4 border-t border-slate-700 flex justify-between items-center">
        <div className="text-sm text-slate-400">
          Showing {results.length} stocks
        </div>
        <Pagination />
      </div>
    </div>
  )
}

function QuickActions({ symbol }) {
  return (
    <div className="flex gap-2">
      <button className="p-1 hover:bg-slate-700 rounded" title="Add to Watchlist">
        +
      </button>
      <button className="p-1 hover:bg-slate-700 rounded text-green-500" title="Buy">
        B
      </button>
      <button className="p-1 hover:bg-slate-700 rounded text-red-500" title="Sell">
        S
      </button>
      <button className="p-1 hover:bg-slate-700 rounded" title="View Chart">
        📈
      </button>
    </div>
  )
}
```

## Part 3: News Feed

### File: `components/news/NewsFeed.tsx`

```tsx
export function NewsFeed() {
  const [news, setNews] = useState<NewsItem[]>([])
  const [category, setCategory] = useState('ALL')
  const { subscribe } = useWebSocket()
  
  useEffect(() => {
    // Subscribe to news feed
    subscribe(['news:feed'])
    
    // Fetch initial news
    fetchNews(category)
  }, [category])
  
  // Listen for new news via WebSocket
  useEffect(() => {
    const handleNewNews = (item: NewsItem) => {
      setNews(prev => [{ ...item, isNew: true }, ...prev.slice(0, 99)])
      
      // Remove "NEW" badge after 5 seconds
      setTimeout(() => {
        setNews(prev => prev.map(n => 
          n.id === item.id ? { ...n, isNew: false } : n
        ))
      }, 5000)
    }
    
    // Subscribe to WebSocket messages
    // ... implementation
  }, [])
  
  return (
    <div className="h-full flex flex-col">
      {/* Category Tabs */}
      <div className="h-12 border-b border-slate-700 flex items-center px-4 gap-2">
        {['ALL', 'RESULTS', 'ECONOMY', 'ANNOUNCEMENTS', 'GLOBAL'].map(cat => (
          <button
            key={cat}
            className={cn(
              'px-3 py-1 rounded text-sm',
              category === cat ? 'bg-blue-600' : 'hover:bg-slate-700'
            )}
            onClick={() => setCategory(cat)}
          >
            {cat}
          </button>
        ))}
      </div>
      
      {/* News List */}
      <div className="flex-1 overflow-y-auto">
        {news.map(item => (
          <NewsCard key={item.id} item={item} />
        ))}
      </div>
    </div>
  )
}

function NewsCard({ item }) {
  return (
    <div className="p-4 border-b border-slate-800 hover:bg-slate-800/50">
      {/* NEW badge */}
      {item.isNew && (
        <span className="inline-block px-2 py-1 bg-blue-600 text-xs rounded mb-2">
          NEW
        </span>
      )}
      
      {/* Headline */}
      <h3 className="font-semibold mb-2 line-clamp-2">
        {item.title}
      </h3>
      
      {/* Meta */}
      <div className="flex items-center gap-3 text-sm text-slate-400 mb-2">
        <span>{item.source}</span>
        <span>•</span>
        <span>{formatRelativeTime(item.publishedAt)}</span>
      </div>
      
      {/* Stock Tags */}
      {item.symbols.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {item.symbols.map(symbol => (
            <button
              key={symbol}
              className="px-2 py-1 bg-blue-900/30 text-blue-400 text-xs rounded hover:bg-blue-900/50"
              onClick={() => navigateToStock(symbol)}
            >
              {symbol}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
```

## Testing Checklist
- [ ] Chart indicators add/remove correctly
- [ ] Indicators calculate accurately
- [ ] Drawing tools work
- [ ] Drawings persist in localStorage
- [ ] Screener filters apply correctly
- [ ] Results table sorts properly
- [ ] Quick actions work
- [ ] News feed loads
- [ ] News updates via WebSocket
- [ ] NEW badge appears and fades
- [ ] Stock tags clickable
- [ ] Category filtering works
