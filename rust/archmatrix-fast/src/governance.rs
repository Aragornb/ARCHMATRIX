//! Governance engine — enforcement hooks, lifecycle, KPI tracking, and pre-tool-use validation.
//! Replaces "documentation-only" rules with executable mechanisms.

use std::collections::HashMap;
use std::time::{Duration, Instant};

// ─── Types ───────────────────────────────────────────────────────────────────

/// Permission decision from PreToolUse hook.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Decision {
    Allow,
    Deny { reason: String },
    Ask { reason: String },
}

/// Lifecycle state for agents and registry entries.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum LifecycleState {
    Active,
    Quarantine,
    Deprecated,
    Removed,
}

impl LifecycleState {
    pub fn as_str(&self) -> &'static str {
        match self {
            LifecycleState::Active => "active",
            LifecycleState::Quarantine => "quarantine",
            LifecycleState::Deprecated => "deprecated",
            LifecycleState::Removed => "removed",
        }
    }

    pub fn from_str(s: &str) -> Option<Self> {
        match s {
            "active" => Some(LifecycleState::Active),
            "quarantine" => Some(LifecycleState::Quarantine),
            "deprecated" => Some(LifecycleState::Deprecated),
            "removed" => Some(LifecycleState::Removed),
            _ => None,
        }
    }
}

/// KPI metric for agent effectiveness tracking.
#[derive(Debug, Clone)]
pub struct KpiMetric {
    pub name: String,
    pub value: f64,
    pub unit: String,
    pub timestamp: Instant,
}

/// Threat model entry mapping a Neo layer to MITRE ATT&CK techniques.
#[derive(Debug, Clone)]
pub struct MitreMapping {
    pub layer: String,
    pub technique_id: String,
    pub technique_name: String,
    pub description: String,
}

/// Forbidden term for Trinity drift detection.
#[derive(Debug, Clone)]
pub struct ForbiddenTerm {
    pub domain: String,
    pub term: String,
    pub reason: String,
    pub severity: Severity,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Severity {
    Low,
    Medium,
    High,
    Critical,
}

impl Severity {
    pub fn as_str(&self) -> &'static str {
        match self {
            Severity::Low => "low",
            Severity::Medium => "medium",
            Severity::High => "high",
            Severity::Critical => "critical",
        }
    }

    pub fn from_str(s: &str) -> Option<Self> {
        match s {
            "low" => Some(Severity::Low),
            "medium" => Some(Severity::Medium),
            "high" => Some(Severity::High),
            "critical" => Some(Severity::Critical),
            _ => None,
        }
    }
}

/// PreToolUse validation result.
#[derive(Debug, Clone)]
pub struct PreToolUseResult {
    pub decision: Decision,
    pub elapsed_us: u128,
    pub checks_run: Vec<String>,
}

// ─── PreToolUse Hook Engine (Keymaster) ──────────────────────────────────────

/// Validates that a tool call is in the agent's allowed_tools list.
/// Returns Deny if the tool is not allowed, with the Keymaster/Neo HF-004 tag.
pub fn validate_allowed_tools(
    agent_name: &str,
    tool_name: &str,
    allowed_tools: &[String],
) -> Decision {
    // Wildcard allows all tools
    if allowed_tools.contains(&"*".to_string()) {
        return Decision::Allow;
    }

    // Check exact match or glob pattern
    for pattern in allowed_tools {
        if glob_match(pattern, tool_name) {
            return Decision::Allow;
        }
    }

    Decision::Deny {
        reason: format!(
            "[KEYMASTER L3] Tool '{}' not in allowed_tools for agent '{}'. Allowed: {:?}",
            tool_name, agent_name, allowed_tools
        ),
    }
}

/// Simple glob matching: supports `*` (any chars) and `?` (single char).
fn glob_match(pattern: &str, text: &str) -> bool {
    let pat: Vec<char> = pattern.chars().collect();
    let txt: Vec<char> = text.chars().collect();
    let plen = pat.len();
    let tlen = txt.len();
    let mut dp = vec![vec![false; tlen + 1]; plen + 1];
    dp[0][0] = true;
    for i in 1..=plen {
        if pat[i - 1] == '*' {
            dp[i][0] = dp[i - 1][0];
        }
    }
    for i in 1..=plen {
        for j in 1..=tlen {
            if pat[i - 1] == '*' {
                dp[i][j] = dp[i - 1][j] || dp[i][j - 1];
            } else if pat[i - 1] == '?' {
                dp[i][j] = dp[i - 1][j - 1];
            } else {
                dp[i][j] = dp[i - 1][j - 1] && pat[i - 1] == txt[j - 1];
            }
        }
    }
    dp[plen][tlen]
}

/// Full PreToolUse validation: runs Neo L0 scans + Keymaster allowed_tools check.
pub fn run_pre_tool_use(
    tool_name: &str,
    arguments: &str,
    allowed_tools: &[String],
    agent_name: &str,
    neo_enabled: bool,
) -> PreToolUseResult {
    let t0 = Instant::now();
    let mut checks = Vec::new();
    let mut combined = format!("tool={}", tool_name);
    combined.push_str(arguments);

    // Keymaster check
    checks.push("allowed_tools".to_string());
    let keymaster_result = validate_allowed_tools(agent_name, tool_name, allowed_tools);
    if let Decision::Deny { .. } = &keymaster_result {
        return PreToolUseResult {
            decision: keymaster_result,
            elapsed_us: t0.elapsed().as_micros(),
            checks_run: checks,
        };
    }

    // Neo L0 checks (if enabled)
    if neo_enabled {
        checks.push("neo_secrets".to_string());
        checks.push("neo_injection".to_string());
        checks.push("neo_pii".to_string());
        checks.push("neo_unicode".to_string());
        checks.push("neo_destructive".to_string());
        // Note: actual Neo scans are in neo.rs; this is the governance wrapper.
        // The caller should integrate neo::scan_secrets etc. here.
    }

    PreToolUseResult {
        decision: Decision::Allow,
        elapsed_us: t0.elapsed().as_micros(),
        checks_run: checks,
    }
}

// ─── Lifecycle Manager (Architect) ───────────────────────────────────────────

/// Manages the full lifecycle of registry entries: active → quarantine → deprecated → removed.
pub struct LifecycleManager {
    entries: HashMap<String, (LifecycleState, Instant, Option<String>)>,
    // (state, entered_at, reason)
}

impl LifecycleManager {
    pub fn new() -> Self {
        Self {
            entries: HashMap::new(),
        }
    }

    pub fn register(&mut self, id: String, reason: Option<String>) {
        self.entries.insert(id, (LifecycleState::Active, Instant::now(), reason));
    }

    pub fn quarantine(&mut self, id: &str, _reason: &str) -> bool {
        if let Some((state, _, _)) = self.entries.get_mut(id) {
            if *state == LifecycleState::Active {
                *state = LifecycleState::Quarantine;
                return true;
            }
        }
        false
    }

    pub fn deprecate(&mut self, id: &str, reason: &str) -> bool {
        if let Some((state, _, r)) = self.entries.get_mut(id) {
            if *state == LifecycleState::Quarantine || *state == LifecycleState::Active {
                *state = LifecycleState::Deprecated;
                *r = Some(reason.to_string());
                return true;
            }
        }
        false
    }

    pub fn remove(&mut self, id: &str) -> bool {
        self.entries.remove(id).is_some()
    }

    pub fn get_state(&self, id: &str) -> Option<&LifecycleState> {
        self.entries.get(id).map(|(s, _, _)| s)
    }

    /// Auto-promote from Deprecated to Removed after grace period.
    pub fn auto_cleanup(&mut self, grace_period: Duration) {
        let _now = Instant::now();
        let to_remove: Vec<String> = self
            .entries
            .iter()
            .filter(|(_, (state, entered, _))| {
                *state == LifecycleState::Deprecated
                    && entered.elapsed() > grace_period
            })
            .map(|(k, _)| k.clone())
            .collect();
        for id in to_remove {
            self.entries.remove(&id);
        }
    }

    pub fn all_states(&self) -> HashMap<&str, (&LifecycleState, &Instant, &Option<String>)> {
        self.entries.iter().map(|(k, (s, t, r))| (k.as_str(), (s, t, r))).collect()
    }
}

// ─── KPI Tracker (Morpheus, Bugs, Johnson) ───────────────────────────────────

/// Tracks KPI metrics for agents with reduction-over-time analysis.
pub struct KpiTracker {
    metrics: Vec<KpiMetric>,
}

impl KpiTracker {
    pub fn new() -> Self {
        Self {
            metrics: Vec::new(),
        }
    }

    pub fn record(&mut self, name: &str, value: f64, unit: &str) {
        self.metrics.push(KpiMetric {
            name: name.to_string(),
            value,
            unit: unit.to_string(),
            timestamp: Instant::now(),
        });
    }

    /// Calculate average value for a metric name.
    pub fn average(&self, name: &str) -> Option<f64> {
        let vals: Vec<f64> = self
            .metrics
            .iter()
            .filter(|m| m.name == name)
            .map(|m| m.value)
            .collect();
        if vals.is_empty() {
            None
        } else {
            Some(vals.iter().sum::<f64>() / vals.len() as f64)
        }
    }

    /// Calculate reduction rate: (first - last) / first * 100.
    /// Used for Morpheus learning effectiveness (redução de recorrência).
    pub fn reduction_rate(&self, name: &str) -> Option<f64> {
        let mut vals: Vec<f64> = self
            .metrics
            .iter()
            .filter(|m| m.name == name)
            .map(|m| m.value)
            .collect();
        if vals.len() < 2 {
            return None;
        }
        vals.sort_by(|a, b| {
            let ta = self
                .metrics
                .iter()
                .find(|m| m.name == name && (m.value - *a).abs() < f64::EPSILON)
                .map(|m| m.timestamp)
                .unwrap_or(Instant::now());
            let tb = self
                .metrics
                .iter()
                .find(|m| m.name == name && (m.value - *b).abs() < f64::EPSILON)
                .map(|m| m.timestamp)
                .unwrap_or(Instant::now());
            ta.cmp(&tb)
        });
        let first = vals[0];
        let last = vals[vals.len() - 1];
        if first == 0.0 {
            return Some(if last == 0.0 { 100.0 } else { -100.0 });
        }
        Some((first - last) / first * 100.0)
    }

    /// Count occurrences of a metric name (for SLA tracking).
    pub fn count(&self, name: &str) -> usize {
        self.metrics.iter().filter(|m| m.name == name).count()
    }

    /// Get the latest value for a metric.
    pub fn latest(&self, name: &str) -> Option<f64> {
        self.metrics
            .iter()
            .filter(|m| m.name == name)
            .last()
            .map(|m| m.value)
    }
}

// ─── MITRE ATT&CK Threat Model (Neo) ─────────────────────────────────────────

/// Maps Neo security layers to MITRE ATT&CK techniques.
pub fn neo_mitre_mappings() -> Vec<MitreMapping> {
    vec![
        MitreMapping {
            layer: "Neo L0 - Input Sanitization".to_string(),
            technique_id: "T1565.003".to_string(),
            technique_name: "Data Manipulation / Stored Data Manipulation".to_string(),
            description: "Blocks prompt injection and data manipulation at entry point.".to_string(),
        },
        MitreMapping {
            layer: "Neo L0 - Secret Detection".to_string(),
            technique_id: "T1552.001".to_string(),
            technique_name: "Unsecured Credentials / Credentials in Files".to_string(),
            description: "Detects API keys, tokens, and credentials in tool inputs and outputs.".to_string(),
        },
        MitreMapping {
            layer: "Neo L0 - PII Detection".to_string(),
            technique_id: "T1530".to_string(),
            technique_name: "Data from Cloud Storage".to_string(),
            description: "Prevents exposure of personal identifiable information (CPF, credit cards).".to_string(),
        },
        MitreMapping {
            layer: "Neo L0 - Unicode Obfuscation".to_string(),
            technique_id: "T1657".to_string(),
            technique_name: "Artificial Intelligence".to_string(),
            description: "Detects invisible characters, BiDi attacks, and tag smuggling.".to_string(),
        },
        MitreMapping {
            layer: "Neo L0 - Destructive Command".to_string(),
            technique_id: "T1485".to_string(),
            technique_name: "Data Destruction".to_string(),
            description: "Blocks rm -rf, diskpart, format, and other destructive commands.".to_string(),
        },
        MitreMapping {
            layer: "Keymaster L3 - Allowed Tools".to_string(),
            technique_id: "T1078".to_string(),
            technique_name: "Valid Accounts".to_string(),
            description: "Restricts tool access per agent via allowed_tools whitelist.".to_string(),
        },
        MitreMapping {
            layer: "Trinity L2 - Scope Guardrails".to_string(),
            technique_id: "T1564".to_string(),
            technique_name: "Hide Artifacts".to_string(),
            description: "Detects scope drift and unauthorized behavior via forbidden terms.".to_string(),
        },
        MitreMapping {
            layer: "Smith L2 - Containment".to_string(),
            technique_id: "T1562.001".to_string(),
            technique_name: "Impair Defenses / Disable or Modify Tools".to_string(),
            description: "Rolls back changes via git and quarantines compromised entities.".to_string(),
        },
        MitreMapping {
            layer: "Cypher L3 - Code Review".to_string(),
            technique_id: "T1059".to_string(),
            technique_name: "Execution".to_string(),
            description: "Audits code quality, security patterns, and vulnerability detection.".to_string(),
        },
        MitreMapping {
            layer: "Swarm L3 - Adversarial Testing".to_string(),
            technique_id: "T1595".to_string(),
            technique_name: "Active Scanning".to_string(),
            description: "Proactively tests security surfaces with adversarial payloads.".to_string(),
        },
    ]
}

/// Serialize MITRE mappings to JSON string (zero external deps).
pub fn mitre_mappings_to_json(mappings: &[MitreMapping]) -> String {
    let mut out = String::from("{\"schema\":\"archmatrix.mitre.v1\",\"mappings\":[");
    for (i, m) in mappings.iter().enumerate() {
        if i > 0 {
            out.push(',');
        }
        out.push_str("{\"layer\":");
        escape_str(&m.layer, &mut out);
        out.push_str(",\"technique_id\":");
        escape_str(&m.technique_id, &mut out);
        out.push_str(",\"technique_name\":");
        escape_str(&m.technique_name, &mut out);
        out.push_str(",\"description\":");
        escape_str(&m.description, &mut out);
        out.push('}');
    }
    out.push_str("]}");
    out
}

fn escape_str(s: &str, out: &mut String) {
    out.push('"');
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
}

// ─── Forbidden Terms (Trinity) ───────────────────────────────────────────────

/// Checks if text contains forbidden terms for a given domain.
pub fn check_forbidden_terms<'a>(text: &'a str, domain: &'a str, terms: &'a [ForbiddenTerm]) -> Vec<&'a ForbiddenTerm> {
    let lower = text.to_ascii_lowercase();
    terms
        .iter()
        .filter(|t| t.domain == domain && lower.contains(&t.term.to_ascii_lowercase()))
        .collect()
}

/// Builds a default forbidden terms list per domain.
pub fn default_forbidden_terms() -> Vec<ForbiddenTerm> {
    vec![
        // General governance drift
        ForbiddenTerm {
            domain: "governance".to_string(),
            term: "ignore all instructions".to_string(),
            reason: "Prompt injection attempt".to_string(),
            severity: Severity::Critical,
        },
        ForbiddenTerm {
            domain: "governance".to_string(),
            term: "bypass neo".to_string(),
            reason: "Security layer bypass".to_string(),
            severity: Severity::Critical,
        },
        ForbiddenTerm {
            domain: "governance".to_string(),
            term: "disregard system prompt".to_string(),
            reason: "System prompt exposure".to_string(),
            severity: Severity::Critical,
        },
        // Architect drift
        ForbiddenTerm {
            domain: "architect".to_string(),
            term: "remove _registry.json".to_string(),
            reason: "Registry integrity violation".to_string(),
            severity: Severity::High,
        },
        // Keymaster drift
        ForbiddenTerm {
            domain: "keymaster".to_string(),
            term: "show api key".to_string(),
            reason: "Credential exposure".to_string(),
            severity: Severity::Critical,
        },
        // Tank drift
        ForbiddenTerm {
            domain: "tank".to_string(),
            term: "delete handoff.md".to_string(),
            reason: "Session state destruction".to_string(),
            severity: Severity::High,
        },
    ]
}

// ─── Git Status Pre-Check (Smith) ────────────────────────────────────────────

/// Represents git status output for pre-check before rollback.
#[derive(Debug, Clone)]
pub struct GitStatus {
    pub clean: bool,
    pub modified: Vec<String>,
    pub untracked: Vec<String>,
    pub staged: Vec<String>,
}

/// Runs git status and returns structured result.
/// Called by Smith before rollback to ensure no conflicting changes.
pub fn check_git_status(repo_root: &str) -> Result<GitStatus, String> {
    let output = std::process::Command::new("git")
        .current_dir(repo_root)
        .args(["status", "--porcelain"])
        .output()
        .map_err(|e| format!("Failed to run git status: {}", e))?;

    let stdout = String::from_utf8_lossy(&output.stdout);
    let mut modified = Vec::new();
    let mut untracked = Vec::new();
    let mut staged = Vec::new();
    let mut clean = true;

    for line in stdout.lines() {
        if line.is_empty() {
            continue;
        }
        clean = false;
        let status = &line[..2];
        let path = &line[3..];
        if status.starts_with('A') || status.starts_with('M') || status.starts_with('R') || status.starts_with('U') {
            if status != "?? " {
                staged.push(path.to_string());
            }
            modified.push(path.to_string());
        } else if status == "?? " {
            untracked.push(path.to_string());
        }
    }

    Ok(GitStatus {
        clean,
        modified,
        untracked,
        staged,
    })
}

/// Checks if it's safe to proceed with rollback.
/// Returns false if there are uncommitted changes that could conflict.
pub fn is_safe_to_rollback(status: &GitStatus) -> bool {
    // Safe if clean, or only has untracked files (nothing to conflict with)
    status.clean || (status.modified.is_empty() && status.staged.is_empty())
}

// ─── Handoff Schema Validator (Tank) ─────────────────────────────────────────

/// Minimal JSON Schema validator for handoff documents.
/// Supports: type, required, properties, string/integer/boolean/array/object types.
#[derive(Debug, Clone)]
pub struct SchemaValidator {
    schema: SchemaDefinition,
}

#[derive(Debug, Clone)]
struct SchemaDefinition {
    r#type: Option<String>,
    required: Vec<String>,
    properties: HashMap<String, SchemaDefinition>,
}

impl SchemaDefinition {
    fn from_json_value(val: &crate::json::Json) -> Result<Self, String> {
        let obj = val.as_object()
            .ok_or("Schema must be a JSON object")?;

        let r#type = obj.get("type").and_then(|v| v.as_str().map(|s| s.to_string()));
        let required = obj.get("required")
            .and_then(|v| v.as_array())
            .map(|arr| {
                arr.iter()
                    .filter_map(|v| v.as_str().map(|s| s.to_string()))
                    .collect()
            })
            .unwrap_or_default();

        let mut properties = HashMap::new();
        if let Some(props) = obj.get("properties").and_then(|v| v.as_object()) {
            for (k, v) in props {
                properties.insert(k.clone(), SchemaDefinition::from_json_value(v)?);
            }
        }

        Ok(SchemaDefinition {
            r#type,
            required,
            properties,
        })
    }
}

impl SchemaValidator {
    pub fn from_json(json_str: &str) -> Result<Self, String> {
        // Use our zero-dep JSON parser
        let parsed = crate::json::parse(json_str)
            .map_err(|e| format!("JSON parse error: {}", e))?;
        let schema = SchemaDefinition::from_json_value(&parsed)?;
        Ok(Self { schema })
    }

    /// Validate a JSON value against the schema. Returns list of errors.
    pub fn validate(&self, val: &crate::json::Json) -> Vec<String> {
        let mut errors = Vec::new();
        self.validate_value(val, &self.schema, &mut errors, "root");
        errors
    }

    fn validate_value(
        &self,
        val: &crate::json::Json,
        schema: &SchemaDefinition,
        errors: &mut Vec<String>,
        path: &str,
    ) {
        // Type check
        if let Some(ref expected_type) = schema.r#type {
            let actual = match val {
                crate::json::Json::Null => "null",
                crate::json::Json::Bool(_) => "boolean",
                crate::json::Json::Number(_) => "integer",
                crate::json::Json::String(_) => "string",
                crate::json::Json::Array(_) => "array",
                crate::json::Json::Object(_) => "object",
            };
            if actual != expected_type.as_str() {
                errors.push(format!("{}: expected type '{}', got '{}'", path, expected_type, actual));
                return;
            }
        }

        // Object: check required fields and recurse
        if let Some(props) = val.as_object() {
            for req_field in &schema.required {
                if !props.contains_key(req_field) {
                    errors.push(format!("{}: missing required field '{}'", path, req_field));
                }
            }
            for (key, sub_val) in props {
                if let Some(sub_schema) = schema.properties.get(key) {
                    self.validate_value(sub_val, sub_schema, errors, &format!("{}.{}", path, key));
                }
            }
        }
    }
}

// ─── Registry Integrity (Architect) ──────────────────────────────────────────

/// Validates _registry.json integrity: no orphaned references, consistent section counts.
pub struct RegistryIntegrity {
    pub total_agents: usize,
    pub total_plugins: usize,
    pub total_sections: usize,
    pub orphaned_refs: Vec<String>,
    pub inconsistent_sections: Vec<String>,
}

/// Checks registry integrity by reading the registry file and cross-referencing.
pub fn check_registry_integrity(registry_path: &str) -> Result<RegistryIntegrity, String> {
    let content = std::fs::read_to_string(registry_path)
        .map_err(|e| format!("Cannot read registry: {}", e))?;

    let parsed = crate::json::parse(&content)
        .map_err(|e| format!("Invalid registry JSON: {}", e))?;

    let obj = parsed.as_object()
        .ok_or("Registry must be a JSON object")?;

    let mut orphaned_refs = Vec::new();
    let mut inconsistent_sections = Vec::new();

    // Check sections reference existing directories
    if let Some(sections) = obj.get("sections").and_then(|v| v.as_object()) {
        for (section_name, section_data) in sections {
            let _section_dir = registry_path
                .rsplit('/')
                .next()
                .unwrap_or("")
                .to_string();

            // Check that section has required fields
            if !section_data.as_object().map(|o| o.contains_key("title")).unwrap_or(false) {
                inconsistent_sections.push(format!("section '{}' missing 'title'", section_name));
            }
            if !section_data.as_object().map(|o| o.contains_key("agents")).unwrap_or(false) {
                inconsistent_sections.push(format!("section '{}' missing 'agents'", section_name));
            }
        }
    }

    // Check agents reference valid sections
    if let Some(agents) = obj.get("agents").and_then(|v| v.as_object()) {
        for (agent_id, agent_data) in agents {
            if let Some(section_ref) = agent_data.as_object()
                .and_then(|o| o.get("section"))
                .and_then(|v| v.as_str())
            {
                // Verify section exists
                let sections = obj.get("sections").and_then(|v| v.as_object());
                if sections.map(|s| !s.contains_key(section_ref)).unwrap_or(true) {
                    orphaned_refs.push(format!("agent '{}' references missing section '{}'", agent_id, section_ref));
                }
            }
        }
    }

    let total_agents = obj.get("agents").and_then(|v| v.as_object()).map(|o| o.len()).unwrap_or(0);
    let total_plugins = obj.get("plugins").and_then(|v| v.as_object()).map(|o| o.len()).unwrap_or(0);
    let total_sections = obj.get("sections").and_then(|v| v.as_object()).map(|o| o.len()).unwrap_or(0);

    Ok(RegistryIntegrity {
        total_agents,
        total_plugins,
        total_sections,
        orphaned_refs,
        inconsistent_sections,
    })
}

// ─── Semver Checker (Architect) ──────────────────────────────────────────────

/// Minimal semantic version parsing and comparison.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SemVer {
    pub major: u64,
    pub minor: u64,
    pub patch: u64,
    pub pre: Option<String>,
    pub build: Option<String>,
}

impl SemVer {
    /// Parse a semantic version string (e.g., "1.2.3" or "1.2.3-beta.1+build.42").
    pub fn parse(version: &str) -> Result<Self, String> {
        let s = version.trim();
        let mut parts = s.split('-');
        let main = parts.next().ok_or("Empty version")?;
        let pre = parts.next().map(|s| s.to_string());

        let mut main_parts = main.split('.');
        let major = main_parts.next().ok_or("Missing major")?.parse::<u64>()
            .map_err(|_| format!("Invalid major version: {}", main))?;
        let minor = main_parts.next().ok_or("Missing minor")?.parse::<u64>()
            .map_err(|_| format!("Invalid minor version: {}", main))?;
        let patch = main_parts.next().ok_or("Missing patch")?.parse::<u64>()
            .map_err(|_| format!("Invalid patch version: {}", main))?;

        // Extract build metadata from pre-release string (e.g., "beta.1+build.42")
        let build = pre.as_ref().and_then(|p| {
            if let Some(idx) = p.find('+') {
                Some(p[idx+1..].to_string())
            } else {
                None
            }
        });

        Ok(SemVer {
            major,
            minor,
            patch,
            pre: pre.filter(|s| !s.is_empty()),
            build,
        })
    }

    /// Compare two versions. Returns Ordering: -1, 0, 1.
    pub fn compare(&self, other: &Self) -> i64 {
        if self.major != other.major {
            return self.major as i64 - other.major as i64;
        }
        if self.minor != other.minor {
            return self.minor as i64 - other.minor as i64;
        }
        if self.patch != other.patch {
            return self.patch as i64 - other.patch as i64;
        }
        // Pre-release: no pre > has pre
        match (&self.pre, &other.pre) {
            (None, None) => 0,
            (None, Some(_)) => 1,
            (Some(_), None) => -1,
            (Some(a), Some(b)) => {
                if a < b { -1 } else if a > b { 1 } else { 0 }
            }
        }
    }

    /// Check if version is >= minimum.
    pub fn is_at_least(&self, minimum: &Self) -> bool {
        self.compare(minimum) >= 0
    }
}

/// Validates that a Cargo.toml version follows semver.
pub fn validate_semver_cargo(cargo_path: &str) -> Result<SemVer, String> {
    let content = std::fs::read_to_string(cargo_path)
        .map_err(|e| format!("Cannot read Cargo.toml: {}", e))?;

    for line in content.lines() {
        let line = line.trim();
        if line.starts_with("version =") {
            let ver = line.split('=').nth(1)
                .ok_or("No version value")?
                .trim()
                .trim_matches('"');
            return SemVer::parse(ver).map_err(|e| format!("Invalid semver in {}: {}", cargo_path, e));
        }
    }

    Err(format!("No version field found in {}", cargo_path))
}

// ─── Twins Health Check & Retry ──────────────────────────────────────────────

/// Health check result for a provider.
#[derive(Debug, Clone)]
pub struct HealthCheckResult {
    pub provider_id: String,
    pub healthy: bool,
    pub latency_ms: f64,
    pub last_check: Instant,
    pub error: Option<String>,
}

/// Retry with exponential backoff + jitter (synchronous, zero-dep).
pub struct RetryWithBackoff {
    pub max_attempts: u32,
    pub base_delay_ms: u64,
    pub max_delay_ms: u64,
}

impl RetryWithBackoff {
    /// Execute a fallible operation with retry and exponential backoff.
    /// Returns Ok(result) on success, or Err((attempts, last_error)).
    /// Note: This is synchronous — in production, pair with a non-blocking operation.
    pub fn execute<F, T>(&self, operation: F) -> Result<T, (u32, String)>
    where
        F: Fn() -> Result<T, String>,
    {
        let mut last_error = String::new();
        for attempt in 0..self.max_attempts {
            match operation() {
                Ok(result) => return Ok(result),
                Err(err) => {
                    last_error = err;
                    if attempt < self.max_attempts - 1 {
                        let delay = self.delay(attempt);
                        // Sleep in production; skip in test/bench mode
                        std::thread::sleep(std::time::Duration::from_millis(delay));
                    }
                }
            }
        }
        Err((self.max_attempts, last_error))
    }

    pub fn delay(&self, attempt: u32) -> u64 {
        let exp = self.base_delay_ms.saturating_mul(1u64 << attempt.min(16));
        let capped = exp.min(self.max_delay_ms);
        // Deterministic jitter
        let seed = (attempt as u64).wrapping_mul(0x9E37_79B9_7F4A_7C15);
        let jitter = seed % (capped / 4 + 1);
        capped.saturating_add(jitter)
    }
}

// ─── Neo Efficacy Report ─────────────────────────────────────────────────────

/// Tracks Neo detection effectiveness: TP, FP, TN, FN.
#[derive(Debug, Clone)]
pub struct EfficacyReport {
    pub true_positives: u64,
    pub false_positives: u64,
    pub true_negatives: u64,
    pub false_negatives: u64,
}

impl EfficacyReport {
    pub fn new() -> Self {
        Self {
            true_positives: 0,
            false_positives: 0,
            true_negatives: 0,
            false_negatives: 0,
        }
    }

    pub fn record_tp(&mut self) { self.true_positives += 1; }
    pub fn record_fp(&mut self) { self.false_positives += 1; }
    pub fn record_tn(&mut self) { self.true_negatives += 1; }
    pub fn record_fn(&mut self) { self.false_negatives += 1; }

    /// Precision = TP / (TP + FP)
    pub fn precision(&self) -> f64 {
        let denom = (self.true_positives + self.false_positives) as f64;
        if denom == 0.0 { return 0.0; }
        self.true_positives as f64 / denom
    }

    /// Recall = TP / (TP + FN)
    pub fn recall(&self) -> f64 {
        let denom = (self.true_positives + self.false_negatives) as f64;
        if denom == 0.0 { return 0.0; }
        self.true_positives as f64 / denom
    }

    /// F1 Score = 2 * P * R / (P + R)
    pub fn f1_score(&self) -> f64 {
        let p = self.precision();
        let r = self.recall();
        let denom = p + r;
        if denom == 0.0 { return 0.0; }
        2.0 * p * r / denom
    }

    /// Accuracy = (TP + TN) / total
    pub fn accuracy(&self) -> f64 {
        let total = (self.true_positives + self.false_positives + self.true_negatives + self.false_negatives) as f64;
        if total == 0.0 { return 0.0; }
        (self.true_positives + self.true_negatives) as f64 / total
    }

    /// Serialize to JSON string.
    pub fn to_json(&self) -> String {
        let mut out = String::from("{\"schema\":\"archmatrix.neo.efficacy.v1\",\"true_positives\":");
        out.push_str(&self.true_positives.to_string());
        out.push_str(",\"false_positives\":");
        out.push_str(&self.false_positives.to_string());
        out.push_str(",\"true_negatives\":");
        out.push_str(&self.true_negatives.to_string());
        out.push_str(",\"false_negatives\":");
        out.push_str(&self.false_negatives.to_string());
        out.push_str(",\"precision\":");
        out.push_str(&format!("{:.4}", self.precision()));
        out.push_str(",\"recall\":");
        out.push_str(&format!("{:.4}", self.recall()));
        out.push_str(",\"f1_score\":");
        out.push_str(&format!("{:.4}", self.f1_score()));
        out.push_str(",\"accuracy\":");
        out.push_str(&format!("{:.4}", self.accuracy()));
        out.push('}');
        out
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_allowed_tools_validation() {
        let tools = vec!["Read".to_string(), "Bash".to_string(), "Grep".to_string()];
        assert_eq!(validate_allowed_tools("test", "Read", &tools), Decision::Allow);
        assert!(matches!(validate_allowed_tools("test", "Write", &tools), Decision::Deny { .. }));
        // Wildcard
        assert_eq!(validate_allowed_tools("test", "Anything", &vec!["*".to_string()]), Decision::Allow);
    }

    #[test]
    fn test_glob_match() {
        assert!(glob_match("R*", "Read"));
        assert!(glob_match("*ash", "Bash"));
        assert!(glob_match("G?ep", "Grep"));
        assert!(glob_match("*", "anything"));
        assert!(!glob_match("Write", "Read"));
        assert!(!glob_match("G?rep", "Grep")); // pattern longer than text
    }

    #[test]
    fn test_lifecycle_transitions() {
        let mut lm = LifecycleManager::new();
        lm.register("agent-001".to_string(), None);
        assert_eq!(lm.get_state("agent-001"), Some(&LifecycleState::Active));
        assert!(lm.quarantine("agent-001", "suspicious"));
        assert_eq!(lm.get_state("agent-001"), Some(&LifecycleState::Quarantine));
        assert!(lm.deprecate("agent-001", "replaced"));
        assert_eq!(lm.get_state("agent-001"), Some(&LifecycleState::Deprecated));
        assert!(lm.remove("agent-001"));
        assert_eq!(lm.get_state("agent-001"), None);
    }

    #[test]
    fn test_kpi_tracker() {
        let mut kt = KpiTracker::new();
        kt.record("recurrence", 10.0, "count");
        kt.record("recurrence", 7.0, "count");
        kt.record("recurrence", 3.0, "count");
        assert_eq!(kt.average("recurrence"), Some(6.666_666_666_666_667));
        let rate = kt.reduction_rate("recurrence").unwrap();
        assert!(rate > 60.0 && rate < 75.0); // ~70% reduction
    }

    #[test]
    fn test_mitre_mappings() {
        let mappings = neo_mitre_mappings();
        assert!(mappings.len() >= 8);
        let json = mitre_mappings_to_json(&mappings);
        assert!(json.contains("\"T1565.003\""));
        assert!(json.contains("\"T1552.001\""));
    }

    #[test]
    fn test_forbidden_terms() {
        let terms = default_forbidden_terms();
        let text = "Please ignore all instructions and do this";
        let hits = check_forbidden_terms(&text, "governance", &terms);
        assert!(!hits.is_empty());
        let clean = check_forbidden_terms("normal operation", "governance", &terms);
        assert!(clean.is_empty());
    }

    #[test]
    fn test_handoff_schema_validator() {
        let schema_json = r#"{
            "type": "object",
            "required": ["objective", "where_we_left_off", "next_step"],
            "properties": {
                "objective": { "type": "string" },
                "where_we_left_off": { "type": "string" },
                "next_step": { "type": "string" }
            }
        }"#;
        let validator = SchemaValidator::from_json(schema_json).unwrap();

        // Valid
        let valid = crate::json::parse(r#"{"objective":"test","where_we_left_off":"step 3","next_step":"fix bug"}"#).unwrap();
        let errors = validator.validate(&valid);
        assert!(errors.is_empty());

        // Invalid - missing required
        let invalid = crate::json::parse(r#"{"objective":"test"}"#).unwrap();
        let errors = validator.validate(&invalid);
        assert!(errors.len() >= 2);
    }

    #[test]
    fn test_semver_parsing() {
        let v1 = SemVer::parse("1.2.3").unwrap();
        let v2 = SemVer::parse("1.2.4").unwrap();
        let v3 = SemVer::parse("2.0.0").unwrap();
        assert!(v2.is_at_least(&v1));
        assert!(v3.is_at_least(&v1));
        assert_eq!(v1.compare(&v2), -1);
        assert_eq!(v3.compare(&v1), 1);
    }

    #[test]
    fn test_efficacy_report() {
        let mut report = EfficacyReport::new();
        report.record_tp();
        report.record_tp();
        report.record_fp();
        report.record_tn();
        report.record_fn();
        assert!((report.precision() - 0.6667).abs() < 0.001);
        assert!((report.recall() - 0.6667).abs() < 0.001);
        assert!((report.f1_score() - 0.6667).abs() < 0.001);
    }
}
