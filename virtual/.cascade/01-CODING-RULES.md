# Absolute Coding Rules

**NEVER break these rules under any circumstances:**

## 1. Virtual Money Engine (VME) Rules
- VME is the **ONLY** module allowed to touch user balances
- No other service may UPDATE `vme_ledger` directly
- All money operations MUST call VME service functions

## 2. Market Data Rules
- All market prices come from **real data feeds**
- NEVER generate, interpolate, or fake prices
- Use mock adapter only for development/testing

## 3. Charge Calculation Rules
- All charges (STT, brokerage, GST, stamp duty) use the **ChargeCalculator service**
- Never hardcode rates inline
- Rates must be exact as per regulations

## 4. Transaction Safety Rules
- Every database write involving money uses `prisma.$transaction()`
- No partial writes allowed
- All financial operations logged to `audit_log` table

## 5. TypeScript Rules
- TypeScript strict mode ON
- No `any` types allowed
- No `ts-ignore` comments

## 6. Validation Rules
- Every API endpoint validates request body with **Zod**
- Input validation is mandatory, not optional

## 7. Audit Rules
- Every financial operation logged to `audit_log` table
- Include: userId, action, module, payload, timestamp

## Code Quality Standards

### Error Handling
- Use custom error classes (e.g., `InsufficientFundsError`)
- Always include meaningful error messages
- Never expose internal errors to clients

### Testing
- Write unit tests for all services
- Mock external dependencies
- Test edge cases and error scenarios

### Documentation
- Add JSDoc comments for public APIs
- Document complex business logic
- Keep README files updated
