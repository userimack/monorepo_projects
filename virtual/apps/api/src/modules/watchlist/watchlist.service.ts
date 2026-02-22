import { prisma } from '../../shared/prisma/client.js';
import { MarketDataService } from '../market-data/market-data.service.js';
import { Exchange, Segment } from '@prisma/client';

export class WatchlistService {
  static async createWatchlist(userId: string, name: string) {
    const existingCount = await prisma.watchlist.count({ where: { userId } });
    
    return prisma.watchlist.create({
      data: {
        userId,
        name,
        isDefault: existingCount === 0,
        position: existingCount
      }
    });
  }

  static async getWatchlists(userId: string) {
    return prisma.watchlist.findMany({
      where: { userId },
      include: {
        symbols: {
          orderBy: { position: 'asc' }
        }
      },
      orderBy: { position: 'asc' }
    });
  }

  static async getWatchlistWithQuotes(watchlistId: string, userId: string) {
    const watchlist = await prisma.watchlist.findFirst({
      where: { id: watchlistId, userId },
      include: {
        symbols: {
          orderBy: { position: 'asc' }
        }
      }
    });

    if (!watchlist) throw new Error('Watchlist not found');

    const symbolsWithQuotes = await Promise.all(
      watchlist.symbols.map(async (symbol) => {
        const actualExchange = symbol.exchange === 'BOTH' ? 'NSE' : symbol.exchange;
        const tick = await MarketDataService.getTick(symbol.symbol, actualExchange);
        
        return {
          ...symbol,
          quote: {
            ltp: tick.ltp.toString(),
            open: tick.open.toString(),
            high: tick.high.toString(),
            low: tick.low.toString(),
            close: tick.close.toString(),
            volume: tick.volume,
            change: tick.change.toString(),
            changePct: tick.changePct.toString()
          }
        };
      })
    );

    return {
      ...watchlist,
      symbols: symbolsWithQuotes
    };
  }

  static async addSymbolToWatchlist(
    watchlistId: string,
    userId: string,
    symbol: string,
    exchange: Exchange,
    segment: Segment
  ) {
    const watchlist = await prisma.watchlist.findFirst({
      where: { id: watchlistId, userId }
    });

    if (!watchlist) throw new Error('Watchlist not found');

    const existingSymbol = await prisma.watchlistSymbol.findFirst({
      where: {
        watchlistId,
        symbol,
        exchange
      }
    });

    if (existingSymbol) throw new Error('Symbol already in watchlist');

    const symbolCount = await prisma.watchlistSymbol.count({ where: { watchlistId } });

    return prisma.watchlistSymbol.create({
      data: {
        watchlistId,
        symbol,
        exchange,
        segment,
        position: symbolCount
      }
    });
  }

  static async removeSymbolFromWatchlist(symbolId: string, userId: string) {
    const symbol = await prisma.watchlistSymbol.findFirst({
      where: {
        id: symbolId,
        watchlist: { userId }
      }
    });

    if (!symbol) throw new Error('Symbol not found');

    return prisma.watchlistSymbol.delete({
      where: { id: symbolId }
    });
  }

  static async deleteWatchlist(watchlistId: string, userId: string) {
    const watchlist = await prisma.watchlist.findFirst({
      where: { id: watchlistId, userId }
    });

    if (!watchlist) throw new Error('Watchlist not found');

    return prisma.watchlist.delete({
      where: { id: watchlistId }
    });
  }

  static async searchSymbols(query: string) {
    const symbols = [
      { symbol: 'RELIANCE', name: 'Reliance Industries Ltd', exchange: 'NSE', segment: 'EQUITY_CASH' },
      { symbol: 'TCS', name: 'Tata Consultancy Services Ltd', exchange: 'NSE', segment: 'EQUITY_CASH' },
      { symbol: 'INFY', name: 'Infosys Ltd', exchange: 'NSE', segment: 'EQUITY_CASH' },
      { symbol: 'HDFCBANK', name: 'HDFC Bank Ltd', exchange: 'NSE', segment: 'EQUITY_CASH' },
      { symbol: 'ICICIBANK', name: 'ICICI Bank Ltd', exchange: 'NSE', segment: 'EQUITY_CASH' },
      { symbol: 'NIFTY', name: 'Nifty 50', exchange: 'NSE', segment: 'EQUITY_FNO' },
      { symbol: 'BANKNIFTY', name: 'Bank Nifty', exchange: 'NSE', segment: 'EQUITY_FNO' }
    ];

    const lowerQuery = query.toLowerCase();
    return symbols.filter(s => 
      s.symbol.toLowerCase().includes(lowerQuery) || 
      s.name.toLowerCase().includes(lowerQuery)
    );
  }
}
