import { createContext, useContext, useMemo, useState, type ReactNode } from "react";
import type { PaymentOrchestrator } from "./orchestrator.ts";
import type { PaymentRequest, PaymentSession, ProviderName } from "./types.ts";

type PaymentContextValue = {
  provider: ProviderName;
  providers: ProviderName[];
  setProvider(provider: ProviderName): void;
  createSession(request: PaymentRequest): Promise<PaymentSession>;
};

const PaymentContext = createContext<PaymentContextValue | undefined>(undefined);

export function PaymentProvider({
  orchestrator,
  initialProvider,
  children,
}: {
  orchestrator: PaymentOrchestrator;
  initialProvider?: ProviderName;
  children: ReactNode;
}) {
  const providers = orchestrator.availableProviders;
  const [provider, setProvider] = useState<ProviderName>(initialProvider ?? providers[0] ?? "stripe");
  const value = useMemo(() => ({
    provider,
    providers,
    setProvider,
    createSession: (request: PaymentRequest) => orchestrator.createSession(request, provider),
  }), [orchestrator, provider, providers.join(",")]);
  return <PaymentContext.Provider value={value}>{children}</PaymentContext.Provider>;
}

export function usePayments(): PaymentContextValue {
  const value = useContext(PaymentContext);
  if (!value) throw new Error("usePayments must be used inside PaymentProvider");
  return value;
}

export function ProviderSwitch({ className }: { className?: string }) {
  const { provider, providers, setProvider } = usePayments();
  return (
    <fieldset className={className} aria-label="Payment processor">
      <legend>Process this payment with</legend>
      {providers.map((name) => (
        <label key={name}>
          <input type="radio" name="payment-provider" value={name} checked={provider === name}
            onChange={() => setProvider(name)} />
          {{ stripe: "Stripe", adyen: "Adyen", paymentus: "Paymentus", worldpay: "Worldpay" }[name]}
        </label>
      ))}
    </fieldset>
  );
}
