# Phase 6: Auth & User Management

**Prerequisites**: Phase 1 complete, JWT library installed

## Objective
Build authentication system with JWT access/refresh tokens and user management.

## Module Location
`apps/api/src/modules/auth/`

## Part 1: Auth Endpoints

### File: `auth.routes.ts` and `auth.service.ts`

#### POST /api/auth/register
**Body**: `{ email, password (min 8 chars, 1 uppercase, 1 number), displayName }`

**Actions**:
1. Check email not already registered
2. Hash password with bcrypt (cost 12)
3. Create User with `tier=FREE`, `segmentsEnabled=['EQUITY_CASH']`
4. Create VmeLedger with `availableCash=500000` (₹V 5 lakhs for FREE tier)
5. Generate `emailVerificationToken` (`crypto.randomBytes(32).toString('hex')`)
6. Set `tokenExpiry = now + 24 hours`
7. Send verification email (queue a BullMQ job, don't await inline)
8. Return: `{ message: 'Verification email sent', userId }`

**Starting balances by tier**:
- FREE: 500000
- STANDARD: 2000000
- PRO: 10000000

#### POST /api/auth/verify-email
**Body**: `{ token }`
- Set `emailVerified=true`, clear token fields

#### POST /api/auth/login
**Body**: `{ email, password }`

**Actions**:
1. Find user, verify password with `bcrypt.compare()`
2. Check `isActive=true` and `isBanned=false`
3. Generate accessToken: JWT with `{ userId, email, tier }` signed with `JWT_SECRET`, exp 15min
4. Generate refreshToken: `crypto.randomBytes(64).toString('hex')`
5. Hash refreshToken with `bcrypt(10)`, store as `refreshTokenHash`, set `refreshTokenExpiry = 30 days`
6. Set cookie: `refreshToken` (httpOnly, secure, sameSite=strict, maxAge=30days)
7. Update `lastLoginAt`
8. Return: `{ accessToken, user: { id, email, displayName, tier, segmentsEnabled } }`

#### POST /api/auth/refresh
- Read `refreshToken` from httpOnly cookie
- Find user where `refreshTokenExpiry > now`
- Verify `bcrypt.compare(cookieToken, storedHash)`
- Rotate: generate new refreshToken, update hash and expiry
- Issue new accessToken
- Return: `{ accessToken }`

#### POST /api/auth/logout
- Clear `refreshTokenHash` and `refreshTokenExpiry` in DB
- Clear cookie
- Return 200

#### GET /api/auth/me (requires auth)
- Return user profile + VmeLedger summary

#### PUT /api/auth/profile (requires auth)
**Updatable fields**: `displayName`, `tradingExperience`, `riskProfile`, `segmentsEnabled`, `preferredExchange`

## Part 2: Middleware

### File: `authenticate.middleware.ts`

```typescript
export async function authenticate(req, res, next) {
  // Read Authorization: Bearer {token} header
  // Verify JWT with JWT_SECRET
  // Attach decoded user to req.user
  // If expired: return 401 { error: 'TOKEN_EXPIRED' }
  // If invalid: return 401 { error: 'INVALID_TOKEN' }
}
```

### File: `auditLog.middleware.ts`

```typescript
export async function auditLog(req, res, next) {
  // For all POST, PUT, PATCH, DELETE requests:
  // After response is sent: write to AuditLog
  // action = `${req.method} ${req.path}`
  // payload = req.body (sanitized — remove password fields)
}
```

## Part 3: Environment Variables

Add to `.env`:
```
JWT_SECRET=<64 char hex string>
JWT_ACCESS_EXPIRY=15m
JWT_REFRESH_EXPIRY=30d
```

## Testing Checklist
- [ ] Registration creates user and VME ledger
- [ ] Email verification works
- [ ] Login returns valid JWT
- [ ] Refresh token rotation works
- [ ] Logout clears tokens
- [ ] Expired JWT returns TOKEN_EXPIRED
- [ ] Invalid JWT returns INVALID_TOKEN
- [ ] Protected routes require authentication
- [ ] Audit log captures all mutations
