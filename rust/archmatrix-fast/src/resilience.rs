//! Architecture & Resilience primitives (from the 19 Fundamentals Guide).
//! Implements: Token Bucket Rate Limiter, Circuit Breaker, Retry with Exponential Backoff + Jitter,
//! Idempotency Ledger, and TTL Cache.

use std::collections::HashMap;
use std::time::{Duration, Instant};

/// 1. Rate Limiting — Token Bucket algorithm.
pub struct TokenBucket {
    capacity: f64,
    tokens: f64,
    refill_per_sec: f64,
    last_refill: Instant,
}

impl TokenBucket {
    pub fn new(capacity: f64, refill_per_sec: f64) -> Self {
        Self {
            capacity,
            tokens: capacity,
            refill_per_sec,
            last_refill: Instant::now(),
        }
    }

    pub fn try_acquire(&mut self, cost: f64) -> Result<(), Duration> {
        let now = Instant::now();
        let elapsed = now.duration_since(self.last_refill).as_secs_f64();
        self.tokens = (self.tokens + elapsed * self.refill_per_sec).min(self.capacity);
        self.last_refill = now;

        if self.tokens >= cost {
            self.tokens -= cost;
            Ok(())
        } else {
            let missing = cost - self.tokens;
            let wait_secs = missing / self.refill_per_sec.max(f64::EPSILON);
            Err(Duration::from_secs_f64(wait_secs))
        }
    }
}

/// 2. Caching — Key-scoped TTL cache (prevents global leaks of stale/sensitive state).
pub struct TtlCache<V> {
    ttl: Duration,
    entries: HashMap<String, (V, Instant)>,
}

impl<V: Clone> TtlCache<V> {
    pub fn new(ttl: Duration) -> Self {
        Self {
            ttl,
            entries: HashMap::new(),
        }
    }

    pub fn get(&mut self, key: &str) -> Option<V> {
        if let Some((val, expires_at)) = self.entries.get(key) {
            if Instant::now() < *expires_at {
                return Some(val.clone());
            }
            self.entries.remove(key);
        }
        None
    }

    pub fn insert(&mut self, key: String, value: V) {
        self.entries.insert(key, (value, Instant::now() + self.ttl));
    }

    pub fn invalidate(&mut self, key: &str) {
        self.entries.remove(key);
    }
}

/// 10. Circuit Breaker — prevents cascading failures across agent/tool dependencies.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum CircuitState {
    Closed,
    Open,
    HalfOpen,
}

pub struct CircuitBreaker {
    failure_threshold: u32,
    consecutive_failures: u32,
    reset_timeout: Duration,
    opened_at: Option<Instant>,
    state: CircuitState,
}

impl CircuitBreaker {
    pub fn new(failure_threshold: u32, reset_timeout: Duration) -> Self {
        Self {
            failure_threshold,
            consecutive_failures: 0,
            reset_timeout,
            opened_at: None,
            state: CircuitState::Closed,
        }
    }

    pub fn state(&self) -> CircuitState {
        self.state
    }

    pub fn allow_request(&mut self) -> bool {
        match self.state {
            CircuitState::Closed | CircuitState::HalfOpen => true,
            CircuitState::Open => {
                if let Some(t) = self.opened_at {
                    if t.elapsed() >= self.reset_timeout {
                        self.state = CircuitState::HalfOpen;
                        return true;
                    }
                }
                false
            }
        }
    }

    pub fn record_success(&mut self) {
        self.consecutive_failures = 0;
        self.opened_at = None;
        self.state = CircuitState::Closed;
    }

    pub fn record_failure(&mut self) {
        self.consecutive_failures += 1;
        if self.consecutive_failures >= self.failure_threshold || self.state == CircuitState::HalfOpen {
            self.state = CircuitState::Open;
            self.opened_at = Some(Instant::now());
        }
    }
}

/// 12 & 13. Retries + Exponential Backoff + Deterministic Jitter.
pub struct RetryPolicy {
    pub max_attempts: u32,
    pub base_delay_ms: u64,
    pub max_delay_ms: u64,
}

impl RetryPolicy {
    pub fn delay_ms(&self, attempt: u32, seed: u64) -> u64 {
        let exp = self.base_delay_ms.saturating_mul(1u64 << attempt.min(16));
        let capped = exp.min(self.max_delay_ms);
        // SplitMix64-style deterministic jitter in [0, capped / 4]
        let mut z = seed.wrapping_add(attempt as u64).wrapping_mul(0x9E37_79B9_7F4A_7C15);
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        let jitter = z % (capped / 4 + 1);
        capped.saturating_add(jitter)
    }

    /// Only transient errors on idempotent operations may be retried.
    pub fn is_retryable_status(status_code: u16, idempotent: bool) -> bool {
        idempotent && matches!(status_code, 408 | 429 | 502 | 503 | 504)
    }
}

/// 14. Idempotency Ledger — prevents duplicate side effects under concurrent retries.
pub struct IdempotencyLedger {
    ttl: Duration,
    seen: HashMap<String, Instant>,
}

impl IdempotencyLedger {
    pub fn new(ttl: Duration) -> Self {
        Self {
            ttl,
            seen: HashMap::new(),
        }
    }

    /// Returns true if the key is new and claimed; false if already processed within TTL.
    pub fn claim(&mut self, key: &str) -> bool {
        let now = Instant::now();
        self.seen.retain(|_, exp| *exp > now);
        if self.seen.contains_key(key) {
            return false;
        }
        self.seen.insert(key.to_string(), now + self.ttl);
        true
    }
}
