import { FastifyInstance, FastifyRequest, FastifyReply } from 'fastify';
import { PortfolioService } from './portfolio.service.js';
import { authMiddleware } from '../auth/auth.middleware.js';

export async function portfolioRoutes(fastify: FastifyInstance) {
  fastify.get('/summary', {
    preHandler: authMiddleware
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const summary = await PortfolioService.getPortfolioSummary(request.user.id);

      return reply.send({
        success: true,
        data: {
          ...summary,
          totalInvested: summary.totalInvested.toString(),
          currentValue: summary.currentValue.toString(),
          totalPnl: summary.totalPnl.toString(),
          totalPnlPercent: summary.totalPnlPercent.toString(),
          dayPnl: summary.dayPnl.toString(),
          realisedPnl: summary.realisedPnl.toString(),
          unrealisedPnl: summary.unrealisedPnl.toString()
        }
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch portfolio summary'
      });
    }
  });

  fastify.get('/holdings', {
    preHandler: authMiddleware
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const holdings = await PortfolioService.getHoldingsWithLTP(request.user.id);

      return reply.send({
        success: true,
        data: holdings
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch holdings'
      });
    }
  });

  fastify.get('/performance', {
    preHandler: authMiddleware
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const metrics = await PortfolioService.getPerformanceMetrics(request.user.id);

      return reply.send({
        success: true,
        data: metrics
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch performance metrics'
      });
    }
  });

  fastify.post('/refresh', {
    preHandler: authMiddleware
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      await Promise.all([
        PortfolioService.updateHoldings(request.user.id),
        PortfolioService.updatePositions(request.user.id)
      ]);

      return reply.send({
        success: true,
        message: 'Portfolio refreshed successfully'
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to refresh portfolio'
      });
    }
  });
}
