//! Fast structured SIPOC envelope for Tank L3 agent <-> hook <-> result IPC.

use crate::json::write_escaped_string;

#[derive(Debug, Clone)]
pub struct SipocEnvelope {
    pub id: String,
    pub source: String,
    pub target: String,
    pub level: u8,
    pub event: String,
    pub idempotency_key: String,
    pub status: &'static str,
    pub decision: &'static str,
    pub reason: String,
    pub elapsed_us: u128,
}

impl SipocEnvelope {
    pub fn to_json(&self) -> String {
        let mut out = String::with_capacity(256);
        out.push_str("{\"schema\":\"archmatrix.sipoc.v1\",\"id\":");
        write_escaped_string(&self.id, &mut out);
        out.push_str(",\"source\":");
        write_escaped_string(&self.source, &mut out);
        out.push_str(",\"target\":");
        write_escaped_string(&self.target, &mut out);
        out.push_str(",\"level\":");
        out.push_str(&self.level.to_string());
        out.push_str(",\"event\":");
        write_escaped_string(&self.event, &mut out);
        out.push_str(",\"idempotency_key\":");
        write_escaped_string(&self.idempotency_key, &mut out);
        out.push_str(",\"status\":");
        write_escaped_string(self.status, &mut out);
        out.push_str(",\"decision\":");
        write_escaped_string(self.decision, &mut out);
        out.push_str(",\"reason\":");
        write_escaped_string(&self.reason, &mut out);
        out.push_str(",\"elapsed_us\":");
        out.push_str(&self.elapsed_us.to_string());
        out.push('}');
        out
    }
}

pub fn format_hook_response(decision: &str, reason: &str, extra_context: &str, elapsed_us: u128) -> String {
    let mut out = String::with_capacity(256);
    out.push_str("{\"hookSpecificOutput\":{\"permissionDecision\":");
    write_escaped_string(decision, &mut out);
    if !reason.is_empty() {
        out.push_str(",\"permissionDecisionReason\":");
        write_escaped_string(reason, &mut out);
    }
    if !extra_context.is_empty() {
        out.push_str(",\"additionalContext\":");
        write_escaped_string(extra_context, &mut out);
    }
    out.push_str("},\"archmatrixFast\":{\"engine\":\"rust\",\"elapsed_us\":");
    out.push_str(&elapsed_us.to_string());
    out.push_str("}}");
    out
}
