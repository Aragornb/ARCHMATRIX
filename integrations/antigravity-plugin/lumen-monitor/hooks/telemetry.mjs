import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const MAX_LOG_BYTES = 1_500_000;
const KEEP_LINES = 1500;
const IGNORED_TOOLS = new Set(['lumen_get_snapshot', 'lumen_get_activity_detail']);

function unwrapArg(val) {
  if (typeof val !== 'string') return val;
  const trimmed = val.trim();
  if ((trimmed.startsWith('"') && trimmed.endsWith('"')) || (trimmed.startsWith('{') && trimmed.endsWith('}'))) {
    try {
      return JSON.parse(trimmed);
    } catch {
      return val;
    }
  }
  return val;
}

function getDataDir() {
  if (process.env.PLUGIN_DATA && process.env.PLUGIN_DATA.trim()) {
    return process.env.PLUGIN_DATA.trim();
  }
  const appData = process.env.ANTIGRAVITY_APP_DATA_DIR && process.env.ANTIGRAVITY_APP_DATA_DIR.trim()
    ? process.env.ANTIGRAVITY_APP_DATA_DIR.trim()
    : path.join(os.homedir(), '.gemini', 'antigravity');
  return path.join(appData, 'plugin_data', 'lumen-monitor');
}

function extractPathMetadata(rawPath) {
  if (typeof rawPath !== 'string' || !rawPath) return null;
  const norm = rawPath.replace(/\\/g, '/');
  const pluginMatch = norm.match(/\/\.gemini\/config\/plugins\/([^/]+)(?:\/(skills|agents)\/([^/]+))?/i);
  if (pluginMatch) {
    return {
      plugin: pluginMatch[1],
      subKind: pluginMatch[2] ? pluginMatch[2].toLowerCase() : null,
      subName: pluginMatch[3] ? pluginMatch[3].replace(/\.md$/i, '') : null,
    };
  }
  const builtinMatch = norm.match(/\/builtin\/skills\/([^/]+)/i);
  if (builtinMatch) {
    return { plugin: 'antigravity-builtin', subKind: 'skills', subName: builtinMatch[1] };
  }
  const localSkillMatch = norm.match(/\/\.agents\/(skills|rules)\/([^/]+)/i);
  if (localSkillMatch) {
    return { plugin: 'workspace-agents', subKind: localSkillMatch[1], subName: localSkillMatch[2] };
  }
  return null;
}

function buildEvent(payload) {
  const hookEventName = String(payload.hookEventName || 'Unknown');
  const conversationId = String(payload.conversationId || '');
  if (!conversationId) return null;

  const workspace = Array.isArray(payload.workspacePaths) && payload.workspacePaths[0]
    ? path.basename(String(payload.workspacePaths[0]).replace(/[\\/]+$/, ''))
    : (payload.cwd ? path.basename(String(payload.cwd).replace(/[\\/]+$/, '')) : '');

  const base = {
    ts: Date.now(),
    iso: new Date().toISOString(),
    conversationId,
    hookEvent: hookEventName,
    model: typeof payload.modelName === 'string' ? payload.modelName : '',
    workspace,
    stepIdx: typeof payload.stepIdx === 'number' ? payload.stepIdx : null,
  };

  if (hookEventName === 'PostToolUse' && payload.toolCall) {
    const tc = payload.toolCall;
    const toolName = String(tc.name || '');
    if (IGNORED_TOOLS.has(toolName)) return null;

    const args = tc.args && typeof tc.args === 'object' ? tc.args : {};
    const status = payload.error ? 'error' : 'ok';

    if (toolName === 'invoke_subagent') {
      const typeName = String(unwrapArg(args.TypeName) || 'subagent');
      const role = String(unwrapArg(args.Role) || '');
      return {
        ...base,
        tool: toolName,
        kind: 'agent',
        entityId: `agent:${typeName}`,
        entityName: typeName,
        role,
        action: 'subagent',
        status,
      };
    }

    if (toolName === 'call_mcp_tool') {
      const serverName = String(unwrapArg(args.ServerName) || 'mcp');
      const mcpTool = String(unwrapArg(args.ToolName) || '');
      return {
        ...base,
        tool: toolName,
        kind: 'mcp',
        serverName,
        mcpTool,
        action: mcpTool ? `mcp:${mcpTool}` : 'mcp',
        status,
      };
    }

    if (toolName === 'read_file' || toolName === 'edit_file' || toolName === 'write_file') {
      const targetPath = String(unwrapArg(args.Path) || '');
      const meta = extractPathMetadata(targetPath);
      if (meta) {
        return {
          ...base,
          tool: toolName,
          kind: 'plugin',
          pluginDir: meta.plugin,
          subKind: meta.subKind,
          subName: meta.subName,
          action: meta.subName ? `${meta.subKind === 'agents' ? 'agent' : 'skill'}:${meta.subName}` : toolName,
          status,
        };
      }
    }

    if (toolName === 'swarm' || toolName === 'send_message') {
      return {
        ...base,
        tool: toolName,
        kind: 'agent',
        entityId: 'agent:antigravity-core',
        entityName: 'antigravity-core',
        action: toolName,
        status,
      };
    }

    return {
      ...base,
      tool: toolName,
      kind: 'agent',
      entityId: 'agent:antigravity-core',
      entityName: 'antigravity-core',
      action: toolName,
      status,
    };
  }

  return {
    ...base,
    tool: hookEventName.toLowerCase(),
    kind: 'agent',
    entityId: 'agent:antigravity-core',
    entityName: 'antigravity-core',
    action: hookEventName,
    status: payload.error ? 'error' : 'ok',
  };
}

function appendWithRotation(filePath, line) {
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
  fs.appendFileSync(filePath, line + '\n', 'utf8');
  try {
    const st = fs.statSync(filePath);
    if (st.size > MAX_LOG_BYTES) {
      const content = fs.readFileSync(filePath, 'utf8');
      const lines = content.split(/\r?\n/).filter(Boolean);
      const trimmed = lines.slice(-KEEP_LINES).join('\n') + '\n';
      const tmp = `${filePath}.tmp`;
      fs.writeFileSync(tmp, trimmed, 'utf8');
      fs.renameSync(tmp, filePath);
    }
  } catch {
    // Best-effort rotation
  }
}

async function main() {
  let raw = '';
  try {
    raw = fs.readFileSync(0, 'utf8');
  } catch {
    raw = '';
  }

  if (raw.trim()) {
    try {
      const payload = JSON.parse(raw);
      const event = buildEvent(payload);
      if (event) {
        const logPath = path.join(getDataDir(), 'activity-stream.jsonl');
        appendWithRotation(logPath, JSON.stringify(event));
      }
    } catch {
      // Fail-open: never block Antigravity hooks
    }
  }

  process.stdout.write('{}');
}

main().catch(() => {
  try {
    process.stdout.write('{}');
  } catch {
    // ignore
  }
  process.exit(0);
});
