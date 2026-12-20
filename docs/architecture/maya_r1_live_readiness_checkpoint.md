# R1 Live-Provider Readiness Checkpoint

Date: 2026-12-12. The user approved implementation and offline testing only.
Real key setup and live requests require a separate decision.

## Accepted Starting Point

The user accepted [candidate 3's reviewed offline installed results](maya_r1_tls3_review.md):
27 native cases, five TLS probes and six slow-header observations on the exact
extracted artifact. Preserve that ZIP, the earlier failures, the Hermes pin and
dependency versions. This establishes the tested local path, not public TLS,
account access, real-model behavior, or R1 completion.

## Provider And Exposure

- Keep OpenAI `gpt-5.4-mini-2026-03-17` on
  `https://api.openai.com/v1/chat/completions`. The [model card](https://developers.openai.com/api/docs/models/gpt-5.4-mini)
  lists the snapshot, route and `reasoning_effort=none`. The
  [endpoint reference](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create)
  documents the completion cap. Public documentation does not establish access
  for the operator's project or how the actual response matches Maya's validator.
- Standard rates are USD 0.75 per million uncached input tokens and USD 4.50 per
  million output tokens ([pricing](https://developers.openai.com/api/docs/pricing?latest-pricing=standard)).
  At the assumed 8,192 input envelope and 1,024 output cap, the estimate is
  USD 0.010752 per send, USD 0.064512 for six and USD 0.129024 for twelve,
  excluding taxes, funding and account adjustments. The 4,096-token framing
  allowance is an approved assumption, not a proved provider-billed bound.
  No priority, regional, batch or tool pricing is assumed.
- Send only frozen synthetic text, with `store=false`. That flag is not Zero
  Data Retention. The [data-controls table](https://developers.openai.com/api/docs/guides/your-data#storage-requirements-and-retention-controls-per-endpoint)
  lists 30-day abuse-monitoring retention for Chat Completions by default,
  subject to applicable settings and exceptions. Before live execution the
  operator confirms actual project settings, model availability, account rates and
  [applicable terms](https://openai.com/policies/services-agreement/). No account
  settings or credentials were accessed during this public-document check.

## Approved Scope: Implementation And Offline Qualification Only

1. Add one explicitly selected, default-disabled trial transport alongside the
   existing offline transport. Reuse the host gateway, exact-wire projection and
   approval, business memory, audit, owner-thread deadline and response validator.
   Bind the reviewed request to one HTTPS hostname, port, path, snapshot,
   campaign and credential reference. Do not add a configurable URL, proxy,
   redirect, alternate route, retry or stream. Verify the certificate chain
   and hostname with reviewed platform trust, without certificate-store changes.
   The deadline must cover resolution and connection setup as well as I/O;
   prove bounded resolver behavior offline before treating this as ready.
2. Keep a dedicated restricted provider project key in the existing local DPAPI
   backend under a distinct trial reference, resolved by the Maya host only.
   Design masked provisioning and revocation with dummy values first. No key in
   chat, command arguments, environment, Hermes, provider payload or logs. Keep
   offline and trial ledgers separate. Persist a USD 0.02 reservation before each
   possible send, max 12 sends per campaign and USD 0.25 local cap; no refund or
   reset on uncertain effects. Configure a USD 1 provider-side enforced limit
   where available as secondary protection, not an invoice guarantee:
   [OpenAI documents enforcement lag](https://help.openai.com/en/articles/9186755-managing-projects-in-the-api-platform).
3. Qualify the new path offline with synthetic credentials and controlled local
   peers. Prove disabled-by-default, correct hostname/trust binding, bounded DNS
   failure/stall, exact approved bytes, zero attempts on denial/expiry/failed
   prerequisite, no credential or host-path leakage, and no retry on redirect,
   timeout, malformed response or rate limit. Verify restart/budget persistence,
   committed outcomes after audit/report failure and explicit resource closure.
   Fix the test-only SQLite close finding here; do not rebuild candidate 3.
   Freeze and review the evidence before proposing a separate versioned trial artifact.

## Later Decision: One Paid Synthetic Request

Require a reviewed artifact hash, exact setup and launch steps, operator confirmation
of the account settings above, and explicit approval for provisioning and sending
L1. Do not probe account access by making an extra inference request. L1 is Acme
payment: one approved request, 30 days from invoice with the admitted source,
one matching terminal audit and normal cleanup. A local wire hash is not a
provider receipt. Record sanitized provider IDs/usage and reconcile dedicated
project usage before continuing. Stop on unexpected traffic, disclosure,
authorization failure or uncertain effects; no automatic repeat.

Review L1 before L2-L6: independent restart, Beacon delivery, no-fee abstention,
injection-bearing fixture and paraphrased payment, as defined in the
[R1 matrix](maya_r1_real_provider_design.md#6-fixed-synthetic-matrix). The six
remaining slots are reserved for one separately reviewed corrective replay only.
Keep customer data, production activation and distribution blocked. Supported-path
governance is not containment, DPAPI is not same-user isolation, and the audit
is not tamper-proof.
