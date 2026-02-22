import Decimal from 'decimal.js';
import { prisma } from '../../shared/prisma/client.js';
import { OrderType, Side, OrderStatus, Product, Segment, Exchange } from '@prisma/client';
import { VmeService } from '../vme/vme.service.js';
import { MarketDataService } from '../market-data/market-data.service.js';
import { ChargeCalculator } from '@trademock/charges';

interface PlaceOrderInput {
  userId: string;
  symbol: string;
  exchange: Exchange;
  segment: Segment;
  product: Product;
  orderType: OrderType;
  side: Side;
  quantity: number;
  price?: Decimal;
  triggerPrice?: Decimal;
}

export class TradingService {
  static async placeOrder(input: PlaceOrderInput) {
    const { userId, symbol, exchange, segment, product, orderType, side, quantity, price, triggerPrice } = input;

    await this.validateOrder(input);

    const user = await prisma.user.findUnique({ where: { id: userId } });
    if (!user) throw new Error('User not found');

    const actualExchange = exchange === 'BOTH' ? 'NSE' : exchange;
    const ltp = await MarketDataService.getLTP(symbol, actualExchange);
    const orderPrice = orderType === OrderType.MARKET ? ltp : (price || ltp);
    const turnover = orderPrice.mul(quantity);

    let charges = new Decimal(0);
    if (segment === Segment.EQUITY_CASH) {
      const breakdown = product === Product.CNC
        ? ChargeCalculator.calculateEquityCNC(turnover, side, actualExchange)
        : ChargeCalculator.calculateEquityMIS(turnover, side, actualExchange);
      charges = breakdown.total;
    }

    const blockedAmount = side === Side.BUY ? turnover.plus(charges) : new Decimal(0);

    const order = await prisma.$transaction(async (tx) => {
      const createdOrder = await tx.order.create({
        data: {
          userId,
          symbol,
          exchange,
          segment,
          product,
          orderType,
          side,
          quantity,
          price: orderType === OrderType.MARKET ? null : orderPrice.toFixed(2),
          triggerPrice: triggerPrice?.toFixed(2),
          status: OrderStatus.PENDING,
          blockedAmount: blockedAmount.toFixed(2)
        }
      });

      if (side === Side.BUY) {
        await VmeService.blockFunds({
          userId,
          amount: blockedAmount,
          orderId: createdOrder.id,
          description: `Blocked for ${side} ${quantity} ${symbol}`
        });
      }

      return createdOrder;
    });

    if (orderType === OrderType.MARKET) {
      await this.executeOrder(order.id);
    }

    return order;
  }

  static async executeOrder(orderId: string) {
    const order = await prisma.order.findUnique({
      where: { id: orderId },
      include: { user: true }
    });

    if (!order) throw new Error('Order not found');
    if (order.status !== OrderStatus.PENDING && order.status !== OrderStatus.OPEN) {
      throw new Error('Order cannot be executed');
    }

    const actualExchange = order.exchange === 'BOTH' ? 'NSE' : order.exchange;
    const ltp = await MarketDataService.getLTP(order.symbol, actualExchange);
    const fillPrice = ltp;
    const turnover = fillPrice.mul(order.quantity);

    let charges = new Decimal(0);
    if (order.segment === Segment.EQUITY_CASH) {
      const breakdown = order.product === Product.CNC
        ? ChargeCalculator.calculateEquityCNC(turnover, order.side, actualExchange)
        : ChargeCalculator.calculateEquityMIS(turnover, order.side, actualExchange);
      charges = breakdown.total;
    }

    await prisma.$transaction(async (tx) => {
      await tx.order.update({
        where: { id: orderId },
        data: {
          status: OrderStatus.FILLED,
          filledQuantity: order.quantity,
          averagePrice: fillPrice.toFixed(2),
          filledAt: new Date()
        }
      });

      const trade = await tx.trade.create({
        data: {
          orderId,
          userId: order.userId,
          symbol: order.symbol,
          exchange: order.exchange,
          segment: order.segment,
          product: order.product,
          side: order.side,
          quantity: order.quantity,
          price: fillPrice.toFixed(2),
          turnover: turnover.toFixed(2),
          charges: { total: charges.toFixed(2) },
          netAmount: order.side === Side.BUY 
            ? turnover.plus(charges).toFixed(2)
            : turnover.minus(charges).toFixed(2)
        }
      });

      await VmeService.settleTrade({
        userId: order.userId,
        orderId,
        tradeId: trade.id,
        side: order.side,
        product: order.product,
        quantity: order.quantity,
        price: fillPrice,
        charges
      });

      await this.updatePosition(order.userId, order.symbol, order.exchange, order.segment, order.product, order.side, order.quantity, fillPrice);
    });
  }

  static async updatePosition(
    userId: string,
    symbol: string,
    exchange: Exchange,
    segment: Segment,
    product: Product,
    side: Side,
    quantity: number,
    price: Decimal
  ) {
    const existingPosition = await prisma.position.findFirst({
      where: {
        userId,
        symbol,
        exchange,
        segment,
        product,
        isOpen: true
      }
    });

    if (!existingPosition) {
      await prisma.position.create({
        data: {
          userId,
          symbol,
          exchange,
          segment,
          product,
          side: side === Side.BUY ? 'LONG' : 'SHORT',
          quantity,
          averagePrice: price.toFixed(2),
          lastPrice: price.toFixed(2),
          pnl: '0.00',
          charges: '0.00',
          marginBlocked: '0.00',
          isOpen: true
        }
      });
    } else {
      const existingSide = existingPosition.side;
      const existingQty = existingPosition.quantity;
      const existingAvgPrice = new Decimal(existingPosition.averagePrice.toString());

      if ((existingSide === 'LONG' && side === Side.BUY) || (existingSide === 'SHORT' && side === Side.SELL)) {
        const newQty = existingQty + quantity;
        const newAvgPrice = existingAvgPrice.mul(existingQty).plus(price.mul(quantity)).div(newQty);

        await prisma.position.update({
          where: { id: existingPosition.id },
          data: {
            quantity: newQty,
            averagePrice: newAvgPrice.toFixed(2),
            lastPrice: price.toFixed(2)
          }
        });
      } else {
        if (quantity >= existingQty) {
          await prisma.position.update({
            where: { id: existingPosition.id },
            data: {
              isOpen: false,
              closedAt: new Date()
            }
          });

          if (quantity > existingQty) {
            await prisma.position.create({
              data: {
                userId,
                symbol,
                exchange,
                segment,
                product,
                side: side === Side.BUY ? 'LONG' : 'SHORT',
                quantity: quantity - existingQty,
                averagePrice: price.toFixed(2),
                lastPrice: price.toFixed(2),
                pnl: '0.00',
                charges: '0.00',
                marginBlocked: '0.00',
                isOpen: true
              }
            });
          }
        } else {
          await prisma.position.update({
            where: { id: existingPosition.id },
            data: {
              quantity: existingQty - quantity,
              lastPrice: price.toFixed(2)
            }
          });
        }
      }
    }
  }

  static async cancelOrder(orderId: string, userId: string) {
    const order = await prisma.order.findUnique({ where: { id: orderId } });
    
    if (!order) throw new Error('Order not found');
    if (order.userId !== userId) throw new Error('Unauthorized');
    if (order.status !== OrderStatus.PENDING && order.status !== OrderStatus.OPEN) {
      throw new Error('Order cannot be cancelled');
    }

    await prisma.$transaction(async (tx) => {
      await tx.order.update({
        where: { id: orderId },
        data: { status: OrderStatus.CANCELLED }
      });

      if (order.side === Side.BUY && new Decimal(order.blockedAmount.toString()).greaterThan(0)) {
        await VmeService.releaseFunds(userId, orderId);
      }
    });
  }

  static async getOrders(userId: string, status?: OrderStatus) {
    return prisma.order.findMany({
      where: {
        userId,
        ...(status && { status })
      },
      orderBy: { createdAt: 'desc' },
      take: 100
    });
  }

  static async getPositions(userId: string, isOpen: boolean = true) {
    return prisma.position.findMany({
      where: { userId, isOpen },
      orderBy: { openedAt: 'desc' }
    });
  }

  static async validateOrder(input: PlaceOrderInput) {
    const { userId, symbol, segment, orderType, quantity, price } = input;

    const user = await prisma.user.findUnique({ where: { id: userId } });
    if (!user) throw new Error('User not found');
    if (!user.isActive || user.isBanned) throw new Error('Account is not active');

    if (!user.segmentsEnabled.includes(segment)) {
      throw new Error(`Segment ${segment} not enabled for your account`);
    }

    const marketStatus = MarketDataService.getMarketStatus(
      segment === Segment.EQUITY_CASH ? 'EQUITY' : 'FNO'
    );
    if (!marketStatus.isOpen) {
      throw new Error('Market is closed');
    }

    if (quantity <= 0) throw new Error('Invalid quantity');

    if (orderType === OrderType.LIMIT && (!price || price.lessThanOrEqualTo(0))) {
      throw new Error('Price required for limit orders');
    }

    const actualExchange = input.exchange === 'BOTH' ? 'NSE' : input.exchange;
    const ltp = await MarketDataService.getLTP(symbol, actualExchange);
    const upperCircuit = ltp.mul(1.20);
    const lowerCircuit = ltp.mul(0.80);

    if (price && (price.greaterThan(upperCircuit) || price.lessThan(lowerCircuit))) {
      throw new Error('Price outside circuit limits');
    }

    if (user.tier === 'FREE' && segment !== Segment.EQUITY_CASH) {
      throw new Error('F&O trading not available for FREE tier');
    }

    return true;
  }
}
