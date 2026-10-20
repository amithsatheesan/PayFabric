import type { PaymentRequest, ProviderName } from "./types.ts";

export type RoutingContext = Readonly<{
  request: PaymentRequest;
  available: readonly ProviderName[];
  preferred?: ProviderName;
}>;

export type RoutingRule = (context: RoutingContext) => ProviderName | undefined;

export const preferProvider = (provider: ProviderName): RoutingRule =>
  ({ available }) => available.includes(provider) ? provider : undefined;

export const routeCountry = (
  provider: ProviderName,
  countries: readonly string[],
): RoutingRule => ({ request, available }) =>
  request.customer.country && countries.includes(request.customer.country.toUpperCase()) && available.includes(provider)
    ? provider
    : undefined;

export const routeCurrency = (
  provider: ProviderName,
  currencies: readonly string[],
): RoutingRule => ({ request, available }) =>
  currencies.includes(request.money.currency.toUpperCase()) && available.includes(provider)
    ? provider
    : undefined;

export class PaymentRouter {
  constructor(
    private readonly rules: readonly RoutingRule[] = [],
    private readonly fallback: ProviderName = "stripe",
  ) {}

  select(context: RoutingContext): ProviderName {
    if (context.preferred && context.available.includes(context.preferred)) return context.preferred;
    for (const rule of this.rules) {
      const selected = rule(context);
      if (selected) return selected;
    }
    if (context.available.includes(this.fallback)) return this.fallback;
    const first = context.available[0];
    if (!first) throw new Error("No payment provider is available");
    return first;
  }
}
