import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { DatabaseSync } from 'node:sqlite';

const IGNORED_TOOLS = new Set(['lumen_get_snapshot', 'lumen_get_activity_detail']);
const INVENTORY_TTL_MS = 10_000;
const RUNNING_THRESHOLD_MS = 25_000;
const RECENT_THRESHOLD_MS = 5 * 60_000;
const ACTIVE_BEAM_MS = 45_000;

const NATIVE_AGENTS = [
  { id: 'agent:antigravity-core', name: 'Antigravity Core', rawName: 'antigravity-core', source: 'builtin', description: 'Agente principal de orquestracao e ferramentas nativas.' },
  { id: 'agent:research', name: 'research', rawName: 'research', source: 'builtin', description: 'Subagente de pesquisa somente leitura.' },
  { id: 'agent:browser', name: 'browser', rawName: 'browser', source: 'builtin', description: 'Subagente de automacao e inspecao no Chrome.' },
  { id: 'agent:image-generator', name: 'image-generator', rawName: 'image-generator', source: 'builtin', description: 'Subagente de geracao e edicao de imagens.' },
  { id: 'agent:self', name: 'self', rawName: 'self', source: 'builtin', description: 'Subagente com configuracao completa herdada.' },
];

const AGENT_COLORS = ['#4CC38A'];
const PLUGIN_COLORS = ['#38BDF8'];

const MATRIX_AGENT_LEVELS = {
  neo: 0,
  oracle: 1,
  architect: 1,
  morpheus: 2,
  trinity: 2,
  smith: 2,
  niobe: 3,
  cypher: 3,
  merovingian: 3,
  brown: 3,
  jones: 3,
  jackson: 3,
  johnson: 3,
  thompson: 3,
  bugs: 3,
  tank: 3,
  keymaster: 3,
};

const GOVERNANCE_PLUGIN_DIRS = ['archmatrix-governance', 'matrix-governance'];
const GOVERNANCE_PLUGIN_SET = new Set(GOVERNANCE_PLUGIN_DIRS);
const isGovernancePluginDir = (dirName) => GOVERNANCE_PLUGIN_SET.has(String(dirName || ''));
const getGovernanceFrameworkLabel = (dirName) => (String(dirName || '') === 'matrix-governance' ? 'MATRIX' : 'ARCHMATRIX');

export function normalizeEntitySlug(name) {
  return String(name || '')
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
}

function resolveAgentEntity(rawName, inventory) {
  const raw = String(rawName || '').trim() || 'subagent';
  const lower = raw.toLowerCase();
  const slug = normalizeEntitySlug(raw);
  const canonicalId = inventory?.agentAliasToId?.get(lower)
    || inventory?.agentAliasToId?.get(slug)
    || `agent:${slug || lower}`;
  const ent = inventory?.entities?.get(canonicalId);
  return {
    entityId: canonicalId,
    entityName: ent?.name || raw,
  };
}

function resolveMcpEntity(serverName, mcpTool, fallbackAction, inventory) {
  const pluginDir = inventory.mcpServerToPlugin.get(serverName)
    || [...inventory.mcpServerToPlugin.entries()].find(([k]) => serverName.endsWith(`_${k}`) || k === serverName)?.[1];
  if (pluginDir) {
    const entityId = `plugin:${pluginDir}`;
    return {
      entityId,
      entityName: inventory.entities.get(entityId)?.name || pluginDir,
      kind: 'plugin',
      action: mcpTool ? `mcp:${mcpTool}` : `mcp:${serverName}`,
    };
  }
  return {
    entityId: `plugin:mcp:${serverName}`,
    entityName: serverName,
    kind: 'plugin',
    action: mcpTool ? `mcp:${mcpTool}` : fallbackAction,
  };
}

function resolvePluginPathEntity(pDir, subKind, subName, toolName, inventory) {
  if (subKind === 'agents' && subName) {
    const resolved = resolveAgentEntity(subName, inventory);
    return {
      entityId: resolved.entityId,
      entityName: resolved.entityName,
      kind: 'agent',
      isSubagent: true,
      action: `agent-spec:${subName}`,
    };
  }
  if ((pDir === 'antigravity-builtin' || pDir === 'workspace-agents') && subKind === 'skills' && subName) {
    const skSlug = normalizeEntitySlug(subName) || subName.toLowerCase();
    return {
      entityId: `skill:${skSlug}`,
      entityName: subName,
      kind: 'skill',
      isSubagent: false,
      action: `skill:${subName}`,
    };
  }
  const entityId = `plugin:${pDir}`;
  return {
    entityId,
    entityName: inventory.entities.get(entityId)?.name || pDir,
    kind: 'plugin',
    isSubagent: false,
    action: subKind === 'skills' && subName ? `skill:${subName}` : toolName,
  };
}

const BEHAVIOR_COLORS = {
  agent_stable: '#4CC38A',
  skill_stable: '#38BDF8',
  receiving: '#F97316',
  sending: '#FACC15',
  protecting: '#E5484D',
};

function classifyBehavior({ kind, action, tool, status, behaviorOverride, active }) {
  if (behaviorOverride && BEHAVIOR_COLORS[behaviorOverride]) {
    return behaviorOverride;
  }

  const actStr = `${tool || ''} ${action || ''}`.trim();

  if (
    status === 'error'
    || status === 'blocked'
    || status === 'denied'
    || /\b(block|blocked|deny|denied|alert|incident|containment|guard-alert|drift-alert|quarantine|rollback|kill|kill_all|firewall|security-alert|rejected)\b/i.test(actStr)
  ) {
    return 'protecting';
  }

  if (active) {
    if (
      /^(read_|get_|list_|search_|find|query|lookup|fetch|load|inspect|check|count|view|receive|poll|aggregate)/i.test(actStr)
      || /\b(read_file|search_web|list_resources|read_resource|list_plugin_accounts|skill:|entry-audit|triage|section:|audit:|feedback)\b/i.test(actStr)
    ) {
      return 'receiving';
    }
    if (
      /^(write_|edit_|send_|invoke_|create_|update_|delete_|run_|exec|post|push|publish|dispatch|emit|call_|ask_|swarm|open_)/i.test(actStr)
      || /\b(write_file|edit_file|send_message|invoke_subagent|run_command|call_mcp_tool|update_steps|ask_question|subagent:|mentor-L4|coord:|bus:push|bus:interactive|neo-learning)\b/i.test(actStr)
    ) {
      return 'sending';
    }
  }

  return kind === 'agent' ? 'agent_stable' : 'skill_stable';
}

function hashString(str) {
  let h = 2166136261;
  for (let i = 0; i < str.length; i += 1) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

function pickColor(id, kind) {
  const palette = kind === 'plugin' ? PLUGIN_COLORS : AGENT_COLORS;
  return palette[hashString(id) % palette.length];
}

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

function parseJsonc(text) {
  try {
    return JSON.parse(text);
  } catch {
    const stripped = text
      .replace(/\/\*[\s\S]*?\*\//g, '')
      .replace(/^\s*\/\/.*$/gm, '')
      .replace(/,\s*([}\]])/g, '$1');
    return JSON.parse(stripped);
  }
}

function parseFrontmatter(mdText) {
  const match = mdText.match(/^---\r?\n([\s\S]*?)\r?\n---/);
  if (!match) return {};
  const meta = {};
  for (const line of match[1].split(/\r?\n/)) {
    const kv = line.match(/^([A-Za-z0-9_-]+):\s*(.+)$/);
    if (kv) {
      meta[kv[1].trim()] = kv[2].trim().replace(/^["']|["']$/g, '');
    }
  }
  return meta;
}

function parseTimestampMs(raw) {
  if (!raw) return 0;
  if (typeof raw === 'number') return raw > 1e12 ? raw : raw * 1000;
  const s = String(raw).trim();
  if (!s || s.startsWith('0001-01-01')) return 0;
  const normalized = s.includes('T') ? s : s.replace(' ', 'T');
  const ms = Date.parse(normalized);
  return Number.isNaN(ms) ? 0 : ms;
}

function extractWorkspaceName(workspaceUrisRaw) {
  if (!workspaceUrisRaw) return '';
  try {
    const arr = typeof workspaceUrisRaw === 'string' ? JSON.parse(workspaceUrisRaw) : workspaceUrisRaw;
    if (Array.isArray(arr) && arr.length > 0) {
      const decoded = decodeURIComponent(String(arr[0])).replace(/^file:\/+/i, '').replace(/[\\/]+$/, '');
      return path.basename(decoded) || decoded;
    }
  } catch {
    // ignore
  }
  return '';
}

function cleanTitle(rawTitle, id) {
  if (!rawTitle) return `Sessao ${id.slice(0, 8)}`;
  return String(rawTitle).replace(/\s+/g, ' ').trim() || `Sessao ${id.slice(0, 8)}`;
}

function getModelTokenLimit(modelId) {
  const m = String(modelId || '').toLowerCase();
  if (!m) return 1_000_000;
  if (m.includes('gemini-1.5-pro')) return 2_000_000;
  if (m.includes('gemini')) return 1_000_000;
  if (m.includes('claude')) {
    if (m.includes('1m')) return 1_000_000;
    return 200_000;
  }
  if (m.includes('gpt-4.1') || m.includes('gpt-5')) return 1_000_000;
  if (m.includes('o1') || m.includes('o3') || m.includes('o4')) return 200_000;
  if (m.includes('gpt-4')) return 128_000;
  return 1_000_000;
}

function formatModelLabel(modelId) {
  const raw = String(modelId || '').trim();
  if (!raw) return 'Sem modelo';
  const parts = raw.split(/[-_]+/).filter(Boolean);
  const formatted = parts.map((p) => {
    if (/^\d+(\.\d+)*$/.test(p)) return p;
    if (p.toLowerCase() === 'gpt') return 'GPT';
    return p.charAt(0).toUpperCase() + p.slice(1);
  });
  const last = formatted[formatted.length - 1];
  if (formatted.length > 2 && ['Low', 'Medium', 'High', 'Max', 'Fast', 'Thinking'].includes(last)) {
    return `${formatted.slice(0, -1).join(' ')} (${last})`;
  }
  return formatted.join(' ');
}

export function createTelemetryEngine(options = {}) {
  const homeDir = options.homeDir || os.homedir();
  const configDir = options.configDir || path.join(homeDir, '.gemini', 'config');
  const appDataDir = options.appDataDir || process.env.ANTIGRAVITY_APP_DATA_DIR || path.join(homeDir, '.gemini', 'antigravity');
  const dataDir = options.dataDir || process.env.PLUGIN_DATA || path.join(appDataDir, 'plugin_data', 'lumen-monitor');

  let cachedInventory = null;
  let inventoryAt = 0;
  const transcriptCache = new Map();

  function loadInventory(force = false) {
    const now = Date.now();
    if (!force && cachedInventory && now - inventoryAt < INVENTORY_TTL_MS) {
      return cachedInventory;
    }

    const pluginsDir = path.join(configDir, 'plugins');
    const configPath = path.join(configDir, 'config.json');
    let configPlugins = {};
    try {
      if (fs.existsSync(configPath)) {
        const cfg = JSON.parse(fs.readFileSync(configPath, 'utf8'));
        if (cfg && typeof cfg.plugins === 'object') {
          configPlugins = cfg.plugins;
        }
      }
    } catch {
      // ignore
    }

    const entities = new Map();
    const mcpServerToPlugin = new Map();
    const skillToPlugin = new Map();
    const agentToPlugin = new Map();
    const agentAliasToId = new Map();

    for (const nat of NATIVE_AGENTS) {
      const slug = normalizeEntitySlug(nat.rawName || nat.name);
      agentAliasToId.set(String(nat.name).toLowerCase(), nat.id);
      if (nat.rawName) agentAliasToId.set(String(nat.rawName).toLowerCase(), nat.id);
      if (slug) agentAliasToId.set(slug, nat.id);
      entities.set(nat.id, {
        id: nat.id,
        kind: 'agent',
        name: nat.name,
        rawName: nat.rawName,
        source: nat.source,
        pluginDir: null,
        enabled: true,
        color: pickColor(nat.id, 'agent'),
        description: nat.description,
        skillsCount: 0,
        agentsCount: 0,
        mcpServers: [],
        hasHooks: false,
      });
    }

    if (fs.existsSync(pluginsDir)) {
      let dirs = [];
      try {
        dirs = fs.readdirSync(pluginsDir, { withFileTypes: true }).filter((d) => d.isDirectory());
        dirs.sort((a, b) => {
          const pa = a.name === 'archmatrix-governance' ? 0 : (a.name === 'matrix-governance' ? 2 : 1);
          const pb = b.name === 'archmatrix-governance' ? 0 : (b.name === 'matrix-governance' ? 2 : 1);
          return pa - pb || a.name.localeCompare(b.name);
        });
      } catch {
        dirs = [];
      }

      for (const dirEntry of dirs) {
        const dirName = dirEntry.name;
        const pDir = path.join(pluginsDir, dirName);
        const manifestPath = path.join(pDir, 'plugin.json');
        let manifest = {};
        if (fs.existsSync(manifestPath)) {
          try {
            manifest = parseJsonc(fs.readFileSync(manifestPath, 'utf8'));
          } catch {
            manifest = {};
          }
        }

        const pluginName = manifest.name || dirName;
        const displayName = manifest.displayName || pluginName;
        const cfgState = configPlugins[dirName];
        const enabled = cfgState && typeof cfgState.enabled === 'boolean'
          ? cfgState.enabled
          : manifest.disabled !== true;

        // Skills
        const skills = [];
        const skillsDir = path.join(pDir, 'skills');
        if (fs.existsSync(skillsDir)) {
          try {
            for (const sd of fs.readdirSync(skillsDir, { withFileTypes: true })) {
              if (!sd.isDirectory()) continue;
              const skillMd = path.join(skillsDir, sd.name, 'SKILL.md');
              let skillName = sd.name;
              if (fs.existsSync(skillMd)) {
                const fm = parseFrontmatter(fs.readFileSync(skillMd, 'utf8').slice(0, 1200));
                if (fm.name) skillName = fm.name;
              }
              skills.push(skillName);
              skillToPlugin.set(skillName, dirName);
              skillToPlugin.set(sd.name, dirName);
            }
          } catch {
            // ignore
          }
        }

        // MCP servers
        const mcpServers = [];
        const mcpPath = path.join(pDir, 'mcp_config.json');
        if (fs.existsSync(mcpPath)) {
          try {
            const mc = parseJsonc(fs.readFileSync(mcpPath, 'utf8'));
            const srvObj = mc && mc.mcpServers ? mc.mcpServers : {};
            for (const srvName of Object.keys(srvObj)) {
              mcpServers.push(srvName);
              mcpServerToPlugin.set(srvName, dirName);
              mcpServerToPlugin.set(`${pluginName}_${srvName}`, dirName);
              mcpServerToPlugin.set(`${dirName}_${srvName}`, dirName);
            }
          } catch {
            // ignore
          }
        }

        // Agents
        const agents = [];
        const agentsDir = path.join(pDir, 'agents');
        if (fs.existsSync(agentsDir)) {
          try {
            for (const af of fs.readdirSync(agentsDir, { withFileTypes: true })) {
              if (!af.isFile() || !af.name.endsWith('.md')) continue;
              const rawStem = af.name.replace(/\.md$/i, '');
              let agentName = rawStem;
              let agentDesc = '';
              try {
                const fm = parseFrontmatter(fs.readFileSync(path.join(agentsDir, af.name), 'utf8').slice(0, 1200));
                if (fm.name) agentName = fm.name;
                if (fm.description) agentDesc = fm.description;
              } catch {
                // ignore
              }
              agents.push(agentName);
              agentToPlugin.set(agentName, dirName);
              agentToPlugin.set(rawStem, dirName);

              const agentSlug = normalizeEntitySlug(agentName) || rawStem.toLowerCase();
              const agentId = `agent:${agentSlug}`;
              agentAliasToId.set(String(agentName).toLowerCase(), agentId);
              agentAliasToId.set(rawStem.toLowerCase(), agentId);
              agentAliasToId.set(agentSlug, agentId);

              const isMatrixAgent = isGovernancePluginDir(dirName);
              const existingAgent = entities.get(agentId);
              if (existingAgent && existingAgent.pluginDir === 'archmatrix-governance' && dirName === 'matrix-governance') {
                continue;
              }
              const matrixLevel = isMatrixAgent
                ? (MATRIX_AGENT_LEVELS[agentName.toLowerCase()] ?? MATRIX_AGENT_LEVELS[rawStem.toLowerCase()] ?? 3)
                : null;
              entities.set(agentId, {
                id: agentId,
                kind: 'agent',
                name: agentName,
                rawName: rawStem,
                source: dirName,
                pluginDir: dirName,
                parentPluginId: isMatrixAgent ? `plugin:${dirName}` : null,
                matrixLevel,
                enabled,
                color: pickColor(agentId, 'agent'),
                description: agentDesc || `Agente do plugin ${displayName}`,
                skillsCount: 0,
                agentsCount: 0,
                mcpServers: [],
                hasHooks: false,
              });
            }
          } catch {
            // ignore
          }
        }

        const pluginId = `plugin:${dirName}`;
        entities.set(pluginId, {
          id: pluginId,
          kind: 'plugin',
          name: displayName,
          rawName: pluginName,
          source: dirName,
          pluginDir: dirName,
          isMatrixHub: isGovernancePluginDir(dirName),
          enabled,
          color: pickColor(pluginId, 'plugin'),
          description: manifest.description || '',
          skillsCount: skills.length,
          agentsCount: agents.length,
          mcpServers,
          hasHooks: fs.existsSync(path.join(pDir, 'hooks.json')),
        });
      }
    }

    cachedInventory = {
      entities,
      mcpServerToPlugin,
      skillToPlugin,
      agentToPlugin,
      agentAliasToId,
    };
    inventoryAt = now;
    return cachedInventory;
  }

  function resolveEntityForToolCall(tc, inventory, defaultAgentName) {
    const toolName = String(tc.name || '');
    if (IGNORED_TOOLS.has(toolName)) return null;
    const args = tc.args && typeof tc.args === 'object' ? tc.args : {};

    if (toolName === 'invoke_subagent') {
      const typeName = String(unwrapArg(args.TypeName) || 'subagent');
      const role = String(unwrapArg(args.Role) || '');
      const resolved = resolveAgentEntity(typeName, inventory);
      return {
        entityId: resolved.entityId,
        entityName: resolved.entityName,
        kind: 'agent',
        isSubagent: true,
        subagentRole: role,
        action: role ? `subagent:${role}` : 'invoke_subagent',
        tool: toolName,
      };
    }

    if (toolName === 'send_message') {
      const recipient = String(unwrapArg(args.Recipient) || 'subagent');
      const shortId = recipient.slice(0, 8);
      const entityId = `agent:sub:${shortId}`;
      return {
        entityId,
        entityName: `subagent:${shortId}`,
        kind: 'agent',
        isSubagent: true,
        subagentRole: 'mensagem',
        action: 'send_message',
        tool: toolName,
      };
    }

    if (toolName === 'manage_subagents') {
      const subAction = String(unwrapArg(args.Action) || 'list');
      return {
        entityId: 'agent:subagents-manager',
        entityName: 'Subagentes',
        kind: 'agent',
        isSubagent: true,
        subagentRole: subAction,
        action: `manage_subagents:${subAction}`,
        tool: toolName,
      };
    }

    if (toolName === 'call_mcp_tool') {
      const serverName = String(unwrapArg(args.ServerName) || 'mcp');
      const mcpTool = String(unwrapArg(args.ToolName) || '');
      return {
        ...resolveMcpEntity(serverName, mcpTool, 'call_mcp_tool', inventory),
        tool: toolName,
      };
    }

    if (toolName === 'read_file' || toolName === 'edit_file' || toolName === 'write_file') {
      const rawPath = String(unwrapArg(args.Path) || '');
      const norm = rawPath.replace(/\\/g, '/');
      const builtinSkillMatch = norm.match(/\/\.gemini\/antigravity\/builtin\/skills\/([^/]+)/i);
      if (builtinSkillMatch) {
        const skName = builtinSkillMatch[1];
        return {
          ...resolvePluginPathEntity('antigravity-builtin', 'skills', skName, toolName, inventory),
          tool: toolName,
        };
      }
      const pluginMatch = norm.match(/\/\.gemini\/config\/plugins\/([^/]+)(?:\/(skills|agents)\/([^/]+))?/i);
      if (pluginMatch) {
        const pDir = pluginMatch[1];
        const subKind = pluginMatch[2]?.toLowerCase() || null;
        const subName = pluginMatch[3]?.replace(/\.md$/i, '') || null;
        return {
          ...resolvePluginPathEntity(pDir, subKind, subName, toolName, inventory),
          tool: toolName,
        };
      }
    }

    const fallbackAgent = defaultAgentName ? String(defaultAgentName) : 'antigravity-core';
    const entityId = `agent:${fallbackAgent}`;
    return {
      entityId,
      entityName: inventory.entities.get(entityId)?.name || fallbackAgent,
      kind: 'agent',
      action: toolName,
      tool: toolName,
    };
  }

  function readAnnotationTitle(conversationId) {
    try {
      const p = path.join(appDataDir, 'annotations', `${conversationId}.pbtxt`);
      if (!fs.existsSync(p)) return '';
      const txt = fs.readFileSync(p, 'utf8');
      const m = txt.match(/title:"((?:[^"\\]|\\.)*)"/);
      return m ? m[1].replace(/\\"/g, '"') : '';
    } catch {
      return '';
    }
  }

  function parseTranscript(conversationId, inventory, defaultAgentName) {
    const transcriptPath = path.join(appDataDir, 'brain', conversationId, '.system_generated', 'logs', 'transcript.jsonl');
    const emptyParsed = {
      events: [],
      lastStepAt: 0,
      stepCount: 0,
      models: [],
      currentModel: '',
      inputTokens: 0,
      cacheReadTokens: 0,
      outputTokens: 0,
      totalTokens: 0,
      contextTokens: 0,
      tokenLimit: 1_000_000,
    };
    if (!fs.existsSync(transcriptPath)) {
      return emptyParsed;
    }

    let st;
    try {
      st = fs.statSync(transcriptPath);
    } catch {
      return emptyParsed;
    }

    const cached = transcriptCache.get(conversationId);
    if (cached && cached.mtimeMs === st.mtimeMs && cached.size === st.size) {
      return cached.parsed;
    }

    const events = [];
    const models = new Set();
    let currentModel = '';
    let inputTokens = 0;
    let cacheReadTokens = 0;
    let outputTokens = 0;
    let contextTokens = 0;
    let lastStepAt = 0;
    let stepCount = 0;

    try {
      const raw = fs.readFileSync(transcriptPath, 'utf8');
      const lines = raw.split(/\r?\n/);
      // Read last 250 lines max to keep parsing fast
      const slice = lines.length > 250 ? lines.slice(-250) : lines;
      for (const line of slice) {
        if (!line.trim()) continue;
        let obj;
        try {
          obj = JSON.parse(line);
        } catch {
          continue;
        }
        const ts = parseTimestampMs(obj.created_at);
        if (ts > lastStepAt) lastStepAt = ts;
        if (typeof obj.step_index === 'number' && obj.step_index + 1 > stepCount) {
          stepCount = obj.step_index + 1;
        }
        if (obj.model) {
          currentModel = String(obj.model);
          models.add(currentModel);
        }
        const stepIn = typeof obj.input_tokens === 'number' ? obj.input_tokens : 0;
        const stepCache = typeof obj.cache_read_tokens === 'number' ? obj.cache_read_tokens : 0;
        const stepOut = typeof obj.output_tokens === 'number' ? obj.output_tokens : 0;
        if (stepIn || stepCache || stepOut) {
          inputTokens += stepIn;
          cacheReadTokens += stepCache;
          outputTokens += stepOut;
          contextTokens = stepIn + stepCache + stepOut;
        }

        if (Array.isArray(obj.tool_calls)) {
          for (const tc of obj.tool_calls) {
            const resolved = resolveEntityForToolCall(tc, inventory, defaultAgentName);
            if (!resolved) continue;
            events.push({
              id: `${conversationId}:${obj.step_index ?? 'x'}:${resolved.entityId}:${resolved.action}:${ts}`,
              ts: ts || st.mtimeMs,
              conversationId,
              entityId: resolved.entityId,
              entityName: resolved.entityName,
              kind: resolved.kind,
              isSubagent: Boolean(resolved.isSubagent),
              subagentRole: resolved.subagentRole || '',
              tool: resolved.tool,
              action: resolved.action,
              model: obj.model || '',
              status: 'ok',
              source: 'transcript',
            });
          }
        }
      }
    } catch {
      // ignore malformed lines
    }

    const totalTokens = inputTokens + cacheReadTokens + outputTokens;
    const parsed = {
      events,
      lastStepAt: lastStepAt || st.mtimeMs,
      stepCount,
      models: [...models],
      currentModel,
      inputTokens,
      cacheReadTokens,
      outputTokens,
      totalTokens,
      contextTokens,
      tokenLimit: getModelTokenLimit(currentModel),
    };
    transcriptCache.set(conversationId, { mtimeMs: st.mtimeMs, size: st.size, parsed });
    return parsed;
  }

  function loadActivitiesFromDb() {
    const dbPath = path.join(appDataDir, 'conversation_summaries.db');
    if (!fs.existsSync(dbPath)) return [];
    let db;
    try {
      db = new DatabaseSync(dbPath, { readOnly: true });
      db.exec('PRAGMA busy_timeout = 1000');
      const rows = db.prepare(`
        SELECT conversation_id, title, preview, step_count, last_modified_time,
               workspace_uris, status, agent_name, parent_conversation_id, not_fully_idle
        FROM conversation_summaries
        WHERE killed = 0
        ORDER BY last_modified_time DESC
        LIMIT 30
      `).all();
      return rows.map((r) => ({
        id: String(r.conversation_id),
        title: cleanTitle(r.title || r.preview || readAnnotationTitle(String(r.conversation_id)), String(r.conversation_id)),
        stepCount: Number(r.step_count || 0),
        lastModifiedMs: parseTimestampMs(r.last_modified_time),
        workspace: extractWorkspaceName(r.workspace_uris),
        rawStatus: String(r.status || ''),
        agentName: String(r.agent_name || ''),
        parentConversationId: String(r.parent_conversation_id || ''),
        notFullyIdle: Boolean(r.not_fully_idle),
      }));
    } catch {
      return [];
    } finally {
      try {
        if (db) db.close();
      } catch {
        // ignore
      }
    }
  }

  function loadActivitiesFromBrainFallback(existingIds) {
    const brainDir = path.join(appDataDir, 'brain');
    if (!fs.existsSync(brainDir)) return [];
    const results = [];
    try {
      const entries = fs.readdirSync(brainDir, { withFileTypes: true })
        .filter((d) => d.isDirectory() && d.name !== 'tempmediaStorage' && !existingIds.has(d.name))
        .map((d) => {
          const full = path.join(brainDir, d.name);
          let mtime = 0;
          try {
            const tp = path.join(full, '.system_generated', 'logs', 'transcript.jsonl');
            mtime = fs.existsSync(tp) ? fs.statSync(tp).mtimeMs : fs.statSync(full).mtimeMs;
          } catch {
            mtime = 0;
          }
          return { id: d.name, mtime };
        })
        .sort((a, b) => b.mtime - a.mtime)
        .slice(0, 15);

      for (const item of entries) {
        results.push({
          id: item.id,
          title: cleanTitle(readAnnotationTitle(item.id), item.id),
          stepCount: 0,
          lastModifiedMs: item.mtime,
          workspace: '',
          rawStatus: '',
          agentName: '',
          parentConversationId: '',
          notFullyIdle: false,
        });
      }
    } catch {
      // ignore
    }
    return results;
  }

  function loadHookEvents(inventory) {
    const logPath = path.join(dataDir, 'activity-stream.jsonl');
    if (!fs.existsSync(logPath)) return [];
    try {
      const raw = fs.readFileSync(logPath, 'utf8');
      const lines = raw.split(/\r?\n/).filter(Boolean).slice(-400);
      const events = [];
      for (const line of lines) {
        let ev;
        try {
          ev = JSON.parse(line);
        } catch {
          continue;
        }
        let entityId = ev.entityId || 'agent:antigravity-core';
        let entityName = ev.entityName || 'Antigravity Core';
        let kind = ev.kind === 'plugin' || ev.kind === 'mcp' ? 'plugin' : 'agent';
        let resolvedAction = ev.action || ev.hookEvent || 'activity';

        if (ev.kind === 'mcp' && ev.serverName) {
          const resolved = resolveMcpEntity(ev.serverName, ev.mcpTool || '', resolvedAction, inventory);
          entityId = resolved.entityId;
          entityName = resolved.entityName;
          kind = resolved.kind;
          if (!ev.action && resolved.action) resolvedAction = resolved.action;
        } else if (ev.kind === 'plugin' && ev.pluginDir) {
          const resolved = resolvePluginPathEntity(
            ev.pluginDir,
            ev.subKind || null,
            ev.subName || null,
            ev.tool || 'read_file',
            inventory,
          );
          entityId = resolved.entityId;
          entityName = resolved.entityName;
          kind = resolved.kind;
          if (!ev.action && resolved.action) resolvedAction = resolved.action;
        } else if (kind === 'agent') {
          const resolved = resolveAgentEntity(ev.entityName || entityId.replace(/^agent:/, ''), inventory);
          entityId = resolved.entityId;
          entityName = resolved.entityName;
        } else if (inventory.entities.has(entityId)) {
          entityName = inventory.entities.get(entityId).name;
        }

        events.push({
          id: `hook:${ev.ts}:${ev.conversationId}:${entityId}:${resolvedAction}`,
          ts: Number(ev.ts || 0),
          conversationId: String(ev.conversationId || ''),
          entityId,
          entityName,
          kind,
          tool: ev.tool || ev.hookEvent || '',
          action: resolvedAction,
          model: ev.model || '',
          status: ev.status || 'ok',
          workspace: ev.workspace || '',
          source: 'hook',
        });
      }
      return events;
    } catch {
      return [];
    }
  }

  function loadMatrixGovernanceEvents(inventory, activeActivityIds) {
    const events = [];
    const seenPrimaryConvs = new Set();
    const seenEventKeys = new Set();

    const collectFromGovernanceDir = (govDir) => {
      const matrixDir = path.join(appDataDir, 'plugin_data', govDir);
      if (!fs.existsSync(matrixDir)) return;

      const hubId = `plugin:${govDir}`;
      const frameworkLabel = getGovernanceFrameworkLabel(govDir);
      const hubName = inventory.entities.get(hubId)?.name || `${frameworkLabel} Governance Bridge`;
      const isSecondary = govDir !== GOVERNANCE_PLUGIN_DIRS[0];
      const localConvs = new Set();

      const pushMatrixAgent = ({
        convId,
        ts,
        agentKey,
        action,
        tool,
        status = 'ok',
        behaviorOverride = null,
        targetProcess = '',
        source = 'matrix-hook',
      }) => {
        const normKey = String(agentKey || '').trim().toLowerCase();
        if (!normKey || !activeActivityIds.has(convId)) return;
        if (isSecondary && seenPrimaryConvs.has(convId)) return;
        const resolved = resolveAgentEntity(normKey, inventory);
        const dedupeKey = `${convId}:${resolved.entityId}:${ts}:${action}`;
        if (seenEventKeys.has(dedupeKey)) return;
        seenEventKeys.add(dedupeKey);
        localConvs.add(convId);
        const level = MATRIX_AGENT_LEVELS[normKey] ?? 3;
        events.push({
          id: `${govDir}:${dedupeKey}`,
          ts,
          conversationId: convId,
          entityId: resolved.entityId,
          entityName: resolved.entityName || normKey,
          kind: 'agent',
          isSubagent: true,
          isMatrixAgent: true,
          parentPluginId: hubId,
          matrixLevel: level,
          subagentRole: `Nivel ${level} ${frameworkLabel}`,
          targetProcess,
          tool: tool || 'matrix_hook',
          action,
          status,
          behaviorOverride,
          model: '',
          source,
        });
      };

      const pushHubHeartbeat = (convId, ts, action) => {
        if (!activeActivityIds.has(convId)) return;
        if (isSecondary && seenPrimaryConvs.has(convId)) return;
        const dedupeKey = `${convId}:hub:${ts}:${action}`;
        if (seenEventKeys.has(dedupeKey)) return;
        seenEventKeys.add(dedupeKey);
        localConvs.add(convId);
        events.push({
          id: `${govDir}-hub:${ts}:${convId}:${action}`,
          ts,
          conversationId: convId,
          entityId: hubId,
          entityName: hubName,
          kind: 'plugin',
          isMatrixHub: true,
          tool: 'matrix_governance',
          action,
          status: 'ok',
          model: '',
          source: 'matrix-hook',
        });
      };

      const readJsonlTail = (fileName, maxLines) => {
        const fp = path.join(matrixDir, fileName);
        if (!fs.existsSync(fp)) return [];
        try {
          const raw = fs.readFileSync(fp, 'utf8');
          const lines = raw.split(/\r?\n/).filter(Boolean).slice(-maxLines);
          const out = [];
          for (const line of lines) {
            try {
              out.push(JSON.parse(line));
            } catch {
              // ignore
            }
          }
          return out;
        } catch {
          return [];
        }
      };

    const auditRows = readJsonlTail('tank_audit.jsonl', 220);
    for (const rec of auditRows) {
      const convId = String(rec.conversationId || '');
      if (!convId || !activeActivityIds.has(convId)) continue;
      const ts = parseTimestampMs(rec.ts);
      if (!ts) continue;
      const evType = String(rec.event || '');

      if (evType === 'PreInvocation') {
        const domain = String(rec.domainController || 'cypher').toLowerCase();
        const section = String(rec.section || 'general');
        const hasAlerts = Array.isArray(rec.neoAlerts) && rec.neoAlerts.length > 0;
        const comms = rec.tankComms && typeof rec.tankComms === 'object' ? rec.tankComms : {};
        const tankGuard = Boolean(comms.informal_change_guard || comms.claim_or_baseline_alert);
        const targetProc = Array.isArray(rec.selectedEntities) && rec.selectedEntities.length > 0
          ? String(rec.selectedEntities[0])
          : section;

        pushHubHeartbeat(convId, ts, `dispatch:L0-L3:${domain}`);
        pushMatrixAgent({
          convId,
          ts,
          agentKey: 'neo',
          action: hasAlerts ? 'L0:guard-alert' : 'L0:entry-audit',
          tool: 'pre_invocation',
          status: hasAlerts ? 'blocked' : 'ok',
          behaviorOverride: hasAlerts ? 'protecting' : null,
          targetProcess: targetProc,
        });
        pushMatrixAgent({
          convId,
          ts,
          agentKey: 'oracle',
          action: `L1:triage:${domain}`,
          tool: 'search_triage',
          targetProcess: targetProc,
        });
        pushMatrixAgent({
          convId,
          ts,
          agentKey: 'architect',
          action: `L1:section:${section}`,
          tool: 'get_section',
          targetProcess: targetProc,
        });
        pushMatrixAgent({
          convId,
          ts,
          agentKey: 'trinity',
          action: hasAlerts ? 'L2:drift-alert' : 'L2:guardrails',
          tool: 'guardrails',
          status: hasAlerts ? 'blocked' : 'ok',
          behaviorOverride: hasAlerts ? 'protecting' : null,
          targetProcess: targetProc,
        });
        pushMatrixAgent({
          convId,
          ts,
          agentKey: 'morpheus',
          action: 'L2:mentor-L4',
          tool: 'send_guidance',
          targetProcess: targetProc,
        });
        pushMatrixAgent({
          convId,
          ts,
          agentKey: domain,
          action: `L3:coord:${section}`,
          tool: 'send_coordination',
          targetProcess: targetProc,
        });
        pushMatrixAgent({
          convId,
          ts,
          agentKey: 'tank',
          action: `L3:bus:${comms.channel_method || 'push'}`,
          tool: comms.domain_handoff ? 'send_handoff' : 'read_bus',
          status: tankGuard ? 'blocked' : 'ok',
          behaviorOverride: tankGuard ? 'protecting' : null,
          targetProcess: targetProc,
        });
      } else if (evType === 'PreToolUse') {
        const agentKey = String(rec.agent || 'neo').toLowerCase();
        const denied = rec.decision === 'deny' || rec.decision === 'ask';
        const toolName = String(rec.toolName || 'tool');
        pushHubHeartbeat(convId, ts, `guard:${toolName}`);
        pushMatrixAgent({
          convId,
          ts,
          agentKey,
          action: denied ? `L0:block:${toolName}` : `L0:check:${toolName}`,
          tool: toolName,
          status: denied ? 'blocked' : 'ok',
          behaviorOverride: denied ? 'protecting' : null,
          targetProcess: toolName,
        });
        if (denied) {
          pushMatrixAgent({
            convId,
            ts,
            agentKey: 'keymaster',
            action: `L3:clearance:${toolName}`,
            tool: toolName,
            status: 'blocked',
            behaviorOverride: 'protecting',
            targetProcess: toolName,
          });
        }
      } else if (evType === 'PostToolUse') {
        const toolName = String(rec.toolName || 'tool');
        const hadError = Boolean(rec.hadError);
        pushHubHeartbeat(convId, ts, `audit:${toolName}`);
        pushMatrixAgent({
          convId,
          ts,
          agentKey: 'tank',
          action: `L3:audit:${toolName}`,
          tool: toolName,
          status: hadError ? 'error' : 'ok',
          targetProcess: toolName,
        });
        if (hadError) {
          pushMatrixAgent({
            convId,
            ts,
            agentKey: 'bugs',
            action: `L3:qa-error:${toolName}`,
            tool: toolName,
            status: 'error',
            behaviorOverride: 'protecting',
            targetProcess: toolName,
          });
        }
        if (rec.touchedMatrix || rec.touchedEntity) {
          pushMatrixAgent({
            convId,
            ts,
            agentKey: 'trinity',
            action: `L2:verify:${toolName}`,
            tool: 'inspect_entity',
            targetProcess: toolName,
          });
          pushMatrixAgent({
            convId,
            ts,
            agentKey: 'architect',
            action: `L1:catalog:${toolName}`,
            tool: 'get_registry',
            targetProcess: toolName,
          });
        }
      } else if (evType === 'PostToolUseSecurityAlert') {
        const toolName = String(rec.toolName || 'tool');
        pushHubHeartbeat(convId, ts, `alert:${toolName}`);
        pushMatrixAgent({
          convId,
          ts,
          agentKey: 'neo',
          action: `L0:output-alert:${toolName}`,
          tool: toolName,
          status: 'blocked',
          behaviorOverride: 'protecting',
          targetProcess: toolName,
        });
      } else if (evType === 'StopExitScan') {
        const rejected = String(rec.status || '').toUpperCase() === 'REJECTED';
        pushHubHeartbeat(convId, ts, 'exit-scan');
        pushMatrixAgent({
          convId,
          ts,
          agentKey: 'neo',
          action: rejected ? 'L0:exit-rejected' : 'L0:exit-approved',
          tool: 'inspect_exit',
          status: rejected ? 'blocked' : 'ok',
          behaviorOverride: rejected ? 'protecting' : 'agent_stable',
        });
      } else if (evType === 'StopAlert') {
        pushHubHeartbeat(convId, ts, 'containment');
        pushMatrixAgent({
          convId,
          ts,
          agentKey: String(rec.agent || 'smith').toLowerCase(),
          action: 'L2:containment',
          tool: 'quarantine',
          status: 'blocked',
          behaviorOverride: 'protecting',
        });
      }
    }

    const neoIncidents = readJsonlTail('neo_incidents.jsonl', 40);
    for (const inc of neoIncidents) {
      const convId = String(inc.conversationId || '');
      if (!convId || !activeActivityIds.has(convId)) continue;
      const ts = parseTimestampMs(inc.ts);
      if (!ts) continue;
      const incKind = String(inc.kind || 'security');
      pushHubHeartbeat(convId, ts, `incident:${incKind}`);
      pushMatrixAgent({
        convId,
        ts,
        agentKey: 'neo',
        action: `L0:incident:${incKind}`,
        tool: 'security_block',
        status: 'blocked',
        behaviorOverride: 'protecting',
        targetProcess: String(inc.stage || incKind),
        source: 'neo-incident',
      });
      pushMatrixAgent({
        convId,
        ts,
        agentKey: 'morpheus',
        action: `L2:learn:${incKind}`,
        tool: 'send_learning',
        targetProcess: 'agent:neo',
        source: 'neo-incident',
      });
    }

    const bugsQueue = readJsonlTail('bugs_feedback_queue.jsonl', 40);
    for (const bq of bugsQueue) {
      const convId = String(bq.conversationId || '');
      if (!convId || !activeActivityIds.has(convId)) continue;
      const ts = parseTimestampMs(bq.ts);
      if (!ts) continue;
      const toolName = String(bq.toolName || 'tool');
      pushHubHeartbeat(convId, ts, `qa:${toolName}`);
      pushMatrixAgent({
        convId,
        ts,
        agentKey: 'bugs',
        action: `L3:feedback:${toolName}`,
        tool: toolName,
        status: 'error',
        behaviorOverride: 'protecting',
        targetProcess: toolName,
        source: 'bugs-queue',
      });
    }
      if (!isSecondary) {
        for (const cid of localConvs) seenPrimaryConvs.add(cid);
      }
    };

    for (const govDir of GOVERNANCE_PLUGIN_DIRS) {
      collectFromGovernanceDir(govDir);
    }

    return events;
  }

  function ensureEntity(inventory, ev) {
    if (inventory.entities.has(ev.entityId)) {
      return inventory.entities.get(ev.entityId);
    }
    const created = {
      id: ev.entityId,
      kind: ev.kind,
      name: ev.entityName || ev.entityId.replace(/^(agent|plugin):/, ''),
      rawName: ev.entityName || ev.entityId,
      source: 'runtime',
      pluginDir: null,
      enabled: true,
      color: pickColor(ev.entityId, ev.kind),
      description: 'Descoberto em atividade recente.',
      skillsCount: 0,
      agentsCount: 0,
      mcpServers: [],
      hasHooks: false,
    };
    inventory.entities.set(ev.entityId, created);
    return created;
  }

  function getSnapshot(params = {}) {
    const now = Date.now();
    const windowMinutes = params.windowMinutes === undefined ? 60 : Number(params.windowMinutes);
    const windowMs = windowMinutes > 0 ? windowMinutes * 60_000 : 0;
    const maxActivities = Math.min(Math.max(Number(params.maxActivities || 14), 4), 24);

    const inventory = loadInventory();
    let activitiesRaw = loadActivitiesFromDb();
    const seenIds = new Set(activitiesRaw.map((a) => a.id));
    if (activitiesRaw.length < maxActivities) {
      activitiesRaw = activitiesRaw.concat(loadActivitiesFromBrainFallback(seenIds));
    }

    // Also include conversations referenced only in live hooks
    const hookEvents = loadHookEvents(inventory);
    for (const he of hookEvents) {
      if (he.conversationId && !seenIds.has(he.conversationId)) {
        seenIds.add(he.conversationId);
        activitiesRaw.unshift({
          id: he.conversationId,
          title: cleanTitle(readAnnotationTitle(he.conversationId), he.conversationId),
          stepCount: 0,
          lastModifiedMs: he.ts,
          workspace: he.workspace || '',
          rawStatus: 'CASCADE_RUN_STATUS_RUNNING',
          agentName: '',
          parentConversationId: '',
          notFullyIdle: true,
        });
      }
    }

    // Sort by recency and parse transcripts for top 14
    activitiesRaw.sort((a, b) => b.lastModifiedMs - a.lastModifiedMs);
    const topActivities = activitiesRaw.slice(0, maxActivities);

    const allEvents = [];
    const activities = [];

    for (const act of topActivities) {
      const parsed = parseTranscript(act.id, inventory, act.agentName);
      const lastEventAt = Math.max(act.lastModifiedMs, parsed.lastStepAt);
      const ageMs = now - lastEventAt;

      let state = 'idle';
      if (act.rawStatus.includes('RUNNING') || act.notFullyIdle || ageMs < RUNNING_THRESHOLD_MS) {
        state = 'running';
      } else if (ageMs < RECENT_THRESHOLD_MS) {
        state = 'recent';
      }

      if (windowMs > 0 && ageMs > windowMs && state === 'idle' && activities.length >= 4) {
        continue;
      }

      const stepCount = Math.max(act.stepCount, parsed.stepCount);
      activities.push({
        id: act.id,
        title: act.title,
        workspace: act.workspace,
        state,
        stepCount,
        lastActiveAt: lastEventAt,
        ageMs: Math.max(0, ageMs),
        models: parsed.models,
        currentModel: parsed.currentModel,
        modelLabel: formatModelLabel(parsed.currentModel),
        inputTokens: parsed.inputTokens,
        cacheReadTokens: parsed.cacheReadTokens,
        outputTokens: parsed.outputTokens,
        totalTokens: parsed.totalTokens,
        contextTokens: parsed.contextTokens,
        tokenLimit: parsed.tokenLimit,
        parentId: act.parentConversationId || null,
        agentName: act.agentName || null,
      });

      for (const ev of parsed.events) {
        allEvents.push(ev);
      }
    }

    const activeActivityIds = new Set(activities.map((a) => a.id));
    const actById = new Map(activities.map((a) => [a.id, a]));
    for (const he of hookEvents) {
      if (activeActivityIds.has(he.conversationId)) {
        if (he.workspace) {
          const targetAct = actById.get(he.conversationId);
          if (targetAct && !targetAct.workspace) targetAct.workspace = he.workspace;
        }
        allEvents.push(he);
      }
    }

    const matrixEvents = loadMatrixGovernanceEvents(inventory, activeActivityIds);
    for (const me of matrixEvents) {
      allEvents.push(me);
    }

    // Link child subagent conversations directly to their parent activity so they orbit it
    for (const act of activities) {
      if (act.parentId && activeActivityIds.has(act.parentId)) {
        const resolvedSub = resolveAgentEntity(act.agentName || act.title || `subagent:${act.id.slice(0, 6)}`, inventory);
        const isLive = act.state === 'running';
        allEvents.push({
          id: `subconv:${act.id}:${act.lastActiveAt}`,
          ts: act.lastActiveAt || now,
          conversationId: act.parentId,
          entityId: resolvedSub.entityId,
          entityName: resolvedSub.entityName,
          kind: 'agent',
          isSubagent: true,
          subagentRole: act.title || 'subagente',
          subagentConversationId: act.id,
          tool: 'invoke_subagent',
          action: isLive ? 'subagent:active' : 'subagent:idle',
          model: act.currentModel || '',
          status: 'ok',
          source: 'subagent',
        });
      }
    }

    // Filter events by window (keep at least recent transcript context when window > 0)
    const filteredEvents = allEvents
      .filter((ev) => (windowMs === 0 ? true : now - ev.ts <= Math.max(windowMs, 15 * 60_000)))
      .sort((a, b) => b.ts - a.ts);

    // Aggregate beams (entity <-> activity)
    const beamMap = new Map();
    const entityStats = new Map();

    for (const ev of filteredEvents) {
      const ent = ensureEntity(inventory, ev);
      const eStat = entityStats.get(ent.id) || { hits: 0, lastActiveAt: 0, errorCount: 0, activeActivities: new Set() };
      eStat.hits += 1;
      if (ev.ts > eStat.lastActiveAt) eStat.lastActiveAt = ev.ts;
      if (ev.status === 'error') eStat.errorCount += 1;
      eStat.activeActivities.add(ev.conversationId);
      entityStats.set(ent.id, eStat);

      const bKey = `${ent.id}-->${ev.conversationId}`;
      const existing = beamMap.get(bKey);
      const isLiveBeam = now - ev.ts < ACTIVE_BEAM_MS;
      const isMatrixAgent = Boolean(ev.isMatrixAgent) || (isGovernancePluginDir(ent.pluginDir) && ent.kind === 'agent');
      const isMatrixHub = Boolean(ev.isMatrixHub) || (isGovernancePluginDir(ent.pluginDir) && ent.kind === 'plugin');
      const isSub = Boolean(ev.isSubagent) || isMatrixAgent || (ent.kind === 'agent' && ent.id !== 'agent:antigravity-core');
      const parentPluginId = ev.parentPluginId || ent.parentPluginId || (isMatrixAgent ? `plugin:${ent.pluginDir || 'archmatrix-governance'}` : null);
      const matrixLevel = ev.matrixLevel !== undefined && ev.matrixLevel !== null
        ? ev.matrixLevel
        : (ent.matrixLevel ?? null);
      if (!existing) {
        const behavior = classifyBehavior({
          kind: ent.kind,
          action: ev.action,
          tool: ev.tool,
          status: ev.status,
          behaviorOverride: ev.behaviorOverride || null,
          active: isLiveBeam,
        });
        beamMap.set(bKey, {
          id: bKey,
          sourceId: ent.id,
          sourceName: ent.name,
          sourceKind: ent.kind,
          isSubagent: isSub,
          isMatrixAgent,
          isMatrixHub,
          parentPluginId,
          matrixLevel,
          targetProcess: ev.targetProcess || '',
          subagentRole: ev.subagentRole || (matrixLevel !== null ? `Nivel ${matrixLevel} ${getGovernanceFrameworkLabel(ent.pluginDir)}` : ''),
          targetId: ev.conversationId,
          color: BEHAVIOR_COLORS[behavior] || ent.color,
          behavior,
          lastAction: ev.action,
          lastTool: ev.tool,
          lastAt: ev.ts,
          count: 1,
          status: ev.status,
          active: isLiveBeam,
          intensity: Math.max(0.25, Math.min(1, 1 - (now - ev.ts) / 180_000)),
        });
      } else {
        existing.count += 1;
        if (isSub) existing.isSubagent = true;
        if (isMatrixAgent) existing.isMatrixAgent = true;
        if (isMatrixHub) existing.isMatrixHub = true;
        if (parentPluginId && !existing.parentPluginId) existing.parentPluginId = parentPluginId;
        if (matrixLevel !== null && existing.matrixLevel === null) existing.matrixLevel = matrixLevel;
        if (ev.subagentRole && !existing.subagentRole) existing.subagentRole = ev.subagentRole;
        if (ev.ts >= existing.lastAt) {
          existing.lastAt = ev.ts;
          existing.lastAction = ev.action;
          existing.lastTool = ev.tool;
          existing.status = ev.status;
          existing.active = isLiveBeam;
          if (ev.targetProcess) existing.targetProcess = ev.targetProcess;
          existing.behavior = classifyBehavior({
            kind: ent.kind,
            action: ev.action,
            tool: ev.tool,
            status: ev.status,
            behaviorOverride: ev.behaviorOverride || null,
            active: isLiveBeam,
          });
          existing.color = BEHAVIOR_COLORS[existing.behavior] || ent.color;
          existing.intensity = Math.max(existing.intensity, Math.max(0.25, Math.min(1, 1 - (now - ev.ts) / 180_000)));
        }
      }
    }

    // Link MATRIX agents acting on a specific tool/entity to that item's beam when present on the same activity
    const nonMatrixBeamsByConv = new Map();
    for (const b of beamMap.values()) {
      if (b.isMatrixAgent || b.isMatrixHub) continue;
      const list = nonMatrixBeamsByConv.get(b.targetId) || [];
      list.push(b);
      nonMatrixBeamsByConv.set(b.targetId, list);
    }
    for (const b of beamMap.values()) {
      if (!b.isMatrixAgent) continue;
      const candidates = nonMatrixBeamsByConv.get(b.targetId) || [];
      if (candidates.length === 0) continue;
      const tp = String(b.targetProcess || '').toLowerCase();
      let matched = null;
      if (tp) {
        matched = candidates.find((c) =>
          String(c.sourceId || '').toLowerCase() === tp
          || String(c.sourceName || '').toLowerCase().includes(tp)
          || String(c.lastTool || '').toLowerCase() === tp
          || String(c.lastAction || '').toLowerCase().includes(tp),
        );
      }
      if (!matched && (b.lastTool === 'call_mcp_tool' || b.lastTool === 'read_file' || b.lastTool === 'edit_file' || b.lastTool === 'write_file')) {
        matched = candidates.find((c) => c.lastTool === b.lastTool);
      }
      if (matched) {
        b.targetOrbitId = matched.id;
        b.targetEntityName = matched.sourceName;
      }
    }

    const entities = [];
    for (const ent of inventory.entities.values()) {
      const stat = entityStats.get(ent.id);
      const lastActiveAt = stat ? stat.lastActiveAt : 0;
      const isLive = stat ? now - lastActiveAt < ACTIVE_BEAM_MS : false;
      entities.push({
        id: ent.id,
        kind: ent.kind,
        name: ent.name,
        source: ent.source,
        parentPluginId: ent.parentPluginId || null,
        matrixLevel: ent.matrixLevel ?? null,
        isMatrixHub: Boolean(ent.isMatrixHub),
        enabled: ent.enabled,
        color: ent.color,
        description: ent.description,
        skillsCount: ent.skillsCount,
        agentsCount: ent.agentsCount,
        mcpServers: ent.mcpServers,
        hasHooks: ent.hasHooks,
        hits: stat ? stat.hits : 0,
        lastActiveAt,
        active: isLive,
        errorCount: stat ? stat.errorCount : 0,
        activityIds: stat ? [...stat.activeActivities] : [],
      });
    }

    // Sort entities: active first, then by hits, then plugins/agents alphabetically
    entities.sort((a, b) => {
      if (a.active !== b.active) return a.active ? -1 : 1;
      if (a.hits !== b.hits) return b.hits - a.hits;
      if (a.enabled !== b.enabled) return a.enabled ? -1 : 1;
      return a.name.localeCompare(b.name);
    });

    const beams = [...beamMap.values()].sort((a, b) => b.lastAt - a.lastAt).slice(0, 80);
    const events = filteredEvents.slice(0, 60);

    const runningCount = activities.filter((a) => a.state === 'running').length;
    const activeEntitiesCount = entities.filter((e) => e.hits > 0).length;
    const totalAgents = entities.filter((e) => e.kind === 'agent').length;
    const totalPlugins = entities.filter((e) => e.kind === 'plugin').length;

    const primaryAct = activities.find((a) => a.state === 'running' && a.currentModel)
      || activities.find((a) => a.currentModel)
      || activities[0]
      || null;
    const windowSpentTokens = activities.reduce((acc, a) => acc + (a.totalTokens || 0), 0);
    const primaryLimit = primaryAct?.tokenLimit || 1_000_000;
    const primaryContext = primaryAct?.contextTokens || 0;
    const tokenUsage = {
      activityId: primaryAct?.id || null,
      activityTitle: primaryAct?.title || '',
      model: primaryAct?.currentModel || '',
      modelLabel: primaryAct?.modelLabel || 'Sem modelo',
      spentTokens: primaryAct?.totalTokens || 0,
      windowSpentTokens,
      contextTokens: primaryContext,
      tokenLimit: primaryLimit,
      usagePct: primaryLimit > 0 ? Math.min(100, (primaryContext / primaryLimit) * 100) : 0,
      inputTokens: primaryAct?.inputTokens || 0,
      cacheReadTokens: primaryAct?.cacheReadTokens || 0,
      outputTokens: primaryAct?.outputTokens || 0,
    };

    return {
      serverTime: now,
      windowMinutes,
      stats: {
        activitiesCount: activities.length,
        runningCount,
        activeEntitiesCount,
        totalAgents,
        totalPlugins,
        beamsCount: beams.length,
        liveBeamsCount: beams.filter((b) => b.active).length,
      },
      tokenUsage,
      activities,
      entities,
      beams,
      events,
    };
  }

  function getActivityDetail(activityId) {
    const snap = getSnapshot({ windowMinutes: 0, maxActivities: 20 });
    const activity = snap.activities.find((a) => a.id === activityId) || null;
    const beams = snap.beams.filter((b) => b.targetId === activityId);
    const events = snap.events.filter((e) => e.conversationId === activityId).slice(0, 40);
    const entityIds = new Set(beams.map((b) => b.sourceId));
    const contributors = snap.entities.filter((e) => entityIds.has(e.id));

    return {
      serverTime: Date.now(),
      activityId,
      activity,
      contributors,
      beams,
      events,
    };
  }

  return {
    getSnapshot,
    getActivityDetail,
    loadInventory,
  };
}
