import Decimal from 'decimal.js';
import { IMarketDataAdapter, TickData, MarketDepth, OHLCVBar } from '../types.js';
import { redisPub } from '../../../shared/redis/client.js';

export class MockMarketDataAdapter implements IMarketDataAdapter {
  private baseprices: Map<string, Decimal> = new Map();
  private intervals: Map<string, NodeJS.Timeout> = new Map();

  constructor() {
    this.baseprices.set('RELIANCE', new Decimal(2800));
    this.baseprices.set('TCS', new Decimal(3500));
    this.baseprices.set('INFY', new Decimal(1450));
    this.baseprices.set('HDFCBANK', new Decimal(1650));
    this.baseprices.set('ICICIBANK', new Decimal(950));
    this.baseprices.set('NIFTY', new Decimal(22000));
    this.baseprices.set('BANKNIFTY', new Decimal(48000));
  }

  async getLTP(symbol: string, _exchange: 'NSE' | 'BSE'): Promise<Decimal> {
    const basePrice = this.baseprices.get(symbol) || new Decimal(1000);
    const variation = (Math.random() - 0.5) * 0.02;
    return basePrice.mul(1 + variation);
  }

  async getTick(symbol: string, exchange: 'NSE' | 'BSE'): Promise<TickData> {
    const basePrice = this.baseprices.get(symbol) || new Decimal(1000);
    const ltp = await this.getLTP(symbol, exchange);
    const open = basePrice;
    const variation = Math.random() * 0.03;
    
    return {
      symbol,
      exchange,
      ltp,
      open,
      high: basePrice.mul(1 + variation),
      low: basePrice.mul(1 - variation),
      close: basePrice,
      volume: Math.floor(Math.random() * 1000000),
      change: ltp.minus(open),
      changePct: ltp.minus(open).div(open).mul(100),
      timestamp: new Date()
    };
  }

  async getDepth(symbol: string, exchange: 'NSE' | 'BSE'): Promise<MarketDepth> {
    const ltp = await this.getLTP(symbol, exchange);
    
    const bids = Array.from({ length: 5 }, (_, i) => ({
      price: ltp.minus((i + 1) * 0.5),
      quantity: Math.floor(Math.random() * 1000) + 100,
      orders: Math.floor(Math.random() * 50) + 1
    }));

    const asks = Array.from({ length: 5 }, (_, i) => ({
      price: ltp.plus((i + 1) * 0.5),
      quantity: Math.floor(Math.random() * 1000) + 100,
      orders: Math.floor(Math.random() * 50) + 1
    }));

    return {
      symbol,
      bids,
      asks,
      timestamp: new Date()
    };
  }

  async getOHLCV(symbol: string, interval: string, from: Date, to: Date): Promise<OHLCVBar[]> {
    const basePrice = this.baseprices.get(symbol) || new Decimal(1000);
    const bars: OHLCVBar[] = [];
    const intervalMs = this.getIntervalMs(interval);
    
    let currentTime = from.getTime();
    while (currentTime <= to.getTime()) {
      const open = basePrice.mul(1 + (Math.random() - 0.5) * 0.02);
      const close = open.mul(1 + (Math.random() - 0.5) * 0.015);
      const high = Decimal.max(open, close).mul(1 + Math.random() * 0.01);
      const low = Decimal.min(open, close).mul(1 - Math.random() * 0.01);

      bars.push({
        symbol,
        interval: interval as any,
        timestamp: new Date(currentTime),
        open,
        high,
        low,
        close,
        volume: Math.floor(Math.random() * 100000)
      });

      currentTime += intervalMs;
    }

    return bars;
  }

  subscribe(symbols: string[]): void {
    symbols.forEach(symbol => {
      if (this.intervals.has(symbol)) return;

      const interval = setInterval(async () => {
        const tick = await this.getTick(symbol, 'NSE');
        
        await redisPub.publish(`tick:${symbol}`, JSON.stringify({
          ...tick,
          ltp: tick.ltp.toString(),
          open: tick.open.toString(),
          high: tick.high.toString(),
          low: tick.low.toString(),
          close: tick.close.toString(),
          change: tick.change.toString(),
          changePct: tick.changePct.toString()
        }));
      }, 1000);

      this.intervals.set(symbol, interval);
    });
  }

  unsubscribe(symbols: string[]): void {
    symbols.forEach(symbol => {
      const interval = this.intervals.get(symbol);
      if (interval) {
        clearInterval(interval);
        this.intervals.delete(symbol);
      }
    });
  }

  private getIntervalMs(interval: string): number {
    const map: Record<string, number> = {
      '1m': 60 * 1000,
      '5m': 5 * 60 * 1000,
      '15m': 15 * 60 * 1000,
      '1h': 60 * 60 * 1000,
      '1d': 24 * 60 * 60 * 1000
    };
    return map[interval] || 60 * 1000;
  }
}
