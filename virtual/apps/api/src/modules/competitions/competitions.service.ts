import { prisma } from '../../shared/prisma/client.js';
import Decimal from 'decimal.js';

export class CompetitionsService {
  static async getActiveCompetitions() {
    const now = new Date();
    return prisma.competition.findMany({
      where: {
        startAt: { lte: now },
        endAt: { gte: now }
      },
      include: {
        _count: {
          select: { participants: true }
        }
      },
      orderBy: { startAt: 'desc' }
    });
  }

  static async getCompetition(competitionId: string) {
    return prisma.competition.findUnique({
      where: { id: competitionId },
      include: {
        participants: {
          include: {
            user: {
              select: {
                id: true,
                displayName: true
              }
            }
          },
          orderBy: { rank: 'asc' },
          take: 100
        }
      }
    });
  }

  static async joinCompetition(userId: string, competitionId: string) {
    const competition = await prisma.competition.findUnique({
      where: { id: competitionId }
    });

    if (!competition) throw new Error('Competition not found');

    const now = new Date();
    if (now < competition.startAt) {
      throw new Error('Competition has not started yet');
    }
    if (now > competition.endAt) {
      throw new Error('Competition has ended');
    }

    const existingParticipant = await prisma.competitionParticipant.findFirst({
      where: { userId, competitionId }
    });

    if (existingParticipant) {
      throw new Error('Already joined this competition');
    }

    const participantCount = await prisma.competitionParticipant.count({
      where: { competitionId }
    });

    if (competition.maxParticipants && participantCount >= competition.maxParticipants) {
      throw new Error('Competition is full');
    }

    return prisma.competitionParticipant.create({
      data: {
        userId,
        competitionId,
        startingBalance: new Decimal(competition.startingBalance.toString()),
        currentBalance: new Decimal(competition.startingBalance.toString()),
        rank: participantCount + 1
      }
    });
  }

  static async getLeaderboard(competitionId: string, limit: number = 100) {
    return prisma.competitionParticipant.findMany({
      where: { competitionId },
      include: {
        user: {
          select: {
            id: true,
            displayName: true
          }
        }
      },
      orderBy: [
        { currentBalance: 'desc' },
        { joinedAt: 'asc' }
      ],
      take: limit
    });
  }

  static async updateParticipantRankings(competitionId: string) {
    const participants = await prisma.competitionParticipant.findMany({
      where: { competitionId },
      orderBy: [
        { currentBalance: 'desc' },
        { joinedAt: 'asc' }
      ]
    });

    for (let i = 0; i < participants.length; i++) {
      await prisma.competitionParticipant.update({
        where: { id: participants[i].id },
        data: { rank: i + 1 }
      });
    }
  }

  static async getUserCompetitions(userId: string) {
    return prisma.competitionParticipant.findMany({
      where: { userId },
      include: {
        competition: true
      },
      orderBy: { joinedAt: 'desc' }
    });
  }
}
