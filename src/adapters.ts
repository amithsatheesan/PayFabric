import type {
  Money,
  PaymentProvider,
  PaymentRequest,
  PaymentResult,
  PaymentSession,
  StoredPaymentMethod,
} from "./types.ts";

export type StripeGateway = {
  createPaymentIntent(input: Record<string, unknown>, idempotencyKey: string): Promise<{ id: string; client_secret: string | null }>;
  retrievePaymentIntent(id: string): Promise<{ id: string; status: string }>;
  createRefund(input: Record<string, unknown>): Promise<{ id: string; status?: string | null }>;
};

export class StripeProvider implements PaymentProvider {
  readonly name = "stripe" as const;
  constructor(private readonly api: StripeGateway) {}

  async createSession(request: PaymentRequest, stored?: StoredPaymentMethod): Promise<PaymentSession> {
    const intent = await this.api.createPaymentIntent({
      amount: request.money.amount,
      currency: request.money.currency.toLowerCase(),
      customer: request.customer.id,
      payment_method: stored?.providerReference,
      metadata: { orderId: request.orderId, ...request.metadata },
      automatic_payment_methods: { enabled: true },
    }, request.idempotencyKey);
    return { provider: this.name, sessionId: intent.id, clientSecret: intent.client_secret ?? undefined };
  }

  async getPayment(id: string): Promise<PaymentResult> {
    const result = await this.api.retrievePaymentIntent(id);
    return { provider: this.name, providerPaymentId: result.id, status: mapStripeStatus(result.status) };
  }

  async refund(id: string, money?: Money): Promise<PaymentResult> {
    const result = await this.api.createRefund({ payment_intent: id, amount: money?.amount });
    return { provider: this.name, providerPaymentId: result.id, status: result.status === "failed" ? "error" : "pending" };
  }
}

export type AdyenGateway = {
  createSession(input: Record<string, unknown>, idempotencyKey: string): Promise<{ id: string; sessionData: string }>;
  getPayment(id: string): Promise<{ id: string; resultCode: string }>;
  refundPayment(id: string, input: Record<string, unknown>, idempotencyKey: string): Promise<{ pspReference: string; status?: string }>;
};

export class AdyenProvider implements PaymentProvider {
  readonly name = "adyen" as const;
  constructor(private readonly api: AdyenGateway, private readonly merchantAccount: string) {}

  async createSession(request: PaymentRequest, stored?: StoredPaymentMethod): Promise<PaymentSession> {
    const session = await this.api.createSession({
      amount: { value: request.money.amount, currency: request.money.currency.toUpperCase() },
      reference: request.orderId,
      returnUrl: request.returnUrl,
      merchantAccount: this.merchantAccount,
      shopperReference: request.customer.id,
      shopperEmail: request.customer.email,
      storedPaymentMethodId: stored?.providerReference,
      metadata: request.metadata,
    }, request.idempotencyKey);
    return { provider: this.name, sessionId: session.id, clientData: { sessionData: session.sessionData } };
  }

  async getPayment(id: string): Promise<PaymentResult> {
    const result = await this.api.getPayment(id);
    return { provider: this.name, providerPaymentId: result.id, status: mapAdyenStatus(result.resultCode) };
  }

  async refund(id: string, money?: Money): Promise<PaymentResult> {
    const result = await this.api.refundPayment(id, money ? { amount: { value: money.amount, currency: money.currency } } : {}, crypto.randomUUID());
    return { provider: this.name, providerPaymentId: result.pspReference, status: "pending" };
  }
}

/**
 * Normalized boundary for a merchant's contracted Paymentus API/SDK client.
 * Paymentus deployments can be hosted, API-driven, or hybrid, so the consuming
 * application maps its assigned Paymentus contract to these operations.
 */
export type PaymentusGateway = {
  createPaymentSession(
    input: {
      amount: Money;
      reference: string;
      customerReference: string;
      customerEmail?: string;
      returnUrl: string;
      accountReference: string;
      storedPaymentMethodReference?: string;
      metadata?: Record<string, string>;
    },
    idempotencyKey: string,
  ): Promise<{
    id: string;
    status?: string;
    redirectUrl?: string;
    sessionToken?: string;
    clientData?: Record<string, unknown>;
  }>;
  getPayment(id: string): Promise<{ id: string; status: string; message?: string }>;
  refundPayment(
    id: string,
    input: { amount?: Money; reference: string },
    idempotencyKey: string,
  ): Promise<{ id: string; status: string; message?: string }>;
};

export type PaymentusProviderOptions = Readonly<{
  accountReference: string;
  mapStatus?: (status: string) => PaymentResult["status"];
}>;

export class PaymentusProvider implements PaymentProvider {
  readonly name = "paymentus" as const;

  constructor(
    private readonly api: PaymentusGateway,
    private readonly options: PaymentusProviderOptions,
  ) {
    if (!options.accountReference) throw new Error("Paymentus accountReference is required");
  }

  async createSession(request: PaymentRequest, stored?: StoredPaymentMethod): Promise<PaymentSession> {
    const session = await this.api.createPaymentSession({
      amount: {
        amount: request.money.amount,
        currency: request.money.currency.toUpperCase(),
      },
      reference: request.orderId,
      customerReference: request.customer.id,
      customerEmail: request.customer.email,
      returnUrl: request.returnUrl,
      accountReference: this.options.accountReference,
      storedPaymentMethodReference: stored?.providerReference,
      metadata: request.metadata,
    }, request.idempotencyKey);

    return {
      provider: this.name,
      sessionId: session.id,
      clientData: {
        ...session.clientData,
        redirectUrl: session.redirectUrl,
        sessionToken: session.sessionToken,
      },
    };
  }

  async getPayment(id: string): Promise<PaymentResult> {
    const result = await this.api.getPayment(id);
    return {
      provider: this.name,
      providerPaymentId: result.id,
      status: this.mapStatus(result.status),
      message: result.message,
    };
  }

  async refund(id: string, money?: Money): Promise<PaymentResult> {
    const result = await this.api.refundPayment(
      id,
      { amount: money, reference: `refund:${id}` },
      crypto.randomUUID(),
    );
    return {
      provider: this.name,
      providerPaymentId: result.id,
      status: this.mapStatus(result.status),
      message: result.message,
    };
  }

  private mapStatus(status: string): PaymentResult["status"] {
    return this.options.mapStatus?.(status) ?? mapPaymentusStatus(status);
  }
}

/** Normalized boundary for Access Worldpay Hosted Payment Pages and payment management APIs. */
export type WorldpayGateway = {
  createHostedPaymentPage(
    input: {
      amount: Money;
      transactionReference: string;
      customerReference: string;
      customerEmail?: string;
      returnUrl: string;
      entityReference: string;
      storedPaymentMethodReference?: string;
      metadata?: Record<string, string>;
    },
    idempotencyKey: string,
  ): Promise<{
    id: string;
    redirectUrl: string;
    status?: string;
    clientData?: Record<string, unknown>;
  }>;
  getPayment(id: string): Promise<{ id: string; status: string; message?: string }>;
  refundPayment(
    id: string,
    input: { amount?: Money; reference: string },
    idempotencyKey: string,
  ): Promise<{ id: string; status: string; message?: string }>;
};

export type WorldpayProviderOptions = Readonly<{
  entityReference: string;
  mapStatus?: (status: string) => PaymentResult["status"];
}>;

export class WorldpayProvider implements PaymentProvider {
  readonly name = "worldpay" as const;

  constructor(
    private readonly api: WorldpayGateway,
    private readonly options: WorldpayProviderOptions,
  ) {
    if (!options.entityReference) throw new Error("Worldpay entityReference is required");
  }

  async createSession(request: PaymentRequest, stored?: StoredPaymentMethod): Promise<PaymentSession> {
    const session = await this.api.createHostedPaymentPage({
      amount: {
        amount: request.money.amount,
        currency: request.money.currency.toUpperCase(),
      },
      transactionReference: request.orderId,
      customerReference: request.customer.id,
      customerEmail: request.customer.email,
      returnUrl: request.returnUrl,
      entityReference: this.options.entityReference,
      storedPaymentMethodReference: stored?.providerReference,
      metadata: request.metadata,
    }, request.idempotencyKey);

    return {
      provider: this.name,
      sessionId: session.id,
      clientData: { ...session.clientData, redirectUrl: session.redirectUrl },
    };
  }

  async getPayment(id: string): Promise<PaymentResult> {
    const result = await this.api.getPayment(id);
    return {
      provider: this.name,
      providerPaymentId: result.id,
      status: this.mapStatus(result.status),
      message: result.message,
    };
  }

  async refund(id: string, money?: Money): Promise<PaymentResult> {
    const result = await this.api.refundPayment(
      id,
      { amount: money, reference: `refund:${id}` },
      crypto.randomUUID(),
    );
    return {
      provider: this.name,
      providerPaymentId: result.id,
      status: this.mapStatus(result.status),
      message: result.message,
    };
  }

  private mapStatus(status: string): PaymentResult["status"] {
    return this.options.mapStatus?.(status) ?? mapWorldpayStatus(status);
  }
}

const mapStripeStatus = (status: string): PaymentResult["status"] => ({
  succeeded: "authorised", processing: "pending", canceled: "cancelled",
  requires_action: "requires_action", requires_payment_method: "refused",
} as const)[status] ?? "pending";

const mapAdyenStatus = (status: string): PaymentResult["status"] => ({
  Authorised: "authorised", Refused: "refused", Cancelled: "cancelled",
  Pending: "pending", Received: "pending", RedirectShopper: "requires_action",
  IdentifyShopper: "requires_action", ChallengeShopper: "requires_action",
} as const)[status] ?? "pending";

const mapPaymentusStatus = (status: string): PaymentResult["status"] => ({
  approved: "authorised", authorised: "authorised", authorized: "authorised",
  completed: "authorised", success: "authorised", succeeded: "authorised",
  declined: "refused", refused: "refused", failed: "error", error: "error",
  cancelled: "cancelled", canceled: "cancelled",
  action_required: "requires_action", requires_action: "requires_action",
  created: "pending", pending: "pending", processing: "pending", submitted: "pending",
} as const)[status.trim().toLowerCase()] ?? "pending";

const mapWorldpayStatus = (status: string): PaymentResult["status"] => ({
  authorized: "authorised", authorised: "authorised", settled: "authorised",
  sentforsettlement: "pending", sentforrefund: "pending", sentforcancellation: "pending",
  refunded: "authorised", refused: "refused", fraudhighrisk: "refused",
  "3dsdevicedatarequired": "requires_action", "3dschallenged": "requires_action",
  "3dsauthenticationfailed": "refused", "3dsunavailable": "refused",
  cancelled: "cancelled", canceled: "cancelled", error: "error", failed: "error",
} as const)[status.replace(/[\s_-]/g, "").toLowerCase()] ?? "pending";
