import { FastifyInstance, FastifyRequest, FastifyReply } from 'fastify';
import { FnoService } from './fno.service.js';

export async function fnoRoutes(fastify: FastifyInstance) {
  fastify.get('/options-chain/:symbol', {
    schema: {
      params: {
        type: 'object',
        required: ['symbol'],
        properties: {
          symbol: { type: 'string' }
        }
      },
      querystring: {
        type: 'object',
        required: ['expiryDate'],
        properties: {
          expiryDate: { type: 'string' }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      const { symbol } = request.params as { symbol: string };
      const { expiryDate } = request.query as { expiryDate: string };

      const chain = await FnoService.getOptionsChain(symbol, new Date(expiryDate));

      return reply.send({
        success: true,
        data: chain
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch options chain'
      });
    }
  });

  fastify.get('/contract/:symbol', {
    schema: {
      params: {
        type: 'object',
        required: ['symbol'],
        properties: {
          symbol: { type: 'string' }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      const { symbol } = request.params as { symbol: string };
      const details = await FnoService.getContractDetails(symbol);

      return reply.send({
        success: true,
        data: details
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch contract details'
      });
    }
  });

  fastify.post('/margin-requirement', {
    schema: {
      body: {
        type: 'object',
        required: ['symbol', 'quantity', 'side'],
        properties: {
          symbol: { type: 'string' },
          quantity: { type: 'integer', minimum: 1 },
          side: { type: 'string', enum: ['BUY', 'SELL'] }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      const { symbol, quantity, side } = request.body as { symbol: string; quantity: number; side: 'BUY' | 'SELL' };

      const margin = await FnoService.calculateMarginRequirement(symbol, quantity, side);

      return reply.send({
        success: true,
        data: {
          spanMargin: margin.spanMargin.toString(),
          exposureMargin: margin.exposureMargin.toString(),
          totalMargin: margin.totalMargin.toString()
        }
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to calculate margin'
      });
    }
  });
}
