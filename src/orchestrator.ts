import { PaymentRouter } from "./routing.ts";
import type { PaymentMethodVault } from "./vault.ts";
import type { PaymentProvider, PaymentRequest, PaymentSession, ProviderName } from "./types.ts";

export class PaymentOrchestrator {
  private readonly providers = new Map<ProviderName, PaymentProvider>();

  constructor(
    providers: readonly PaymentProvider[],
    private readonly router: PaymentRouter,
    private readonly vault?: PaymentMethodVault,
  ) {
    for (const provider of providers) this.providers.set(provider.name, provider);
  }

  get availableProviders(): ProviderName[] {
    return [...this.providers.keys()];
  }

  async createSession(request: PaymentRequest, preferred?: ProviderName): Promise<PaymentSession> {
    this.validate(request);
    const providerName = this.router.select({
      request,
      preferred,
      available: this.availableProviders,
    });
    const provider = this.providers.get(providerName)!;
    const storedMethod = request.universalPaymentMethodId
      ? await this.vault?.resolve(request.universalPaymentMethodId, providerName)
      : undefined;
    return provider.createSession(request, storedMethod);
  }

  private validate(request: PaymentRequest): void {
    if (!Number.isSafeInteger(request.money.amount) || request.money.amount <= 0) {
      throw new Error("Money amount must be a positive integer in the currency's minor unit");
    }
    if (!/^[A-Z]{3}$/i.test(request.money.currency)) throw new Error("Currency must be a 3-letter code");
    if (!request.idempotencyKey) throw new Error("An idempotency key is required");
  }
}
