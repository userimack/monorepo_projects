-- CreateEnum
CREATE TYPE "UserTier" AS ENUM ('FREE', 'STANDARD', 'PRO', 'INSTITUTION');

-- CreateEnum
CREATE TYPE "TradingExperience" AS ENUM ('BEGINNER', 'INTERMEDIATE', 'ADVANCED');

-- CreateEnum
CREATE TYPE "RiskProfile" AS ENUM ('CONSERVATIVE', 'MODERATE', 'AGGRESSIVE');

-- CreateEnum
CREATE TYPE "Exchange" AS ENUM ('NSE', 'BSE', 'BOTH');

-- CreateEnum
CREATE TYPE "Segment" AS ENUM ('EQUITY_CASH', 'EQUITY_FNO', 'CURRENCY');

-- CreateEnum
CREATE TYPE "Product" AS ENUM ('CNC', 'MIS', 'NRML');

-- CreateEnum
CREATE TYPE "OrderType" AS ENUM ('MARKET', 'LIMIT', 'SL', 'SL_M', 'IOC', 'GTC', 'GTD', 'AMO', 'CO', 'BO');

-- CreateEnum
CREATE TYPE "Side" AS ENUM ('BUY', 'SELL');

-- CreateEnum
CREATE TYPE "OrderStatus" AS ENUM ('PENDING', 'OPEN', 'PARTIALLY_FILLED', 'FILLED', 'CANCELLED', 'REJECTED');

-- CreateEnum
CREATE TYPE "ValidityType" AS ENUM ('DAY', 'GTC', 'GTD', 'IOC');

-- CreateEnum
CREATE TYPE "PositionSide" AS ENUM ('LONG', 'SHORT');

-- CreateEnum
CREATE TYPE "VmeTxType" AS ENUM ('TRADE_DEBIT', 'TRADE_CREDIT', 'CHARGE_DEBIT', 'MARGIN_BLOCK', 'MARGIN_RELEASE', 'DIVIDEND', 'RESET', 'COMPETITION_INIT');

-- CreateEnum
CREATE TYPE "AlertType" AS ENUM ('ABOVE', 'BELOW', 'PCT_UP', 'PCT_DOWN', 'W52_HIGH', 'W52_LOW');

-- CreateEnum
CREATE TYPE "ContractType" AS ENUM ('FUTURE', 'CALL', 'PUT');

-- CreateEnum
CREATE TYPE "CompetitionStatus" AS ENUM ('DRAFT', 'ACTIVE', 'ENDED');

-- CreateEnum
CREATE TYPE "ResultMetric" AS ENUM ('PORTFOLIO_RETURN', 'ABSOLUTE_PNL', 'SHARPE_RATIO', 'WIN_RATE');

-- CreateTable
CREATE TABLE "users" (
    "id" TEXT NOT NULL,
    "email" TEXT NOT NULL,
    "passwordHash" TEXT NOT NULL,
    "displayName" TEXT NOT NULL,
    "mobileNumber" TEXT,
    "mobileVerified" BOOLEAN NOT NULL DEFAULT false,
    "tier" "UserTier" NOT NULL DEFAULT 'FREE',
    "tradingExperience" "TradingExperience" NOT NULL DEFAULT 'BEGINNER',
    "riskProfile" "RiskProfile" NOT NULL DEFAULT 'MODERATE',
    "segmentsEnabled" TEXT[],
    "preferredExchange" "Exchange" NOT NULL DEFAULT 'NSE',
    "emailVerified" BOOLEAN NOT NULL DEFAULT false,
    "emailVerificationToken" TEXT,
    "tokenExpiry" TIMESTAMP(3),
    "refreshTokenHash" TEXT,
    "refreshTokenExpiry" TIMESTAMP(3),
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL,
    "lastLoginAt" TIMESTAMP(3),
    "isActive" BOOLEAN NOT NULL DEFAULT true,
    "isBanned" BOOLEAN NOT NULL DEFAULT false,
    "accountResetCount" INTEGER NOT NULL DEFAULT 0,
    "lastResetAt" TIMESTAMP(3),

    CONSTRAINT "users_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "vme_ledger" (
    "id" TEXT NOT NULL,
    "userId" TEXT NOT NULL,
    "availableCash" DECIMAL(20,2) NOT NULL,
    "blockedForOrders" DECIMAL(20,2) NOT NULL DEFAULT 0,
    "marginUtilised" DECIMAL(20,2) NOT NULL DEFAULT 0,
    "premiumBlocked" DECIMAL(20,2) NOT NULL DEFAULT 0,
    "realisedPnl" DECIMAL(20,2) NOT NULL DEFAULT 0,
    "chargesDebited" DECIMAL(20,2) NOT NULL DEFAULT 0,
    "dividendCredit" DECIMAL(20,2) NOT NULL DEFAULT 0,
    "updatedAt" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "vme_ledger_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "vme_transactions" (
    "id" TEXT NOT NULL,
    "userId" TEXT NOT NULL,
    "type" "VmeTxType" NOT NULL,
    "amount" DECIMAL(20,2) NOT NULL,
    "balanceBefore" DECIMAL(20,2) NOT NULL,
    "balanceAfter" DECIMAL(20,2) NOT NULL,
    "description" TEXT NOT NULL,
    "referenceId" TEXT NOT NULL,
    "metadata" JSONB,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "vme_transactions_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "orders" (
    "id" TEXT NOT NULL,
    "userId" TEXT NOT NULL,
    "symbol" TEXT NOT NULL,
    "exchange" "Exchange" NOT NULL,
    "segment" "Segment" NOT NULL,
    "product" "Product" NOT NULL,
    "orderType" "OrderType" NOT NULL,
    "side" "Side" NOT NULL,
    "quantity" INTEGER NOT NULL,
    "filledQuantity" INTEGER NOT NULL DEFAULT 0,
    "price" DECIMAL(12,2),
    "triggerPrice" DECIMAL(12,2),
    "status" "OrderStatus" NOT NULL DEFAULT 'PENDING',
    "rejectionReason" TEXT,
    "validityType" "ValidityType" NOT NULL DEFAULT 'DAY',
    "validTillDate" TIMESTAMP(3),
    "blockedAmount" DECIMAL(20,2) NOT NULL DEFAULT 0,
    "averagePrice" DECIMAL(12,2),
    "parentOrderId" TEXT,
    "isAutoSquareoff" BOOLEAN NOT NULL DEFAULT false,
    "competitionId" TEXT,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL,
    "filledAt" TIMESTAMP(3),

    CONSTRAINT "orders_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "trades" (
    "id" TEXT NOT NULL,
    "orderId" TEXT NOT NULL,
    "userId" TEXT NOT NULL,
    "symbol" TEXT NOT NULL,
    "exchange" "Exchange" NOT NULL,
    "segment" "Segment" NOT NULL,
    "product" "Product" NOT NULL,
    "side" "Side" NOT NULL,
    "quantity" INTEGER NOT NULL,
    "price" DECIMAL(12,2) NOT NULL,
    "turnover" DECIMAL(20,2) NOT NULL,
    "charges" JSONB NOT NULL,
    "netAmount" DECIMAL(20,2) NOT NULL,
    "tradeDate" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "settledAt" TIMESTAMP(3),
    "competitionId" TEXT,

    CONSTRAINT "trades_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "positions" (
    "id" TEXT NOT NULL,
    "userId" TEXT NOT NULL,
    "symbol" TEXT NOT NULL,
    "exchange" "Exchange" NOT NULL,
    "segment" "Segment" NOT NULL,
    "product" "Product" NOT NULL,
    "side" "PositionSide" NOT NULL,
    "quantity" INTEGER NOT NULL,
    "averagePrice" DECIMAL(12,2) NOT NULL,
    "lastPrice" DECIMAL(12,2) NOT NULL,
    "pnl" DECIMAL(20,2) NOT NULL,
    "charges" DECIMAL(20,2) NOT NULL,
    "marginBlocked" DECIMAL(20,2) NOT NULL,
    "isOpen" BOOLEAN NOT NULL DEFAULT true,
    "openedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "closedAt" TIMESTAMP(3),
    "updatedAt" TIMESTAMP(3) NOT NULL,
    "competitionId" TEXT,

    CONSTRAINT "positions_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "holdings" (
    "id" TEXT NOT NULL,
    "userId" TEXT NOT NULL,
    "symbol" TEXT NOT NULL,
    "exchange" "Exchange" NOT NULL,
    "quantity" INTEGER NOT NULL,
    "averagePrice" DECIMAL(12,2) NOT NULL,
    "currentPrice" DECIMAL(12,2) NOT NULL,
    "investedValue" DECIMAL(20,2) NOT NULL,
    "currentValue" DECIMAL(20,2) NOT NULL,
    "pnl" DECIMAL(20,2) NOT NULL,
    "pnlPercent" DECIMAL(8,4) NOT NULL,
    "dayPnl" DECIMAL(20,2) NOT NULL,
    "isBtst" BOOLEAN NOT NULL DEFAULT false,
    "firstBoughtAt" TIMESTAMP(3) NOT NULL,
    "lastUpdatedAt" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "holdings_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "watchlists" (
    "id" TEXT NOT NULL,
    "userId" TEXT NOT NULL,
    "name" TEXT NOT NULL,
    "isDefault" BOOLEAN NOT NULL DEFAULT false,
    "position" INTEGER NOT NULL,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "watchlists_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "watchlist_symbols" (
    "id" TEXT NOT NULL,
    "watchlistId" TEXT NOT NULL,
    "symbol" TEXT NOT NULL,
    "exchange" "Exchange" NOT NULL,
    "segment" "Segment" NOT NULL,
    "position" INTEGER NOT NULL,
    "addedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "watchlist_symbols_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "price_alerts" (
    "id" TEXT NOT NULL,
    "userId" TEXT NOT NULL,
    "symbol" TEXT NOT NULL,
    "exchange" "Exchange" NOT NULL,
    "alertType" "AlertType" NOT NULL,
    "targetValue" DECIMAL(12,2) NOT NULL,
    "isTriggered" BOOLEAN NOT NULL DEFAULT false,
    "triggeredAt" TIMESTAMP(3),
    "isActive" BOOLEAN NOT NULL DEFAULT true,
    "channels" TEXT[],
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "price_alerts_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "fno_contracts" (
    "id" TEXT NOT NULL,
    "symbol" TEXT NOT NULL,
    "exchange" "Exchange" NOT NULL DEFAULT 'NSE',
    "contractType" "ContractType" NOT NULL,
    "underlyingSymbol" TEXT NOT NULL,
    "expiryDate" TIMESTAMP(3) NOT NULL,
    "strikePrice" DECIMAL(10,2),
    "lotSize" INTEGER NOT NULL,
    "tickSize" DECIMAL(6,2) NOT NULL,
    "isActive" BOOLEAN NOT NULL DEFAULT true,
    "isBanned" BOOLEAN NOT NULL DEFAULT false,
    "lastUpdatedAt" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "fno_contracts_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "fno_margin_requirements" (
    "id" TEXT NOT NULL,
    "symbol" TEXT NOT NULL,
    "expiryDate" TIMESTAMP(3) NOT NULL,
    "spanMargin" DECIMAL(20,2) NOT NULL,
    "exposureMargin" DECIMAL(20,2) NOT NULL,
    "effectiveDate" TIMESTAMP(3) NOT NULL,
    "source" TEXT NOT NULL,

    CONSTRAINT "fno_margin_requirements_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "competitions" (
    "id" TEXT NOT NULL,
    "name" TEXT NOT NULL,
    "description" TEXT NOT NULL,
    "createdByUserId" TEXT NOT NULL,
    "startAt" TIMESTAMP(3) NOT NULL,
    "endAt" TIMESTAMP(3) NOT NULL,
    "startingBalance" DECIMAL(20,2) NOT NULL,
    "allowedSegments" TEXT[],
    "maxParticipants" INTEGER,
    "resultMetric" "ResultMetric" NOT NULL DEFAULT 'PORTFOLIO_RETURN',
    "isPublic" BOOLEAN NOT NULL DEFAULT true,
    "status" "CompetitionStatus" NOT NULL DEFAULT 'DRAFT',
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "competitions_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "competition_participants" (
    "id" TEXT NOT NULL,
    "competitionId" TEXT NOT NULL,
    "userId" TEXT NOT NULL,
    "startingBalance" DECIMAL(20,2) NOT NULL,
    "currentBalance" DECIMAL(20,2) NOT NULL,
    "rank" INTEGER,
    "returnPct" DECIMAL(10,4) NOT NULL DEFAULT 0,
    "joinedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "lastUpdatedAt" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "competition_participants_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "audit_logs" (
    "id" TEXT NOT NULL,
    "userId" TEXT NOT NULL,
    "action" TEXT NOT NULL,
    "module" TEXT NOT NULL,
    "payload" JSONB,
    "ipAddress" TEXT,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "audit_logs_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE UNIQUE INDEX "users_email_key" ON "users"("email");

-- CreateIndex
CREATE UNIQUE INDEX "vme_ledger_userId_key" ON "vme_ledger"("userId");

-- CreateIndex
CREATE INDEX "vme_transactions_userId_createdAt_idx" ON "vme_transactions"("userId", "createdAt");

-- CreateIndex
CREATE INDEX "orders_userId_status_createdAt_idx" ON "orders"("userId", "status", "createdAt");

-- CreateIndex
CREATE INDEX "orders_symbol_status_idx" ON "orders"("symbol", "status");

-- CreateIndex
CREATE INDEX "trades_userId_tradeDate_idx" ON "trades"("userId", "tradeDate");

-- CreateIndex
CREATE INDEX "trades_symbol_tradeDate_idx" ON "trades"("symbol", "tradeDate");

-- CreateIndex
CREATE INDEX "positions_userId_isOpen_idx" ON "positions"("userId", "isOpen");

-- CreateIndex
CREATE INDEX "holdings_userId_idx" ON "holdings"("userId");

-- CreateIndex
CREATE INDEX "price_alerts_symbol_isActive_idx" ON "price_alerts"("symbol", "isActive");

-- CreateIndex
CREATE INDEX "fno_contracts_expiryDate_isActive_idx" ON "fno_contracts"("expiryDate", "isActive");

-- CreateIndex
CREATE UNIQUE INDEX "fno_contracts_symbol_expiryDate_strikePrice_contractType_key" ON "fno_contracts"("symbol", "expiryDate", "strikePrice", "contractType");

-- CreateIndex
CREATE INDEX "fno_margin_requirements_symbol_effectiveDate_idx" ON "fno_margin_requirements"("symbol", "effectiveDate");

-- CreateIndex
CREATE UNIQUE INDEX "competition_participants_competitionId_userId_key" ON "competition_participants"("competitionId", "userId");

-- CreateIndex
CREATE INDEX "audit_logs_userId_createdAt_idx" ON "audit_logs"("userId", "createdAt");

-- CreateIndex
CREATE INDEX "audit_logs_module_createdAt_idx" ON "audit_logs"("module", "createdAt");

-- AddForeignKey
ALTER TABLE "vme_ledger" ADD CONSTRAINT "vme_ledger_userId_fkey" FOREIGN KEY ("userId") REFERENCES "users"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "vme_transactions" ADD CONSTRAINT "vme_transactions_userId_fkey" FOREIGN KEY ("userId") REFERENCES "users"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "orders" ADD CONSTRAINT "orders_userId_fkey" FOREIGN KEY ("userId") REFERENCES "users"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "trades" ADD CONSTRAINT "trades_orderId_fkey" FOREIGN KEY ("orderId") REFERENCES "orders"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "trades" ADD CONSTRAINT "trades_userId_fkey" FOREIGN KEY ("userId") REFERENCES "users"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "positions" ADD CONSTRAINT "positions_userId_fkey" FOREIGN KEY ("userId") REFERENCES "users"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "holdings" ADD CONSTRAINT "holdings_userId_fkey" FOREIGN KEY ("userId") REFERENCES "users"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "watchlists" ADD CONSTRAINT "watchlists_userId_fkey" FOREIGN KEY ("userId") REFERENCES "users"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "watchlist_symbols" ADD CONSTRAINT "watchlist_symbols_watchlistId_fkey" FOREIGN KEY ("watchlistId") REFERENCES "watchlists"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "price_alerts" ADD CONSTRAINT "price_alerts_userId_fkey" FOREIGN KEY ("userId") REFERENCES "users"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "competitions" ADD CONSTRAINT "competitions_createdByUserId_fkey" FOREIGN KEY ("createdByUserId") REFERENCES "users"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "competition_participants" ADD CONSTRAINT "competition_participants_competitionId_fkey" FOREIGN KEY ("competitionId") REFERENCES "competitions"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "competition_participants" ADD CONSTRAINT "competition_participants_userId_fkey" FOREIGN KEY ("userId") REFERENCES "users"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "audit_logs" ADD CONSTRAINT "audit_logs_userId_fkey" FOREIGN KEY ("userId") REFERENCES "users"("id") ON DELETE CASCADE ON UPDATE CASCADE;
