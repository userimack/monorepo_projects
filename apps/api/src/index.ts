import Fastify from 'fastify';
import cors from '@fastify/cors';
import cookie from '@fastify/cookie';
import helmet from '@fastify/helmet';
import rateLimit from '@fastify/rate-limit';
import { config } from 'dotenv';
import { createServer } from 'http';
import { vmeRoutes } from './modules/vme/vme.routes.js';
import { marketDataRoutes } from './modules/market-data/market-data.routes.js';
import { tradingRoutes } from './modules/trading/trading.routes.js';
import { fnoRoutes } from './modules/fno/fno.routes.js';
import { authRoutes } from './modules/auth/auth.routes.js';
import { portfolioRoutes } from './modules/portfolio/portfolio.routes.js';
import { watchlistRoutes } from './modules/watchlist/watchlist.routes.js';
import { alertsRoutes } from './modules/alerts/alerts.routes.js';
import { competitionsRoutes } from './modules/competitions/competitions.routes.js';
import { WebSocketManager } from './shared/websocket/manager.js';
import { setupWorkers } from './shared/jobs/queue.js';
import { prisma } from './shared/prisma/client.js';

config();

const fastify = Fastify({
  logger: {
    level: process.env.LOG_LEVEL || 'info',
    transport: process.env.NODE_ENV === 'development' ? {
      target: 'pino-pretty',
      options: {
        colorize: true,
        translateTime: 'HH:MM:ss Z',
        ignore: 'pid,hostname'
      }
    } : undefined
  }
});

await fastify.register(cors, {
  origin: process.env.CORS_ORIGIN || true,
  credentials: true
});

await fastify.register(cookie, {
  secret: process.env.COOKIE_SECRET || 'change-this-secret'
});

await fastify.register(helmet, {
  contentSecurityPolicy: false
});

await fastify.register(rateLimit, {
  max: 100,
  timeWindow: '1 minute'
});

fastify.setErrorHandler((error, request, reply) => {
  request.log.error(error);
  
  if (error.validation) {
    return reply.code(400).send({
      success: false,
      error: 'Validation failed',
      details: error.validation
    });
  }
  
  return reply.code(error.statusCode || 500).send({
    success: false,
    error: error.message || 'Internal server error'
  });
});

fastify.decorate('prisma', prisma);

fastify.get('/health', async () => {
  return { status: 'ok', timestamp: new Date().toISOString() };
});

await fastify.register(authRoutes, { prefix: '/api/auth' });
await fastify.register(vmeRoutes, { prefix: '/api/vme' });
await fastify.register(marketDataRoutes, { prefix: '/api/market' });
await fastify.register(tradingRoutes, { prefix: '/api/trading' });
await fastify.register(fnoRoutes, { prefix: '/api/fno' });
await fastify.register(portfolioRoutes, { prefix: '/api/portfolio' });
await fastify.register(watchlistRoutes, { prefix: '/api/watchlist' });
await fastify.register(alertsRoutes, { prefix: '/api/alerts' });
await fastify.register(competitionsRoutes, { prefix: '/api/competitions' });

const start = async () => {
  try {
    const port = parseInt(process.env.PORT || '3001', 10);
    const host = process.env.HOST || '0.0.0.0';
    
    await fastify.listen({ port, host });
    
    const httpServer = createServer(fastify.server);
    new WebSocketManager(httpServer);
    setupWorkers();
    
    fastify.log.info(`🚀 Server running on http://${host}:${port}`);
    fastify.log.info(`🔌 WebSocket ready on ws://${host}:${port}`);
    fastify.log.info(`⚙️  Background workers started`);
  } catch (err) {
    fastify.log.error(err);
    process.exit(1);
  }
};

start();
