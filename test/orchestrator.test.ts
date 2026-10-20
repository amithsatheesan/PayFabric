import assert from "node:assert/strict";
import test from "node:test";
import { PaymentOrchestrator, PaymentRouter, PaymentusProvider, WorldpayProvider, routeCountry } from "../src/index.ts";
import type { PaymentProvider, PaymentRequest } from "../src/index.ts";

const request: PaymentRequest = {
  idempotencyKey: "checkout-1", orderId: "order-1",
  money: { amount: 2499, currency: "EUR" },
  customer: { id: "customer-1", country: "NL" },
  returnUrl: "https://merchant.example/complete",
};

const fake = (name: "stripe" | "adyen" | "paymentus" | "worldpay"): PaymentProvider => ({
  name,
  async createSession() { return { provider: name, sessionId: `${name}-session` }; },
  async getPayment(id) { return { provider: name, providerPaymentId: id, status: "authorised" }; },
  async refund(id) { return { provider: name, providerPaymentId: id, status: "pending" }; },
});

test("routes by algorithm", async () => {
  const payments = new PaymentOrchestrator(
    [fake("stripe"), fake("adyen")],
    new PaymentRouter([routeCountry("adyen", ["NL"])]),
  );
  assert.equal((await payments.createSession(request)).provider, "adyen");
});

test("manual preference overrides algorithm", async () => {
  const payments = new PaymentOrchestrator(
    [fake("stripe"), fake("adyen")],
    new PaymentRouter([routeCountry("adyen", ["NL"])]),
  );
  assert.equal((await payments.createSession(request, "stripe")).provider, "stripe");
});

test("rejects non-minor-unit amounts", async () => {
  const payments = new PaymentOrchestrator([fake("stripe")], new PaymentRouter());
  await assert.rejects(() => payments.createSession({ ...request, money: { amount: 2.5, currency: "USD" } }));
});

test("supports a manual Paymentus selection", async () => {
  const payments = new PaymentOrchestrator(
    [fake("stripe"), fake("adyen"), fake("paymentus")],
    new PaymentRouter([], "stripe"),
  );
  assert.equal((await payments.createSession(request, "paymentus")).provider, "paymentus");
});

test("Paymentus adapter passes normalized checkout data and maps status", async () => {
  let captured: Record<string, unknown> | undefined;
  const provider = new PaymentusProvider({
    async createPaymentSession(input) {
      captured = input;
      return { id: "pus-session-1", redirectUrl: "https://payments.example/hosted" };
    },
    async getPayment(id) { return { id, status: "APPROVED" }; },
    async refundPayment(id) { return { id: `refund-${id}`, status: "PENDING" }; },
  }, { accountReference: "merchant-account-1" });

  const session = await provider.createSession(request);
  assert.equal(session.provider, "paymentus");
  assert.equal(session.clientData?.redirectUrl, "https://payments.example/hosted");
  assert.equal(captured?.reference, request.orderId);
  assert.equal(captured?.accountReference, "merchant-account-1");
  assert.equal((await provider.getPayment("payment-1")).status, "authorised");
});

test("supports a manual Worldpay selection", async () => {
  const payments = new PaymentOrchestrator(
    [fake("stripe"), fake("adyen"), fake("paymentus"), fake("worldpay")],
    new PaymentRouter([], "stripe"),
  );
  assert.equal((await payments.createSession(request, "worldpay")).provider, "worldpay");
});

test("Worldpay adapter creates a hosted session and maps outcomes", async () => {
  let captured: Record<string, unknown> | undefined;
  const provider = new WorldpayProvider({
    async createHostedPaymentPage(input) {
      captured = input;
      return { id: "wp-session-1", redirectUrl: "https://payments.worldpay.example/session" };
    },
    async getPayment(id) { return { id, status: "authorized" }; },
    async refundPayment(id) { return { id: `refund-${id}`, status: "sentForRefund" }; },
  }, { entityReference: "worldpay-entity-1" });

  const session = await provider.createSession(request);
  assert.equal(session.provider, "worldpay");
  assert.equal(session.clientData?.redirectUrl, "https://payments.worldpay.example/session");
  assert.equal(captured?.transactionReference, request.orderId);
  assert.equal(captured?.entityReference, "worldpay-entity-1");
  assert.equal((await provider.getPayment("payment-1")).status, "authorised");
  assert.equal((await provider.refund("payment-1")).status, "pending");
});
