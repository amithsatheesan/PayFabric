from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Payment_Orchestrator_Integration_Guide.docx"

BLUE = "215B78"
DARK = "17324D"
LIGHT = "E8F1F5"
PALE = "F4F7F9"
GRAY = "5E6B73"
WHITE = "FFFFFF"
GREEN = "176B4D"
GOLD = "8A6500"

def set_font(run, name="Aptos", size=11, bold=False, color="222222", italic=False):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), name)
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), name)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor.from_string(color)
    return run

def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)

def set_cell_margins(cell, top=100, start=120, bottom=100, end=120):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for edge, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{edge}"))
        if node is None:
            node = OxmlElement(f"w:{edge}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value)); node.set(qn("w:type"), "dxa")

def set_table_geometry(table, widths):
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_pr = table._tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    tbl_w.set(qn("w:w"), str(sum(widths))); tbl_w.set(qn("w:type"), "dxa")
    tbl_ind = OxmlElement("w:tblInd"); tbl_ind.set(qn("w:w"), "120"); tbl_ind.set(qn("w:type"), "dxa")
    tbl_pr.append(tbl_ind)
    grid = table._tbl.tblGrid
    for child in list(grid): grid.remove(child)
    for width in widths:
        col = OxmlElement("w:gridCol"); col.set(qn("w:w"), str(width)); grid.append(col)
    for row in table.rows:
        for idx, cell in enumerate(row.cells):
            cell.width = Inches(widths[idx] / 1440)
            tc_w = cell._tc.get_or_add_tcPr().find(qn("w:tcW"))
            tc_w.set(qn("w:w"), str(widths[idx])); tc_w.set(qn("w:type"), "dxa")
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cell)

def set_repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    repeat = OxmlElement("w:tblHeader"); repeat.set(qn("w:val"), "true"); tr_pr.append(repeat)

def prevent_row_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    if tr_pr.find(qn("w:cantSplit")) is None:
        tr_pr.append(OxmlElement("w:cantSplit"))

def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = paragraph.add_run("PAYMENT ORCHESTRATOR  •  ")
    set_font(run, size=8.5, color=GRAY)
    fld = OxmlElement("w:fldSimple"); fld.set(qn("w:instr"), "PAGE")
    paragraph._p.append(fld)

def add_title(doc, text, subtitle=None):
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(120); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    set_font(p.add_run("INTEGRATION HANDBOOK"), size=10, bold=True, color=BLUE)
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(18); p.paragraph_format.space_after = Pt(10)
    set_font(p.add_run(text), size=30, bold=True, color=DARK)
    if subtitle:
        p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(24)
        set_font(p.add_run(subtitle), size=15, color=BLUE)
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(30)
    set_font(p.add_run("Stripe + Adyen + Paymentus + Worldpay  |  Node.js + TypeScript  |  React UI"), size=10.5, bold=True, color=GRAY)
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(8)
    set_font(p.add_run("Version 0.3  •  August 2026"), size=10, color=GRAY)

def add_heading(doc, text, level=1):
    p = doc.add_paragraph(text, style=f"Heading {level}")
    p.paragraph_format.keep_with_next = True
    return p

def add_body(doc, text, bold_prefix=None):
    p = doc.add_paragraph()
    if bold_prefix and text.startswith(bold_prefix):
        set_font(p.add_run(bold_prefix), bold=True, color=DARK)
        set_font(p.add_run(text[len(bold_prefix):]))
    else:
        set_font(p.add_run(text))
    return p

def add_bullet(doc, text, level=0):
    p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
    set_font(p.add_run(text)); return p

def add_step(doc, title, body):
    p = doc.add_paragraph(style="List Number")
    set_font(p.add_run(title + ". "), bold=True, color=DARK)
    set_font(p.add_run(body)); return p

def add_callout(doc, label, text, color=BLUE, fill=LIGHT):
    table = doc.add_table(rows=1, cols=1)
    set_table_geometry(table, [9360])
    cell = table.cell(0, 0); shade(cell, fill)
    p = cell.paragraphs[0]; p.paragraph_format.space_after = Pt(0)
    set_font(p.add_run(label.upper() + "  "), size=9.5, bold=True, color=color)
    set_font(p.add_run(text), size=10.5, color=DARK)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)

def add_code(doc, code):
    table = doc.add_table(rows=1, cols=1)
    set_table_geometry(table, [9360]); cell = table.cell(0, 0); shade(cell, "F2F4F6")
    p = cell.paragraphs[0]; p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.05
    for i, line in enumerate(code.strip().splitlines()):
        if i: p.add_run("\n")
        set_font(p.add_run(line), name="Aptos Mono", size=8.3, color="263238")
    doc.add_paragraph().paragraph_format.space_after = Pt(0)

def add_table(doc, headers, rows, widths):
    table = doc.add_table(rows=1, cols=len(headers)); table.style = "Table Grid"
    set_table_geometry(table, widths)
    for i, header in enumerate(headers):
        shade(table.rows[0].cells[i], BLUE)
        p = table.rows[0].cells[i].paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        set_font(p.add_run(header), size=9.5, bold=True, color=WHITE)
    set_repeat_header(table.rows[0])
    for row_index, values in enumerate(rows):
        cells = table.add_row().cells
        for i, value in enumerate(values):
            if row_index % 2: shade(cells[i], PALE)
            p = cells[i].paragraphs[0]
            set_font(p.add_run(value), size=9.3, color="27343B")
    for row in table.rows:
        prevent_row_split(row)
    set_table_geometry(table, widths)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return table

doc = Document()
sec = doc.sections[0]
sec.page_width = Inches(8.5); sec.page_height = Inches(11)
sec.top_margin = sec.bottom_margin = sec.left_margin = sec.right_margin = Inches(1)
sec.header_distance = sec.footer_distance = Inches(0.492)

styles = doc.styles
normal = styles["Normal"]
normal.font.name = "Aptos"; normal.font.size = Pt(11); normal.font.color.rgb = RGBColor(34,34,34)
normal.paragraph_format.space_after = Pt(6); normal.paragraph_format.line_spacing = 1.25
for name, size, color, before, after in [
    ("Heading 1", 16, BLUE, 18, 10), ("Heading 2", 13, BLUE, 14, 7), ("Heading 3", 12, DARK, 10, 5)
]:
    style = styles[name]; style.font.name = "Aptos Display"; style.font.size = Pt(size)
    style.font.bold = True; style.font.color.rgb = RGBColor.from_string(color)
    style.paragraph_format.space_before = Pt(before); style.paragraph_format.space_after = Pt(after)
    style.paragraph_format.keep_with_next = True
for name, left, first in [("List Bullet", 0.375, -0.188), ("List Bullet 2", 0.70, -0.18), ("List Number", 0.375, -0.188)]:
    style = styles[name]; style.font.name = "Aptos"; style.font.size = Pt(11)
    style.paragraph_format.left_indent = Inches(left); style.paragraph_format.first_line_indent = Inches(first)
    style.paragraph_format.space_after = Pt(4); style.paragraph_format.line_spacing = 1.25

header = sec.header.paragraphs[0]
set_font(header.add_run("PAYMENT ORCHESTRATOR  /  INTEGRATION GUIDE"), size=8.5, bold=True, color=GRAY)
add_page_number(sec.footer.paragraphs[0])

add_title(doc, "One Checkout. Four Payment Providers.", "How to integrate, route, and operate Stripe, Adyen, Paymentus, and Worldpay through one Node.js package")
add_callout(doc, "Purpose", "This guide helps application teams integrate the package quickly without exposing card data or coupling business logic to one payment service provider.")
doc.add_page_break()

add_heading(doc, "1. Executive overview")
add_body(doc, "The Payment Orchestrator gives your application one stable payment interface while Stripe, Adyen, Paymentus, and Access Worldpay remain independent providers behind it. Your checkout can let a user choose a provider, allow an algorithm to choose, or combine both approaches by treating the user’s explicit choice as an override.")
add_heading(doc, "What the package provides", 2)
for text in [
    "A headless Node.js orchestration layer with provider-neutral request and result types.",
    "Stripe, Adyen, Paymentus, and Worldpay adapters behind a common PaymentProvider contract.",
    "Rules for routing by country, currency, availability, or your own business logic.",
    "React context and a ProviderSwitch control for explicit selection.",
    "A merchant-owned universal alias that resolves to separate provider-specific stored-payment references.",
    "Validation for positive minor-unit amounts and required idempotency keys."
]: add_bullet(doc, text)
add_callout(doc, "Core rule", "All credentialed operations run on your server. The selected provider's hosted or embedded experience collects sensitive payment details in provider-controlled UI.", GREEN, "E9F5F0")

add_heading(doc, "How a payment moves through the system", 2)
add_table(doc, ["Stage", "Owner", "What happens"], [
    ("1. Checkout request", "Browser", "Sends order intent and optional provider preference to your backend."),
    ("2. Validation", "Backend", "Authenticates the shopper, loads the order, and validates amount/currency."),
    ("3. Routing", "Orchestrator", "Selects Stripe, Adyen, Paymentus, or Worldpay using preference, rules, and fallback."),
    ("4. Session creation", "Adapter", "Creates the provider-specific payment/session object with an idempotency key."),
    ("5. Secure collection", "Provider UI", "The selected provider's hosted or embedded UI collects and confirms details."),
    ("6. Final state", "Webhook handler", "Verifies the signed event and updates the order idempotently."),
], [1550, 1600, 6210])

add_heading(doc, "2. Architecture and package map")
add_body(doc, "The design follows ports-and-adapters: business code depends on PaymentOrchestrator and PaymentProvider, not on provider SDK objects. Thin gateway wrappers translate official or contracted clients into the package’s adapter contracts.")
add_code(doc, """
React checkout / API consumer
             |
             v
    PaymentOrchestrator ----> PaymentRouter
             |
       +--------+--------+--------+
       |        |        |        |
       v        v        v        v
    Stripe    Adyen   Paymentus Worldpay
    Provider  Provider Provider  Provider
       |        |        |        |
     SDK      SDK    Contracted  Access API

Universal alias ---> Vault ---> provider-specific references
""")
add_table(doc, ["File", "Responsibility"], [
    ("src/types.ts", "Shared money, customer, request, session, result, and provider contracts."),
    ("src/routing.ts", "Built-in country/currency rules and deterministic provider selection."),
    ("src/orchestrator.ts", "Validation, routing, vault resolution, and session delegation."),
    ("src/adapters.ts", "Stripe, Adyen, Paymentus, and Worldpay request/response translation."),
    ("src/vault.ts", "Universal alias contract plus a development-only in-memory implementation."),
    ("src/react.tsx", "React provider context, hook, and accessible provider radio control."),
], [2350, 7010])

add_heading(doc, "Provider flow comparison", 2)
add_table(doc, ["Concern", "Stripe", "Adyen"], [
    ("Server object", "PaymentIntent", "Checkout Session"),
    ("Browser UI", "Payment Element", "Web Drop-in"),
    ("Client payload", "clientSecret", "id + sessionData"),
    ("Stored reference", "PaymentMethod ID", "storedPaymentMethodId"),
    ("Completion authority", "Verified webhook", "Verified webhook"),
], [2300, 3530, 3530])
add_table(doc, ["Concern", "Paymentus", "Worldpay"], [
    ("Server object", "Contracted session/payment", "Hosted Payment Page session"),
    ("Browser UI", "Hosted/embedded experience", "Redirect, iframe, or lightbox"),
    ("Client payload", "Redirect/token/client data", "redirectUrl"),
    ("Stored reference", "Contracted method reference", "Worldpay token"),
    ("Completion authority", "Verified callback/webhook", "Verified event/webhook"),
], [2300, 3530, 3530])

add_heading(doc, "3. Install and configure")
add_step(doc, "Install dependencies", "Run npm install in the package repository, then build the distributable JavaScript.")
add_code(doc, """
npm install
npm run check
npm test
npm run build
""")
add_step(doc, "Add provider clients", "Install the Stripe and Adyen libraries, use the Paymentus client supplied for your contract, and implement Access Worldpay Hosted Payment Pages. Keep versions controlled by the consuming application.")
add_step(doc, "Configure environment secrets", "Provide secret keys through your deployment platform’s secret manager. Never commit .env files or send keys to the browser.")
add_code(doc, """
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
ADYEN_API_KEY=AQ...
ADYEN_MERCHANT_ACCOUNT=YourMerchantAccount
ADYEN_HMAC_KEY=...
PAYMENTUS_ACCOUNT_REFERENCE=...
PAYMENTUS_API_CREDENTIAL=...
WORLDPAY_ENTITY_REFERENCE=...
WORLDPAY_API_CREDENTIAL=...
""")
add_step(doc, "Create gateway wrappers", "Adapt provider calls to StripeGateway, AdyenGateway, PaymentusGateway, and WorldpayGateway. Keep provider-specific request shapes and credentials at this boundary.")
add_step(doc, "Compose the orchestrator", "Register all four providers, ordered routing rules, a fallback provider, and a production vault implementation.")
add_code(doc, """
const payments = new PaymentOrchestrator(
  [
    new StripeProvider(stripeGateway),
    new AdyenProvider(adyenGateway, env.ADYEN_MERCHANT_ACCOUNT),
    new PaymentusProvider(paymentusGateway, {
      accountReference: env.PAYMENTUS_ACCOUNT_REFERENCE,
    }),
    new WorldpayProvider(worldpayGateway, {
      entityReference: env.WORLDPAY_ENTITY_REFERENCE,
    }),
  ],
  new PaymentRouter([
    routeCountry("adyen", ["NL", "DE", "BE"]),
    routeCurrency("stripe", ["USD", "CAD"]),
    routeCurrency("worldpay", ["GBP"]),
  ], "stripe"),
  paymentMethodVault,
);
""")

add_heading(doc, "4. Backend integration")
add_heading(doc, "Create a checkout endpoint", 2)
add_body(doc, "The browser should request a provider session from your backend. The backend must derive the trusted order amount, currency, and customer identity from its own records; never trust price or customer identifiers supplied directly by the browser.")
add_code(doc, """
app.post("/api/payments/session", requireUser, async (req, res) => {
  const order = await orders.requirePayable(req.body.orderId, req.user.id);
  const session = await payments.createSession({
    idempotencyKey: `checkout:${order.id}:${order.paymentVersion}`,
    orderId: order.id,
    money: { amount: order.totalMinorUnits, currency: order.currency },
    customer: { id: req.user.id, email: req.user.email, country: order.country },
    returnUrl: `${env.APP_URL}/payments/complete`,
    universalPaymentMethodId: req.body.paymentMethodAlias,
  }, req.body.provider); // optional manual override

  await attempts.record(order.id, session.provider, session.sessionId);
  res.json(session);
});
""")
add_callout(doc, "Idempotency", "Reuse the same idempotency key for retries of the same logical attempt. Generate a new version only when the payment intent materially changes, such as after an amount change.", GOLD, "FFF7DD")

add_heading(doc, "Status, refunds, and records", 2)
for text in [
    "Persist orderId, provider, providerPaymentId/sessionId, amount, currency, and internal attempt status.",
    "Call the same provider that owns the original payment when retrieving or refunding it.",
    "Validate refund ownership and prevent cumulative refunds from exceeding the captured amount.",
    "Treat synchronous API responses as progress signals; use verified webhooks as the durable source of truth."
]: add_bullet(doc, text)

add_heading(doc, "Webhook requirements", 2)
add_table(doc, ["Requirement", "Implementation expectation"], [
    ("Signature verification", "Use the provider’s raw request body and official verification mechanism."),
    ("Idempotency", "Store provider event IDs; repeated delivery must not repeat fulfillment."),
    ("State machine", "Allow only valid transitions such as pending → authorised or refused."),
    ("Fast response", "Acknowledge promptly; send slow fulfillment work to a queue."),
    ("Audit trail", "Record sanitized event metadata without secrets or full personal data."),
], [2450, 6910])

add_heading(doc, "5. Frontend integration")
add_heading(doc, "Manual provider switch", 2)
add_body(doc, "Wrap the checkout in PaymentProvider and render ProviderSwitch. The selected value is supplied as a preferred provider and overrides algorithmic routing when that provider is available.")
add_code(doc, """
<PaymentProvider orchestrator={orchestrator} initialProvider="stripe">
  <ProviderSwitch />
  <CheckoutButton request={request} />
</PaymentProvider>
""")
add_callout(doc, "Recommended browser boundary", "For production, expose a browser client whose createSession method calls your backend. Do not instantiate server adapters or provider secret-key clients in React.")
add_heading(doc, "Mount the correct secure UI", 2)
add_step(doc, "Request a session", "POST the order ID, optional provider choice, and optional universal alias to your authenticated backend endpoint.")
add_step(doc, "Inspect session.provider", "Branch on stripe, adyen, paymentus, or worldpay only at the secure provider-UI boundary.")
add_step(doc, "Mount secure UI", "Initialize Stripe Elements, Adyen Web Drop-in, the contracted Paymentus experience, or redirect/embed the Worldpay Hosted Payment Page.")
add_step(doc, "Handle actions", "Let the provider component perform validation, authentication, redirects, and 3-D Secure challenges.")
add_step(doc, "Show processing state", "After confirmation, show a pending/processing screen and reconcile from the server rather than declaring success from browser state alone.")

add_heading(doc, "Algorithmic routing", 2)
add_body(doc, "Rules run in the order supplied. A matching rule returns a provider; otherwise the configured fallback is used. If the fallback is unavailable, the first registered provider is selected. A request fails clearly when no provider is available.")
add_code(doc, """
const router = new PaymentRouter([
  routeCountry("adyen", ["NL", "DE", "BE"]),
  routeCurrency("stripe", ["USD", "CAD"]),
  ({ request, available }) =>
    request.money.amount > 100_000 && available.includes("adyen")
      ? "adyen" : undefined,
], "stripe");
""")

add_heading(doc, "6. The universal payment-method alias")
add_callout(doc, "Not a portable token", "Stripe, Adyen, Paymentus, and Worldpay stored-method references cannot be charged by one another. The package therefore maps one merchant-owned alias to a separate reference for each provider.", GOLD, "FFF7DD")
add_code(doc, """
upm_a1b2c3...
  +-- stripe --> pm_123...
  +-- adyen  --> storedPaymentMethodId 841...
  +-- paymentus --> contracted method reference ...
  +-- worldpay --> Worldpay token ...
""")
add_heading(doc, "Enrollment flow", 2)
add_step(doc, "Obtain consent", "Tell the customer that the method will be saved and explain the intended future usage.")
add_step(doc, "Tokenize with each provider", "Use each provider’s hosted UI and setup/tokenization flow. The customer may need to complete provider-specific authentication.")
add_step(doc, "Store only references", "Save the provider name, provider reference, internal customer reference, and display metadata such as brand and last four digits.")
add_step(doc, "Create the alias", "Create a random upm_... identifier and associate the available provider records with it.")
add_step(doc, "Resolve during routing", "After the orchestrator chooses a provider, the vault returns only that provider’s stored reference. If none exists, collect a new payment method through hosted UI.")

add_heading(doc, "Production vault contract", 2)
add_table(doc, ["Control", "Required behavior"], [
    ("Tenant/customer isolation", "Resolve an alias only inside the authenticated merchant and customer scope."),
    ("Encryption", "Encrypt references at rest using managed KMS and rotate keys safely."),
    ("Opaque IDs", "Use high-entropy random aliases; never encode provider IDs or customer data."),
    ("Deletion", "Remove local mappings and call provider deletion APIs when consent is withdrawn."),
    ("Access logging", "Audit create, resolve, add, and remove operations without logging token values."),
    ("No card data", "Never store PAN, CVC, track data, or raw provider client secrets."),
], [2500, 6860])
add_body(doc, "MemoryPaymentMethodVault is intentionally development-only. It loses data on restart and provides no encryption, multi-tenant isolation, or cross-process consistency.")

add_heading(doc, "7. Testing and rollout")
add_heading(doc, "Test pyramid", 2)
add_table(doc, ["Layer", "What to verify", "Typical technique"], [
    ("Unit", "Routing precedence, fallback, validation, status mapping", "Fake PaymentProvider objects"),
    ("Contract", "Gateway request shapes and provider response mapping", "Recorded fixtures / SDK mocks"),
    ("Sandbox", "3DS, redirects, declines, webhooks, refunds", "Provider test accounts"),
    ("End-to-end", "Order state, browser UI, retry behavior, observability", "Staging checkout journey"),
], [1550, 4650, 3160])
add_heading(doc, "Current repository checks", 2)
add_code(doc, """
npm run check   # TypeScript type validation
npm test        # Node test runner
npm run build   # Emits dist JavaScript and declarations
""")
add_heading(doc, "Suggested rollout", 2)
for title, body in [
    ("Shadow", "Run routing decisions without sending traffic to the new provider; compare expected choices."),
    ("Pilot", "Enable the second provider for internal users or a small country/currency segment."),
    ("Ramp", "Increase traffic gradually while watching authorization rate, latency, failures, and disputes."),
    ("Resilience", "Test provider outages and confirm that retries do not duplicate charges."),
    ("Optimize", "Adjust routing using measured total cost and conversion—not assumptions alone."),
]: add_step(doc, title, body)

add_heading(doc, "Operational metrics", 2)
for text in [
    "Authorization and refusal rate by provider, payment method, country, currency, and risk segment.",
    "Session creation latency, client completion time, redirect return rate, and webhook delay.",
    "Technical error rate, timeout rate, duplicate-attempt prevention, and fallback usage.",
    "Refund success, dispute rate, processor fees, and net acceptance economics."
]: add_bullet(doc, text)

add_heading(doc, "8. Security and production-readiness checklist")
for text in [
    "Secret keys exist only in the backend secret manager and are rotated under a documented procedure.",
    "Checkout endpoints authenticate users and derive price, currency, order ownership, and customer ID server-side.",
    "Only positive integer minor-unit amounts and approved currencies are accepted.",
    "Every create/refund operation uses a stable idempotency strategy.",
    "Stripe, Adyen, Paymentus, and Worldpay callbacks/webhooks are verified using provider mechanisms.",
    "Webhook handlers are idempotent and update orders through an explicit state machine.",
    "Logs redact client secrets, sessionData, provider references, email addresses, and personal data.",
    "The production vault is encrypted, tenant-aware, audited, and supports deletion.",
    "Hosted provider components collect payment details; raw PAN and CVC never reach application servers.",
    "Redirect URLs use HTTPS and are allow-listed; browser responses are not treated as final payment authority.",
    "Refunds enforce ownership, currency, amount, and cumulative-refund limits.",
    "PCI DSS scope and regional privacy/consent requirements are reviewed with qualified specialists."
]: add_bullet(doc, "☐ " + text)

add_heading(doc, "Common integration mistakes", 2)
add_table(doc, ["Mistake", "Correct approach"], [
    ("Sending secret keys to React", "React calls your backend; the backend calls provider APIs."),
    ("Treating upm_... as a processor token", "Resolve it in the vault after provider selection."),
    ("Trusting browser totals", "Load the authoritative order and total on the server."),
    ("Marking paid after redirect", "Wait for a verified webhook or authoritative backend query."),
    ("Retrying with new idempotency keys", "Reuse the logical attempt key to prevent duplicate charges."),
    ("Falling back after uncertain create", "Reconcile the original attempt before trying another provider."),
], [3600, 5760])

add_heading(doc, "9. Troubleshooting and extension points")
add_table(doc, ["Symptom", "Likely cause", "Next check"], [
    ("No providers available", "No adapters registered", "Confirm composition and environment configuration."),
    ("Wrong provider selected", "Preference or earlier rule won", "Log rule decisions without sensitive data."),
    ("Saved method not found", "Alias lacks chosen provider mapping", "Collect/tokenize with that provider."),
    ("Duplicate payment concern", "Retry state is uncertain", "Retrieve original attempt using stored provider ID."),
    ("Payment appears stuck", "Redirect/webhook delay", "Check provider dashboard, event logs, and webhook queue."),
    ("Refund rejected", "Amount/ownership/state invalid", "Validate captured balance and provider payment ID."),
], [2450, 2900, 4010])
add_heading(doc, "Extension points", 2)
for text in [
    "Add another processor by implementing PaymentProvider without changing checkout business logic.",
    "Add routing rules for cost, payment method support, risk, provider health, merchant entity, or experiments.",
    "Replace the memory vault with Postgres/DynamoDB plus KMS, using the same PaymentMethodVault interface.",
    "Add authorize/capture, void, recurring-payment, dispute, and reconciliation operations as explicit contracts.",
    "Introduce a browser-safe API client package separate from server adapters to make the trust boundary obvious."
]: add_bullet(doc, text)

add_heading(doc, "Repository and references", 2)
add_body(doc, "Package repository: /Users/amith/Documents/PaymentPackage")
add_body(doc, "Start with README.md, then review src/types.ts and src/orchestrator.ts before implementing provider gateway wrappers.")
add_body(doc, "Official references:")
add_bullet(doc, "Stripe Payment Element: https://docs.stripe.com/payments/payment-element")
add_bullet(doc, "React Stripe.js: https://docs.stripe.com/sdks/stripejs-react")
add_bullet(doc, "Adyen Sessions flow / Web Drop-in: https://docs.adyen.com/online-payments/build-your-integration/sessions-flow/")
add_bullet(doc, "Adyen tokenization: https://docs.adyen.com/online-payments/tokenization/")
add_bullet(doc, "Paymentus platform and integration options: https://www.paymentus.com/intelligent-payment-platform/")
add_body(doc, "Paymentus endpoint names, credentials, status values, and verification rules must come from your organization's contracted implementation guide; the public site describes integration modes but does not expose that merchant-specific API contract.")
add_bullet(doc, "Access Worldpay developer hub: https://docs.worldpay.com/access/")

doc.save(OUT)
print(OUT)
