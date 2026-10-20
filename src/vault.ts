import type { ProviderName, StoredPaymentMethod } from "./types.ts";

export interface PaymentMethodVault {
  create(customerId: string, methods: readonly StoredPaymentMethod[]): Promise<string>;
  resolve(alias: string, provider: ProviderName): Promise<StoredPaymentMethod | undefined>;
  add(alias: string, method: StoredPaymentMethod): Promise<void>;
  remove(alias: string): Promise<void>;
}

/** Development implementation. Use an encrypted database/KMS-backed implementation in production. */
export class MemoryPaymentMethodVault implements PaymentMethodVault {
  private readonly records = new Map<string, Map<ProviderName, StoredPaymentMethod>>();

  async create(customerId: string, methods: readonly StoredPaymentMethod[]): Promise<string> {
    const alias = `upm_${crypto.randomUUID()}`;
    const byProvider = new Map<ProviderName, StoredPaymentMethod>();
    for (const method of methods) {
      if (method.customerReference !== customerId) throw new Error("Payment method customer mismatch");
      byProvider.set(method.provider, method);
    }
    this.records.set(alias, byProvider);
    return alias;
  }

  async resolve(alias: string, provider: ProviderName): Promise<StoredPaymentMethod | undefined> {
    return this.records.get(alias)?.get(provider);
  }

  async add(alias: string, method: StoredPaymentMethod): Promise<void> {
    const record = this.records.get(alias);
    if (!record) throw new Error("Unknown universal payment method");
    record.set(method.provider, method);
  }

  async remove(alias: string): Promise<void> {
    this.records.delete(alias);
  }
}
