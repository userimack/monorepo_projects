import { FastifyInstance, FastifyRequest, FastifyReply } from 'fastify';
import { WatchlistService } from './watchlist.service.js';
import { authMiddleware } from '../auth/auth.middleware.js';
import { Exchange, Segment } from '@prisma/client';

export async function watchlistRoutes(fastify: FastifyInstance) {
  fastify.get('/', {
    preHandler: authMiddleware
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const watchlists = await WatchlistService.getWatchlists(request.user.id);

      return reply.send({
        success: true,
        data: watchlists
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch watchlists'
      });
    }
  });

  fastify.post('/', {
    preHandler: authMiddleware,
    schema: {
      body: {
        type: 'object',
        required: ['name'],
        properties: {
          name: { type: 'string', minLength: 1, maxLength: 50 }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const { name } = request.body as { name: string };
      const watchlist = await WatchlistService.createWatchlist(request.user.id, name);

      return reply.send({
        success: true,
        data: watchlist
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to create watchlist'
      });
    }
  });

  fastify.get('/:watchlistId', {
    preHandler: authMiddleware
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const { watchlistId } = request.params as { watchlistId: string };
      const watchlist = await WatchlistService.getWatchlistWithQuotes(watchlistId, request.user.id);

      return reply.send({
        success: true,
        data: watchlist
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: error instanceof Error ? error.message : 'Failed to fetch watchlist'
      });
    }
  });

  fastify.post('/:watchlistId/symbols', {
    preHandler: authMiddleware,
    schema: {
      body: {
        type: 'object',
        required: ['symbol', 'exchange', 'segment'],
        properties: {
          symbol: { type: 'string' },
          exchange: { type: 'string', enum: ['NSE', 'BSE', 'BOTH'] },
          segment: { type: 'string', enum: ['EQUITY_CASH', 'EQUITY_FNO', 'CURRENCY'] }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const { watchlistId } = request.params as { watchlistId: string };
      const { symbol, exchange, segment } = request.body as {
        symbol: string;
        exchange: Exchange;
        segment: Segment;
      };

      const watchlistSymbol = await WatchlistService.addSymbolToWatchlist(
        watchlistId,
        request.user.id,
        symbol,
        exchange,
        segment
      );

      return reply.send({
        success: true,
        data: watchlistSymbol
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(400).send({
        success: false,
        error: error instanceof Error ? error.message : 'Failed to add symbol'
      });
    }
  });

  fastify.delete('/symbols/:symbolId', {
    preHandler: authMiddleware
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const { symbolId } = request.params as { symbolId: string };
      await WatchlistService.removeSymbolFromWatchlist(symbolId, request.user.id);

      return reply.send({
        success: true,
        message: 'Symbol removed successfully'
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(400).send({
        success: false,
        error: error instanceof Error ? error.message : 'Failed to remove symbol'
      });
    }
  });

  fastify.delete('/:watchlistId', {
    preHandler: authMiddleware
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const { watchlistId } = request.params as { watchlistId: string };
      await WatchlistService.deleteWatchlist(watchlistId, request.user.id);

      return reply.send({
        success: true,
        message: 'Watchlist deleted successfully'
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(400).send({
        success: false,
        error: error instanceof Error ? error.message : 'Failed to delete watchlist'
      });
    }
  });

  fastify.get('/search/symbols', {
    preHandler: authMiddleware,
    schema: {
      querystring: {
        type: 'object',
        required: ['q'],
        properties: {
          q: { type: 'string', minLength: 1 }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      const { q } = request.query as { q: string };
      const results = await WatchlistService.searchSymbols(q);

      return reply.send({
        success: true,
        data: results
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to search symbols'
      });
    }
  });
}
