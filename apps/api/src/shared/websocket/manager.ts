import { Server as SocketIOServer } from 'socket.io';
import { Server as HTTPServer } from 'http';
import { createAdapter } from '@socket.io/redis-adapter';
import { redisPub, redisSub } from '../redis/client.js';
import jwt from 'jsonwebtoken';

export class WebSocketManager {
  private io: SocketIOServer;

  constructor(httpServer: HTTPServer) {
    this.io = new SocketIOServer(httpServer, {
      cors: {
        origin: process.env.CORS_ORIGIN || true,
        credentials: true
      },
      transports: ['websocket', 'polling']
    });

    this.io.adapter(createAdapter(redisPub, redisSub));
    this.setupMiddleware();
    this.setupHandlers();
  }

  private setupMiddleware(): void {
    this.io.use(async (socket, next) => {
      try {
        const token = socket.handshake.auth.token || socket.handshake.headers.authorization?.split(' ')[1];
        
        if (!token) {
          return next(new Error('Authentication token required'));
        }

        const decoded = jwt.verify(token, process.env.JWT_SECRET || 'secret') as { userId: string; email: string };
        socket.data.userId = decoded.userId;
        socket.data.email = decoded.email;
        
        next();
      } catch (error) {
        next(new Error('Authentication failed'));
      }
    });
  }

  private setupHandlers(): void {
    this.io.on('connection', (socket) => {
      const userId = socket.data.userId;
      console.log(`User ${userId} connected`);

      socket.join(`portfolio:${userId}`);

      socket.on('subscribe', (data: { rooms: string[] }) => {
        const { rooms } = data;
        rooms.forEach(room => socket.join(room));
        socket.emit('subscribed', { rooms });
      });

      socket.on('unsubscribe', (data: { rooms: string[] }) => {
        const { rooms } = data;
        rooms.forEach(room => socket.leave(room));
        socket.emit('unsubscribed', { rooms });
      });

      socket.on('disconnect', () => {
        console.log(`User ${userId} disconnected`);
      });
    });

    redisSub.on('message', (channel, message) => {
      this.io.to(channel).emit(channel.split(':')[0], JSON.parse(message));
    });

    redisSub.subscribe('tick:*', 'portfolio:*', 'notification:*');
  }

  broadcast(room: string, event: string, data: any): void {
    this.io.to(room).emit(event, data);
  }

  broadcastToUser(userId: string, event: string, data: any): void {
    this.io.to(`portfolio:${userId}`).emit(event, data);
  }

  getIO(): SocketIOServer {
    return this.io;
  }
}
