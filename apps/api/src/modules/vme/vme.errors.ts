import Decimal from 'decimal.js';

export class InsufficientFundsError extends Error {
  constructor(public available: Decimal, public required: Decimal) {
    super(`Insufficient funds. Available: ₹V${available.toFixed(2)}, Required: ₹V${required.toFixed(2)}`);
    this.name = 'InsufficientFundsError';
  }
}

export class InsufficientMarginError extends Error {
  constructor(public available: Decimal, public required: Decimal) {
    super(`Insufficient margin. Available: ₹V${available.toFixed(2)}, Required: ₹V${required.toFixed(2)}`);
    this.name = 'InsufficientMarginError';
  }
}

export class VmeLedgerNotFoundError extends Error {
  constructor(public userId: string) {
    super(`VME ledger not found for user: ${userId}`);
    this.name = 'VmeLedgerNotFoundError';
  }
}

export class AccountFrozenError extends Error {
  constructor(public userId: string, public reason: string) {
    super(`Account frozen for user ${userId}: ${reason}`);
    this.name = 'AccountFrozenError';
  }
}

export class InvalidTransactionError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'InvalidTransactionError';
  }
}
