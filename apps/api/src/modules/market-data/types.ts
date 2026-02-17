import Decimal from 'decimal.js';

export interface TickData {
  symbol: string;
  exchange: 'NSE' | 'BSE';
  ltp: Decimal;
  open: Decimal;
  high: Decimal;
  low: Decimal;
  close: Decimal;
  volume: number;
  change: Decimal;
  changePct: Decimal;
  timestamp: Date;
}

export interface MarketDepth {
  symbol: string;
  bids: Array<{ price: Decimal; quantity: number; orders: number }>;
  asks: Array<{ price: Decimal; quantity: number; orders: number }>;
  timestamp: Date;
}

export interface OHLCVBar {
  symbol: string;
  interval: '1m' | '5m' | '15m' | '1h' | '1d';
  timestamp: Date;
  open: Decimal;
  high: Decimal;
  low: Decimal;
  close: Decimal;
  volume: number;
}

export interface MarketStatus {
  isOpen: boolean;
  segment: 'EQUITY' | 'FNO' | 'CURRENCY';
  nextOpen?: Date;
  nextClose?: Date;
}

export interface IMarketDataAdapter {
  getLTP(symbol: string, exchange: 'NSE' | 'BSE'): Promise<Decimal>;
  getTick(symbol: string, exchange: 'NSE' | 'BSE'): Promise<TickData>;
  getDepth(symbol: string, exchange: 'NSE' | 'BSE'): Promise<MarketDepth>;
  getOHLCV(symbol: string, interval: string, from: Date, to: Date): Promise<OHLCVBar[]>;
  subscribe(symbols: string[]): void;
  unsubscribe(symbols: string[]): void;
}
