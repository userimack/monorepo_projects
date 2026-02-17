# Charge Calculation Rates

**All rates are exact as per Indian regulations. Never modify these.**

## Equity CNC (Cash & Carry)

### Buy Side
- **Brokerage**: ₹0 (zero brokerage)
- **STT**: 0.1% (0.001) on turnover
- **Exchange Charge**: 
  - NSE: 0.00297% (0.0000297)
  - BSE: 0.00375% (0.0000375)
- **GST**: 18% on (brokerage + exchange charge)
- **SEBI Charge**: 0.0001% (0.000001) on turnover
- **Stamp Duty**: 0.015% (0.00015) on turnover

### Sell Side
- **Brokerage**: ₹0
- **STT**: 0.1% (0.001) on turnover
- **Exchange Charge**: Same as buy
- **GST**: 18% on exchange charge only
- **SEBI Charge**: 0.0001% on turnover
- **Stamp Duty**: ₹0

## Equity MIS (Intraday)

### Buy Side
- **Brokerage**: ₹20 or 0.03% (whichever is lower)
- **STT**: ₹0 (no STT on buy)
- **Exchange Charge**: Same as CNC
- **GST**: 18% on (brokerage + exchange charge)
- **SEBI Charge**: 0.0001% on turnover
- **Stamp Duty**: 0.003% (0.00003) on turnover

### Sell Side
- **Brokerage**: ₹20 or 0.03% (whichever is lower)
- **STT**: 0.025% (0.00025) on turnover
- **Exchange Charge**: Same as buy
- **GST**: 18% on (brokerage + exchange charge)
- **SEBI Charge**: 0.0001% on turnover
- **Stamp Duty**: ₹0

## Futures

### Buy Side
- **Brokerage**: ₹20 flat
- **STT**: ₹0 (no STT on buy)
- **Exchange Charge**: 0.0019% (0.000019) on turnover
- **GST**: 18% on (brokerage + exchange charge)
- **SEBI Charge**: 0.0001% on turnover
- **Stamp Duty**: 0.002% (0.00002) on turnover

### Sell Side
- **Brokerage**: ₹20 flat
- **STT**: 0.02% (0.0002) on turnover
- **Exchange Charge**: 0.0019% on turnover
- **GST**: 18% on (brokerage + exchange charge)
- **SEBI Charge**: 0.0001% on turnover
- **Stamp Duty**: ₹0

## Options

### Buy (Long)
- **Brokerage**: ₹20 flat
- **STT**: ₹0 (no STT on option buy)
- **Exchange Charge**: 0.053% (0.00053) on premium
- **GST**: 18% on (brokerage + exchange charge)
- **SEBI Charge**: 0.0001% on premium
- **Stamp Duty**: 0.003% (0.00003) on premium

### Sell (Write)
- **Brokerage**: ₹20 flat
- **STT**: 0.05% (0.0005) on premium
- **Exchange Charge**: 0.053% on premium
- **GST**: 18% on (brokerage + exchange charge)
- **SEBI Charge**: 0.0001% on premium
- **Stamp Duty**: ₹0

### ITM Exercise/Assignment (CRITICAL)
- **STT on Exercise**: 0.125% (0.00125) on **contract value** (strike × lot size × lots)
- **NOT on premium** — this is on the intrinsic value settlement
- Example: NIFTY 22000 CE, 1 lot (50 qty) exercised
  - STT = 22000 × 50 × 0.00125 = ₹1,375

## Test Cases for Verification

### Test A: CNC Buy
- 100 shares @ ₹2,800 = ₹2,80,000 turnover
- Expected total charges: ₹332.09

### Test B: ITM Option Exercise
- NIFTY 22000 CE, 1 lot (50), closes at 22500
- Intrinsic: ₹25,000
- STT: ₹1,375
- Net credit: ₹23,625

### Test C: Futures Buy
- 1 lot NIFTY @ 22000 (lot size 50) = ₹11,00,000 turnover
- Expected total charges: ₹71.36
