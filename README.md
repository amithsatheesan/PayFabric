# Payment Orchestrator

A small, provider-neutral TypeScript package for Stripe, Adyen, Paymentus, and Access Worldpay. It supports manual provider selection, algorithmic routing, provider-specific checkout sessions, refunds, and a merchant-owned payment-method alias.

## Important: what “universal token” means

Stripe payment method IDs, Adyen stored payment method IDs, Paymentus references, and Worldpay tokens are not portable. `upm_...` is therefore an opaque ID owned by your application; the vault maps it to **separate provider tokens** created with each provider's hosted UI. It never contains a PAN, CVC, API key, or raw provider token.

```
upm_customer_card_1
  -> Stripe: pm_...
  -> Adyen:  storedPaymentMethodId ...
  -> Paymentus: contracted stored-method reference ...
  -> Worldpay: Worldpay token ...
```

A customer must consent to saving a payment method, and each provider reference must be created through that provider. Use a database with encryption/KMS and strict tenant/customer checks in production; `MemoryPaymentMethodVault` is for development only.

## Install and build

```bash
npm install
npm run check
npm test
npm run build
```

## Server usage

Wrap the official/contracted clients so they satisfy `StripeGateway`, `AdyenGateway`, `PaymentusGateway`, and `WorldpayGateway`, then compose the package:

```ts
import {
  AdyenProvider, MemoryPaymentMethodVault, PaymentOrchestrator,
  PaymentRouter, PaymentusProvider, routeCountry, routeCurrency, StripeProvider,
  WorldpayProvider,
} from "@acme/payment-orchestrator";

const payments = new PaymentOrchestrator(
  [
    new StripeProvider(stripeGateway),
    new AdyenProvider(adyenGateway, process.env.ADYEN_MERCHANT_ACCOUNT!),
    new PaymentusProvider(paymentusGateway, {
      accountReference: process.env.PAYMENTUS_ACCOUNT_REFERENCE!,
    }),
    new WorldpayProvider(worldpayGateway, {
      entityReference: process.env.WORLDPAY_ENTITY_REFERENCE!,
    }),
  ],
  new PaymentRouter([
    routeCountry("adyen", ["NL", "DE", "BE"]),
    routeCurrency("stripe", ["USD", "CAD"]),
    routeCountry("paymentus", ["US"]),
    routeCurrency("worldpay", ["GBP"]),
  ], "stripe"),
  new MemoryPaymentMethodVault(),
);

const session = await payments.createSession({
  idempotencyKey: "checkout:order_123:v1",
  orderId: "order_123",
  money: { amount: 2499, currency: "EUR" }, // minor units
  customer: { id: "customer_42", email: "buyer@example.com", country: "NL" },
  returnUrl: "https://shop.example/payments/complete",
});
```

Do this on the server. Never expose provider credentials or session secrets in a browser bundle. Persist `orderId -> provider + providerPaymentId`, use idempotency keys, and verify provider callbacks/webhooks before changing order state.

### Paymentus gateway boundary

Paymentus supports hosted, SDK/API, and hybrid deployments, and detailed merchant contracts can vary. Implement `PaymentusGateway` as a thin wrapper around the endpoints and credentials assigned to your organization:

```ts
const paymentusGateway: PaymentusGateway = {
  createPaymentSession: (input, idempotencyKey) => contractedClient.createSession(input, idempotencyKey),
  getPayment: (id) => contractedClient.getPayment(id),
  refundPayment: (id, input, idempotencyKey) => contractedClient.refund(id, input, idempotencyKey),
};
```

The gateway returns opaque `redirectUrl`, `sessionToken`, and/or `clientData` values for your assigned Paymentus hosted or embedded experience. Map the package's normalized fields to the exact names in your Paymentus implementation guide. If your deployment uses different status strings, pass a `mapStatus` function in `PaymentusProviderOptions`.

### Worldpay gateway boundary

`WorldpayProvider` targets Access Worldpay Hosted Payment Pages. Implement `WorldpayGateway` as a thin wrapper around your Access Worldpay credentials and APIs:

```ts
const worldpayGateway: WorldpayGateway = {
  createHostedPaymentPage: (input, idempotencyKey) => worldpayClient.createHppSession(input, idempotencyKey),
  getPayment: (id) => worldpayClient.queryPayment(id),
  refundPayment: (id, input, idempotencyKey) => worldpayClient.refund(id, input, idempotencyKey),
};
```

Return the Hosted Payment Pages URL as `redirectUrl`. The browser can redirect to it or use Worldpay's supported iframe/lightbox integration. The gateway should retain or recover Worldpay hypermedia action links for queries and refunds rather than constructing management URLs. If your Worldpay outcomes differ, pass a `mapStatus` function in `WorldpayProviderOptions`.

## React provider switch

```tsx
import { PaymentProvider, ProviderSwitch, usePayments } from "@acme/payment-orchestrator/react";

function CheckoutButton({ request }) {
  const { createSession } = usePayments();
  return <button onClick={() => createSession(request)}>Continue securely</button>;
}

export function Checkout({ orchestrator, request }) {
  return (
    <PaymentProvider orchestrator={orchestrator}>
      <ProviderSwitch />
      <CheckoutButton request={request} />
    </PaymentProvider>
  );
}
```

In a real browser app, `createSession` should call your own backend endpoint. Mount Stripe Payment Element for `stripe`, Adyen Web Drop-in for `adyen`, the contracted Paymentus experience for `paymentus`, or redirect/embed Worldpay Hosted Payment Pages for `worldpay`. Let the provider-hosted component collect payment details.

## Production checklist

- Replace the memory vault with an encrypted, tenant-aware database implementation.
- Authenticate checkout endpoints and derive customer/order IDs server-side.
- Verify Stripe, Adyen, Paymentus, and Worldpay callbacks/webhooks using each provider's verification mechanism; make handlers idempotent.
- Enforce allowed currencies, minimum/maximum values, refund limits, and order ownership.
- Do not log client secrets, session data, provider tokens, or personal information.
- Configure retry/circuit-breaker rules only for safe/idempotent operations.
- Complete PCI DSS scoping and provider-specific compliance review.
