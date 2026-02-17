import Decimal from 'decimal.js';

export interface ChargeBreakdown {
  brokerage: Decimal;
  stt: Decimal;
  exchangeCharge: Decimal;
  gst: Decimal;
  sebiCharge: Decimal;
  stampDuty: Decimal;
  total: Decimal;
}

export type Side = 'BUY' | 'SELL';
export type Exchange = 'NSE' | 'BSE';

export class ChargeCalculator {
  static calculateEquityCNC(
    turnover: Decimal,
    side: Side,
    exchange: Exchange
  ): ChargeBreakdown {
    const brokerage = new Decimal(0);
    const stt = turnover.mul(0.001);
    
    const exchangeChargeRate = exchange === 'NSE' ? 0.0000297 : 0.0000375;
    const exchangeCharge = turnover.mul(exchangeChargeRate);
    
    const gstBase = side === 'BUY' 
      ? brokerage.plus(exchangeCharge)
      : exchangeCharge;
    const gst = gstBase.mul(0.18);
    
    const sebiCharge = turnover.mul(0.000001);
    
    const stampDuty = side === 'BUY' 
      ? turnover.mul(0.00015)
      : new Decimal(0);
    
    const total = brokerage
      .plus(stt)
      .plus(exchangeCharge)
      .plus(gst)
      .plus(sebiCharge)
      .plus(stampDuty);
    
    return {
      brokerage,
      stt,
      exchangeCharge,
      gst,
      sebiCharge,
      stampDuty,
      total
    };
  }

  static calculateEquityMIS(
    turnover: Decimal,
    side: Side,
    exchange: Exchange
  ): ChargeBreakdown {
    const brokerageFlat = new Decimal(20);
    const brokeragePercent = turnover.mul(0.0003);
    const brokerage = Decimal.min(brokerageFlat, brokeragePercent);
    
    const stt = side === 'SELL' 
      ? turnover.mul(0.00025)
      : new Decimal(0);
    
    const exchangeChargeRate = exchange === 'NSE' ? 0.0000297 : 0.0000375;
    const exchangeCharge = turnover.mul(exchangeChargeRate);
    
    const gst = brokerage.plus(exchangeCharge).mul(0.18);
    
    const sebiCharge = turnover.mul(0.000001);
    
    const stampDuty = side === 'BUY'
      ? turnover.mul(0.00003)
      : new Decimal(0);
    
    const total = brokerage
      .plus(stt)
      .plus(exchangeCharge)
      .plus(gst)
      .plus(sebiCharge)
      .plus(stampDuty);
    
    return {
      brokerage,
      stt,
      exchangeCharge,
      gst,
      sebiCharge,
      stampDuty,
      total
    };
  }

  static calculateFutures(
    turnover: Decimal,
    side: Side
  ): ChargeBreakdown {
    const brokerage = new Decimal(20);
    
    const stt = side === 'SELL'
      ? turnover.mul(0.0002)
      : new Decimal(0);
    
    const exchangeCharge = turnover.mul(0.000019);
    
    const gst = brokerage.plus(exchangeCharge).mul(0.18);
    
    const sebiCharge = turnover.mul(0.000001);
    
    const stampDuty = side === 'BUY'
      ? turnover.mul(0.00002)
      : new Decimal(0);
    
    const total = brokerage
      .plus(stt)
      .plus(exchangeCharge)
      .plus(gst)
      .plus(sebiCharge)
      .plus(stampDuty);
    
    return {
      brokerage,
      stt,
      exchangeCharge,
      gst,
      sebiCharge,
      stampDuty,
      total
    };
  }

  static calculateOptionsBuy(premium: Decimal): ChargeBreakdown {
    const brokerage = new Decimal(20);
    
    const stt = new Decimal(0);
    
    const exchangeCharge = premium.mul(0.00053);
    
    const gst = brokerage.plus(exchangeCharge).mul(0.18);
    
    const sebiCharge = premium.mul(0.000001);
    
    const stampDuty = premium.mul(0.00003);
    
    const total = brokerage
      .plus(stt)
      .plus(exchangeCharge)
      .plus(gst)
      .plus(sebiCharge)
      .plus(stampDuty);
    
    return {
      brokerage,
      stt,
      exchangeCharge,
      gst,
      sebiCharge,
      stampDuty,
      total
    };
  }

  static calculateOptionsSell(premium: Decimal): ChargeBreakdown {
    const brokerage = new Decimal(20);
    
    const stt = premium.mul(0.0005);
    
    const exchangeCharge = premium.mul(0.00053);
    
    const gst = brokerage.plus(exchangeCharge).mul(0.18);
    
    const sebiCharge = premium.mul(0.000001);
    
    const stampDuty = new Decimal(0);
    
    const total = brokerage
      .plus(stt)
      .plus(exchangeCharge)
      .plus(gst)
      .plus(sebiCharge)
      .plus(stampDuty);
    
    return {
      brokerage,
      stt,
      exchangeCharge,
      gst,
      sebiCharge,
      stampDuty,
      total
    };
  }

  static calculateITMExerciseSTT(
    strikePrice: Decimal,
    lotSize: number,
    lots: number
  ): Decimal {
    return strikePrice.mul(lotSize).mul(lots).mul(0.00125);
  }
}
