import Decimal from 'decimal.js';
import { IMarketDataAdapter, TickData, MarketDepth, OHLCVBar, MarketStatus } from './types.js';
import { MockMarketDataAdapter } from './adapters/mock.adapter.js';
import { redis } from '../../shared/redis/client.js';

export class MarketDataService {
  private static adapter: IMarketDataAdapter = new MockMarketDataAdapter();
  private static readonly CACHE_TTL = 1;

  static setAdapter(adapter: IMarketDataAdapter): void {
    this.adapter = adapter;
  }

  static async getLTP(symbol: string, exchange: 'NSE' | 'BSE' = 'NSE'): Promise<Decimal> {
    const cacheKey = `ltp:${symbol}:${exchange}`;
    const cached = await redis.get(cacheKey);
    
    if (cached) {
      return new Decimal(cached);
    }

    const ltp = await this.adapter.getLTP(symbol, exchange);
    await redis.setex(cacheKey, this.CACHE_TTL, ltp.toString());
    
    return ltp;
  }

  static async getTick(symbol: string, exchange: 'NSE' | 'BSE' = 'NSE'): Promise<TickData> {
    const cacheKey = `tick:${symbol}:${exchange}`;
    const cached = await redis.get(cacheKey);
    
    if (cached) {
      const data = JSON.parse(cached);
      return {
        ...data,
        ltp: new Decimal(data.ltp),
        open: new Decimal(data.open),
        high: new Decimal(data.high),
        low: new Decimal(data.low),
        close: new Decimal(data.close),
        change: new Decimal(data.change),
        changePct: new Decimal(data.changePct),
        timestamp: new Date(data.timestamp)
      };
    }

    const tick = await this.adapter.getTick(symbol, exchange);
    await redis.setex(cacheKey, this.CACHE_TTL, JSON.stringify({
      ...tick,
      ltp: tick.ltp.toString(),
      open: tick.open.toString(),
      high: tick.high.toString(),
      low: tick.low.toString(),
      close: tick.close.toString(),
      change: tick.change.toString(),
      changePct: tick.changePct.toString()
    }));
    
    return tick;
  }

  static async getDepth(symbol: string, exchange: 'NSE' | 'BSE' = 'NSE'): Promise<MarketDepth> {
    return this.adapter.getDepth(symbol, exchange);
  }

  static async getOHLCV(
    symbol: string,
    interval: '1m' | '5m' | '15m' | '1h' | '1d',
    from: Date,
    to: Date
  ): Promise<OHLCVBar[]> {
    return this.adapter.getOHLCV(symbol, interval, from, to);
  }

  static async getQuotes(symbols: string[]): Promise<TickData[]> {
    return Promise.all(symbols.map(symbol => this.getTick(symbol, 'NSE')));
  }

  static getMarketStatus(segment: 'EQUITY' | 'FNO' | 'CURRENCY' = 'EQUITY'): MarketStatus {
    const now = new Date();
    const day = now.getDay();
    const hours = now.getHours();
    const minutes = now.getMinutes();
    const currentTime = hours * 60 + minutes;

    const isWeekend = day === 0 || day === 6;
    const marketOpen = 9 * 60 + 15;
    const marketClose = 15 * 60 + 30;

    const isOpen = !isWeekend && currentTime >= marketOpen && currentTime < marketClose;

    return {
      isOpen,
      segment,
      nextOpen: isOpen ? undefined : this.getNextMarketOpen(now),
      nextClose: isOpen ? this.getNextMarketClose(now) : undefined
    };
  }

  static subscribe(symbols: string[]): void {
    this.adapter.subscribe(symbols);
  }

  static unsubscribe(symbols: string[]): void {
    this.adapter.unsubscribe(symbols);
  }

  private static getNextMarketOpen(now: Date): Date {
    const next = new Date(now);
    next.setHours(9, 15, 0, 0);

    if (now.getHours() >= 15 || now.getDay() === 6) {
      next.setDate(next.getDate() + 1);
    }

    while (next.getDay() === 0 || next.getDay() === 6) {
      next.setDate(next.getDate() + 1);
    }

    return next;
  }

  private static getNextMarketClose(now: Date): Date {
    const next = new Date(now);
    next.setHours(15, 30, 0, 0);
    return next;
  }
}
