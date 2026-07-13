# Sentinel Zero - Database Schema (PostgreSQL)

**Convention:** `snake_case` (All identifiers must be lowercase)
**Version:** 1.1

---

## 1. Core Tables

### 1.1 `users`
Tracks user profiles, subscription tiers, and payment status.

| Column | Type | Description |
|---|---|---|
| `id` | UUID (PK) | Immutable system ID |
| `email` | VARCHAR(255) | Unique user email |
| `subscription_tier` | VARCHAR(50) | `free`, `pro`, `whale` |
| `payment_provider` | VARCHAR(20) | `paypal`, `paddle`, `payoneer` |
| `subscription_expires_at` | TIMESTAMP | Null for `free`; used to gate lapsed subscribers |
| `created_at` | TIMESTAMP | Registration date |
| `last_login` | TIMESTAMP | Last activity |

### 1.2 `signals`
Stores generated trade signals.

| Column | Type | Description |
|---|---|---|
| `id` | UUID (PK) | Unique signal ID |
| `pair_name` | VARCHAR(20) | e.g., `BTC/USDT` |
| `signal_type` | VARCHAR(10) | `long` or `short` |
| `entry_price` | DECIMAL | Price at signal generation |
| `target_price` | DECIMAL | Take profit target |
| `stop_loss` | DECIMAL | Stop loss price |
| `confidence_score` | FLOAT | 0.0 to 1.0 AI confidence |
| `model_version` | VARCHAR(50) | Identifies which model/version generated this signal — critical for isolating a bad model update from a bad market call |
| `reasoning` | TEXT | AI-generated "The Why" |
| `status` | VARCHAR(20) | `active`, `hit_tp`, `hit_sl`, `expired` |
| `min_tier_required` | VARCHAR(50) | Minimum subscription tier that can view this signal live |
| `created_at` | TIMESTAMP | Generation time |

### 1.3 `market_data`
Cached data used for signal generation.

| Column | Type | Description |
|---|---|---|
| `id` | SERIAL (PK) | Record ID |
| `pair_name` | VARCHAR(20) | e.g., `ETH/USDT` |
| `price` | DECIMAL | Current price |
| `volume_24h` | DECIMAL | 24-hour volume |
| `rsi_14` | FLOAT | Relative Strength Index |
| `sentiment_score` | FLOAT | Normalized social sentiment |
| `captured_at` | TIMESTAMP | Timestamp of data fetch |

### 1.4 `signal_results`
Tracks the outcome of each signal once closed. This is the source of truth for win-rate and performance analytics.

| Column | Type | Description |
|---|---|---|
| `id` | UUID (PK) | Unique result ID |
| `signal_id` | UUID (FK → `signals.id`) | The signal this result belongs to |
| `outcome` | VARCHAR(20) | `hit_tp`, `hit_sl`, `expired` |
| `pnl_pct` | DECIMAL | Realized percentage gain/loss had the signal been followed |
| `duration_hours` | FLOAT | Time from signal creation to close |
| `closed_at` | TIMESTAMP | When the outcome was determined |

### 1.5 `user_watchlist`
Which pairs a given user is tracking — drives notification targeting and dashboard filtering.

| Column | Type | Description |
|---|---|---|
| `id` | UUID (PK) | Record ID |
| `user_id` | UUID (FK → `users.id`) | Owning user |
| `pair_name` | VARCHAR(20) | e.g., `SOL/USDT` |
| `created_at` | TIMESTAMP | When added to watchlist |

### 1.6 `audit_log`
Tracks signal views and tier-gated access decisions, for compliance and dispute resolution.

| Column | Type | Description |
|---|---|---|
| `id` | UUID (PK) | Record ID |
| `user_id` | UUID (FK → `users.id`) | Who triggered the event |
| `signal_id` | UUID (FK → `signals.id`, nullable) | Related signal, if applicable |
| `event_type` | VARCHAR(50) | `signal_viewed`, `access_denied_tier`, `signal_delayed` |
| `created_at` | TIMESTAMP | When the event occurred |

---

## 2. Relationships
- `signals.id` ← `signal_results.signal_id` (one-to-one; each signal closes to exactly one result).
- `users.id` ← `user_watchlist.user_id` (one-to-many).
- `users.id` ← `audit_log.user_id`, `signals.id` ← `audit_log.signal_id` (many-to-many via log rows).
- `signals` are global (not owned by a user) but gated for visibility via `signals.min_tier_required` checked against `users.subscription_tier`.

## 3. Indexes
Both hot-path tables are queried by pair first, time second — index accordingly:

- `signals`: composite index on `(pair_name, created_at)`, plus a partial index on `status = 'active'` for the Evaluation Engine's polling query.
- `market_data`: composite index on `(pair_name, captured_at)`.
- `signal_results`: index on `signal_id` (FK lookup).
- `user_watchlist`: index on `user_id`.

## 4. Data Retention
- `market_data` rows older than 90 days should be pruned or downsampled into a rollup table — this table grows unbounded under continuous ingestion and has no natural cap otherwise.
- `signals` and `signal_results` are kept indefinitely — they're the performance track record the product's credibility rests on.
