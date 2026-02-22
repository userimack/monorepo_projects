import Redis from 'ioredis';

const redisUrl = process.env.REDIS_URL || 'redis://localhost:6379';

export const redis = new Redis(redisUrl, {
  maxRetriesPerRequest: 3,
  retryStrategy(times) {
    const delay = Math.min(times * 50, 2000);
    return delay;
  }
});

export const redisPub = new Redis(redisUrl);
export const redisSub = new Redis(redisUrl);

redis.on('error', (err) => {
  console.error('Redis Client Error:', err);
});

redisPub.on('error', (err) => {
  console.error('Redis Pub Error:', err);
});

redisSub.on('error', (err) => {
  console.error('Redis Sub Error:', err);
});
