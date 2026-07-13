# Sentinel Zero: AI Crypto Signal Platform - Architecture

**Version:** 1.1
**Project:** Sentinel Zero
**Stack:** Flutter (Frontend) · Python (Backend) · PostgreSQL (Database)

---

## 1. System Overview
Sentinel Zero is an AI-driven cryptocurrency signal platform designed to provide real-time market intelligence, sentiment analysis, and actionable trade signals, gated by user subscription tier.

## 2. Component Breakdown

### 2.1 Backend (Python)
- **Ingestion Engine:** Periodically fetches market data (price, volume, order book) via CCXT and social sentiment via external APIs. Writes to `market_data`.
- **Signal Engine:**
    - Analyzes technical indicators (RSI, MACD, EMA).
    - AI-based pattern recognition for "Breakout" and "Accumulation" phases.
    - Generates signals with confidence scores, a `model_version` tag, and "The Why" explanations.
- **Evaluation Engine:**
    - Watches active signals against live price.
    - On TP/SL hit or expiry, closes the signal and writes the outcome to `signal_results`.
    - This is the component that produces your win-rate stats — treat it as core, not a stub.
- **Access/Tiering Layer:**
    - Resolves what a given user is allowed to see based on `subscription_tier`.
    - Handles delay/throttle logic for lower tiers (e.g. free tier sees signals 15 min delayed, `pro`/`whale` see them live).
- **Rate Limiter:** Custom-built (stack TBD alongside your Python framework choice). Protects the Ingestion Engine from exchange API bans and protects your own API layer from abuse. Sits in front of both outbound (exchange) and inbound (client) calls.
- **API Layer (FastAPI/Flask):** Serves signals and user data to the Flutter frontend. Also exposes the polling fallback endpoint (see 2.4).
- **Task Scheduler:** Manages periodic scans and signal updates.

### 2.2 Database (PostgreSQL)
- **Naming Convention:** `snake_case` (per SoulLink AGENTS.md).
- **Core Tables:**
    - `users`: Profile, subscription tier, and payment provider data.
    - `signals`: Historical and active trading signals.
    - `market_data`: Cached snapshots of relevant pairs.
    - `signal_results`: Tracking the accuracy of signals post-generation. Feeds performance analytics.
    - `user_watchlist`: Which pairs a user cares about (used for notification targeting and dashboard filtering).
    - `audit_log`: Who saw what signal, when, and any admin/system actions on financial-facing data.

Full column-level detail lives in `SCHEMA.md`.

### 2.3 Frontend (Flutter)
- **Real-time Dashboard:** Reactive UI for signal feeds, subscribed via websocket.
- **Performance Analytics:** Visual representation of signal win rates, pulled from `signal_results`.
- **Notification Service:** Instant alerts for high-confidence signals (see 2.4 for delivery strategy).
- **Compliance Surfaces:** Disclaimer banner/modal on first launch and on every signal detail view (see Section 5).

### 2.4 Notification Delivery Strategy
Real-time is the whole value proposition here, so delivery can't be an afterthought:

- **Primary — Websocket channel per active session.** App open and foregrounded → signal pushes over the open connection, near-instant.
- **Secondary — FCM (Firebase Cloud Messaging).** App backgrounded/closed → push notification wakes the user. This is what actually gets a "high-confidence signal" seen in time to act on it.
- **Fallback — REST polling endpoint.** For degraded connectivity or clients where websocket/FCM isn't viable. This should never be the primary path — a signal that's "live" but arrives on a 10-30s poll cycle undercuts the product's core promise.

Tier gating applies here too: free tier could reasonably be polling-only or delayed-websocket, while `pro`/`whale` get full real-time push.

---

## 3. Data Flow
1. **Fetch:** Python Ingestion Engine pulls data from Exchanges/Socials → `market_data`.
2. **Analyze:** Signal Engine processes data and generates a `signal` object, tagged with `model_version`.
3. **Persist:** Signal is written to PostgreSQL `signals` table.
4. **Gate & Notify:** Access/Tiering Layer resolves who's allowed to see it now vs. later, then Notification Service pushes (websocket → FCM → poll fallback per 2.4).
5. **Evaluate:** Once a TP (Take Profit) or SL (Stop Loss) is hit, or the signal expires, the Evaluation Engine updates `signal_results` with the outcome.
6. **Audit:** Signal views and tier-gated access events are written to `audit_log`.

---

## 4. Monetization

- Subscription tiers (`free`, `pro`, `whale`) are the primary revenue mechanism, gating signal timeliness, pair coverage, and historical depth.
- **Payment stack:** reuse the existing SynonTech payment stack rather than standing up new infra — PayPal as primary processor, Paddle as the planned future option, Payoneer as backup. Consistent with what KerfPortal already runs.
- `users.subscription_tier`, `users.payment_provider`, and `users.subscription_expires_at` (see SCHEMA.md) give you the fields needed to know who's actually current vs. lapsed, so tier gating doesn't silently keep serving a lapsed subscriber.
- Open question for later: does `whale` tier get anything beyond speed/coverage — e.g. raw model confidence internals, API access for their own bots? Worth deciding before pricing is set, since it affects the API Layer's surface area.

---

## 5. Security & Compliance
- Parameterized SQL queries to prevent injection.
- Secure API key management for exchange integrations.
- Tiered access based on user subscription levels, enforced at the Access/Tiering Layer, not just in the frontend.
- **"Not financial advice" disclaimer** — surfaced on first launch and on every signal detail view. This is standard practice for signal/analytics products and matters more once real money and real regulators are in the picture.
- **Data retention policy** — `market_data` will grow unbounded on a scheduler-driven ingestion loop. Define an archival/pruning window now (e.g. raw snapshots pruned after 90 days, downsampled/aggregated data kept longer) rather than letting it become a migration problem later.
- **Audit logging** — `audit_log` table tracks signal views and access-gating decisions. Depending on your eventual jurisdiction, this may matter for dispute resolution ("the user says they never saw this signal") as much as for compliance.

---

## 6. Performance Notes
- `signals` and `market_data` are both hot on `pair_name` + timestamp lookups — composite indexes defined in SCHEMA.md.
- Evaluation Engine polling active signals against live price should be a tight, indexed query (`status = 'active'`) — this runs frequently and at scale becomes the backend's most expensive recurring job.
