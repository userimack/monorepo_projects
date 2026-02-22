import { FastifyInstance, FastifyRequest, FastifyReply } from 'fastify';
import { AuthService } from './auth.service.js';
import { authMiddleware } from './auth.middleware.js';

export async function authRoutes(fastify: FastifyInstance) {
  fastify.post('/register', {
    schema: {
      body: {
        type: 'object',
        required: ['email', 'password', 'displayName'],
        properties: {
          email: { type: 'string', format: 'email' },
          password: { type: 'string', minLength: 8 },
          displayName: { type: 'string', minLength: 2 },
          tier: { type: 'string', enum: ['FREE', 'STANDARD', 'PRO', 'INSTITUTION'] }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      const body = request.body as {
        email: string;
        password: string;
        displayName: string;
        tier?: 'FREE' | 'STANDARD' | 'PRO' | 'INSTITUTION';
      };

      const result = await AuthService.register(body);

      return reply.send({
        success: true,
        data: result
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(400).send({
        success: false,
        error: error instanceof Error ? error.message : 'Registration failed'
      });
    }
  });

  fastify.post('/login', {
    schema: {
      body: {
        type: 'object',
        required: ['email', 'password'],
        properties: {
          email: { type: 'string', format: 'email' },
          password: { type: 'string' }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      const { email, password } = request.body as { email: string; password: string };

      const result = await AuthService.login(email, password);

      return reply.send({
        success: true,
        data: result
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(401).send({
        success: false,
        error: error instanceof Error ? error.message : 'Login failed'
      });
    }
  });

  fastify.post('/refresh', {
    schema: {
      body: {
        type: 'object',
        required: ['refreshToken'],
        properties: {
          refreshToken: { type: 'string' }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      const { refreshToken } = request.body as { refreshToken: string };

      const result = await AuthService.refreshAccessToken(refreshToken);

      return reply.send({
        success: true,
        data: result
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(401).send({
        success: false,
        error: 'Invalid refresh token'
      });
    }
  });

  fastify.post('/logout', {
    preHandler: authMiddleware
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      await AuthService.logout(request.user.id);

      return reply.send({
        success: true,
        message: 'Logged out successfully'
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Logout failed'
      });
    }
  });

  fastify.get('/profile', {
    preHandler: authMiddleware
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const user = await fastify.prisma.user.findUnique({
        where: { id: request.user.id },
        select: {
          id: true,
          email: true,
          displayName: true,
          mobileNumber: true,
          tier: true,
          tradingExperience: true,
          riskProfile: true,
          segmentsEnabled: true,
          preferredExchange: true,
          emailVerified: true,
          createdAt: true,
          lastLoginAt: true
        }
      });

      return reply.send({
        success: true,
        data: user
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to fetch profile'
      });
    }
  });

  fastify.put('/profile', {
    preHandler: authMiddleware,
    schema: {
      body: {
        type: 'object',
        properties: {
          displayName: { type: 'string', minLength: 2 },
          mobileNumber: { type: 'string' }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const body = request.body as { displayName?: string; mobileNumber?: string };
      const user = await AuthService.updateProfile(request.user.id, body);

      return reply.send({
        success: true,
        data: {
          id: user.id,
          email: user.email,
          displayName: user.displayName,
          mobileNumber: user.mobileNumber
        }
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(500).send({
        success: false,
        error: 'Failed to update profile'
      });
    }
  });

  fastify.post('/change-password', {
    preHandler: authMiddleware,
    schema: {
      body: {
        type: 'object',
        required: ['currentPassword', 'newPassword'],
        properties: {
          currentPassword: { type: 'string' },
          newPassword: { type: 'string', minLength: 8 }
        }
      }
    }
  }, async (request: FastifyRequest, reply: FastifyReply) => {
    try {
      if (!request.user) {
        return reply.code(401).send({ success: false, error: 'Unauthorized' });
      }

      const { currentPassword, newPassword } = request.body as {
        currentPassword: string;
        newPassword: string;
      };

      await AuthService.changePassword(request.user.id, currentPassword, newPassword);

      return reply.send({
        success: true,
        message: 'Password changed successfully'
      });
    } catch (error) {
      fastify.log.error(error);
      return reply.code(400).send({
        success: false,
        error: error instanceof Error ? error.message : 'Failed to change password'
      });
    }
  });
}
