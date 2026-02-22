# Phase 12: Frontend — Trading Dashboard

**Prerequisites**: Phase 1-11 complete (backend APIs ready)

## Objective
Build the main trading dashboard with real-time charts, order form, and portfolio views.

## Module Location
`apps/web/src/`

## Part 1: Design System

### File: `lib/design-tokens.ts`

```typescript
export const colors = {
  background: '#0F172A',      // slate-900
  surface: '#1E293B',         // slate-800
  border: '#334155',          // slate-700
  positive: '#22C55E',        // green-500
  negative: '#EF4444',        // red-500
  primary: '#3B82F6',         // blue-500
  textPrimary: '#F1F5F9',     // slate-100
  textSecondary: '#94A3B8'    // slate-400
}

export const fonts = {
  ui: 'Inter, sans-serif',
  mono: 'JetBrains Mono, monospace'
}
```

### Utility: `lib/format-currency.ts`

```typescript
export function formatCurrency(value: number): string {
  // Indian number format: ₹V 1,23,456.78
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(value).replace('₹', '₹V ')
}

export function formatPriceChange(value: number): string {
  const prefix = value >= 0 ? '▲' : '▼'
  return `${prefix} ${Math.abs(value).toFixed(2)}`
}
```

## Part 2: Global State (Zustand)

### File: `stores/market.store.ts`

```typescript
interface MarketStore {
  ticks: Map<string, TickData>
  updateTick: (tick: TickData) => void
  getLTP: (symbol: string) => number | null
}

export const useMarketStore = create<MarketStore>((set, get) => ({
  ticks: new Map(),
  
  updateTick: (tick) => set((state) => {
    const newTicks = new Map(state.ticks)
    newTicks.set(tick.symbol, tick)
    return { ticks: newTicks }
  }),
  
  getLTP: (symbol) => {
    const tick = get().ticks.get(symbol)
    return tick?.ltp ?? null
  }
}))
```

### File: `stores/portfolio.store.ts`

```typescript
interface PortfolioStore {
  holdings: Holding[]
  positions: Position[]
  openOrders: Order[]
  balance: VmeBalanceSummary | null
  setHoldings: (holdings: Holding[]) => void
  setPositions: (positions: Position[]) => void
  setOpenOrders: (orders: Order[]) => void
  setBalance: (balance: VmeBalanceSummary) => void
}

export const usePortfolioStore = create<PortfolioStore>((set) => ({
  holdings: [],
  positions: [],
  openOrders: [],
  balance: null,
  setHoldings: (holdings) => set({ holdings }),
  setPositions: (positions) => set({ positions }),
  setOpenOrders: (orders) => set({ openOrders: orders }),
  setBalance: (balance) => set({ balance })
}))
```

### File: `stores/ui.store.ts`

```typescript
interface UIStore {
  selectedSymbol: string | null
  selectedExpiry: string | null
  activeWatchlistId: string | null
  orderFormState: OrderFormState
  setSelectedSymbol: (symbol: string) => void
  setSelectedExpiry: (expiry: string) => void
  setActiveWatchlistId: (id: string) => void
  setOrderFormState: (state: OrderFormState) => void
}
```

### File: `stores/ws.store.ts`

```typescript
interface WSStore {
  connectionStatus: 'connecting' | 'connected' | 'disconnected'
  subscribe: (rooms: string[]) => void
  unsubscribe: (rooms: string[]) => void
}
```

## Part 3: WebSocket Hook

### File: `hooks/useWebSocket.ts`

```typescript
export function useWebSocket() {
  const [ws, setWs] = useState<WebSocket | null>(null)
  const [status, setStatus] = useState<'connecting' | 'connected' | 'disconnected'>('disconnected')
  const reconnectAttempts = useRef(0)
  
  const connect = useCallback(() => {
    const token = localStorage.getItem('accessToken')
    const socket = new WebSocket(`${process.env.NEXT_PUBLIC_WS_URL}/ws?token=${token}`)
    
    socket.onopen = () => {
      setStatus('connected')
      reconnectAttempts.current = 0
    }
    
    socket.onmessage = (event) => {
      const message = JSON.parse(event.data)
      handleMessage(message)
    }
    
    socket.onclose = () => {
      setStatus('disconnected')
      // Exponential backoff reconnect
      const delay = Math.min(1000 * Math.pow(2, reconnectAttempts.current), 30000)
      reconnectAttempts.current++
      setTimeout(connect, delay)
    }
    
    setWs(socket)
  }, [])
  
  useEffect(() => {
    connect()
    return () => ws?.close()
  }, [connect])
  
  const subscribe = useCallback((rooms: string[]) => {
    if (ws && status === 'connected') {
      ws.send(JSON.stringify({ type: 'subscribe', rooms }))
    }
  }, [ws, status])
  
  const unsubscribe = useCallback((rooms: string[]) => {
    if (ws && status === 'connected') {
      ws.send(JSON.stringify({ type: 'unsubscribe', rooms }))
    }
  }, [ws, status])
  
  return { status, subscribe, unsubscribe }
}

function handleMessage(message: any) {
  switch (message.type) {
    case 'tick':
      useMarketStore.getState().updateTick(message.data)
      break
    case 'order_update':
      // Update order in portfolio store
      break
    case 'position_update':
      // Update position in portfolio store
      break
    // ... other message types
  }
}
```

## Part 4: Main Layout

### File: `app/dashboard/layout.tsx`

```tsx
export default function DashboardLayout({ children }) {
  return (
    <div className="h-screen flex flex-col bg-slate-900">
      {/* Top Bar - Fixed 48px */}
      <header className="h-12 bg-slate-800 border-b border-slate-700 flex items-center px-4">
        {/* Left: Logo + Search */}
        <div className="flex items-center gap-4">
          <Logo />
          <SearchBar />
        </div>
        
        {/* Center: Indices Ticker */}
        <div className="flex-1 mx-8">
          <IndicesTicker />
        </div>
        
        {/* Right: Market Status + Balance + User */}
        <div className="flex items-center gap-4">
          <MarketStatusBadge />
          <BalanceDisplay />
          <UserMenu />
        </div>
      </header>
      
      {/* Main Content - 3 Column Grid */}
      <main className="flex-1 grid grid-cols-[280px_1fr_320px] gap-0 overflow-hidden">
        {/* Left Panel: Watchlist */}
        <aside className="border-r border-slate-700 overflow-y-auto">
          <Watchlist />
        </aside>
        
        {/* Center Panel: Chart + Tabs */}
        <section className="flex flex-col overflow-hidden">
          <div className="flex-1 overflow-hidden">
            <TradingChart />
          </div>
          <div className="h-64 border-t border-slate-700">
            <BottomTabs />
          </div>
        </section>
        
        {/* Right Panel: Order Form + Depth */}
        <aside className="border-l border-slate-700 flex flex-col overflow-y-auto">
          <OrderForm />
          <MarketDepth />
        </aside>
      </main>
    </div>
  )
}
```

## Part 5: Key Components

### OrderForm Component
**File**: `components/trading/OrderForm.tsx`

```tsx
export function OrderForm() {
  const [segment, setSegment] = useState<'EQUITY' | 'FNO'>('EQUITY')
  const [product, setProduct] = useState<'CNC' | 'MIS'>('CNC')
  const [orderType, setOrderType] = useState<'MARKET' | 'LIMIT' | 'SL' | 'SL_M'>('MARKET')
  const [quantity, setQuantity] = useState(0)
  const [price, setPrice] = useState<number | null>(null)
  const [triggerPrice, setTriggerPrice] = useState<number | null>(null)
  
  const selectedSymbol = useUIStore(state => state.selectedSymbol)
  const ltp = useMarketStore(state => state.getLTP(selectedSymbol))
  const balance = usePortfolioStore(state => state.balance)
  
  // Live preview calculations
  const estimatedCharges = useMemo(() => {
    if (!quantity || !ltp) return 0
    // Calculate using charge rates
  }, [quantity, ltp, product, segment])
  
  const marginRequired = useMemo(() => {
    // Calculate margin for F&O
  }, [quantity, ltp, segment])
  
  return (
    <div className="p-4 space-y-4">
      {/* Tabs: Equity | F&O */}
      <SegmentTabs value={segment} onChange={setSegment} />
      
      {/* Sub-tabs: CNC | MIS */}
      <ProductTabs value={product} onChange={setProduct} />
      
      {/* Order Type */}
      <OrderTypeSelector value={orderType} onChange={setOrderType} />
      
      {/* Symbol Input */}
      <SymbolInput value={selectedSymbol} onChange={...} />
      
      {/* Quantity */}
      <QuantityInput value={quantity} onChange={setQuantity} />
      
      {/* Price (if not market) */}
      {orderType !== 'MARKET' && (
        <PriceInput value={price} onChange={setPrice} />
      )}
      
      {/* Trigger Price (if SL) */}
      {(orderType === 'SL' || orderType === 'SL_M') && (
        <TriggerPriceInput value={triggerPrice} onChange={setTriggerPrice} />
      )}
      
      {/* Live Preview */}
      <div className="p-3 bg-slate-800 rounded space-y-2 text-sm">
        <div className="flex justify-between">
          <span className="text-slate-400">Approx. charges:</span>
          <span className="font-mono">{formatCurrency(estimatedCharges)}</span>
        </div>
        {segment === 'FNO' && (
          <div className="flex justify-between">
            <span className="text-slate-400">Margin required:</span>
            <span className="font-mono">{formatCurrency(marginRequired)}</span>
          </div>
        )}
        <div className="flex justify-between">
          <span className="text-slate-400">Available:</span>
          <span className="font-mono">{formatCurrency(balance?.availableCash ?? 0)}</span>
        </div>
      </div>
      
      {/* BUY / SELL Buttons */}
      <div className="grid grid-cols-2 gap-2">
        <button 
          className="py-3 bg-green-600 hover:bg-green-700 rounded font-semibold"
          onClick={() => placeOrder('BUY')}
        >
          BUY
        </button>
        <button 
          className="py-3 bg-red-600 hover:bg-red-700 rounded font-semibold"
          onClick={() => placeOrder('SELL')}
        >
          SELL
        </button>
      </div>
    </div>
  )
}
```

### TradingChart Component
**File**: `components/charts/TradingChart.tsx`

Use `lightweight-charts` v4:

```tsx
import { createChart } from 'lightweight-charts'

export function TradingChart() {
  const chartContainerRef = useRef<HTMLDivElement>(null)
  const chartRef = useRef<IChartApi | null>(null)
  const [timeframe, setTimeframe] = useState('1d')
  
  useEffect(() => {
    if (!chartContainerRef.current) return
    
    const chart = createChart(chartContainerRef.current, {
      layout: {
        background: { color: '#0F172A' },
        textColor: '#94A3B8'
      },
      grid: {
        vertLines: { color: '#334155' },
        horzLines: { color: '#334155' }
      }
    })
    
    const candlestickSeries = chart.addCandlestickSeries()
    const volumeSeries = chart.addHistogramSeries({
      priceScaleId: 'volume'
    })
    
    chartRef.current = chart
    
    return () => chart.remove()
  }, [])
  
  // Load data when symbol or timeframe changes
  useEffect(() => {
    loadChartData(selectedSymbol, timeframe)
  }, [selectedSymbol, timeframe])
  
  // Real-time updates via WebSocket
  useEffect(() => {
    const unsubscribe = useMarketStore.subscribe(
      state => state.ticks.get(selectedSymbol),
      (tick) => {
        if (tick) updateChart(tick)
      }
    )
    return unsubscribe
  }, [selectedSymbol])
  
  return (
    <div className="h-full flex flex-col">
      {/* Timeframe Bar */}
      <div className="h-10 border-b border-slate-700 flex items-center px-4 gap-2">
        {['1m', '5m', '15m', '1h', '1d'].map(tf => (
          <button
            key={tf}
            className={cn(
              'px-3 py-1 rounded text-sm',
              timeframe === tf ? 'bg-blue-600' : 'hover:bg-slate-700'
            )}
            onClick={() => setTimeframe(tf)}
          >
            {tf}
          </button>
        ))}
      </div>
      
      {/* Chart */}
      <div ref={chartContainerRef} className="flex-1" />
    </div>
  )
}
```

### Watchlist Component
**File**: `components/watchlist/Watchlist.tsx`

```tsx
export function Watchlist() {
  const [watchlists, setWatchlists] = useState<Watchlist[]>([])
  const [activeId, setActiveId] = useState<string | null>(null)
  
  const activeWatchlist = watchlists.find(w => w.id === activeId)
  
  return (
    <div className="h-full flex flex-col">
      {/* Tabs */}
      <div className="h-10 border-b border-slate-700 flex items-center px-2 gap-1 overflow-x-auto">
        {watchlists.slice(0, 5).map(wl => (
          <button
            key={wl.id}
            className={cn(
              'px-3 py-1 rounded text-sm whitespace-nowrap',
              activeId === wl.id ? 'bg-slate-700' : 'hover:bg-slate-800'
            )}
            onClick={() => setActiveId(wl.id)}
          >
            {wl.name}
          </button>
        ))}
      </div>
      
      {/* Symbol List */}
      <div className="flex-1 overflow-y-auto">
        {activeWatchlist?.symbols.map(symbol => (
          <WatchlistRow key={symbol.symbol} symbol={symbol} />
        ))}
      </div>
      
      {/* Add Symbol Button */}
      <button className="h-10 border-t border-slate-700 hover:bg-slate-800">
        + Add Symbol
      </button>
    </div>
  )
}

function WatchlistRow({ symbol }) {
  const tick = useMarketStore(state => state.ticks.get(symbol.symbol))
  const setSelectedSymbol = useUIStore(state => state.setSelectedSymbol)
  
  return (
    <div
      className="px-3 py-2 border-b border-slate-700 hover:bg-slate-800 cursor-pointer"
      onClick={() => setSelectedSymbol(symbol.symbol)}
    >
      <div className="flex justify-between items-center">
        <span className="font-medium">{symbol.symbol}</span>
        <span className="font-mono">{tick?.ltp.toFixed(2)}</span>
      </div>
      <div className="flex justify-between items-center text-sm">
        <span className={tick?.change >= 0 ? 'text-green-500' : 'text-red-500'}>
          {formatPriceChange(tick?.changePct ?? 0)}%
        </span>
        <Sparkline data={...} />
      </div>
    </div>
  )
}
```

## Testing Checklist
- [ ] Layout responsive and functional
- [ ] WebSocket connects and reconnects
- [ ] Real-time ticks update UI
- [ ] Order form validation works
- [ ] Order placement successful
- [ ] Chart loads and displays data
- [ ] Timeframe switching works
- [ ] Watchlist CRUD operations work
- [ ] Symbol selection updates chart
- [ ] All components styled per design system
