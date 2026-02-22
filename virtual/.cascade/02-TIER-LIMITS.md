# User Tier Limits & Features

## Tier Structure

### FREE Tier
- **Starting Balance**: ₹V 5,00,000
- **Segments**: EQUITY_CASH only
- **F&O Trading**: Not allowed
- **Max Order Value**: ₹V 5,00,000
- **Price Alerts**: 10 max
- **Account Reset**: Once every 30 days
- **Competitions**: Can participate only

### STANDARD Tier
- **Starting Balance**: ₹V 20,00,000
- **Segments**: EQUITY_CASH + EQUITY_FNO
- **F&O Lot Limit**: 1 lot per order
- **Max Order Value**: ₹V 50,00,000
- **Price Alerts**: 50 max
- **Account Reset**: Once every 7 days
- **Competitions**: Can participate only

### PRO Tier
- **Starting Balance**: ₹V 1,00,00,000
- **Segments**: All (EQUITY_CASH, EQUITY_FNO, CURRENCY)
- **F&O Lot Limit**: 10 lots per order
- **Max Order Value**: ₹V 5,00,00,000
- **Price Alerts**: 200 max
- **Account Reset**: Anytime
- **Competitions**: Can create and participate
- **Export**: CSV export enabled

### INSTITUTION Tier
- **Starting Balance**: Custom
- **All PRO features**
- **Competitions**: Can create private competitions
- **API Access**: Available
- **Custom Limits**: Configurable

## Segment Permissions

### EQUITY_CASH
- CNC (Cash & Carry) orders
- MIS (Margin Intraday Square-off) orders
- All tiers have access

### EQUITY_FNO
- Futures trading
- Options trading (buying & writing)
- NRML (Normal) and MIS products
- STANDARD tier and above

### CURRENCY
- Currency derivatives
- PRO tier and above only
- Currently disabled by default

## Leverage Limits

### MIS Leverage (Intraday)
- **Large Cap**: 5x
- **Mid Cap**: 3x
- **Small Cap**: 2x

### F&O Margin
- **NRML**: Full SPAN + Exposure margin
- **MIS**: 50% of NRML margin
