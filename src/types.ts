export type ProviderName = "stripe" | "adyen" | "paymentus" | "worldpay";

export type Money = Readonly<{ amount: number; currency: string }>;

export type Customer = Readonly<{
  id: string;
  email?: string;
  country?: string;
}>;

export type PaymentRequest = Readonly<{
  idempotencyKey: string;
  orderId: string;
  money: Money;
  customer: Customer;
  returnUrl: string;
  universalPaymentMethodId?: string;
  metadata?: Record<string, string>;
}>;

export type PaymentSession = Readonly<{
  provider: ProviderName;
  sessionId: string;
  clientSecret?: string;
  clientData?: Record<string, unknown>;
}>;

export type PaymentStatus =
  | "requires_action"
  | "authorised"
  | "refunded"
  | "refused"
  | "pending"
  | "cancelled"
  | "error";

export type PaymentResult = Readonly<{
  provider: ProviderName;
  providerPaymentId: string;
  status: PaymentStatus;
  message?: string;
}>;

export type StoredPaymentMethod = Readonly<{
  provider: ProviderName;
  providerReference: string;
  customerReference: string;
  brand?: string;
  last4?: string;
  expires?: string;
}>;

export interface PaymentProvider {
  readonly name: ProviderName;
  createSession(request: PaymentRequest, storedMethod?: StoredPaymentMethod): Promise<PaymentSession>;
  getPayment(providerPaymentId: string): Promise<PaymentResult>;
  refund(providerPaymentId: string, money?: Money): Promise<PaymentResult>;
}
