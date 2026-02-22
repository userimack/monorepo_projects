import { FastifyInstance, FastifyRequest, FastifyReply } from 'fastify';
import { VmeService } from './vme.service.js';
import { authMiddleware } from '../auth/auth.middleware.js';

declare module 'fastify' {
  interface FastifyRequest {
    user?: {
      id: string;
      email: string;
    };
  }
}

export async function vmeRoutes(fastify: FastifyInstance) {
  fastify.get('/balance', {
    preHandler: authMiddleware
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }
      
      const balance = await VmeService.getBalance(request.user.id);
      
      return reply.send({
        success: true,
        data: {
          availableCash: balance.availableCash.toFixed(2),
          blockedForOrders: balance.blockedForOrders.toFixed(2),
          marginUtilised: balance.marginUtilised.toFixed(2),
          premiumBlocked: balance.premiumBlocked.toFixed(2),
          realisedPnl: balance.realisedPnl.toFixed(2),
          chargesDebited: balance.chargesDebited.toFixed(2),
          dividendCredit: balance.dividendCredit.toFixed(2),
          totalBalance: balance.totalBalance.toFixed(2)
        }
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch balance'
      });
    }
  });

  fastify.get('/transactions', {
    preHandler: authMiddleware,
    schema: {
      querystring: {
        type: 'object',
        properties: {
          page: { type: 'integer', minimum: 1, default: 1 },
          limit: { type: 'integer', minimum: 1, maximum: 100, default: 50 }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }
      
      const { page = 1, limit = 50 } = request.query as { page?: number; limit?: number };
      
      const result = await VmeService.getTransactions(request.user.id, page, limit);
      
      return reply.send({
        success: true,
        data: result.data.map(tx => ({
          ...tx,
          amount: tx.amount.toString(),
          balanceBefore: tx.balanceBefore.toString(),
          balanceAfter: tx.balanceAfter.toString()
        })),
        pagination: result.pagination
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch transactions'
      });
    }
  });

  fastify.post('/reset', {
    preHandler: authMiddleware
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }
      
      await VmeService.resetAccount(request.user.id);
      
      return reply.send({
        success: true,
        message: 'Account reset successfully'
      });
    } catch (error) {
      fastify.log.error(error);
      
      if (error instanceof Error && error.message.includes('once every')) {
        return reply.code(400).send({
          success: false,
          error: error.message
        });
      }
      
      return reply.code(500).send({
        success: false,
        error: 'Failed to reset account'
      });
    }
  });
}
