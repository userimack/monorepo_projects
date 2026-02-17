import { prisma } from '../../shared/prisma/client.js';
import { MarketDataService } from '../market-data/market-data.service.js';
import Decimal from 'decimal.js';
import { Exchange, AlertType } from '@prisma/client';

export class AlertsService {
  static async createAlert(
    userId: string,
    symbol: string,
    exchange: Exchange,
    alertType: AlertType,
    targetPrice: Decimal
  ) {
    return prisma.priceAlert.create({
      data: {
        userId,
        symbol,
        exchange,
        alertType,
        targetValue: targetPrice.toFixed(2),
        isActive: true
      }
    });
  }

  static async getAlerts(userId: string, isActive?: boolean) {
    return prisma.priceAlert.findMany({
      where: {
        userId,
        ...(isActive !== undefined && { isActive })
      },
      orderBy: { createdAt: 'desc' }
    });
  }

  static async deleteAlert(alertId: string, userId: string) {
    const alert = await prisma.priceAlert.findFirst({
      where: { id: alertId, userId }
    });

    if (!alert) throw new Error('Alert not found');

    return prisma.priceAlert.delete({
      where: { id: alertId }
    });
  }

  static async checkAlerts() {
    const activeAlerts = await prisma.priceAlert.findMany({
      where: { isActive: true, isTriggered: false }
    });

    for (const alert of activeAlerts) {
      try {
        const actualExchange = alert.exchange === 'BOTH' ? 'NSE' : alert.exchange;
        const ltp = await MarketDataService.getLTP(alert.symbol, actualExchange);
        const targetPrice = new Decimal(alert.targetValue.toString());

        let triggered = false;
        if (alert.alertType === AlertType.ABOVE && ltp.greaterThanOrEqualTo(targetPrice)) {
          triggered = true;
        } else if (alert.alertType === AlertType.BELOW && ltp.lessThanOrEqualTo(targetPrice)) {
          triggered = true;
        }

        if (triggered) {
          await prisma.priceAlert.update({
            where: { id: alert.id },
            data: {
              isTriggered: true,
              triggeredAt: new Date()
            }
          });

          console.log(`Alert triggered for ${alert.symbol}: ${alert.alertType} ${targetPrice.toString()}`);
        }
      } catch (error) {
        console.error(`Error checking alert ${alert.id}:`, error);
      }
    }
  }
}
