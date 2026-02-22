import { FastifyInstance, FastifyRequest, FastifyReply } from 'fastify';
import { MarketDataService } from './market-data.service.js';

export async function marketDataRoutes(fastify: FastifyInstance) {
  fastify.get('/quote/:symbol', {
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
        properties: {
          exchange: { type: 'string', enum: ['NSE', 'BSE'], default: 'NSE' }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      const { symbol } = request.params as { symbol: string };
      const { exchange = 'NSE' } = request.query as { exchange?: 'NSE' | 'BSE' };
      
      const tick = await MarketDataService.getTick(symbol, exchange);
      
      return reply.send({
        success: true,
        data: {
          ...tick,
          ltp: tick.ltp.toString(),
          open: tick.open.toString(),
          high: tick.high.toString(),
          low: tick.low.toString(),
          close: tick.close.toString(),
          change: tick.change.toString(),
          changePct: tick.changePct.toString()
        }
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch quote'
      });
    }
  });

  fastify.get('/quotes', {
    schema: {
      querystring: {
        type: 'object',
        required: ['symbols'],
        properties: {
          symbols: { type: 'string' }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      const { symbols } = request.query as { symbols: string };
      const symbolList = symbols.split(',').map(s => s.trim());
      
      const quotes = await MarketDataService.getQuotes(symbolList);
      
      return reply.send({
        success: true,
        data: quotes.map(tick => ({
          ...tick,
          ltp: tick.ltp.toString(),
          open: tick.open.toString(),
          high: tick.high.toString(),
          low: tick.low.toString(),
          close: tick.close.toString(),
          change: tick.change.toString(),
          changePct: tick.changePct.toString()
        }))
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch quotes'
      });
    }
  });

  fastify.get('/depth/:symbol', {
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
      const depth = await MarketDataService.getDepth(symbol, 'NSE');
      
      return reply.send({
        success: true,
        data: {
          ...depth,
          bids: depth.bids.map(b => ({
            ...b,
            price: b.price.toString()
          })),
          asks: depth.asks.map(a => ({
            ...a,
            price: a.price.toString()
          }))
        }
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch market depth'
      });
    }
  });

  fastify.get('/ohlcv/:symbol', {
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
        required: ['interval', 'from', 'to'],
        properties: {
          interval: { type: 'string', enum: ['1m', '5m', '15m', '1h', '1d'] },
          from: { type: 'string' },
          to: { type: 'string' }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      const { symbol } = request.params as { symbol: string };
      const { interval, from, to } = request.query as { interval: '1m' | '5m' | '15m' | '1h' | '1d'; from: string; to: string };
      
      const bars = await MarketDataService.getOHLCV(
        symbol,
        interval,
        new Date(from),
        new Date(to)
      );
      
      return reply.send({
        success: true,
        data: bars.map(bar => ({
          ...bar,
          open: bar.open.toString(),
          high: bar.high.toString(),
          low: bar.low.toString(),
          close: bar.close.toString()
        }))
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch OHLCV data'
      });
    }
  });

  fastify.get('/status', async (_request: FastifyRequest, reply: FastifyReply) => {
    try {
      const status = MarketDataService.getMarketStatus('EQUITY');
      
      return reply.send({
        success: true,
        data: status
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch market status'
      });
    }
  });
}
