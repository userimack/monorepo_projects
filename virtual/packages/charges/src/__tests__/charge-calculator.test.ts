import Decimal from 'decimal.js';
import { ChargeCalculator } from '../charge-calculator.js';

describe('ChargeCalculator', () => {
  describe('Equity CNC', () => {
    it('should calculate CNC buy charges correctly', () => {
      const turnover = new Decimal(280000);
      const result = ChargeCalculator.calculateEquityCNC(turnover, 'BUY', 'NSE');
      
      expect(result.brokerage.toNumber()).toBe(0);
      expect(result.stt.toFixed(2)).toBe('280.00');
      expect(result.exchangeCharge.toFixed(3)).toBe('8.316');
      expect(result.gst.toFixed(3)).toBe('1.497');
      expect(result.sebiCharge.toFixed(2)).toBe('0.28');
      expect(result.stampDuty.toFixed(2)).toBe('42.00');
      expect(result.total.toFixed(2)).toBe('332.09');
    });

    it('should calculate CNC sell charges correctly', () => {
      const turnover = new Decimal(280000);
      const result = ChargeCalculator.calculateEquityCNC(turnover, 'SELL', 'NSE');
      
      expect(result.brokerage.toNumber()).toBe(0);
      expect(result.stt.toFixed(2)).toBe('280.00');
      expect(result.stampDuty.toNumber()).toBe(0);
      expect(result.total.toNumber()).toBeGreaterThan(280);
    });
  });

  describe('Equity MIS', () => {
    it('should calculate MIS charges with flat brokerage', () => {
      const turnover = new Decimal(100000);
      const result = ChargeCalculator.calculateEquityMIS(turnover, 'BUY', 'NSE');
      
      expect(result.brokerage.toNumber()).toBe(20);
    });

    it('should calculate MIS charges with percentage brokerage', () => {
      const turnover = new Decimal(50000);
      const result = ChargeCalculator.calculateEquityMIS(turnover, 'BUY', 'NSE');
      
      expect(result.brokerage.toNumber()).toBe(15);
    });
  });

  describe('Futures', () => {
    it('should calculate futures buy charges correctly', () => {
      const turnover = new Decimal(1100000);
      const result = ChargeCalculator.calculateFutures(turnover, 'BUY');
      
      expect(result.brokerage.toNumber()).toBe(20);
      expect(result.stt.toNumber()).toBe(0);
      expect(result.exchangeCharge.toFixed(2)).toBe('20.90');
      expect(result.gst.toFixed(3)).toBe('7.362');
      expect(result.sebiCharge.toFixed(2)).toBe('1.10');
      expect(result.stampDuty.toFixed(2)).toBe('22.00');
      expect(result.total.toFixed(2)).toBe('71.36');
    });

    it('should calculate futures sell charges with STT', () => {
      const turnover = new Decimal(1100000);
      const result = ChargeCalculator.calculateFutures(turnover, 'SELL');
      
      expect(result.stt.toFixed(2)).toBe('220.00');
      expect(result.stampDuty.toNumber()).toBe(0);
    });
  });

  describe('Options', () => {
    it('should calculate options buy charges correctly', () => {
      const premium = new Decimal(50000);
      const result = ChargeCalculator.calculateOptionsBuy(premium);
      
      expect(result.brokerage.toNumber()).toBe(20);
      expect(result.stt.toNumber()).toBe(0);
      expect(result.exchangeCharge.toFixed(2)).toBe('26.50');
      expect(result.total.toNumber()).toBeGreaterThan(45);
    });

    it('should calculate options sell charges with STT', () => {
      const premium = new Decimal(50000);
      const result = ChargeCalculator.calculateOptionsSell(premium);
      
      expect(result.brokerage.toNumber()).toBe(20);
      expect(result.stt.toFixed(2)).toBe('25.00');
      expect(result.stampDuty.toNumber()).toBe(0);
    });
  });

  describe('ITM Exercise STT', () => {
    it('should calculate ITM exercise STT correctly', () => {
      const strikePrice = new Decimal(22000);
      const lotSize = 50;
      const lots = 1;
      
      const stt = ChargeCalculator.calculateITMExerciseSTT(strikePrice, lotSize, lots);
      
      expect(stt.toFixed(2)).toBe('1375.00');
    });

    it('should calculate ITM exercise STT for multiple lots', () => {
      const strikePrice = new Decimal(22000);
      const lotSize = 50;
      const lots = 2;
      
      const stt = ChargeCalculator.calculateITMExerciseSTT(strikePrice, lotSize, lots);
      
      expect(stt.toFixed(2)).toBe('2750.00');
    });
  });
});
