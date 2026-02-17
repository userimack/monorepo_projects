# Phase 13: Frontend — F&O Options Chain

**Prerequisites**: Phase 12 complete, F&O backend APIs ready

## Objective
Build options chain UI, strategy builder, and Greeks visualization.

## Module Location
`apps/web/src/app/fno/`

## Part 1: F&O Page Layout

### File: `app/fno/page.tsx`

```tsx
export default function FNOPage() {
  const [underlying, setUnderlying] = useState('NIFTY')
  const [selectedExpiry, setSelectedExpiry] = useState<string | null>(null)
  const [expiries, setExpiries] = useState<ExpiryInfo[]>([])
  
  return (
    <div className="h-screen flex flex-col bg-slate-900">
      {/* Top Section: Controls */}
      <header className="h-20 bg-slate-800 border-b border-slate-700 px-6 flex items-center justify-between">
        {/* Left: Underlying Selector */}
        <div className="flex items-center gap-4">
          <UnderlyingSelector value={underlying} onChange={setUnderlying} />
          <div className="text-2xl font-mono">
            {formatCurrency(underlyingPrice)}
            <span className={cn(
              'text-sm ml-2',
              change >= 0 ? 'text-green-500' : 'text-red-500'
            )}>
              {formatPriceChange(changePct)}%
            </span>
          </div>
        </div>
        
        {/* Center: Expiry Selector */}
        <ExpirySelector 
          expiries={expiries} 
          selected={selectedExpiry} 
          onChange={setSelectedExpiry} 
        />
        
        {/* Right: Metrics */}
        <div className="flex items-center gap-6">
          <MetricBadge label="PCR" value={pcr} trend="bull" />
          <MetricBadge label="India VIX" value={vix} />
        </div>
      </header>
      
      {/* Main Content: Options Chain */}
      <main className="flex-1 overflow-hidden">
        <OptionsChain underlying={underlying} expiry={selectedExpiry} />
      </main>
      
      {/* Right Sidebar: Strategy Builder (collapsible) */}
      <aside className="w-96 border-l border-slate-700">
        <StrategyBuilder underlying={underlying} expiry={selectedExpiry} />
      </aside>
    </div>
  )
}
```

## Part 2: Options Chain Component

### File: `components/fno/OptionsChain.tsx`

```tsx
export function OptionsChain({ underlying, expiry }) {
  const [chainData, setChainData] = useState<OptionsChainRow[]>([])
  const [atmStrike, setAtmStrike] = useState<number | null>(null)
  const [maxPain, setMaxPain] = useState<number | null>(null)
  
  // Fetch chain data
  useEffect(() => {
    if (!expiry) return
    fetchChainData(underlying, expiry)
  }, [underlying, expiry])
  
  // Auto-refresh every 3 seconds
  useEffect(() => {
    const interval = setInterval(() => {
      fetchChainData(underlying, expiry)
    }, 3000)
    return () => clearInterval(interval)
  }, [underlying, expiry])
  
  return (
    <div className="h-full overflow-auto">
      <table className="w-full text-sm">
        <thead className="sticky top-0 bg-slate-800 z-10">
          <tr>
            {/* CALLS Header */}
            <th colSpan={9} className="py-3 border-b border-slate-700 text-green-500">
              CALLS
            </th>
            {/* STRIKE Header */}
            <th className="py-3 border-b border-slate-700 bg-slate-700">
              STRIKE
            </th>
            {/* PUTS Header */}
            <th colSpan={9} className="py-3 border-b border-slate-700 text-red-500">
              PUTS
            </th>
          </tr>
          <tr className="text-xs text-slate-400">
            {/* CALLS Columns */}
            <th className="py-2 px-2">OI</th>
            <th className="py-2 px-2">OI Chg</th>
            <th className="py-2 px-2">Volume</th>
            <th className="py-2 px-2">IV</th>
            <th className="py-2 px-2">LTP</th>
            <th className="py-2 px-2">Bid</th>
            <th className="py-2 px-2">Ask</th>
            <th className="py-2 px-2">Δ</th>
            <th className="py-2 px-2">Θ</th>
            
            {/* STRIKE */}
            <th className="py-2 px-4 bg-slate-700">Price</th>
            
            {/* PUTS Columns */}
            <th className="py-2 px-2">Θ</th>
            <th className="py-2 px-2">Δ</th>
            <th className="py-2 px-2">Ask</th>
            <th className="py-2 px-2">Bid</th>
            <th className="py-2 px-2">LTP</th>
            <th className="py-2 px-2">IV</th>
            <th className="py-2 px-2">Volume</th>
            <th className="py-2 px-2">OI Chg</th>
            <th className="py-2 px-2">OI</th>
          </tr>
        </thead>
        
        <tbody>
          {chainData.map(row => (
            <OptionsChainRow 
              key={row.strike} 
              row={row} 
              isATM={row.strike === atmStrike}
              isMaxPain={row.strike === maxPain}
            />
          ))}
        </tbody>
      </table>
    </div>
  )
}

function OptionsChainRow({ row, isATM, isMaxPain }) {
  const { strike, call, put } = row
  
  return (
    <tr className={cn(
      'border-b border-slate-800 hover:bg-slate-800/50',
      isATM && 'ring-2 ring-yellow-500/50',
      isMaxPain && 'bg-purple-900/20'
    )}>
      {/* CALLS Data */}
      <td className="py-2 px-2 text-right">
        <OICell value={call.oi} maxOI={row.maxCallOI} />
      </td>
      <td className={cn(
        'py-2 px-2 text-right',
        call.oiChange > 0 ? 'text-green-500' : 'text-red-500'
      )}>
        {formatNumber(call.oiChange)}
      </td>
      <td className="py-2 px-2 text-right">{formatNumber(call.volume)}</td>
      <td className="py-2 px-2 text-right">{call.iv?.toFixed(2)}%</td>
      <td className="py-2 px-2 text-right font-mono font-semibold">
        {call.ltp.toFixed(2)}
      </td>
      <td className="py-2 px-2 text-right">{call.bidPrice.toFixed(2)}</td>
      <td className="py-2 px-2 text-right">{call.askPrice.toFixed(2)}</td>
      <td className="py-2 px-2 text-right">{call.delta?.toFixed(3)}</td>
      <td className="py-2 px-2 text-right">{call.theta?.toFixed(2)}</td>
      
      {/* STRIKE */}
      <td className="py-2 px-4 text-center font-bold bg-slate-700">
        {strike}
      </td>
      
      {/* PUTS Data */}
      <td className="py-2 px-2 text-right">{put.theta?.toFixed(2)}</td>
      <td className="py-2 px-2 text-right">{put.delta?.toFixed(3)}</td>
      <td className="py-2 px-2 text-right">{put.askPrice.toFixed(2)}</td>
      <td className="py-2 px-2 text-right">{put.bidPrice.toFixed(2)}</td>
      <td className="py-2 px-2 text-right font-mono font-semibold">
        {put.ltp.toFixed(2)}
      </td>
      <td className="py-2 px-2 text-right">{put.iv?.toFixed(2)}%</td>
      <td className="py-2 px-2 text-right">{formatNumber(put.volume)}</td>
      <td className={cn(
        'py-2 px-2 text-right',
        put.oiChange > 0 ? 'text-green-500' : 'text-red-500'
      )}>
        {formatNumber(put.oiChange)}
      </td>
      <td className="py-2 px-2 text-right">
        <OICell value={put.oi} maxOI={row.maxPutOI} />
      </td>
    </tr>
  )
}

function OICell({ value, maxOI }) {
  const percentage = (value / maxOI) * 100
  
  return (
    <div className="relative">
      <div 
        className="absolute inset-0 bg-blue-500/20 rounded"
        style={{ width: `${percentage}%` }}
      />
      <span className="relative z-10">{formatNumber(value)}</span>
    </div>
  )
}
```

## Part 3: Strategy Builder

### File: `components/fno/StrategyBuilder.tsx`

```tsx
export function StrategyBuilder({ underlying, expiry }) {
  const [legs, setLegs] = useState<StrategyLeg[]>([])
  const [payoffData, setPayoffData] = useState<PayoffPoint[]>([])
  const [analysis, setAnalysis] = useState<StrategyAnalysis | null>(null)
  
  const addLeg = () => {
    setLegs([...legs, {
      id: crypto.randomUUID(),
      strike: null,
      type: 'CALL',
      side: 'BUY',
      quantity: 1,
      ltp: 0
    }])
  }
  
  const removeLeg = (id: string) => {
    setLegs(legs.filter(leg => leg.id !== id))
  }
  
  // Analyze strategy whenever legs change
  useEffect(() => {
    if (legs.length > 0) {
      analyzeStrategy()
    }
  }, [legs])
  
  const analyzeStrategy = async () => {
    const response = await fetch('/api/fno/strategy/analyse', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ legs })
    })
    const data = await response.json()
    setPayoffData(data.payoffData)
    setAnalysis(data)
  }
  
  const placeStrategy = async () => {
    // Place all legs atomically
    await fetch('/api/fno/strategy/execute', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ legs })
    })
  }
  
  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="p-4 border-b border-slate-700">
        <h2 className="text-lg font-semibold">Strategy Builder</h2>
      </div>
      
      {/* Pre-built Templates */}
      <div className="p-4 border-b border-slate-700">
        <div className="grid grid-cols-2 gap-2">
          <button onClick={() => loadTemplate('BULL_CALL_SPREAD')}>
            Bull Call Spread
          </button>
          <button onClick={() => loadTemplate('BEAR_PUT_SPREAD')}>
            Bear Put Spread
          </button>
          <button onClick={() => loadTemplate('IRON_CONDOR')}>
            Iron Condor
          </button>
          <button onClick={() => loadTemplate('STRADDLE')}>
            Straddle
          </button>
        </div>
      </div>
      
      {/* Legs */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3">
        {legs.map((leg, index) => (
          <StrategyLegRow 
            key={leg.id}
            leg={leg}
            index={index}
            onChange={(updated) => updateLeg(leg.id, updated)}
            onRemove={() => removeLeg(leg.id)}
          />
        ))}
        
        {legs.length < 4 && (
          <button 
            className="w-full py-2 border-2 border-dashed border-slate-600 rounded hover:border-slate-500"
            onClick={addLeg}
          >
            + Add Leg
          </button>
        )}
      </div>
      
      {/* Payoff Chart */}
      {payoffData.length > 0 && (
        <div className="h-64 border-t border-slate-700 p-4">
          <PayoffChart data={payoffData} analysis={analysis} />
        </div>
      )}
      
      {/* Summary & Execute */}
      {analysis && (
        <div className="p-4 border-t border-slate-700 space-y-3">
          <div className="grid grid-cols-2 gap-3 text-sm">
            <div>
              <div className="text-slate-400">Max Profit</div>
              <div className="text-green-500 font-semibold">
                {formatCurrency(analysis.maxProfit)}
              </div>
            </div>
            <div>
              <div className="text-slate-400">Max Loss</div>
              <div className="text-red-500 font-semibold">
                {formatCurrency(analysis.maxLoss)}
              </div>
            </div>
            <div>
              <div className="text-slate-400">Breakeven(s)</div>
              <div className="font-mono">
                {analysis.breakevens.map(be => be.toFixed(2)).join(', ')}
              </div>
            </div>
            <div>
              <div className="text-slate-400">Net Premium</div>
              <div className={cn(
                'font-semibold',
                analysis.netPremium >= 0 ? 'text-green-500' : 'text-red-500'
              )}>
                {formatCurrency(Math.abs(analysis.netPremium))}
                {analysis.netPremium >= 0 ? ' Credit' : ' Debit'}
              </div>
            </div>
          </div>
          
          <button 
            className="w-full py-3 bg-blue-600 hover:bg-blue-700 rounded font-semibold"
            onClick={placeStrategy}
          >
            Place Strategy
          </button>
        </div>
      )}
    </div>
  )
}

function PayoffChart({ data, analysis }) {
  const chartRef = useRef<HTMLCanvasElement>(null)
  
  useEffect(() => {
    if (!chartRef.current) return
    
    const ctx = chartRef.current.getContext('2d')
    // Draw payoff diagram using Canvas API
    // X-axis: underlying price range
    // Y-axis: profit/loss
    // Green area above zero, red below
    // Vertical line at current price
    // Labels at breakevens, max profit, max loss
  }, [data, analysis])
  
  return <canvas ref={chartRef} className="w-full h-full" />
}
```

## Part 4: Greeks Panel

### File: `components/fno/GreeksPanel.tsx`

```tsx
export function GreeksPanel({ underlying }) {
  const positions = usePortfolioStore(state => 
    state.positions.filter(p => p.symbol.includes(underlying) && p.isOpen)
  )
  
  const netGreeks = useMemo(() => {
    return positions.reduce((acc, pos) => {
      const greeks = calculatePositionGreeks(pos)
      return {
        delta: acc.delta + greeks.delta,
        gamma: acc.gamma + greeks.gamma,
        theta: acc.theta + greeks.theta,
        vega: acc.vega + greeks.vega
      }
    }, { delta: 0, gamma: 0, theta: 0, vega: 0 })
  }, [positions])
  
  if (positions.length === 0) return null
  
  return (
    <div className="p-4 bg-slate-800 rounded-lg space-y-4">
      <h3 className="font-semibold">Portfolio Greeks</h3>
      
      {/* Net Greeks */}
      <div className="grid grid-cols-4 gap-4">
        <GreekCard 
          symbol="Δ" 
          name="Delta" 
          value={netGreeks.delta}
          description={`Portfolio gains ₹${Math.abs(netGreeks.delta).toFixed(2)} for every ₹1 ${netGreeks.delta >= 0 ? 'rise' : 'fall'} in ${underlying}`}
        />
        <GreekCard 
          symbol="Γ" 
          name="Gamma" 
          value={netGreeks.gamma}
          description="Rate of change of Delta"
        />
        <GreekCard 
          symbol="Θ" 
          name="Theta" 
          value={netGreeks.theta}
          description={`Daily time decay: ${netGreeks.theta >= 0 ? 'gaining' : 'losing'} ₹${Math.abs(netGreeks.theta).toFixed(2)}/day`}
        />
        <GreekCard 
          symbol="V" 
          name="Vega" 
          value={netGreeks.vega}
          description="Sensitivity to volatility changes"
        />
      </div>
      
      {/* Individual Positions */}
      <div className="space-y-2">
        <h4 className="text-sm text-slate-400">Position Breakdown</h4>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-xs text-slate-400">
              <th className="text-left">Position</th>
              <th className="text-right">Δ</th>
              <th className="text-right">Γ</th>
              <th className="text-right">Θ</th>
              <th className="text-right">V</th>
            </tr>
          </thead>
          <tbody>
            {positions.map(pos => {
              const greeks = calculatePositionGreeks(pos)
              return (
                <tr key={pos.id} className="border-t border-slate-700">
                  <td className="py-2">{pos.symbol}</td>
                  <td className="text-right">{greeks.delta.toFixed(2)}</td>
                  <td className="text-right">{greeks.gamma.toFixed(3)}</td>
                  <td className="text-right">{greeks.theta.toFixed(2)}</td>
                  <td className="text-right">{greeks.vega.toFixed(2)}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function GreekCard({ symbol, name, value, description }) {
  return (
    <div className="p-3 bg-slate-700 rounded">
      <div className="flex items-baseline gap-2">
        <span className="text-2xl font-bold text-blue-400">{symbol}</span>
        <span className="text-xs text-slate-400">{name}</span>
      </div>
      <div className="text-xl font-mono mt-1">{value.toFixed(2)}</div>
      <div className="text-xs text-slate-400 mt-2">{description}</div>
    </div>
  )
}
```

## Part 5: Margin Meter

### File: `components/fno/MarginMeter.tsx`

```tsx
export function MarginMeter() {
  const [marginSummary, setMarginSummary] = useState<MarginSummary | null>(null)
  
  useEffect(() => {
    fetchMarginSummary()
    const interval = setInterval(fetchMarginSummary, 5000)
    return () => clearInterval(interval)
  }, [])
  
  const { usagePct, status } = marginSummary || { usagePct: 0, status: 'OK' }
  
  const getColor = () => {
    if (usagePct < 75) return '#22C55E' // green
    if (usagePct < 90) return '#EAB308' // yellow
    return '#EF4444' // red
  }
  
  return (
    <div className="p-4">
      <h3 className="text-sm font-semibold mb-4">Margin Usage</h3>
      
      {/* Radial Gauge */}
      <div className="relative w-32 h-32 mx-auto">
        <svg viewBox="0 0 100 100" className={cn(
          status === 'FORCE_SQUAREOFF' && 'animate-pulse'
        )}>
          {/* Background Circle */}
          <circle
            cx="50"
            cy="50"
            r="40"
            fill="none"
            stroke="#334155"
            strokeWidth="8"
          />
          {/* Progress Circle */}
          <circle
            cx="50"
            cy="50"
            r="40"
            fill="none"
            stroke={getColor()}
            strokeWidth="8"
            strokeDasharray={`${usagePct * 2.51} 251`}
            strokeLinecap="round"
            transform="rotate(-90 50 50)"
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <div className="text-center">
            <div className="text-2xl font-bold">{usagePct.toFixed(0)}%</div>
            <div className="text-xs text-slate-400">Used</div>
          </div>
        </div>
      </div>
      
      {/* Details */}
      <div className="mt-4 space-y-2 text-sm">
        <div className="flex justify-between">
          <span className="text-slate-400">Used:</span>
          <span className="font-mono">{formatCurrency(marginSummary?.utilized ?? 0)}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-slate-400">Available:</span>
          <span className="font-mono">{formatCurrency(marginSummary?.available ?? 0)}</span>
        </div>
      </div>
      
      {/* Status Alert */}
      {status !== 'OK' && (
        <div className={cn(
          'mt-4 p-3 rounded text-sm',
          status === 'WARNING' && 'bg-yellow-900/30 text-yellow-500',
          status === 'MARGIN_CALL' && 'bg-orange-900/30 text-orange-500',
          status === 'FORCE_SQUAREOFF' && 'bg-red-900/30 text-red-500'
        )}>
          {status === 'WARNING' && '⚠️ Margin usage high'}
          {status === 'MARGIN_CALL' && '🚨 Margin call! Add funds or reduce positions'}
          {status === 'FORCE_SQUAREOFF' && '❌ Force square-off in progress'}
        </div>
      )}
    </div>
  )
}
```

## Testing Checklist
- [ ] Options chain loads and displays correctly
- [ ] Real-time updates work (3s refresh)
- [ ] ATM strike highlighted
- [ ] Max pain line displayed
- [ ] OI bars show relative size
- [ ] Greeks calculate correctly
- [ ] Strategy builder adds/removes legs
- [ ] Pre-built templates load
- [ ] Payoff chart displays correctly
- [ ] Strategy analysis accurate
- [ ] Margin meter updates in real-time
- [ ] Margin status colors correct
- [ ] Greeks panel shows net Greeks
