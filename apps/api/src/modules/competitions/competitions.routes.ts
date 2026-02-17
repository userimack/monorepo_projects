import { FastifyInstance, FastifyRequest, FastifyReply } from 'fastify';
import { CompetitionsService } from './competitions.service.js';
import { authMiddleware } from '../auth/auth.middleware.js';

export async function competitionsRoutes(fastify: FastifyInstance) {
  fastify.get('/', async (_request: FastifyRequest, reply: FastifyReply) => {
    try {
      const competitions = await CompetitionsService.getActiveCompetitions();

      return reply.send({
        success: true,
        data: competitions
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch competitions'
      });
    }
  });

  fastify.get('/:competitionId', async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      const { competitionId } = request.params as { competitionId: string };
      const competition = await CompetitionsService.getCompetition(competitionId);

      if (!competition) {
        return reply.code(404).send({
          success: false,
          error: 'Competition not found'
        });
      }

      return reply.send({
        success: true,
        data: competition
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch competition'
      });
    }
  });

  fastify.post('/:competitionId/join', {
    preHandler: authMiddleware
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const { competitionId } = request.params as { competitionId: string };
      const participant = await CompetitionsService.joinCompetition(request.user.id, competitionId);

      return reply.send({
        success: true,
        data: participant
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(400).send({
        success: false,
        error: error instanceof Error ? error.message : 'Failed to join competition'
      });
    }
  });

  fastify.get('/:competitionId/leaderboard', async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      const { competitionId } = request.params as { competitionId: string };
      const { limit = 100 } = request.query as { limit?: number };

      const leaderboard = await CompetitionsService.getLeaderboard(competitionId, limit);

      return reply.send({
        success: true,
        data: leaderboard
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch leaderboard'
      });
    }
  });

  fastify.get('/user/my-competitions', {
    preHandler: authMiddleware
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const competitions = await CompetitionsService.getUserCompetitions(request.user.id);

      return reply.send({
        success: true,
        data: competitions
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch user competitions'
      });
    }
  });
}
