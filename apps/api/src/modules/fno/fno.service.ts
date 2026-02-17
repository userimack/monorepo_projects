import Decimal from 'decimal.js';
import { prisma } from '../../shared/prisma/client.js';
import { GreeksService } from './greeks.service.js';
import { MarketDataService } from '../market-data/market-data.service.js';
import { VmeService } from '../vme/vme.service.js';

export class FnoService {
  static async getOptionsChain(underlyingSymbol: string, expiryDate: Date) {
    const contracts = await prisma.fnoContract.findMany({
      where: {
        underlyingSymbol,
        expiryDate,
        isActive: true,
        contractType: { in: ['CALL', 'PUT'] }
      },
      orderBy: [
        { strikePrice: 'asc' }
      ]
    });

    const spotPrice = await MarketDataService.getLTP(underlyingSymbol, 'NSE');
    const now = new Date();
    const timeToExpiry = Math.max(1, Math.floor((expiryDate.getTime() - now.getTime()) / (1000 * 60 * 60 * 24)));

    const chainData = await Promise.all(
      contracts.map(async (contract) => {
        if (!contract.strikePrice) return null;

        const ltp = await MarketDataService.getLTP(contract.symbol, 'NSE');
        const greeks = GreeksService.calculateGreeks(
          spotPrice,
          new Decimal(contract.strikePrice.toString()),
          timeToExpiry,
          new Decimal(0.2),
          contract.contractType as 'CALL' | 'PUT'
        );

        const isITM = contract.contractType === 'CALL'
          ? spotPrice.greaterThan(contract.strikePrice.toString())
          : spotPrice.lessThan(contract.strikePrice.toString());

        return {
          symbol: contract.symbol,
          strikePrice: contract.strikePrice.toString(),
          contractType: contract.contractType,
          ltp: ltp.toString(),
          lotSize: contract.lotSize,
          isITM,
          greeks: {
            delta: greeks.delta.toFixed(4),
            gamma: greeks.gamma.toFixed(4),
            vega: greeks.vega.toFixed(4),
            theta: greeks.theta.toFixed(4),
            rho: greeks.rho.toFixed(4),
            iv: greeks.iv.toFixed(4)
          }
        };
      })
    );

    return {
      underlyingSymbol,
      spotPrice: spotPrice.toString(),
      expiryDate,
      timeToExpiry,
      chain: chainData.filter(c => c !== null)
    };
  }

  static async calculateMarginRequirement(
    symbol: string,
    quantity: number,
    _side: 'BUY' | 'SELL'
  ): Promise<{ spanMargin: Decimal; exposureMargin: Decimal; totalMargin: Decimal }> {
    const contract = await prisma.fnoContract.findFirst({
      where: { symbol, isActive: true }
    });

    if (!contract) throw new Error('Contract not found');

    const marginReq = await prisma.fnoMarginRequirement.findFirst({
      where: { symbol },
      orderBy: { effectiveDate: 'desc' }
    });

    if (!marginReq) {
      const ltp = await MarketDataService.getLTP(symbol, 'NSE');
      const contractValue = ltp.mul(contract.lotSize).mul(quantity);
      const spanMargin = contractValue.mul(0.15);
      const exposureMargin = contractValue.mul(0.05);
      const totalMargin = spanMargin.plus(exposureMargin);

      return { spanMargin, exposureMargin, totalMargin };
    }

    const spanMargin = new Decimal(marginReq.spanMargin.toString()).mul(quantity);
    const exposureMargin = new Decimal(marginReq.exposureMargin.toString()).mul(quantity);
    const totalMargin = spanMargin.plus(exposureMargin);

    return { spanMargin, exposureMargin, totalMargin };
  }

  static async settleExpiredContracts(expiryDate: Date) {
    const expiredContracts = await prisma.fnoContract.findMany({
      where: {
        expiryDate: {
          lte: expiryDate
        },
        isActive: true
      }
    });

    for (const contract of expiredContracts) {
      await prisma.fnoContract.update({
        where: { id: contract.id },
        data: { isActive: false }
      });

      const positions = await prisma.position.findMany({
        where: {
          symbol: contract.symbol,
          isOpen: true
        }
      });

      const fsp = await MarketDataService.getLTP(contract.underlyingSymbol, 'NSE');

      for (const position of positions) {
        await VmeService.settleExpiry({
          userId: position.userId,
          symbol: contract.symbol,
          contractType: contract.contractType as 'FUTURE' | 'CALL' | 'PUT',
          strikePrice: contract.strikePrice ? new Decimal(contract.strikePrice.toString()) : null,
          fsp,
          quantity: position.quantity,
          lotSize: contract.lotSize,
          side: position.side as 'LONG' | 'SHORT',
          avgPrice: new Decimal(position.averagePrice.toString())
        });

        await prisma.position.update({
          where: { id: position.id },
          data: {
            isOpen: false,
            closedAt: new Date()
          }
        });
      }
    }
  }

  static async getContractDetails(symbol: string) {
    const contract = await prisma.fnoContract.findFirst({
      where: { symbol, isActive: true }
    });

    if (!contract) throw new Error('Contract not found');

    const ltp = await MarketDataService.getLTP(symbol, 'NSE');
    const spotPrice = await MarketDataService.getLTP(contract.underlyingSymbol, 'NSE');

    let greeks = null;
    if (contract.contractType !== 'FUTURE' && contract.strikePrice) {
      const now = new Date();
      const timeToExpiry = Math.max(1, Math.floor((contract.expiryDate.getTime() - now.getTime()) / (1000 * 60 * 60 * 24)));

      greeks = GreeksService.calculateGreeks(
        spotPrice,
        new Decimal(contract.strikePrice.toString()),
        timeToExpiry,
        new Decimal(0.2),
        contract.contractType as 'CALL' | 'PUT'
      );
    }

    return {
      ...contract,
      ltp: ltp.toString(),
      spotPrice: spotPrice.toString(),
      greeks: greeks ? {
        delta: greeks.delta.toFixed(4),
        gamma: greeks.gamma.toFixed(4),
        vega: greeks.vega.toFixed(4),
        theta: greeks.theta.toFixed(4),
        rho: greeks.rho.toFixed(4),
        iv: greeks.iv.toFixed(4)
      } : null
    };
  }
}
