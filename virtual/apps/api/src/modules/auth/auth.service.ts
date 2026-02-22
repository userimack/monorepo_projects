import bcrypt from 'bcrypt';
import jwt from 'jsonwebtoken';
import { prisma } from '../../shared/prisma/client.js';
import Decimal from 'decimal.js';
import { UserTier } from '@prisma/client';

interface RegisterInput {
  email: string;
  password: string;
  displayName: string;
  tier?: UserTier;
}

interface LoginResult {
  user: {
    id: string;
    email: string;
    displayName: string;
    tier: UserTier;
  };
  accessToken: string;
  refreshToken: string;
}

export class AuthService {
  private static readonly JWT_SECRET = process.env.JWT_SECRET || 'change-this-secret';
  private static readonly JWT_REFRESH_SECRET = process.env.JWT_REFRESH_SECRET || 'change-this-refresh-secret';
  private static readonly ACCESS_TOKEN_EXPIRY = '15m';
  private static readonly REFRESH_TOKEN_EXPIRY = '7d';

  static async register(input: RegisterInput): Promise<LoginResult> {
    const { email, password, displayName, tier = UserTier.FREE } = input;

    const existingUser = await prisma.user.findUnique({ where: { email } });
    if (existingUser) {
      throw new Error('Email already registered');
    }

    if (password.length < 8) {
      throw new Error('Password must be at least 8 characters');
    }

    const passwordHash = await bcrypt.hash(password, 10);

    const startingBalances: Record<UserTier, number> = {
      FREE: 500000,
      STANDARD: 2000000,
      PRO: 10000000,
      INSTITUTION: 50000000
    };

    const user = await prisma.user.create({
      data: {
        email,
        passwordHash,
        displayName,
        tier,
        segmentsEnabled: tier === UserTier.FREE ? ['EQUITY_CASH'] : ['EQUITY_CASH', 'EQUITY_FNO'],
        emailVerified: false,
        vmeLedger: {
          create: {
            availableCash: new Decimal(startingBalances[tier]),
            blockedForOrders: new Decimal(0),
            marginUtilised: new Decimal(0),
            premiumBlocked: new Decimal(0),
            realisedPnl: new Decimal(0),
            chargesDebited: new Decimal(0),
            dividendCredit: new Decimal(0)
          }
        }
      }
    });

    const { accessToken, refreshToken } = await this.generateTokens(user.id, user.email);

    const refreshTokenHash = await bcrypt.hash(refreshToken, 10);
    await prisma.user.update({
      where: { id: user.id },
      data: {
        refreshTokenHash,
        refreshTokenExpiry: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000)
      }
    });

    return {
      user: {
        id: user.id,
        email: user.email,
        displayName: user.displayName,
        tier: user.tier
      },
      accessToken,
      refreshToken
    };
  }

  static async login(email: string, password: string): Promise<LoginResult> {
    const user = await prisma.user.findUnique({ where: { email } });
    
    if (!user) {
      throw new Error('Invalid credentials');
    }

    if (!user.isActive || user.isBanned) {
      throw new Error('Account is not active');
    }

    const isValidPassword = await bcrypt.compare(password, user.passwordHash);
    if (!isValidPassword) {
      throw new Error('Invalid credentials');
    }

    const { accessToken, refreshToken } = await this.generateTokens(user.id, user.email);

    const refreshTokenHash = await bcrypt.hash(refreshToken, 10);
    await prisma.user.update({
      where: { id: user.id },
      data: {
        refreshTokenHash,
        refreshTokenExpiry: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000),
        lastLoginAt: new Date()
      }
    });

    return {
      user: {
        id: user.id,
        email: user.email,
        displayName: user.displayName,
        tier: user.tier
      },
      accessToken,
      refreshToken
    };
  }

  static async refreshAccessToken(refreshToken: string): Promise<{ accessToken: string }> {
    try {
      const decoded = jwt.verify(refreshToken, this.JWT_REFRESH_SECRET) as { userId: string; email: string };
      
      const user = await prisma.user.findUnique({ where: { id: decoded.userId } });
      if (!user || !user.refreshTokenHash || !user.refreshTokenExpiry) {
        throw new Error('Invalid refresh token');
      }

      if (new Date() > user.refreshTokenExpiry) {
        throw new Error('Refresh token expired');
      }

      const isValidToken = await bcrypt.compare(refreshToken, user.refreshTokenHash);
      if (!isValidToken) {
        throw new Error('Invalid refresh token');
      }

      const accessToken = jwt.sign(
        { userId: user.id, email: user.email },
        this.JWT_SECRET,
        { expiresIn: this.ACCESS_TOKEN_EXPIRY }
      );

      return { accessToken };
    } catch (error) {
      throw new Error('Invalid refresh token');
    }
  }

  static async logout(userId: string): Promise<void> {
    await prisma.user.update({
      where: { id: userId },
      data: {
        refreshTokenHash: null,
        refreshTokenExpiry: null
      }
    });
  }

  static async verifyAccessToken(token: string): Promise<{ userId: string; email: string }> {
    try {
      const decoded = jwt.verify(token, this.JWT_SECRET) as { userId: string; email: string };
      return decoded;
    } catch (error) {
      throw new Error('Invalid access token');
    }
  }

  static async updateProfile(userId: string, data: { displayName?: string; mobileNumber?: string }) {
    return prisma.user.update({
      where: { id: userId },
      data
    });
  }

  static async changePassword(userId: string, currentPassword: string, newPassword: string): Promise<void> {
    const user = await prisma.user.findUnique({ where: { id: userId } });
    if (!user) throw new Error('User not found');

    const isValidPassword = await bcrypt.compare(currentPassword, user.passwordHash);
    if (!isValidPassword) {
      throw new Error('Current password is incorrect');
    }

    if (newPassword.length < 8) {
      throw new Error('New password must be at least 8 characters');
    }

    const passwordHash = await bcrypt.hash(newPassword, 10);
    await prisma.user.update({
      where: { id: userId },
      data: { passwordHash }
    });
  }

  private static async generateTokens(userId: string, email: string) {
    const accessToken = jwt.sign(
      { userId, email },
      this.JWT_SECRET,
      { expiresIn: this.ACCESS_TOKEN_EXPIRY }
    );

    const refreshToken = jwt.sign(
      { userId, email },
      this.JWT_REFRESH_SECRET,
      { expiresIn: this.REFRESH_TOKEN_EXPIRY }
    );

    return { accessToken, refreshToken };
  }
}
