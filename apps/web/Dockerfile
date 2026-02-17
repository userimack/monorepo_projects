FROM node:20-alpine AS base

# Install pnpm
RUN corepack enable && corepack prepare pnpm@latest --activate

# Set working directory
WORKDIR /app

# Copy root workspace files
COPY pnpm-workspace.yaml ./
COPY pnpm-lock.yaml ./
COPY package.json ./

# Copy web app
COPY apps/web ./apps/web

# Install dependencies from root
RUN pnpm install --frozen-lockfile

# Build the application
WORKDIR /app/apps/web
RUN pnpm build

# Production stage
FROM node:20-alpine AS production

RUN corepack enable && corepack prepare pnpm@latest --activate

WORKDIR /app

# Copy built files and dependencies
COPY --from=base /app/apps/web/.next ./.next
COPY --from=base /app/apps/web/node_modules ./node_modules
COPY --from=base /app/apps/web/package.json ./
COPY --from=base /app/apps/web/public ./public
COPY --from=base /app/apps/web/next.config.ts ./

# Expose port
EXPOSE 3000

# Start the application
CMD ["pnpm", "start"]
