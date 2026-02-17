import { FastifyRequest, FastifyReply } from 'fastify';
import { AuthService } from './auth.service.js';

export async function authMiddleware(request: FastifyRequest, reply: FastifyReply) {
  try {
    const authHeader = request.headers.authorization;
    
    if (!authHeader || !authHeader.startsWith('Bearer ')) {
      return reply.code(401).send({
        success: false,
        error: 'No authorization token provided'
      });
    }

    const token = authHeader.substring(7);
    const decoded = await AuthService.verifyAccessToken(token);
    
    request.user = {
      id: decoded.userId,
      email: decoded.email
    };
  } catch (error) {
    return reply.code(401).send({
      success: false,
      error: 'Invalid or expired token'
    });
  }
}
