import { PrismaClient, UserTier, TradingExperience, RiskProfile, Exchange, ContractType } from '@prisma/client';
import bcrypt from 'bcrypt';
import Decimal from 'decimal.js';
const prisma = new PrismaClient();
async function main() {
    console.log('🌱 Starting database seed...');
    const testUsers = [
        {
            email: 'free@test.com',
            displayName: 'Free User',
            tier: UserTier.FREE,
            startingBalance: new Decimal(500000),
            segmentsEnabled: ['EQUITY_CASH']
        },
        {
            email: 'standard@test.com',
            displayName: 'Standard User',
            tier: UserTier.STANDARD,
            startingBalance: new Decimal(2000000),
            segmentsEnabled: ['EQUITY_CASH', 'EQUITY_FNO']
        },
        {
            email: 'pro@test.com',
            displayName: 'Pro User',
            tier: UserTier.PRO,
            startingBalance: new Decimal(10000000),
            segmentsEnabled: ['EQUITY_CASH', 'EQUITY_FNO', 'CURRENCY']
        },
        {
            email: 'institution@test.com',
            displayName: 'Institution User',
            tier: UserTier.INSTITUTION,
            startingBalance: new Decimal(50000000),
            segmentsEnabled: ['EQUITY_CASH', 'EQUITY_FNO', 'CURRENCY']
        },
        {
            email: 'demo@test.com',
            displayName: 'Demo User',
            tier: UserTier.STANDARD,
            startingBalance: new Decimal(1000000),
            segmentsEnabled: ['EQUITY_CASH', 'EQUITY_FNO']
        }
    ];
    const passwordHash = await bcrypt.hash('Test@1234', 10);
    for (const userData of testUsers) {
        const user = await prisma.user.upsert({
            where: { email: userData.email },
            update: {},
            create: {
                email: userData.email,
                passwordHash,
                displayName: userData.displayName,
                tier: userData.tier,
                tradingExperience: TradingExperience.INTERMEDIATE,
                riskProfile: RiskProfile.MODERATE,
                segmentsEnabled: userData.segmentsEnabled,
                preferredExchange: Exchange.NSE,
                emailVerified: true,
                isActive: true,
                vmeLedger: {
                    create: {
                        availableCash: userData.startingBalance,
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
        console.log(`✅ Created user: ${user.email} (${user.tier})`);
    }
    const today = new Date();
    const currentWeekExpiry = getNextThursday(today);
    const nextWeekExpiry = getNextThursday(new Date(currentWeekExpiry.getTime() + 7 * 24 * 60 * 60 * 1000));
    const niftyStrikes = [21000, 21500, 22000, 22500, 23000, 23500, 24000];
    const bankNiftyStrikes = [45000, 46000, 47000, 48000, 49000, 50000, 51000];
    for (const expiry of [currentWeekExpiry, nextWeekExpiry]) {
        const expiryStr = expiry.toISOString().split('T')[0].replace(/-/g, '').slice(2);
        const niftyFuture = await prisma.fnoContract.findFirst({
            where: {
                symbol: `NIFTY${expiryStr}FUT`,
                expiryDate: expiry,
                contractType: ContractType.FUTURE
            }
        });
        if (!niftyFuture) {
            await prisma.fnoContract.create({
                data: {
                    symbol: `NIFTY${expiryStr}FUT`,
                    exchange: Exchange.NSE,
                    contractType: ContractType.FUTURE,
                    underlyingSymbol: 'NIFTY',
                    expiryDate: expiry,
                    strikePrice: null,
                    lotSize: 50,
                    tickSize: new Decimal(0.05),
                    isActive: true
                }
            });
        }
        for (const strike of niftyStrikes) {
            await prisma.fnoContract.upsert({
                where: {
                    symbol_expiryDate_strikePrice_contractType: {
                        symbol: `NIFTY${expiryStr}${strike}CE`,
                        expiryDate: expiry,
                        strikePrice: new Decimal(strike),
                        contractType: ContractType.CALL
                    }
                },
                update: {},
                create: {
                    symbol: `NIFTY${expiryStr}${strike}CE`,
                    exchange: Exchange.NSE,
                    contractType: ContractType.CALL,
                    underlyingSymbol: 'NIFTY',
                    expiryDate: expiry,
                    strikePrice: new Decimal(strike),
                    lotSize: 50,
                    tickSize: new Decimal(0.05),
                    isActive: true
                }
            });
            await prisma.fnoContract.upsert({
                where: {
                    symbol_expiryDate_strikePrice_contractType: {
                        symbol: `NIFTY${expiryStr}${strike}PE`,
                        expiryDate: expiry,
                        strikePrice: new Decimal(strike),
                        contractType: ContractType.PUT
                    }
                },
                update: {},
                create: {
                    symbol: `NIFTY${expiryStr}${strike}PE`,
                    exchange: Exchange.NSE,
                    contractType: ContractType.PUT,
                    underlyingSymbol: 'NIFTY',
                    expiryDate: expiry,
                    strikePrice: new Decimal(strike),
                    lotSize: 50,
                    tickSize: new Decimal(0.05),
                    isActive: true
                }
            });
        }
        const bankNiftyFuture = await prisma.fnoContract.findFirst({
            where: {
                symbol: `BANKNIFTY${expiryStr}FUT`,
                expiryDate: expiry,
                contractType: ContractType.FUTURE
            }
        });
        if (!bankNiftyFuture) {
            await prisma.fnoContract.create({
                data: {
                    symbol: `BANKNIFTY${expiryStr}FUT`,
                    exchange: Exchange.NSE,
                    contractType: ContractType.FUTURE,
                    underlyingSymbol: 'BANKNIFTY',
                    expiryDate: expiry,
                    strikePrice: null,
                    lotSize: 25,
                    tickSize: new Decimal(0.05),
                    isActive: true
                }
            });
        }
        for (const strike of bankNiftyStrikes) {
            await prisma.fnoContract.upsert({
                where: {
                    symbol_expiryDate_strikePrice_contractType: {
                        symbol: `BANKNIFTY${expiryStr}${strike}CE`,
                        expiryDate: expiry,
                        strikePrice: new Decimal(strike),
                        contractType: ContractType.CALL
                    }
                },
                update: {},
                create: {
                    symbol: `BANKNIFTY${expiryStr}${strike}CE`,
                    exchange: Exchange.NSE,
                    contractType: ContractType.CALL,
                    underlyingSymbol: 'BANKNIFTY',
                    expiryDate: expiry,
                    strikePrice: new Decimal(strike),
                    lotSize: 25,
                    tickSize: new Decimal(0.05),
                    isActive: true
                }
            });
            await prisma.fnoContract.upsert({
                where: {
                    symbol_expiryDate_strikePrice_contractType: {
                        symbol: `BANKNIFTY${expiryStr}${strike}PE`,
                        expiryDate: expiry,
                        strikePrice: new Decimal(strike),
                        contractType: ContractType.PUT
                    }
                },
                update: {},
                create: {
                    symbol: `BANKNIFTY${expiryStr}${strike}PE`,
                    exchange: Exchange.NSE,
                    contractType: ContractType.PUT,
                    underlyingSymbol: 'BANKNIFTY',
                    expiryDate: expiry,
                    strikePrice: new Decimal(strike),
                    lotSize: 25,
                    tickSize: new Decimal(0.05),
                    isActive: true
                }
            });
        }
        console.log(`✅ Created F&O contracts for expiry: ${expiry.toISOString().split('T')[0]}`);
    }
    const niftyMargin = await prisma.fnoMarginRequirement.findFirst({
        where: {
            symbol: `NIFTY${currentWeekExpiry.toISOString().split('T')[0].replace(/-/g, '').slice(2)}FUT`,
            effectiveDate: today
        }
    });
    if (!niftyMargin) {
        await prisma.fnoMarginRequirement.create({
            data: {
                symbol: `NIFTY${currentWeekExpiry.toISOString().split('T')[0].replace(/-/g, '').slice(2)}FUT`,
                expiryDate: currentWeekExpiry,
                spanMargin: new Decimal(75000),
                exposureMargin: new Decimal(25000),
                effectiveDate: today,
                source: 'NSE_SPAN'
            }
        });
    }
    const bankNiftyMargin = await prisma.fnoMarginRequirement.findFirst({
        where: {
            symbol: `BANKNIFTY${currentWeekExpiry.toISOString().split('T')[0].replace(/-/g, '').slice(2)}FUT`,
            effectiveDate: today
        }
    });
    if (!bankNiftyMargin) {
        await prisma.fnoMarginRequirement.create({
            data: {
                symbol: `BANKNIFTY${currentWeekExpiry.toISOString().split('T')[0].replace(/-/g, '').slice(2)}FUT`,
                expiryDate: currentWeekExpiry,
                spanMargin: new Decimal(95000),
                exposureMargin: new Decimal(35000),
                effectiveDate: today,
                source: 'NSE_SPAN'
            }
        });
    }
    console.log('✅ Created SPAN margin requirements');
    console.log('🎉 Database seed completed successfully!');
}
function getNextThursday(date) {
    const result = new Date(date);
    result.setHours(15, 30, 0, 0);
    const day = result.getDay();
    const daysUntilThursday = (4 - day + 7) % 7;
    if (daysUntilThursday === 0 && date.getHours() >= 15) {
        result.setDate(result.getDate() + 7);
    }
    else {
        result.setDate(result.getDate() + daysUntilThursday);
    }
    return result;
}
main()
    .catch((e) => {
    console.error('❌ Seed failed:', e);
    process.exit(1);
})
    .finally(async () => {
    await prisma.$disconnect();
});
//# sourceMappingURL=seed.js.map