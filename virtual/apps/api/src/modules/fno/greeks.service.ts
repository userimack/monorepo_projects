import Decimal from 'decimal.js';

export interface GreeksResult {
  delta: Decimal;
  gamma: Decimal;
  vega: Decimal;
  theta: Decimal;
  rho: Decimal;
  iv: Decimal;
}

export class GreeksService {
  private static readonly RISK_FREE_RATE = 0.07;
  private static readonly DAYS_IN_YEAR = 365;

  static calculateGreeks(
    spotPrice: Decimal,
    strikePrice: Decimal,
    timeToExpiry: number,
    volatility: Decimal,
    optionType: 'CALL' | 'PUT',
    riskFreeRate: number = this.RISK_FREE_RATE
  ): GreeksResult {
    const S = spotPrice.toNumber();
    const K = strikePrice.toNumber();
    const T = timeToExpiry / this.DAYS_IN_YEAR;
    const sigma = volatility.toNumber();
    const r = riskFreeRate;

    const d1 = (Math.log(S / K) + (r + (sigma ** 2) / 2) * T) / (sigma * Math.sqrt(T));
    const d2 = d1 - sigma * Math.sqrt(T);

    const nd1 = this.normalCDF(d1);
    const nd2 = this.normalCDF(d2);
    const npd1 = this.normalPDF(d1);

    let delta: number;
    let theta: number;
    let rho: number;

    if (optionType === 'CALL') {
      delta = nd1;
      theta = (-S * npd1 * sigma / (2 * Math.sqrt(T)) - r * K * Math.exp(-r * T) * nd2) / this.DAYS_IN_YEAR;
      rho = K * T * Math.exp(-r * T) * nd2 / 100;
    } else {
      delta = nd1 - 1;
      theta = (-S * npd1 * sigma / (2 * Math.sqrt(T)) + r * K * Math.exp(-r * T) * (1 - nd2)) / this.DAYS_IN_YEAR;
      rho = -K * T * Math.exp(-r * T) * (1 - nd2) / 100;
    }

    const gamma = npd1 / (S * sigma * Math.sqrt(T));
    const vega = S * npd1 * Math.sqrt(T) / 100;

    return {
      delta: new Decimal(delta),
      gamma: new Decimal(gamma),
      vega: new Decimal(vega),
      theta: new Decimal(theta),
      rho: new Decimal(rho),
      iv: volatility
    };
  }

  static calculateImpliedVolatility(
    optionPrice: Decimal,
    spotPrice: Decimal,
    strikePrice: Decimal,
    timeToExpiry: number,
    optionType: 'CALL' | 'PUT',
    riskFreeRate: number = this.RISK_FREE_RATE
  ): Decimal {
    const targetPrice = optionPrice.toNumber();
    let sigma = 0.3;
    let iterations = 0;
    const maxIterations = 100;
    const tolerance = 0.0001;

    while (iterations < maxIterations) {
      const price = this.blackScholesPrice(
        spotPrice,
        strikePrice,
        timeToExpiry,
        new Decimal(sigma),
        optionType,
        riskFreeRate
      );

      const diff = price.toNumber() - targetPrice;
      if (Math.abs(diff) < tolerance) {
        return new Decimal(sigma);
      }

      const greeks = this.calculateGreeks(
        spotPrice,
        strikePrice,
        timeToExpiry,
        new Decimal(sigma),
        optionType,
        riskFreeRate
      );

      const vega = greeks.vega.toNumber();
      if (vega === 0) break;

      sigma = sigma - diff / (vega * 100);
      sigma = Math.max(0.01, Math.min(5, sigma));

      iterations++;
    }

    return new Decimal(sigma);
  }

  static blackScholesPrice(
    spotPrice: Decimal,
    strikePrice: Decimal,
    timeToExpiry: number,
    volatility: Decimal,
    optionType: 'CALL' | 'PUT',
    riskFreeRate: number = this.RISK_FREE_RATE
  ): Decimal {
    const S = spotPrice.toNumber();
    const K = strikePrice.toNumber();
    const T = timeToExpiry / this.DAYS_IN_YEAR;
    const sigma = volatility.toNumber();
    const r = riskFreeRate;

    const d1 = (Math.log(S / K) + (r + (sigma ** 2) / 2) * T) / (sigma * Math.sqrt(T));
    const d2 = d1 - sigma * Math.sqrt(T);

    let price: number;
    if (optionType === 'CALL') {
      price = S * this.normalCDF(d1) - K * Math.exp(-r * T) * this.normalCDF(d2);
    } else {
      price = K * Math.exp(-r * T) * this.normalCDF(-d2) - S * this.normalCDF(-d1);
    }

    return new Decimal(Math.max(0, price));
  }

  private static normalCDF(x: number): number {
    const t = 1 / (1 + 0.2316419 * Math.abs(x));
    const d = 0.3989423 * Math.exp(-x * x / 2);
    const prob = d * t * (0.3193815 + t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274))));
    return x > 0 ? 1 - prob : prob;
  }

  private static normalPDF(x: number): number {
    return Math.exp(-x * x / 2) / Math.sqrt(2 * Math.PI);
  }
}
