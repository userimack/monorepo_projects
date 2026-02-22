import Decimal from 'decimal.js';
import { prisma } from '../../shared/prisma/client.js';
import { VmeTxType, UserTier } from '@prisma/client';
import {
  InsufficientFundsError,
  InsufficientMarginError,
  VmeLedgerNotFoundError,
  AccountFrozenError,
  InvalidTransactionError
} from './vme.errors.js';

interface BlockFundsInput {
  userId: string;
  amount: Decimal;
  orderId: string;
  description: string;
}

interface BlockMarginInput {
  userId: string;
  spanMargin: Decimal;
  exposureMargin: Decimal;
  orderId: string;
  symbol: string;
}

interface SettleTradeInput {
  userId: string;
  orderId: string;
  tradeId: string;
  side: 'BUY' | 'SELL';
  product: 'CNC' | 'MIS' | 'NRML';
  quantity: number;
  price: Decimal;
  charges: Decimal;
  isClosing?: boolean;
  avgBuyPrice?: Decimal;
}

interface SettleExpiryInput {
  userId: string;
  symbol: string;
  contractType: 'FUTURE' | 'CALL' | 'PUT';
  strikePrice: Decimal | null;
  fsp: Decimal;
  quantity: number;
  lotSize: number;
  side: 'LONG' | 'SHORT';
  avgPrice: Decimal;
}

interface VmeBalanceSummary {
  availableCash: Decimal;
  blockedForOrders: Decimal;
  marginUtilised: Decimal;
  premiumBlocked: Decimal;
  realisedPnl: Decimal;
  chargesDebited: Decimal;
  dividendCredit: Decimal;
  totalBalance: Decimal;
}

export class VmeService {
  static async blockFunds(input: BlockFundsInput): Promise<void> {
    const { userId, amount, orderId, description } = input;

    await prisma.$transaction(async (tx) => {
      const ledger = await tx.vmeLedger.findUnique({
        where: { userId },
        include: { user: true }
      });

      if (!ledger) {
        throw new VmeLedgerNotFoundError(userId);
      }

      if (!ledger.user.isActive || ledger.user.isBanned) {
        throw new AccountFrozenError(userId, 'Account is not active');
      }

      const availableCash = new Decimal(ledger.availableCash.toString());
      
      if (availableCash.lessThan(amount)) {
        throw new InsufficientFundsError(availableCash, amount);
      }

      const newAvailableCash = availableCash.minus(amount);
      const newBlockedForOrders = new Decimal(ledger.blockedForOrders.toString()).plus(amount);

      await tx.vmeLedger.update({
        where: { userId },
        data: {
          availableCash: newAvailableCash.toFixed(2),
          blockedForOrders: newBlockedForOrders.toFixed(2)
        }
      });

      await tx.vmeTransaction.create({
        data: {
          userId,
          type: VmeTxType.MARGIN_BLOCK,
          amount: amount.toFixed(2),
          balanceBefore: availableCash.toFixed(2),
          balanceAfter: newAvailableCash.toFixed(2),
          description,
          referenceId: orderId,
          metadata: { orderId, type: 'FUNDS_BLOCK' }
        }
      });

      await tx.auditLog.create({
        data: {
          userId,
          action: 'BLOCK_FUNDS',
          module: 'VME',
          payload: { orderId, amount: amount.toFixed(2) }
        }
      });
    });
  }

  static async releaseFunds(userId: string, orderId: string): Promise<void> {
    await prisma.$transaction(async (tx) => {
      const blockTransaction = await tx.vmeTransaction.findFirst({
        where: {
          userId,
          referenceId: orderId,
          type: VmeTxType.MARGIN_BLOCK
        },
        orderBy: { createdAt: 'desc' }
      });

      if (!blockTransaction) {
        throw new InvalidTransactionError(`No block transaction found for order ${orderId}`);
      }

      const ledger = await tx.vmeLedger.findUnique({ where: { userId } });
      if (!ledger) throw new VmeLedgerNotFoundError(userId);

      const amount = new Decimal(blockTransaction.amount.toString());
      const availableCash = new Decimal(ledger.availableCash.toString());
      const blockedForOrders = new Decimal(ledger.blockedForOrders.toString());

      const newAvailableCash = availableCash.plus(amount);
      const newBlockedForOrders = blockedForOrders.minus(amount);

      await tx.vmeLedger.update({
        where: { userId },
        data: {
          availableCash: newAvailableCash.toFixed(2),
          blockedForOrders: newBlockedForOrders.toFixed(2)
        }
      });

      await tx.vmeTransaction.create({
        data: {
          userId,
          type: VmeTxType.MARGIN_RELEASE,
          amount: amount.toFixed(2),
          balanceBefore: availableCash.toFixed(2),
          balanceAfter: newAvailableCash.toFixed(2),
          description: `Released funds for order ${orderId}`,
          referenceId: orderId,
          metadata: { orderId, type: 'FUNDS_RELEASE' }
        }
      });

      await tx.auditLog.create({
        data: {
          userId,
          action: 'RELEASE_FUNDS',
          module: 'VME',
          payload: { orderId, amount: amount.toFixed(2) }
        }
      });
    });
  }

  static async blockMargin(input: BlockMarginInput): Promise<void> {
    const { userId, spanMargin, exposureMargin, orderId, symbol } = input;
    const totalMargin = spanMargin.plus(exposureMargin);

    await prisma.$transaction(async (tx) => {
      const ledger = await tx.vmeLedger.findUnique({
        where: { userId },
        include: { user: true }
      });

      if (!ledger) throw new VmeLedgerNotFoundError(userId);
      if (!ledger.user.isActive || ledger.user.isBanned) {
        throw new AccountFrozenError(userId, 'Account is not active');
      }

      const availableCash = new Decimal(ledger.availableCash.toString());
      
      if (availableCash.lessThan(totalMargin)) {
        throw new InsufficientMarginError(availableCash, totalMargin);
      }

      const newAvailableCash = availableCash.minus(totalMargin);
      const newMarginUtilised = new Decimal(ledger.marginUtilised.toString()).plus(totalMargin);

      await tx.vmeLedger.update({
        where: { userId },
        data: {
          availableCash: newAvailableCash.toFixed(2),
          marginUtilised: newMarginUtilised.toFixed(2)
        }
      });

      await tx.vmeTransaction.create({
        data: {
          userId,
          type: VmeTxType.MARGIN_BLOCK,
          amount: totalMargin.toFixed(2),
          balanceBefore: availableCash.toFixed(2),
          balanceAfter: newAvailableCash.toFixed(2),
          description: `Blocked margin for ${symbol}`,
          referenceId: orderId,
          metadata: { orderId, symbol, spanMargin: spanMargin.toFixed(2), exposureMargin: exposureMargin.toFixed(2) }
        }
      });

      await tx.auditLog.create({
        data: {
          userId,
          action: 'BLOCK_MARGIN',
          module: 'VME',
          payload: { orderId, symbol, totalMargin: totalMargin.toFixed(2) }
        }
      });
    });
  }

  static async releaseMargin(userId: string, orderId: string): Promise<void> {
    await prisma.$transaction(async (tx) => {
      const blockTransaction = await tx.vmeTransaction.findFirst({
        where: {
          userId,
          referenceId: orderId,
          type: VmeTxType.MARGIN_BLOCK
        },
        orderBy: { createdAt: 'desc' }
      });

      if (!blockTransaction) {
        throw new InvalidTransactionError(`No margin block found for order ${orderId}`);
      }

      const ledger = await tx.vmeLedger.findUnique({ where: { userId } });
      if (!ledger) throw new VmeLedgerNotFoundError(userId);

      const amount = new Decimal(blockTransaction.amount.toString());
      const availableCash = new Decimal(ledger.availableCash.toString());
      const marginUtilised = new Decimal(ledger.marginUtilised.toString());

      const newAvailableCash = availableCash.plus(amount);
      const newMarginUtilised = marginUtilised.minus(amount);

      await tx.vmeLedger.update({
        where: { userId },
        data: {
          availableCash: newAvailableCash.toFixed(2),
          marginUtilised: newMarginUtilised.toFixed(2)
        }
      });

      await tx.vmeTransaction.create({
        data: {
          userId,
          type: VmeTxType.MARGIN_RELEASE,
          amount: amount.toFixed(2),
          balanceBefore: availableCash.toFixed(2),
          balanceAfter: newAvailableCash.toFixed(2),
          description: `Released margin for order ${orderId}`,
          referenceId: orderId,
          metadata: { orderId, type: 'MARGIN_RELEASE' }
        }
      });

      await tx.auditLog.create({
        data: {
          userId,
          action: 'RELEASE_MARGIN',
          module: 'VME',
          payload: { orderId, amount: amount.toFixed(2) }
        }
      });
    });
  }

  static async settleTrade(input: SettleTradeInput): Promise<void> {
    const { userId, orderId, tradeId, side, product, quantity, price, charges, isClosing, avgBuyPrice } = input;

    await prisma.$transaction(async (tx) => {
      const ledger = await tx.vmeLedger.findUnique({ where: { userId } });
      if (!ledger) throw new VmeLedgerNotFoundError(userId);

      const availableCash = new Decimal(ledger.availableCash.toString());
      const blockedForOrders = new Decimal(ledger.blockedForOrders.toString());
      const chargesDebited = new Decimal(ledger.chargesDebited.toString());
      const realisedPnl = new Decimal(ledger.realisedPnl.toString());

      let newAvailableCash = availableCash;
      let newBlockedForOrders = blockedForOrders;
      let newChargesDebited = chargesDebited.plus(charges);
      let newRealisedPnl = realisedPnl;

      if (product === 'CNC' && side === 'BUY') {
        newBlockedForOrders = blockedForOrders.minus(price.mul(quantity));
        newAvailableCash = availableCash.minus(charges);
      } else if (product === 'CNC' && side === 'SELL') {
        const creditAmount = price.mul(quantity).minus(charges);
        newAvailableCash = availableCash.plus(creditAmount);
      } else if ((product === 'MIS' || product === 'NRML') && isClosing && avgBuyPrice) {
        const pnl = side === 'SELL' 
          ? price.minus(avgBuyPrice).mul(quantity)
          : avgBuyPrice.minus(price).mul(quantity);
        
        const netPnl = pnl.minus(charges);
        newAvailableCash = availableCash.plus(netPnl);
        newRealisedPnl = realisedPnl.plus(pnl);
      }

      await tx.vmeLedger.update({
        where: { userId },
        data: {
          availableCash: newAvailableCash.toFixed(2),
          blockedForOrders: newBlockedForOrders.toFixed(2),
          chargesDebited: newChargesDebited.toFixed(2),
          realisedPnl: newRealisedPnl.toFixed(2)
        }
      });

      await tx.vmeTransaction.create({
        data: {
          userId,
          type: side === 'BUY' ? VmeTxType.TRADE_DEBIT : VmeTxType.TRADE_CREDIT,
          amount: price.mul(quantity).toFixed(2),
          balanceBefore: availableCash.toFixed(2),
          balanceAfter: newAvailableCash.toFixed(2),
          description: `Trade settlement: ${side} ${quantity} @ ${price.toFixed(2)}`,
          referenceId: tradeId,
          metadata: { orderId, tradeId, side, product, charges: charges.toFixed(2) }
        }
      });

      await tx.vmeTransaction.create({
        data: {
          userId,
          type: VmeTxType.CHARGE_DEBIT,
          amount: charges.toFixed(2),
          balanceBefore: availableCash.toFixed(2),
          balanceAfter: newAvailableCash.toFixed(2),
          description: `Charges for trade ${tradeId}`,
          referenceId: tradeId,
          metadata: { tradeId, charges: charges.toFixed(2) }
        }
      });

      await tx.auditLog.create({
        data: {
          userId,
          action: 'SETTLE_TRADE',
          module: 'VME',
          payload: { tradeId, side, quantity, price: price.toFixed(2), charges: charges.toFixed(2) }
        }
      });
    });
  }

  static async settleExpiry(input: SettleExpiryInput): Promise<void> {
    const { userId, symbol, contractType, strikePrice, fsp, quantity, lotSize, side, avgPrice } = input;

    await prisma.$transaction(async (tx) => {
      const ledger = await tx.vmeLedger.findUnique({ where: { userId } });
      if (!ledger) throw new VmeLedgerNotFoundError(userId);

      const availableCash = new Decimal(ledger.availableCash.toString());
      const realisedPnl = new Decimal(ledger.realisedPnl.toString());
      let pnl = new Decimal(0);
      let stt = new Decimal(0);

      if (contractType === 'FUTURE') {
        pnl = side === 'LONG'
          ? fsp.minus(avgPrice).mul(quantity).mul(lotSize)
          : avgPrice.minus(fsp).mul(quantity).mul(lotSize);
      } else if (contractType === 'CALL' || contractType === 'PUT') {
        if (!strikePrice) throw new InvalidTransactionError('Strike price required for options');

        const isITM = contractType === 'CALL' 
          ? fsp.greaterThan(strikePrice)
          : fsp.lessThan(strikePrice);

        if (isITM) {
          const intrinsic = contractType === 'CALL'
            ? fsp.minus(strikePrice).mul(quantity).mul(lotSize)
            : strikePrice.minus(fsp).mul(quantity).mul(lotSize);

          if (side === 'LONG') {
            stt = strikePrice.mul(lotSize).mul(quantity).mul(0.00125);
            pnl = intrinsic.minus(stt);
          } else {
            pnl = intrinsic.negated();
          }
        }
      }

      const newAvailableCash = availableCash.plus(pnl);
      const newRealisedPnl = realisedPnl.plus(pnl);

      await tx.vmeLedger.update({
        where: { userId },
        data: {
          availableCash: newAvailableCash.toFixed(2),
          realisedPnl: newRealisedPnl.toFixed(2)
        }
      });

      await tx.vmeTransaction.create({
        data: {
          userId,
          type: pnl.greaterThanOrEqualTo(0) ? VmeTxType.TRADE_CREDIT : VmeTxType.TRADE_DEBIT,
          amount: pnl.abs().toFixed(2),
          balanceBefore: availableCash.toFixed(2),
          balanceAfter: newAvailableCash.toFixed(2),
          description: `Expiry settlement: ${symbol}`,
          referenceId: symbol,
          metadata: { symbol, contractType, fsp: fsp.toFixed(2), pnl: pnl.toFixed(2), stt: stt.toFixed(2) }
        }
      });

      await tx.auditLog.create({
        data: {
          userId,
          action: 'SETTLE_EXPIRY',
          module: 'VME',
          payload: { symbol, contractType, pnl: pnl.toFixed(2) }
        }
      });
    });
  }

  static async creditDividend(userId: string, symbol: string, dividendPerShare: Decimal, quantity: number): Promise<void> {
    const creditAmount = dividendPerShare.mul(quantity);

    await prisma.$transaction(async (tx) => {
      const ledger = await tx.vmeLedger.findUnique({ where: { userId } });
      if (!ledger) throw new VmeLedgerNotFoundError(userId);

      const availableCash = new Decimal(ledger.availableCash.toString());
      const dividendCredit = new Decimal(ledger.dividendCredit.toString());

      const newAvailableCash = availableCash.plus(creditAmount);
      const newDividendCredit = dividendCredit.plus(creditAmount);

      await tx.vmeLedger.update({
        where: { userId },
        data: {
          availableCash: newAvailableCash.toFixed(2),
          dividendCredit: newDividendCredit.toFixed(2)
        }
      });

      await tx.vmeTransaction.create({
        data: {
          userId,
          type: VmeTxType.DIVIDEND,
          amount: creditAmount.toFixed(2),
          balanceBefore: availableCash.toFixed(2),
          balanceAfter: newAvailableCash.toFixed(2),
          description: `Dividend credit: ${symbol}`,
          referenceId: symbol,
          metadata: { symbol, dividendPerShare: dividendPerShare.toFixed(2), quantity }
        }
      });

      await tx.auditLog.create({
        data: {
          userId,
          action: 'CREDIT_DIVIDEND',
          module: 'VME',
          payload: { symbol, amount: creditAmount.toFixed(2) }
        }
      });
    });
  }

  static async getBalance(userId: string): Promise<VmeBalanceSummary> {
    const ledger = await prisma.vmeLedger.findUnique({ where: { userId } });
    if (!ledger) throw new VmeLedgerNotFoundError(userId);

    const availableCash = new Decimal(ledger.availableCash.toString());
    const blockedForOrders = new Decimal(ledger.blockedForOrders.toString());
    const marginUtilised = new Decimal(ledger.marginUtilised.toString());
    const premiumBlocked = new Decimal(ledger.premiumBlocked.toString());

    const totalBalance = availableCash.plus(blockedForOrders).plus(marginUtilised).plus(premiumBlocked);

    return {
      availableCash,
      blockedForOrders,
      marginUtilised,
      premiumBlocked,
      realisedPnl: new Decimal(ledger.realisedPnl.toString()),
      chargesDebited: new Decimal(ledger.chargesDebited.toString()),
      dividendCredit: new Decimal(ledger.dividendCredit.toString()),
      totalBalance
    };
  }

  static async getTransactions(userId: string, page: number = 1, limit: number = 50) {
    const skip = (page - 1) * limit;

    const [transactions, total] = await Promise.all([
      prisma.vmeTransaction.findMany({
        where: { userId },
        orderBy: { createdAt: 'desc' },
        skip,
        take: limit
      }),
      prisma.vmeTransaction.count({ where: { userId } })
    ]);

    return {
      data: transactions,
      pagination: {
        page,
        limit,
        total,
        totalPages: Math.ceil(total / limit)
      }
    };
  }

  static async resetAccount(userId: string): Promise<void> {
    await prisma.$transaction(async (tx) => {
      const user = await tx.user.findUnique({ where: { id: userId } });
      if (!user) throw new Error('User not found');

      const now = new Date();
      const resetLimits: Record<UserTier, number> = {
        FREE: 30,
        STANDARD: 7,
        PRO: 0,
        INSTITUTION: 0
      };

      const daysSinceLastReset = user.lastResetAt 
        ? Math.floor((now.getTime() - user.lastResetAt.getTime()) / (1000 * 60 * 60 * 24))
        : Infinity;

      const requiredDays = resetLimits[user.tier];
      if (requiredDays > 0 && daysSinceLastReset < requiredDays) {
        throw new Error(`Account can only be reset once every ${requiredDays} days`);
      }

      const startingBalances: Record<UserTier, number> = {
        FREE: 500000,
        STANDARD: 2000000,
        PRO: 10000000,
        INSTITUTION: 50000000
      };

      const startingBalance = new Decimal(startingBalances[user.tier]);

      const ledger = await tx.vmeLedger.findUnique({ where: { userId } });
      if (!ledger) throw new VmeLedgerNotFoundError(userId);

      const oldBalance = new Decimal(ledger.availableCash.toString());

      await tx.vmeLedger.update({
        where: { userId },
        data: {
          availableCash: startingBalance.toFixed(2),
          blockedForOrders: '0.00',
          marginUtilised: '0.00',
          premiumBlocked: '0.00',
          realisedPnl: '0.00',
          chargesDebited: '0.00',
          dividendCredit: '0.00'
        }
      });

      await tx.user.update({
        where: { id: userId },
        data: {
          accountResetCount: { increment: 1 },
          lastResetAt: now
        }
      });

      await tx.vmeTransaction.create({
        data: {
          userId,
          type: VmeTxType.RESET,
          amount: startingBalance.toFixed(2),
          balanceBefore: oldBalance.toFixed(2),
          balanceAfter: startingBalance.toFixed(2),
          description: 'Account reset',
          referenceId: `reset-${now.getTime()}`,
          metadata: { tier: user.tier, resetCount: user.accountResetCount + 1 }
        }
      });

      await tx.auditLog.create({
        data: {
          userId,
          action: 'RESET_ACCOUNT',
          module: 'VME',
          payload: { tier: user.tier, startingBalance: startingBalance.toFixed(2) }
        }
      });
    });
  }
}
