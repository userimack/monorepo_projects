import { FastifyInstance, FastifyRequest, FastifyReply } from 'fastify';
import { AlertsService } from './alerts.service.js';
import { authMiddleware } from '../auth/auth.middleware.js';
import Decimal from 'decimal.js';
import { Exchange, AlertType } from '@prisma/client';

export async function alertsRoutes(fastify: FastifyInstance) {
  fastify.post('/', {
    preHandler: authMiddleware,
    schema: {
      body: {
        type: 'object',
        required: ['symbol', 'exchange', 'alertType', 'targetPrice'],
        properties: {
          symbol: { type: 'string' },
          exchange: { type: 'string', enum: ['NSE', 'BSE', 'BOTH'] },
          alertType: { type: 'string', enum: ['ABOVE', 'BELOW'] },
          targetPrice: { type: 'number' }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const { symbol, exchange, alertType, targetPrice } = request.body as {
        symbol: string;
        exchange: Exchange;
        alertType: AlertType;
        targetPrice: number;
      };

      const alert = await AlertsService.createAlert(
        request.user.id,
        symbol,
        exchange,
        alertType,
        new Decimal(targetPrice)
      );

      return reply.send({
        success: true,
        data: alert
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to create alert'
      });
    }
  });

  fastify.get('/', {
    preHandler: authMiddleware,
    schema: {
      querystring: {
        type: 'object',
        properties: {
          isActive: { type: 'boolean' }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const { isActive } = request.query as { isActive?: boolean };
      const alerts = await AlertsService.getAlerts(request.user.id, isActive);

      return reply.send({
        success: true,
        data: alerts
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch alerts'
      });
    }
  });

  fastify.delete('/:alertId', {
    preHandler: authMiddleware
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const { alertId } = request.params as { alertId: string };
      await AlertsService.deleteAlert(alertId, request.user.id);

      return reply.send({
        success: true,
        message: 'Alert deleted successfully'
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(400).send({
        success: false,
        error: error instanceof Error ? error.message : 'Failed to delete alert'
      });
    }
  });
}
