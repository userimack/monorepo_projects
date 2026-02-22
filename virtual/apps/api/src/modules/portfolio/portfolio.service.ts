import Decimal from 'decimal.js';
import { prisma } from '../../shared/prisma/client.js';
import { MarketDataService } from '../market-data/market-data.service.js';
import { VmeService } from '../vme/vme.service.js';

interface PortfolioSummary {
  totalInvested: Decimal;
  currentValue: Decimal;
  totalPnl: Decimal;
  totalPnlPercent: Decimal;
  dayPnl: Decimal;
  realisedPnl: Decimal;
  unrealisedPnl: Decimal;
  holdings: any[];
  positions: any[];
}

export class PortfolioService {
  static async getPortfolioSummary(userId: string): Promise<PortfolioSummary> {
    const [holdings, positions, balance] = await Promise.all([
      this.getHoldingsWithLTP(userId),
      this.getPositionsWithLTP(userId),
      VmeService.getBalance(userId)
    ]);

    const holdingsInvested = holdings.reduce((sum, h) => sum.plus(h.investedValue), new Decimal(0));
    const holdingsCurrentValue = holdings.reduce((sum, h) => sum.plus(h.currentValue), new Decimal(0));
    const holdingsPnl = holdings.reduce((sum, h) => sum.plus(h.pnl), new Decimal(0));
    const holdingsDayPnl = holdings.reduce((sum, h) => sum.plus(h.dayPnl), new Decimal(0));

    const positionsPnl = positions.reduce((sum, p) => sum.plus(p.pnl), new Decimal(0));

    const totalInvested = holdingsInvested;
    const currentValue = holdingsCurrentValue.plus(balance.availableCash);
    const unrealisedPnl = holdingsPnl.plus(positionsPnl);
    const totalPnl = balance.realisedPnl.plus(unrealisedPnl);
    const totalPnlPercent = totalInvested.greaterThan(0) 
      ? totalPnl.div(totalInvested).mul(100)
      : new Decimal(0);

    return {
      totalInvested,
      currentValue,
      totalPnl,
      totalPnlPercent,
      dayPnl: holdingsDayPnl,
      realisedPnl: balance.realisedPnl,
      unrealisedPnl,
      holdings,
      positions
    };
  }

  static async getHoldingsWithLTP(userId: string) {
    const holdings = await prisma.holding.findMany({
      where: { userId },
      orderBy: { lastUpdatedAt: 'desc' }
    });

    return Promise.all(
      holdings.map(async (holding) => {
        const actualExchange = holding.exchange === 'BOTH' ? 'NSE' : holding.exchange;
        const ltp = await MarketDataService.getLTP(holding.symbol, actualExchange);
        const currentValue = ltp.mul(holding.quantity);
        const investedValue = new Decimal(holding.averagePrice.toString()).mul(holding.quantity);
        const pnl = currentValue.minus(investedValue);
        const pnlPercent = investedValue.greaterThan(0) ? pnl.div(investedValue).mul(100) : new Decimal(0);
        
        const prevClose = new Decimal(holding.currentPrice.toString());
        const dayPnl = ltp.minus(prevClose).mul(holding.quantity);

        return {
          ...holding,
          currentPrice: ltp.toString(),
          currentValue: currentValue.toString(),
          investedValue: investedValue.toString(),
          pnl: pnl.toString(),
          pnlPercent: pnlPercent.toString(),
          dayPnl: dayPnl.toString()
        };
      })
    );
  }

  static async getPositionsWithLTP(userId: string) {
    const positions = await prisma.position.findMany({
      where: { userId, isOpen: true },
      orderBy: { openedAt: 'desc' }
    });

    return Promise.all(
      positions.map(async (position) => {
        const actualExchange = position.exchange === 'BOTH' ? 'NSE' : position.exchange;
        const ltp = await MarketDataService.getLTP(position.symbol, actualExchange);
        const avgPrice = new Decimal(position.averagePrice.toString());
        
        let pnl: Decimal;
        if (position.side === 'LONG') {
          pnl = ltp.minus(avgPrice).mul(position.quantity);
        } else {
          pnl = avgPrice.minus(ltp).mul(position.quantity);
        }

        const charges = new Decimal(position.charges.toString());
        const netPnl = pnl.minus(charges);

        return {
          ...position,
          lastPrice: ltp.toString(),
          pnl: netPnl.toString(),
          grossPnl: pnl.toString()
        };
      })
    );
  }

  static async updateHoldings(userId: string) {
    const holdings = await prisma.holding.findMany({ where: { userId } });

    for (const holding of holdings) {
      const actualExchange = holding.exchange === 'BOTH' ? 'NSE' : holding.exchange;
      const ltp = await MarketDataService.getLTP(holding.symbol, actualExchange);
      const currentValue = ltp.mul(holding.quantity);
      const investedValue = new Decimal(holding.averagePrice.toString()).mul(holding.quantity);
      const pnl = currentValue.minus(investedValue);
      const pnlPercent = investedValue.greaterThan(0) ? pnl.div(investedValue).mul(100) : new Decimal(0);
      
      const prevClose = new Decimal(holding.currentPrice.toString());
      const dayPnl = ltp.minus(prevClose).mul(holding.quantity);

      await prisma.holding.update({
        where: { id: holding.id },
        data: {
          currentPrice: ltp.toFixed(2),
          currentValue: currentValue.toFixed(2),
          pnl: pnl.toFixed(2),
          pnlPercent: pnlPercent.toFixed(4),
          dayPnl: dayPnl.toFixed(2),
          lastUpdatedAt: new Date()
        }
      });
    }
  }

  static async updatePositions(userId: string) {
    const positions = await prisma.position.findMany({
      where: { userId, isOpen: true }
    });

    for (const position of positions) {
      const actualExchange = position.exchange === 'BOTH' ? 'NSE' : position.exchange;
      const ltp = await MarketDataService.getLTP(position.symbol, actualExchange);
      const avgPrice = new Decimal(position.averagePrice.toString());
      
      let pnl: Decimal;
      if (position.side === 'LONG') {
        pnl = ltp.minus(avgPrice).mul(position.quantity);
      } else {
        pnl = avgPrice.minus(ltp).mul(position.quantity);
      }

      const charges = new Decimal(position.charges.toString());
      const netPnl = pnl.minus(charges);

      await prisma.position.update({
        where: { id: position.id },
        data: {
          lastPrice: ltp.toFixed(2),
          pnl: netPnl.toFixed(2),
          updatedAt: new Date()
        }
      });
    }
  }

  static async getPerformanceMetrics(userId: string) {
    const [trades, balance] = await Promise.all([
      prisma.trade.findMany({
        where: { userId },
        orderBy: { tradeDate: 'asc' }
      }),
      VmeService.getBalance(userId)
    ]);

    const totalTrades = trades.length;
    const buyTrades = trades.filter(t => t.side === 'BUY').length;
    const sellTrades = trades.filter(t => t.side === 'SELL').length;

    const totalTurnover = trades.reduce((sum, t) => 
      sum.plus(new Decimal(t.turnover.toString())), new Decimal(0)
    );

    const totalCharges = new Decimal(balance.chargesDebited.toString());

    return {
      totalTrades,
      buyTrades,
      sellTrades,
      totalTurnover: totalTurnover.toString(),
      totalCharges: totalCharges.toString(),
      realisedPnl: balance.realisedPnl.toString(),
      winRate: this.calculateWinRate(trades)
    };
  }

  private static calculateWinRate(trades: any[]): string {
    if (trades.length === 0) return '0.00';

    const tradePairs = new Map<string, { buy: any; sell: any }>();
    
    trades.forEach(trade => {
      const key = `${trade.symbol}-${trade.product}`;
      if (!tradePairs.has(key)) {
        tradePairs.set(key, { buy: null, sell: null });
      }
      
      const pair = tradePairs.get(key)!;
      if (trade.side === 'BUY') {
        pair.buy = trade;
      } else {
        pair.sell = trade;
      }
    });

    let winningTrades = 0;
    let completedTrades = 0;

    tradePairs.forEach(pair => {
      if (pair.buy && pair.sell) {
        completedTrades++;
        const buyPrice = new Decimal(pair.buy.price.toString());
        const sellPrice = new Decimal(pair.sell.price.toString());
        
        if (sellPrice.greaterThan(buyPrice)) {
          winningTrades++;
        }
      }
    });

    if (completedTrades === 0) return '0.00';
    
    return ((winningTrades / completedTrades) * 100).toFixed(2);
  }
}
