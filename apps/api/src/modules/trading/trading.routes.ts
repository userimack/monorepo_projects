import { FastifyInstance, FastifyRequest, FastifyReply } from 'fastify';
import { TradingService } from './trading.service.js';
import { authMiddleware } from '../auth/auth.middleware.js';
import Decimal from 'decimal.js';
import { OrderType, Side, Product, Segment, Exchange, OrderStatus } from '@prisma/client';

export async function tradingRoutes(fastify: FastifyInstance) {
  fastify.post('/orders', {
    preHandler: authMiddleware,
    schema: {
      body: {
        type: 'object',
        required: ['symbol', 'exchange', 'segment', 'product', 'orderType', 'side', 'quantity'],
        properties: {
          symbol: { type: 'string' },
          exchange: { type: 'string', enum: ['NSE', 'BSE'] },
          segment: { type: 'string', enum: ['EQUITY_CASH', 'EQUITY_FNO', 'CURRENCY'] },
          product: { type: 'string', enum: ['CNC', 'MIS', 'NRML'] },
          orderType: { type: 'string', enum: ['MARKET', 'LIMIT', 'SL', 'SL_M'] },
          side: { type: 'string', enum: ['BUY', 'SELL'] },
          quantity: { type: 'integer', minimum: 1 },
          price: { type: 'number' },
          triggerPrice: { type: 'number' }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const body = request.body as {
        symbol: string;
        exchange: Exchange;
        segment: Segment;
        product: Product;
        orderType: OrderType;
        side: Side;
        quantity: number;
        price?: number;
        triggerPrice?: number;
      };

      const order = await TradingService.placeOrder({
        userId: request.user.id,
        symbol: body.symbol,
        exchange: body.exchange,
        segment: body.segment,
        product: body.product,
        orderType: body.orderType,
        side: body.side,
        quantity: body.quantity,
        price: body.price ? new Decimal(body.price) : undefined,
        triggerPrice: body.triggerPrice ? new Decimal(body.triggerPrice) : undefined
      });

      return reply.send({
        success: true,
        data: {
          ...order,
          price: order.price?.toString(),
          triggerPrice: order.triggerPrice?.toString(),
          blockedAmount: order.blockedAmount.toString(),
          averagePrice: order.averagePrice?.toString()
        }
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(400).send({
        success: false,
        error: error instanceof Error ? error.message : 'Failed to place order'
      });
    }
  });

  fastify.get('/orders', {
    preHandler: authMiddleware,
    schema: {
      querystring: {
        type: 'object',
        properties: {
          status: { type: 'string', enum: ['PENDING', 'OPEN', 'PARTIALLY_FILLED', 'FILLED', 'CANCELLED', 'REJECTED'] }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const { status } = request.query as { status?: OrderStatus };
      const orders = await TradingService.getOrders(request.user.id, status);

      return reply.send({
        success: true,
        data: orders.map(order => ({
          ...order,
          price: order.price?.toString(),
          triggerPrice: order.triggerPrice?.toString(),
          blockedAmount: order.blockedAmount.toString(),
          averagePrice: order.averagePrice?.toString()
        }))
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch orders'
      });
    }
  });

  fastify.delete('/orders/:orderId', {
    preHandler: authMiddleware,
    schema: {
      params: {
        type: 'object',
        required: ['orderId'],
        properties: {
          orderId: { type: 'string' }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const { orderId } = request.params as { orderId: string };
      await TradingService.cancelOrder(orderId, request.user.id);

      return reply.send({
        success: true,
        message: 'Order cancelled successfully'
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(400).send({
        success: false,
        error: error instanceof Error ? error.message : 'Failed to cancel order'
      });
    }
  });

  fastify.get('/positions', {
    preHandler: authMiddleware,
    schema: {
      querystring: {
        type: 'object',
        properties: {
          isOpen: { type: 'boolean', default: true }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const { isOpen = true } = request.query as { isOpen?: boolean };
      const positions = await TradingService.getPositions(request.user.id, isOpen);

      return reply.send({
        success: true,
        data: positions.map(pos => ({
          ...pos,
          averagePrice: pos.averagePrice.toString(),
          lastPrice: pos.lastPrice.toString(),
          pnl: pos.pnl.toString(),
          charges: pos.charges.toString(),
          marginBlocked: pos.marginBlocked.toString()
        }))
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch positions'
      });
    }
  });
}
