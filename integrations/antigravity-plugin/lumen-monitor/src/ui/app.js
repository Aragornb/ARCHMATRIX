import {
  App,
  applyDocumentTheme,
  applyHostFonts,
  applyHostStyleVariables,
} from '@modelcontextprotocol/ext-apps';

const state = {
  snapshot: null,
  theme: 'dark',
  filterKind: 'all',
  search: '',
  windowMinutes: 0,
  showFrameworkCore: true,
  demoMode: false,
  paused: false,
  selected: null,
  hovered: null,
  selectedDetail: null,
  inFlight: false,
  camera: { x: 0, y: 0, zoom: 1 },
  userMovedCamera: false,
  drag: null,
  project: null,
  orbits: [],
  orbitById: new Map(),
  matrixHub: null,
  orbitAngles: new Map(),
  spawnProgress: new Map(),
  lastFrameAt: 0,
};

const els = {
  stage: document.getElementById('canvasStage'),
  canvas: document.getElementById('opticalCanvas'),
  statusBadge: document.getElementById('statusBadge'),
  statusText: document.getElementById('statusText'),
  statRunning: document.getElementById('statRunning'),
  statBeams: document.getElementById('statBeams'),
  statAgents: document.getElementById('statAgents'),
  statPlugins: document.getElementById('statPlugins'),
  tokenMonitor: document.getElementById('tokenMonitor'),
  tokenModel: document.getElementById('tokenModel'),
  tokenSpent: document.getElementById('tokenSpent'),
  tokenLimitRatio: document.getElementById('tokenLimitRatio'),
  tokenLimitPct: document.getElementById('tokenLimitPct'),
  tokenBar: document.getElementById('tokenBar'),
  tokenBarFill: document.getElementById('tokenBarFill'),
  searchInput: document.getElementById('searchInput'),
  windowSelect: document.getElementById('windowSelect'),
  toggleCoreBtn: document.getElementById('toggleCoreBtn'),
  toggleDemoBtn: document.getElementById('toggleDemoBtn'),
  togglePauseBtn: document.getElementById('togglePauseBtn'),
  resetCamBtn: document.getElementById('resetCamBtn'),
  toggleDrawerBtn: document.getElementById('toggleDrawerBtn'),
  drawer: document.getElementById('inspectorDrawer'),
  tabDetails: document.getElementById('tabDetails'),
  tabFeed: document.getElementById('tabFeed'),
  feedList: document.getElementById('feedList'),
  emptyHint: document.getElementById('emptyHint'),
};

const ctx = els.canvas.getContext('2d');
let viewW = 800;
let viewH = 560;
let dpr = Math.min(window.devicePixelRatio || 1, 2);

const FONT_UI_MED = '500 12px "IBM Plex Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
const FONT_UI_SM = '500 11px "IBM Plex Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
const FONT_MONO_TAG = '500 11px "IBM Plex Mono", ui-monospace, SFMono-Regular, monospace';
const FONT_MONO_SM = '400 10px "IBM Plex Mono", ui-monospace, SFMono-Regular, monospace';

const app = new App({ name: 'Lumen Monitor', version: '1.0.0' }, {});

function applyHostContext(hostCtx) {
  if (!hostCtx) return;
  if (hostCtx.theme) {
    state.theme = hostCtx.theme;
    document.documentElement.setAttribute('data-theme', hostCtx.theme);
    applyDocumentTheme(hostCtx.theme);
    rebuildGraph();
  }
  if (hostCtx.styles?.variables) applyHostStyleVariables(hostCtx.styles.variables);
  if (hostCtx.styles?.css?.fonts) applyHostFonts(hostCtx.styles.css.fonts);
}

app.ontoolinput = () => setStatus('Sincronizando', '');
app.ontoolresult = (result) => {
  if (result?.structuredContent) {
    ingestSnapshot(result.structuredContent);
    if (result.structuredContent.focusActivityId) {
      selectNode({ kind: 'activity', id: result.structuredContent.focusActivityId });
    }
  }
};
app.onhostcontextchanged = (hostCtx) => applyHostContext(hostCtx);

function setStatus(text, modeClass) {
  if (els.statusText) els.statusText.textContent = text;
  els.statusBadge.className = `status-tag${modeClass ? ` ${modeClass}` : ''}`;
}

function hashSeed(str) {
  let h = 2166136261;
  for (let i = 0; i < str.length; i += 1) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

function seededRand(seed, salt) {
  return (hashSeed(`${seed}:${salt}`) % 10000) / 10000;
}

function escapeHtml(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function formatAgo(ts) {
  if (!ts) return '\u2014';
  const diff = Math.max(0, Math.floor((Date.now() - ts) / 1000));
  if (diff < 5) return 'agora';
  if (diff < 60) return `${diff}s`;
  if (diff < 3600) return `${Math.floor(diff / 60)}m`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h`;
  return `${Math.floor(diff / 86400)}d`;
}

function formatActivityState(raw) {
  if (raw === 'running') return 'em curso';
  if (raw === 'recent') return 'recente';
  return 'est\u00e1vel';
}

const isGovPluginId = (v) => v === 'plugin:archmatrix-governance' || v === 'plugin:matrix-governance';
const isGovSource = (v) => v === 'archmatrix-governance' || v === 'matrix-governance';
const getGovHubLabel = (id) => (id === 'plugin:matrix-governance' ? 'MATRIX' : 'ARCHMATRIX');

function formatKindLabel(kind, isSubagent, isMatrixHub, matrixLevel, hubId) {
  if (isMatrixHub) return `${getGovHubLabel(hubId)} Hub`;
  if (matrixLevel !== null && matrixLevel !== undefined) return `N\u00edvel ${matrixLevel}`;
  if (isSubagent) return 'Subagente';
  if (kind === 'skill') return 'Skill';
  if (kind === 'plugin') return 'Skill / Plugin';
  if (kind === 'agent') return 'Agente';
  return kind || 'Emissor';
}

function formatBehaviorLabel(behavior) {
  switch (behavior) {
    case 'agent_stable': return 'Agente est\u00e1vel';
    case 'skill_stable': return 'Skill est\u00e1vel';
    case 'receiving': return 'Recebendo informa\u00e7\u00f5es';
    case 'sending': return 'Enviando informa\u00e7\u00f5es';
    case 'protecting': return 'Protegendo-se';
    default: return 'Ativo';
  }
}

function getBehaviorColor(behavior, isDark) {
  switch (behavior) {
    case 'agent_stable': return isDark ? '#4CC38A' : '#16A34A';
    case 'skill_stable': return isDark ? '#38BDF8' : '#0284C7';
    case 'receiving': return isDark ? '#F97316' : '#EA580C';
    case 'sending': return isDark ? '#FACC15' : '#CA8A04';
    case 'protecting': return isDark ? '#E5484D' : '#DC2626';
    default: return isDark ? '#4CC38A' : '#16A34A';
  }
}

function formatCompactTokens(n) {
  const val = Number(n || 0);
  if (val >= 1_000_000) {
    const m = val / 1_000_000;
    return `${m % 1 === 0 ? m.toFixed(0) : m.toFixed(1).replace('.', ',')}M`;
  }
  if (val >= 1_000) {
    const k = val / 1_000;
    return `${k >= 100 ? Math.round(k) : k.toFixed(1).replace('.', ',')}K`;
  }
  return String(Math.round(val));
}

function matchesSearch(text) {
  if (!state.search) return true;
  return String(text || '').toLowerCase().includes(state.search);
}

function normalizeEntityKey(v) {
  return String(v || '')
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
}

function canonicalTaskKey(beam, ent) {
  if (ent?.isMatrixHub || beam?.isMatrixHub || isGovPluginId(beam?.sourceId)) {
    return 'hub:governance';
  }
  if (ent?.kind === 'agent' || beam?.sourceKind === 'agent') {
    const raw = ent?.name || beam?.sourceName || String(beam?.sourceId || '').replace(/^agent:/, '');
    return `agent:${normalizeEntityKey(raw) || beam?.sourceId}`;
  }
  const rawCap = ent?.name || beam?.sourceName || String(beam?.sourceId || '').replace(/^(plugin|skill):/, '');
  return `cap:${normalizeEntityKey(rawCap) || beam?.sourceId}`;
}

function isFrameworkOrCoreEntity(entity, sampleBeam) {
  if (!entity) return false;
  const id = String(entity.id || '');
  const src = String(entity.source || '');
  return (
    id === 'agent:antigravity-core'
    || id === 'plugin:lumen-monitor'
    || id === 'skill:lumen-monitor'
    || src === 'lumen-monitor'
    || isGovPluginId(id)
    || isGovSource(src)
    || Boolean(entity.isMatrixHub)
    || isGovPluginId(entity.parentPluginId)
    || Boolean(sampleBeam?.isMatrixHub)
    || Boolean(sampleBeam?.isMatrixAgent)
    || isGovPluginId(sampleBeam?.parentPluginId)
  );
}

function renderTokenMonitor() {
  const snap = state.snapshot;
  if (!snap || !els.tokenModel) return;

  const targetAct = state.project?.data || null;
  const base = snap.tokenUsage || {};
  const modelLabel = targetAct?.modelLabel || base.modelLabel || 'Sem modelo';
  const spentTokens = targetAct ? (targetAct.totalTokens || 0) : (base.spentTokens || 0);
  const contextTokens = targetAct ? (targetAct.contextTokens || 0) : (base.contextTokens || 0);
  const tokenLimit = targetAct ? (targetAct.tokenLimit || 1_000_000) : (base.tokenLimit || 1_000_000);
  const inputTokens = targetAct ? (targetAct.inputTokens || 0) : (base.inputTokens || 0);
  const cacheReadTokens = targetAct ? (targetAct.cacheReadTokens || 0) : (base.cacheReadTokens || 0);
  const outputTokens = targetAct ? (targetAct.outputTokens || 0) : (base.outputTokens || 0);
  const pct = tokenLimit > 0 ? Math.min(100, (contextTokens / tokenLimit) * 100) : 0;

  els.tokenModel.textContent = modelLabel;
  els.tokenSpent.textContent = formatCompactTokens(spentTokens);
  els.tokenLimitRatio.textContent = `${formatCompactTokens(contextTokens)} / ${formatCompactTokens(tokenLimit)}`;
  els.tokenLimitPct.textContent = pct < 1 && contextTokens > 0 ? '<1%' : `${Math.round(pct)}%`;

  els.tokenBarFill.style.transform = `scaleX(${Math.max(0, Math.min(1, pct / 100))})`;
  els.tokenBarFill.classList.toggle('warn', pct >= 75 && pct < 90);
  els.tokenBarFill.classList.toggle('danger', pct >= 90);
  els.tokenBar.setAttribute('aria-valuenow', String(Math.round(pct)));

  const actTitle = targetAct?.workspace || targetAct?.title || base.activityTitle || '';
  els.tokenMonitor.title = [
    actTitle ? `Projeto: ${actTitle}` : '',
    `Modelo: ${modelLabel}`,
    `Gastos totais: ${spentTokens.toLocaleString('pt-BR')} (entrada ${inputTokens.toLocaleString('pt-BR')} + cache ${cacheReadTokens.toLocaleString('pt-BR')} + saida ${outputTokens.toLocaleString('pt-BR')})`,
    `Contexto atual: ${contextTokens.toLocaleString('pt-BR')} / ${tokenLimit.toLocaleString('pt-BR')} (${pct.toFixed(1)}%)`,
  ].filter(Boolean).join('\n');
}

function ingestSnapshot(snap) {
  if (!snap || !Array.isArray(snap.activities)) return;
  state.snapshot = snap;
  if (!state.demoMode) {
    setStatus(state.paused ? 'Pausado' : 'Ao vivo', state.paused ? '' : 'live');
  }
  rebuildGraph();
  renderTokenMonitor();
  renderFeed();
  if (state.selected) renderInspector();
}

function resolveCurrentProject(allActivities) {
  if (!allActivities.length) return null;
  const primary = allActivities.find((a) => a.state === 'running' && !a.parentId)
    || allActivities.find((a) => a.state === 'running')
    || allActivities[0];
  if (!primary) return null;

  // Group all activities belonging to the same open project folder (or just the active session if no workspace)
  const ws = String(primary.workspace || '').trim();
  const projectActivities = ws
    ? allActivities.filter((a) => String(a.workspace || '').trim() === ws)
    : allActivities.filter((a) => a.id === primary.id || a.parentId === primary.id);

  return {
    id: primary.id,
    workspace: ws,
    label: ws || primary.title || 'Projeto atual',
    subtitle: ws ? primary.title : formatActivityState(primary.state),
    state: primary.state,
    data: primary,
    activityIds: new Set(projectActivities.map((a) => a.id)),
  };
}

function getEffectiveData() {
  const snap = state.snapshot;
  if (!snap) return { project: null, entities: [], beams: [] };

  const allActivities = snap.activities || [];
  const allEntities = snap.entities || [];
  const entityMap = new Map(allEntities.map((e) => [e.id, e]));
  const project = resolveCurrentProject(allActivities);
  if (!project) return { project: null, entities: [], beams: [] };

  // Collect all beams belonging to the open project (both active pulsing and stable)
  let rawBeams = (snap.beams || []).filter((b) => project.activityIds.has(b.targetId));

  if (state.demoMode && allEntities.length > 0) {
    const now = Date.now();
    const skillsPool = allEntities.filter((e) => e.enabled !== false && e.kind !== 'agent' && !e.isMatrixHub && e.id !== 'plugin:lumen-monitor');
    const demoSkill = skillsPool[0];
    const demoSkill2 = skillsPool[1] || skillsPool[0];
    const matrixHubEnt = allEntities.find((e) => isGovPluginId(e.id));
    const govHubId = matrixHubEnt?.id || 'plugin:archmatrix-governance';
    const findAgent = (name, fb) =>
      allEntities.find((e) => e.id === `agent:${name}`) || allEntities.filter((e) => e.kind === 'agent' && e.enabled !== false)[fb];

    const demoBeams = [...rawBeams];
    const skillBeamId = demoSkill ? `demo:${demoSkill.id}-->${project.id}` : null;
    if (demoSkill && !demoBeams.some((b) => b.sourceId === demoSkill.id)) {
      demoBeams.push({
        id: skillBeamId,
        sourceId: demoSkill.id,
        sourceName: demoSkill.name,
        sourceKind: 'skill',
        targetId: project.id,
        behavior: 'receiving',
        lastAction: 'read_file',
        lastTool: 'read_file',
        lastAt: now - 1000,
        count: 4,
        status: 'ok',
        active: true,
      });
    }
    if (demoSkill2 && !demoBeams.some((b) => b.sourceId === demoSkill2.id)) {
      demoBeams.push({
        id: `demo:${demoSkill2.id}-->${project.id}`,
        sourceId: demoSkill2.id,
        sourceName: demoSkill2.name,
        sourceKind: 'skill',
        targetId: project.id,
        behavior: 'skill_stable',
        lastAction: 'skill:ready',
        lastTool: 'read_file',
        lastAt: now - 60000,
        count: 2,
        status: 'ok',
        active: false,
      });
    }
    if (matrixHubEnt && !demoBeams.some((b) => b.sourceId === matrixHubEnt.id)) {
      demoBeams.push({
        id: `demo:${matrixHubEnt.id}-->${project.id}`,
        sourceId: matrixHubEnt.id,
        sourceName: matrixHubEnt.name,
        sourceKind: 'plugin',
        isMatrixHub: true,
        targetId: project.id,
        behavior: 'skill_stable',
        lastAction: 'dispatch:L0-L3',
        lastTool: 'matrix_governance',
        lastAt: now - 400,
        count: 6,
        status: 'ok',
        active: true,
      });
    }

    const specs = [
      { name: 'neo', fb: 0, level: 0, behavior: 'protecting', action: 'L0:guard-alert', status: 'blocked', active: true, targetOrbitId: skillBeamId, targetEntityName: demoSkill?.name || '' },
      { name: 'oracle', fb: 1, level: 1, behavior: 'receiving', action: 'L1:triage:cypher', status: 'ok', active: true },
      { name: 'morpheus', fb: 2, level: 2, behavior: 'sending', action: 'L2:mentor-L4', status: 'ok', active: true, targetOrbitId: skillBeamId, targetEntityName: demoSkill?.name || '' },
      { name: 'cypher', fb: 3, level: 3, behavior: 'agent_stable', action: 'L3:coord:code', status: 'ok', active: false },
    ];
    specs.forEach((s, idx) => {
      const ent = findAgent(s.name, s.fb);
      if (!ent || demoBeams.some((b) => b.sourceId === ent.id)) return;
      demoBeams.push({
        id: `demo:${ent.id}-->${project.id}`,
        sourceId: ent.id,
        sourceName: ent.name,
        sourceKind: 'agent',
        isSubagent: true,
        isMatrixAgent: true,
        parentPluginId: govHubId,
        matrixLevel: s.level,
        targetId: project.id,
        targetOrbitId: s.targetOrbitId || null,
        targetEntityName: s.targetEntityName || '',
        targetProcess: s.targetEntityName || project.label,
        behavior: s.behavior,
        lastAction: s.action,
        lastTool: 'matrix_hook',
        lastAt: now - idx * 800,
        count: 2 + idx,
        status: s.status,
        active: s.active,
      });
    });
    rawBeams = demoBeams;
  }

  // Deduplicate beams per canonical entity within the same folder/project
  const taskScope = project.workspace || project.id;
  const mergedByKey = new Map();
  const rawIdToStableId = new Map();
  for (const b of rawBeams) {
    const ent = entityMap.get(b.sourceId);
    // Remove skills/agents that were disabled or removed from the project/environment
    if (!ent || ent.enabled === false) continue;

    const canonKey = canonicalTaskKey(b, ent);
    const stableId = `${canonKey}@${taskScope}`;
    rawIdToStableId.set(b.id, stableId);

    const prev = mergedByKey.get(canonKey);
    if (!prev) {
      mergedByKey.set(canonKey, { ...b, id: stableId, entity: ent });
    } else {
      const newer = (b.lastAt || 0) >= (prev.lastAt || 0) ? b : prev;
      const preferNewEnt = (canonKey === 'hub:governance' && ent.id === 'plugin:archmatrix-governance')
        || (prev.entity.source === 'runtime' && ent.source !== 'runtime')
        || ((b.lastAt || 0) >= (prev.lastAt || 0) && ent.source !== 'runtime' && !(canonKey === 'hub:governance' && prev.entity.id === 'plugin:archmatrix-governance'));
      const chosenEnt = preferNewEnt ? ent : prev.entity;
      mergedByKey.set(canonKey, {
        ...prev,
        ...newer,
        id: stableId,
        sourceId: chosenEnt.id,
        sourceName: chosenEnt.name || newer.sourceName || prev.sourceName,
        sourceKind: chosenEnt.kind || newer.sourceKind || prev.sourceKind,
        count: (prev.count || 0) + (b.count || 0),
        active: Boolean(prev.active || b.active),
        isSubagent: Boolean(prev.isSubagent || b.isSubagent),
        isMatrixAgent: Boolean(prev.isMatrixAgent || b.isMatrixAgent),
        isMatrixHub: Boolean(prev.isMatrixHub || b.isMatrixHub),
        targetOrbitId: newer.targetOrbitId || prev.targetOrbitId || null,
        targetEntityName: newer.targetEntityName || prev.targetEntityName || '',
        entity: chosenEnt,
      });
    }
  }

  for (const b of mergedByKey.values()) {
    if (b.targetOrbitId && rawIdToStableId.has(b.targetOrbitId)) {
      b.targetOrbitId = rawIdToStableId.get(b.targetOrbitId);
    }
  }

  const hasMatrixAgents = [...mergedByKey.values()].some((b) => b.isMatrixAgent);

  // Extract Antigravity Core beam to merge directly into the central Project Sun (never orbits)
  let coreBeam = null;
  for (const [k, b] of mergedByKey.entries()) {
    if (b.sourceId === 'agent:antigravity-core' || b.entity?.id === 'agent:antigravity-core') {
      coreBeam = b;
      mergedByKey.delete(k);
      break;
    }
  }

  // Filter by Framework/Core toggle, kind filter, and search
  const visibleBeams = [];
  for (const b of mergedByKey.values()) {
    const e = b.entity;
    if (!state.showFrameworkCore && isFrameworkOrCoreEntity(e, b)) continue;
    const isHub = Boolean(e.isMatrixHub || b.isMatrixHub);
    const isSub = Boolean(b.isSubagent) || (e.kind === 'agent' && e.id !== 'agent:antigravity-core');
    if (isHub && hasMatrixAgents) {
      if (matchesSearch(`${e.name} ${e.source} ${e.description}`)) visibleBeams.push(b);
      continue;
    }
    if (state.filterKind === 'agent' && e.kind !== 'agent') continue;
    if (state.filterKind === 'subagent' && !isSub) continue;
    if (state.filterKind === 'skill' && e.kind === 'agent') continue;
    if (!matchesSearch(`${e.name} ${e.source} ${e.description}`)) continue;
    visibleBeams.push(b);
  }

  return {
    project: {
      ...project,
      coreBeam,
    },
    entities: visibleBeams.map((b) => b.entity),
    beams: visibleBeams,
  };
}

function computeOrbitPos(cx, cy, orbit, angle) {
  const lx = Math.cos(angle) * orbit.rx;
  const ly = Math.sin(angle) * orbit.ry;
  return {
    x: cx + lx * orbit.cosT - ly * orbit.sinT,
    y: cy + lx * orbit.sinT + ly * orbit.cosT,
  };
}

function rebuildGraph() {
  const { project, beams } = getEffectiveData();
  const isDark = state.theme !== 'light';

  const moonCount = beams.filter((b) => b.sourceKind === 'agent').length;
  const satCount = beams.filter((b) => b.sourceKind !== 'agent' && !b.isMatrixHub).length;
  const subCount = beams.filter((b) => b.isSubagent).length;

  els.statRunning.textContent = project && project.state === 'running' ? '1' : '0';
  els.statBeams.textContent = String(beams.length);
  els.statAgents.textContent = String(subCount);
  els.statPlugins.textContent = String(satCount);

  if (!project) {
    state.project = null;
    state.orbits = [];
    state.orbitById.clear();
    state.matrixHub = null;
    els.emptyHint.classList.remove('hidden');
    return;
  }

  const coreBeam = project.coreBeam || null;
  const coreBehavior = coreBeam?.behavior || 'agent_stable';
  const corePulsing = Boolean(coreBeam?.active)
    || coreBehavior === 'receiving'
    || coreBehavior === 'sending'
    || coreBehavior === 'protecting';

  state.project = {
    ...project,
    x: 0,
    y: 0,
    radius: 18,
    moonCount,
    satCount,
    coreBeam,
    coreBehavior,
    corePulsing,
    coreColor: getBehaviorColor(coreBehavior, isDark),
  };

  const regularList = beams.filter((b) => !b.isMatrixAgent);
  const matrixList = beams.filter((b) => b.isMatrixAgent);
  const deployedCount = matrixList.length;
  const beamIdSet = new Set(beams.map((b) => b.id));
  const nextOrbits = [];
  const maxR = Math.min(270, Math.max(170, Math.min(viewW, viewH) * 0.42));

  const pushOrbit = (b, {
    seed,
    idx,
    total,
    rx,
    ry,
    speed,
    orbitMode,
    bodyType,
    isHub = false,
    nodeRadius,
    prefix = '',
    defaultBehavior,
  }) => {
    const tilt = seededRand(seed, `${prefix}tilt`) * Math.PI;
    const angle = state.orbitAngles.get(b.id)
      ?? ((idx / Math.max(total, 1)) * Math.PI * 2 + seededRand(seed, `${prefix}ph`) * 0.9);
    state.orbitAngles.set(b.id, angle);
    // New agents/skills emerge smoothly from inside the Project Sun (0, 0)
    if (!state.spawnProgress.has(b.id)) state.spawnProgress.set(b.id, 0);

    const behavior = b.behavior || defaultBehavior;
    const orbitObj = {
      ...b,
      orbitKey: b.id,
      orbitMode,
      bodyType,
      isMatrixHub: isHub,
      deployedCount: isHub ? deployedCount : 0,
      behavior,
      isPulsing: Boolean(b.active) || behavior === 'receiving' || behavior === 'sending' || behavior === 'protecting',
      color: getBehaviorColor(behavior, isDark),
      rx,
      ry,
      tilt,
      cosT: Math.cos(tilt),
      sinT: Math.sin(tilt),
      dir: seededRand(seed, `${prefix}dir`) >= 0.5 ? 1 : -1,
      speed,
      angle,
      pulseOffset: seededRand(seed, `${prefix}pls`),
      x: 0,
      y: 0,
      nodeRadius,
    };
    const pos = computeOrbitPos(0, 0, orbitObj, angle);
    orbitObj.x = pos.x;
    orbitObj.y = pos.y;
    nextOrbits.push(orbitObj);
  };

  regularList.forEach((b, idx) => {
    const seed = `${b.sourceId}@${project.id}:${regularList.length}`;
    const isHub = Boolean(b.isMatrixHub || isGovPluginId(b.sourceId));
    const isMoon = b.sourceKind === 'agent';
    const baseR = isHub ? 78 : (isMoon ? 74 : 96);
    const stepR = regularList.length <= 4 ? 26 : 18;
    const rx = Math.max(66, Math.min(maxR, baseR + idx * stepR + (seededRand(seed, 'rj') - 0.5) * 14));
    const ry = Math.max(46, rx * (0.64 + seededRand(seed, 'ecc') * 0.26));
    pushOrbit(b, {
      seed,
      idx,
      total: regularList.length,
      rx,
      ry,
      speed: (b.active ? 0.22 : 0.10) * Math.sqrt(100 / rx) * (0.85 + seededRand(seed, 'spd') * 0.3),
      orbitMode: 'project',
      bodyType: isHub ? 'hub' : (isMoon ? 'moon' : 'satellite'),
      isHub,
      nodeRadius: isHub ? 9 : (isMoon ? 7 : 6.5),
      defaultBehavior: isMoon ? 'agent_stable' : 'skill_stable',
    });
  });

  const itemCounts = new Map();
  matrixList.forEach((b, idx) => {
    const seed = `${b.sourceId}@${project.id}:matrix:${deployedCount}`;
    const orbitMode = b.targetOrbitId && beamIdSet.has(b.targetOrbitId) ? 'item' : 'project';
    let rx;
    let ry;
    let speed;
    if (orbitMode === 'item') {
      const subIdx = itemCounts.get(b.targetOrbitId) || 0;
      itemCounts.set(b.targetOrbitId, subIdx + 1);
      rx = 26 + Math.min(subIdx, 3) * 7 + seededRand(seed, 'irx') * 5;
      ry = rx * (0.66 + seededRand(seed, 'iecc') * 0.22);
      speed = (b.active ? 0.42 : 0.22) * (0.85 + seededRand(seed, 'ispd') * 0.3);
    } else {
      const level = b.matrixLevel ?? 3;
      rx = Math.max(70, Math.min(maxR, 82 + level * 26 + (seededRand(seed, 'mrj') - 0.5) * 14));
      ry = Math.max(48, rx * (0.64 + seededRand(seed, 'mecc') * 0.26));
      speed = (b.active ? 0.24 : 0.11) * Math.sqrt(100 / rx) * (0.85 + seededRand(seed, 'mspd') * 0.3);
    }
    pushOrbit(b, {
      seed,
      idx,
      total: deployedCount,
      rx,
      ry,
      speed,
      orbitMode,
      bodyType: 'moon',
      isHub: false,
      nodeRadius: 6.5,
      prefix: 'm',
      defaultBehavior: 'agent_stable',
    });
  });

  // Prune removed/disabled entities from angle/spawn maps
  const activeIds = new Set(nextOrbits.map((o) => o.id));
  for (const k of [...state.spawnProgress.keys()]) {
    if (!activeIds.has(k)) state.spawnProgress.delete(k);
  }
  for (const k of [...state.orbitAngles.keys()]) {
    if (!activeIds.has(k)) state.orbitAngles.delete(k);
  }

  state.orbits = nextOrbits;
  state.orbitById = new Map(nextOrbits.map((o) => [o.id, o]));
  state.matrixHub = nextOrbits.find((o) => o.isMatrixHub) || null;

  if (!state.userMovedCamera) fitCameraToScene();
  els.emptyHint.classList.toggle('hidden', nextOrbits.length > 0 || state.demoMode);
}

function fitCameraToScene() {
  let maxReach = 140;
  for (const o of state.orbits) {
    if (o.orbitMode === 'project' && o.rx + 42 > maxReach) {
      maxReach = o.rx + 42;
    }
  }
  const avail = Math.max(220, Math.min(viewW - 64, viewH - 96));
  state.camera = {
    x: 0,
    y: 0,
    zoom: Math.max(0.55, Math.min(1.15, avail / (maxReach * 2))),
  };
}

function screenToWorld(sx, sy) {
  return {
    x: (sx - viewW / 2 - state.camera.x) / state.camera.zoom,
    y: (sy - viewH / 2 - state.camera.y) / state.camera.zoom,
  };
}

function distToOrbitEllipse(wx, wy, cx, cy, orbit) {
  const dx = wx - cx;
  const dy = wy - cy;
  const lx = dx * orbit.cosT + dy * orbit.sinT;
  const ly = -dx * orbit.sinT + dy * orbit.cosT;
  const norm = Math.hypot(lx / orbit.rx, ly / orbit.ry);
  if (norm < 0.001) return Math.min(orbit.rx, orbit.ry);
  return Math.abs(norm - 1) * (orbit.rx + orbit.ry) * 0.5;
}

function hitTest(sx, sy) {
  const w = screenToWorld(sx, sy);
  const invZ = 1 / state.camera.zoom;

  for (const orbit of state.orbits) {
    if (Math.hypot(w.x - orbit.x, w.y - orbit.y) <= (orbit.nodeRadius + 10) * invZ) {
      return { type: 'orbitNode', orbit };
    }
  }
  if (state.project && Math.hypot(w.x, w.y) <= (state.project.radius + 10) * invZ) {
    return { type: 'project' };
  }

  let bestTrack = null;
  let bestDist = 7 * invZ;
  for (const orbit of state.orbits) {
    const center = orbit.orbitMode === 'item' && orbit.targetOrbitId
      ? state.orbitById.get(orbit.targetOrbitId)
      : null;
    const d = distToOrbitEllipse(w.x, w.y, center ? center.x : 0, center ? center.y : 0, orbit);
    if (d < bestDist) {
      bestDist = d;
      bestTrack = orbit;
    }
  }
  return bestTrack ? { type: 'orbitTrack', orbit: bestTrack } : null;
}

function resolveFocus() {
  if (state.hovered) return state.hovered;
  if (!state.selected) return null;
  if (state.selected.kind === 'activity') return { type: 'project' };
  if (state.selected.kind === 'beam') {
    const orbit = state.orbitById.get(state.selected.id);
    return orbit ? { type: 'orbitTrack', orbit } : null;
  }
  const orbit = state.orbits.find((o) => o.sourceId === state.selected.id);
  return orbit ? { type: 'orbitNode', orbit } : null;
}

function isOrbitFocused(focus, orbit) {
  if (!focus || focus.type === 'project') return true;
  if (focus.type === 'orbitNode' || focus.type === 'orbitTrack') {
    const fo = focus.orbit;
    if (orbit.id === fo.id || orbit.sourceId === fo.sourceId) return true;
    if (fo.isMatrixHub && orbit.isMatrixAgent) return true;
    if (fo.isMatrixAgent && (orbit.isMatrixHub || (fo.targetOrbitId && orbit.id === fo.targetOrbitId))) return true;
    return false;
  }
  return true;
}

function drawTag(x, y, text, dotColor, alpha, isDark) {
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.font = FONT_MONO_TAG;
  const padX = 8;
  const dotR = 2.5;
  const dotGap = 6;
  const h = 20;
  const textW = Math.min(204, ctx.measureText(text).width);
  const w = padX * 2 + dotR * 2 + dotGap + textW;
  const rx = x - w / 2;
  const ry = y - h / 2;

  ctx.beginPath();
  ctx.roundRect(rx, ry, w, h, 6);
  ctx.fillStyle = isDark ? '#19191B' : '#FFFFFF';
  ctx.fill();
  ctx.lineWidth = 1;
  ctx.strokeStyle = isDark ? 'rgba(237, 237, 237, 0.14)' : 'rgba(23, 23, 23, 0.14)';
  ctx.stroke();

  ctx.fillStyle = dotColor;
  ctx.beginPath();
  ctx.arc(rx + padX + dotR, y, dotR, 0, Math.PI * 2);
  ctx.fill();

  ctx.fillStyle = isDark ? '#EDEDED' : '#171717';
  ctx.textAlign = 'left';
  ctx.textBaseline = 'middle';
  ctx.fillText(text, rx + padX + dotR * 2 + dotGap, y + 0.5, textW);
  ctx.restore();
}

function drawProjectPlate(x, y, title, subtitle, isRunning, isFocused, isDark) {
  ctx.save();
  ctx.font = FONT_UI_MED;
  const titleW = Math.min(188, ctx.measureText(title).width);
  ctx.font = FONT_MONO_SM;
  const subW = Math.min(188, ctx.measureText(subtitle).width);

  const w = Math.max(titleW, subW) + 20;
  const h = 32;
  const rx = x - w / 2;

  ctx.beginPath();
  ctx.roundRect(rx, y, w, h, 6);
  ctx.fillStyle = isDark ? 'rgba(25, 25, 27, 0.94)' : 'rgba(255, 255, 255, 0.96)';
  ctx.fill();
  ctx.lineWidth = 1;
  ctx.strokeStyle = isFocused
    ? (isDark ? 'rgba(56, 189, 248, 0.65)' : 'rgba(2, 132, 199, 0.65)')
    : (isRunning
      ? (isDark ? 'rgba(237, 237, 237, 0.16)' : 'rgba(23, 23, 23, 0.16)')
      : (isDark ? 'rgba(237, 237, 237, 0.08)' : 'rgba(23, 23, 23, 0.09)'));
  ctx.stroke();

  ctx.textAlign = 'center';
  ctx.textBaseline = 'top';
  ctx.font = FONT_UI_MED;
  ctx.fillStyle = isDark ? '#EDEDED' : '#171717';
  ctx.fillText(title, x, y + 5, 188);

  ctx.font = FONT_MONO_SM;
  ctx.fillStyle = isDark ? '#85858B' : '#737373';
  ctx.fillText(subtitle, x, y + 19, 188);
  ctx.restore();
}

function drawNodeScrimLabel(x, y, title, actionSub, isDark) {
  ctx.save();
  ctx.font = FONT_UI_SM;
  const titleW = Math.min(148, ctx.measureText(title).width);
  let subW = 0;
  if (actionSub) {
    ctx.font = FONT_MONO_SM;
    subW = Math.min(148, ctx.measureText(actionSub).width);
  }
  const w = Math.max(titleW, subW) + 12;
  const h = actionSub ? 28 : 16;

  ctx.beginPath();
  ctx.roundRect(x - w / 2, y, w, h, 4);
  ctx.fillStyle = isDark ? 'rgba(15, 15, 16, 0.84)' : 'rgba(244, 244, 245, 0.90)';
  ctx.fill();

  ctx.textAlign = 'center';
  ctx.textBaseline = 'top';
  ctx.font = FONT_UI_SM;
  ctx.fillStyle = isDark ? '#D4D4D8' : '#27272A';
  ctx.fillText(title, x, y + 2, 148);

  if (actionSub) {
    ctx.font = FONT_MONO_SM;
    ctx.fillStyle = isDark ? '#85858B' : '#737373';
    ctx.fillText(actionSub, x, y + 15, 148);
  }
  ctx.restore();
}

function advanceOrbitWithSpawn(orbit, cx, cy, originX, originY, dt) {
  const isHoveredThis = (state.hovered?.type === 'orbitNode' || state.hovered?.type === 'orbitTrack')
    && state.hovered.orbit.id === orbit.id;

  if (!state.paused && !isHoveredThis) {
    orbit.angle += orbit.speed * orbit.dir * dt;
    state.orbitAngles.set(orbit.id, orbit.angle);
  }

  const target = computeOrbitPos(cx, cy, orbit, orbit.angle);
  let p = state.spawnProgress.get(orbit.id);
  if (p === undefined) p = 1;
  if (!state.paused && p < 1) {
    p = Math.min(1, p + dt / 0.85);
    state.spawnProgress.set(orbit.id, p);
  }

  if (p < 1) {
    const ease = 1 - Math.pow(1 - p, 3);
    const dx = target.x - originX;
    const dy = target.y - originY;
    const len = Math.hypot(dx, dy) || 1;
    const sign = orbit.dir >= 0 ? 1 : -1;
    const ctrlX = (originX + target.x) * 0.5 + (-dy / len) * 22 * sign;
    const ctrlY = (originY + target.y) * 0.5 + (dx / len) * 22 * sign;
    const inv = 1 - ease;
    orbit.x = inv * inv * originX + 2 * inv * ease * ctrlX + ease * ease * target.x;
    orbit.y = inv * inv * originY + 2 * inv * ease * ctrlY + ease * ease * target.y;
  } else {
    orbit.x = target.x;
    orbit.y = target.y;
  }
  return p;
}

function drawFrame(now) {
  const dt = state.lastFrameAt ? Math.min(0.05, (now - state.lastFrameAt) / 1000) : 0.016;
  state.lastFrameAt = now;

  const isDark = state.theme !== 'light';
  const stageBg = isDark ? '#0F0F10' : '#F4F4F5';
  const invSqrtZoom = 1 / Math.sqrt(state.camera.zoom);
  const focus = resolveFocus();

  // Pass 0a: Advance primary project orbits (emerging from Project Sun at 0,0)
  for (const orbit of state.orbits) {
    if (orbit.isMatrixAgent) continue;
    advanceOrbitWithSpawn(orbit, 0, 0, 0, 0, dt);
  }

  // Pass 0b: Advance MATRIX agents (emerging from inside MATRIX Hub onto Project or Skill orbit)
  const hub = state.matrixHub;
  for (const orbit of state.orbits) {
    if (!orbit.isMatrixAgent) continue;
    const center = orbit.orbitMode === 'item' && orbit.targetOrbitId
      ? state.orbitById.get(orbit.targetOrbitId)
      : null;
    const originX = hub ? hub.x : 0;
    const originY = hub ? hub.y : 0;
    advanceOrbitWithSpawn(orbit, center ? center.x : 0, center ? center.y : 0, originX, originY, dt);
  }

  ctx.save();
  ctx.scale(dpr, dpr);
  ctx.fillStyle = stageBg;
  ctx.fillRect(0, 0, viewW, viewH);

  ctx.translate(viewW / 2 + state.camera.x, viewH / 2 + state.camera.y);
  ctx.scale(state.camera.zoom, state.camera.zoom);

  // 1. Draw tilted elliptical orbital tracks + compact wake arcs + emergence tethers
  for (const orbit of state.orbits) {
    const center = orbit.orbitMode === 'item' && orbit.targetOrbitId
      ? state.orbitById.get(orbit.targetOrbitId)
      : null;
    const cx = center ? center.x : 0;
    const cy = center ? center.y : 0;
    const connected = isOrbitFocused(focus, orbit);
    const isExactFocus = (focus?.type === 'orbitNode' || focus?.type === 'orbitTrack') && focus.orbit.id === orbit.id;

    ctx.save();
    ctx.strokeStyle = orbit.color;
    ctx.lineWidth = (isExactFocus ? 1.5 : 1) * invSqrtZoom;
    ctx.globalAlpha = connected ? (isExactFocus ? 0.56 : (orbit.isPulsing ? 0.24 : 0.14)) : 0.04;
    if (orbit.isSubagent) ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.ellipse(cx, cy, orbit.rx, orbit.ry, orbit.tilt, 0, Math.PI * 2);
    ctx.stroke();
    ctx.setLineDash([]);

    // Compact 6-segment tapered orbital wake (optimized draw calls)
    if (connected) {
      const trailArc = orbit.isPulsing ? 0.58 : 0.30;
      const steps = 6;
      ctx.lineCap = 'round';
      for (let s = 0; s < steps; s += 1) {
        const f0 = s / steps;
        const f1 = (s + 1) / steps;
        const p0 = computeOrbitPos(cx, cy, orbit, orbit.angle - orbit.dir * trailArc * f0);
        const p1 = computeOrbitPos(cx, cy, orbit, orbit.angle - orbit.dir * trailArc * f1);
        ctx.globalAlpha = (1 - f1) * (orbit.isPulsing ? 0.62 : 0.30);
        ctx.lineWidth = ((1 - f0) * 1.7 + 0.5) * invSqrtZoom;
        ctx.beginPath();
        ctx.moveTo(p0.x, p0.y);
        ctx.lineTo(p1.x, p1.y);
        ctx.stroke();
      }
    }

    // Emergence tether while spawning out of Project Sun or MATRIX Hub (or when focused)
    const spawnP = state.spawnProgress.get(orbit.id) ?? 1;
    const hubFocused = (focus?.type === 'orbitNode' || focus?.type === 'orbitTrack') && focus.orbit.isMatrixHub;
    const showMatrixTether = orbit.isMatrixAgent && hub && (spawnP < 1 || isExactFocus || hubFocused || (connected && orbit.isPulsing));
    const showSunEmergence = !orbit.isMatrixAgent && spawnP < 1;
    if (showMatrixTether || showSunEmergence) {
      const ox = orbit.isMatrixAgent && hub ? hub.x : 0;
      const oy = orbit.isMatrixAgent && hub ? hub.y : 0;
      const dx = orbit.x - ox;
      const dy = orbit.y - oy;
      const len = Math.hypot(dx, dy) || 1;
      const sign = orbit.dir >= 0 ? 1 : -1;
      const ctrlX = (ox + orbit.x) * 0.5 + (-dy / len) * 22 * sign;
      const ctrlY = (oy + orbit.y) * 0.5 + (dx / len) * 22 * sign;

      ctx.strokeStyle = orbit.color;
      ctx.lineWidth = (spawnP < 1 || isExactFocus ? 1.3 : 1) * invSqrtZoom;
      ctx.globalAlpha = spawnP < 1 ? 0.52 : (isExactFocus || hubFocused ? 0.40 : 0.14);
      ctx.setLineDash([3, 4]);
      ctx.beginPath();
      ctx.moveTo(ox, oy);
      ctx.quadraticCurveTo(ctrlX, ctrlY, orbit.x, orbit.y);
      ctx.stroke();
      ctx.setLineDash([]);
    }
    ctx.restore();
  }

  // 2. Draw central Project Sun at (0, 0) — hosts Antigravity Core and its live interactions
  if (state.project) {
    const p = state.project;
    const isRunning = p.state === 'running';
    const isFocused = focus?.type === 'project';
    const sunR = p.radius;
    const sunColor = state.showFrameworkCore && p.coreBeam ? p.coreColor : (isDark ? '#EDEDED' : '#171717');

    ctx.save();
    if (state.showFrameworkCore && p.corePulsing && !state.paused) {
      const pulsePhase = (now / 1500) % 1;
      const breath = 0.5 + 0.5 * Math.sin(pulsePhase * Math.PI * 2);

      const haloR = sunR * (1.85 + breath * 0.45);
      const halo = ctx.createRadialGradient(0, 0, sunR * 0.4, 0, 0, haloR);
      halo.addColorStop(0, sunColor);
      halo.addColorStop(1, 'rgba(0, 0, 0, 0)');
      ctx.save();
      ctx.globalAlpha = 0.16 + breath * 0.18;
      ctx.fillStyle = halo;
      ctx.beginPath();
      ctx.arc(0, 0, haloR, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      const ringR = sunR + 4 + pulsePhase * 18;
      const ringFade = (1 - pulsePhase) * (1 - pulsePhase);
      ctx.save();
      ctx.globalAlpha = ringFade * 0.5;
      ctx.strokeStyle = sunColor;
      ctx.lineWidth = 1.25 * invSqrtZoom;
      ctx.beginPath();
      ctx.arc(0, 0, ringR, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }

    ctx.strokeStyle = isDark ? 'rgba(237, 237, 237, 0.14)' : 'rgba(23, 23, 23, 0.15)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.arc(0, 0, sunR + 7, 0, Math.PI * 2);
    ctx.stroke();

    if (isRunning || isFocused) {
      ctx.strokeStyle = isFocused ? (isDark ? '#38BDF8' : '#0284C7') : sunColor;
      ctx.globalAlpha = isFocused ? 0.85 : 0.42;
      ctx.setLineDash([3, 4]);
      ctx.beginPath();
      ctx.arc(0, 0, sunR + 14, 0, Math.PI * 2);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.globalAlpha = 1;
    }

    ctx.fillStyle = sunColor;
    ctx.beginPath();
    ctx.arc(0, 0, sunR, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = stageBg;
    ctx.beginPath();
    ctx.arc(0, 0, 4.5, 0, Math.PI * 2);
    ctx.fill();

    const title = p.label.length > 26 ? `${p.label.slice(0, 25)}\u2026` : p.label;
    const moonTxt = p.moonCount === 1 ? '1 agente' : `${p.moonCount} agentes`;
    const satTxt = p.satCount === 1 ? '1 skill' : `${p.satCount} skills`;
    const coreAction = state.showFrameworkCore && p.corePulsing && p.coreBeam?.lastAction
      ? p.coreBeam.lastAction
      : `${moonTxt} \u00b7 ${satTxt}`;
    drawProjectPlate(0, sunR + 12, title, coreAction, isRunning, isFocused, isDark);
    ctx.restore();
  }

  // 3. Draw orbiting Moons (Agents), Satellites (Skills), and MATRIX Hub
  for (const orbit of state.orbits) {
    const connected = isOrbitFocused(focus, orbit);
    const isExactFocus = (focus?.type === 'orbitNode' || focus?.type === 'orbitTrack') && focus.orbit.id === orbit.id;
    const orbitColor = orbit.color;
    const baseAlpha = connected ? 1 : 0.16;

    ctx.save();
    ctx.globalAlpha = baseAlpha;

    // Pulsing optical light when actively executing
    let breath = 0;
    if (orbit.isPulsing && !state.paused) {
      const pulsePhase = ((now / 1400) + (orbit.pulseOffset || 0)) % 1;
      breath = 0.5 + 0.5 * Math.sin(pulsePhase * Math.PI * 2);

      const haloR = orbit.nodeRadius * (1.85 + breath * 0.6);
      const halo = ctx.createRadialGradient(orbit.x, orbit.y, orbit.nodeRadius * 0.3, orbit.x, orbit.y, haloR);
      halo.addColorStop(0, orbitColor);
      halo.addColorStop(1, 'rgba(0, 0, 0, 0)');
      ctx.save();
      ctx.globalAlpha = baseAlpha * (0.18 + breath * 0.22);
      ctx.fillStyle = halo;
      ctx.beginPath();
      ctx.arc(orbit.x, orbit.y, haloR, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      const ringR = orbit.nodeRadius + 1.5 + pulsePhase * 11;
      const ringFade = (1 - pulsePhase) * (1 - pulsePhase);
      ctx.save();
      ctx.globalAlpha = baseAlpha * ringFade * 0.58;
      ctx.strokeStyle = orbitColor;
      ctx.lineWidth = 1.2 * invSqrtZoom;
      ctx.beginPath();
      ctx.arc(orbit.x, orbit.y, ringR, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }

    if (orbit.bodyType === 'hub') {
      const hexR = orbit.nodeRadius + 2;
      const hexColor = orbit.deployedCount > 0 ? (isDark ? '#4CC38A' : '#16A34A') : orbitColor;
      ctx.fillStyle = stageBg;
      ctx.beginPath();
      for (let k = 0; k < 6; k += 1) {
        const a = (k / 6) * Math.PI * 2 - Math.PI / 6;
        const hx = orbit.x + Math.cos(a) * hexR;
        const hy = orbit.y + Math.sin(a) * hexR;
        if (k === 0) ctx.moveTo(hx, hy);
        else ctx.lineTo(hx, hy);
      }
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = hexColor;
      ctx.lineWidth = isExactFocus ? 2 : 1.5;
      ctx.stroke();

      ctx.fillStyle = hexColor;
      ctx.beginPath();
      ctx.arc(orbit.x, orbit.y, 2.8, 0, Math.PI * 2);
      ctx.fill();

      const govLbl = getGovHubLabel(orbit.sourceId);
      if (isExactFocus) {
        drawTag(orbit.x, orbit.y - hexR - 14, `${govLbl} Hub \u00b7 ${orbit.deployedCount} agentes`, hexColor, 0.98, isDark);
      } else {
        drawNodeScrimLabel(orbit.x, orbit.y + hexR + 6, orbit.deployedCount > 0 ? `${govLbl} \u00b7 ${orbit.deployedCount}` : govLbl, '', isDark);
      }
    } else if (orbit.bodyType === 'satellite') {
      const satR = orbit.nodeRadius;
      const wingAngle = orbit.angle + Math.PI / 2;
      const wx = Math.cos(wingAngle) * (satR + 4.5);
      const wy = Math.sin(wingAngle) * (satR + 4.5);

      ctx.strokeStyle = orbitColor;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(orbit.x - wx, orbit.y - wy);
      ctx.lineTo(orbit.x + wx, orbit.y + wy);
      ctx.stroke();

      ctx.fillStyle = orbitColor;
      ctx.beginPath();
      ctx.moveTo(orbit.x, orbit.y - satR);
      ctx.lineTo(orbit.x + satR, orbit.y);
      ctx.lineTo(orbit.x, orbit.y + satR);
      ctx.lineTo(orbit.x - satR, orbit.y);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = stageBg;
      ctx.lineWidth = 1.25;
      ctx.stroke();

      if (orbit.isPulsing) {
        ctx.save();
        ctx.globalAlpha = baseAlpha * (0.45 + breath * 0.5);
        ctx.fillStyle = '#FFFFFF';
        ctx.beginPath();
        ctx.arc(orbit.x, orbit.y, satR * 0.34, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }

      if (isExactFocus) {
        drawTag(orbit.x, orbit.y - satR - 16, `sat \u00b7 ${orbit.sourceName} \u00b7 ${formatBehaviorLabel(orbit.behavior)}`, orbitColor, 0.98, isDark);
      } else {
        const lbl = orbit.sourceName.length > 22 ? `${orbit.sourceName.slice(0, 21)}\u2026` : orbit.sourceName;
        const actSub = orbit.isPulsing && orbit.lastAction && orbit.lastAction !== orbit.sourceName
          ? (orbit.lastAction.length > 22 ? `${orbit.lastAction.slice(0, 21)}\u2026` : orbit.lastAction)
          : '';
        drawNodeScrimLabel(orbit.x, orbit.y + satR + 6, lbl, actSub, isDark);
      }
    } else {
      if (orbit.isSubagent) {
        ctx.save();
        ctx.strokeStyle = orbitColor;
        ctx.globalAlpha = connected ? 0.62 : 0.12;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.arc(orbit.x, orbit.y, orbit.nodeRadius + 2.8, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      }

      if (isExactFocus) {
        ctx.strokeStyle = orbitColor;
        ctx.lineWidth = 1.25;
        ctx.beginPath();
        ctx.arc(orbit.x, orbit.y, orbit.nodeRadius + (orbit.isSubagent ? 5.5 : 3.5), 0, Math.PI * 2);
        ctx.stroke();
      }

      ctx.fillStyle = orbitColor;
      ctx.beginPath();
      ctx.arc(orbit.x, orbit.y, orbit.nodeRadius, 0, Math.PI * 2);
      ctx.fill();

      if (orbit.isPulsing) {
        ctx.save();
        ctx.globalAlpha = baseAlpha * (0.45 + breath * 0.5);
        ctx.fillStyle = '#FFFFFF';
        ctx.beginPath();
        ctx.arc(orbit.x, orbit.y, orbit.nodeRadius * 0.38, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }

      ctx.strokeStyle = stageBg;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.arc(orbit.x, orbit.y, orbit.nodeRadius, 0, Math.PI * 2);
      ctx.stroke();

      if (isExactFocus) {
        const prefix = orbit.isMatrixAgent && orbit.matrixLevel !== null && orbit.matrixLevel !== undefined
          ? `L${orbit.matrixLevel} \u00b7 `
          : (orbit.isSubagent ? 'lua \u00b7 ' : '');
        const targetInfo = orbit.isMatrixAgent && orbit.targetEntityName ? ` \u2192 ${orbit.targetEntityName}` : '';
        drawTag(orbit.x, orbit.y - orbit.nodeRadius - 16, `${prefix}${orbit.sourceName}${targetInfo} \u00b7 ${formatBehaviorLabel(orbit.behavior)}`, orbitColor, 0.98, isDark);
      } else {
        const rawLbl = orbit.isMatrixAgent && orbit.matrixLevel !== null && orbit.matrixLevel !== undefined
          ? `L${orbit.matrixLevel} \u00b7 ${orbit.sourceName}`
          : (orbit.isSubagent ? `sub: ${orbit.sourceName}` : orbit.sourceName);
        const lbl = rawLbl.length > 22 ? `${rawLbl.slice(0, 21)}\u2026` : rawLbl;
        const actSub = orbit.isPulsing && orbit.lastAction && orbit.lastAction !== orbit.sourceName
          ? (orbit.lastAction.length > 22 ? `${orbit.lastAction.slice(0, 21)}\u2026` : orbit.lastAction)
          : '';
        drawNodeScrimLabel(orbit.x, orbit.y + orbit.nodeRadius + 6, lbl, actSub, isDark);
      }
    }

    ctx.restore();
  }

  ctx.restore();
  requestAnimationFrame(drawFrame);
}

async function selectNode(sel) {
  state.selected = sel;
  state.selectedDetail = null;
  els.drawer.classList.remove('collapsed');
  els.toggleDrawerBtn.classList.add('active');
  els.toggleDrawerBtn.setAttribute('aria-pressed', 'true');
  switchTab('details');
  renderTokenMonitor();
  renderInspector();

  if (sel.kind === 'activity') {
    try {
      const res = await app.callServerTool({
        name: 'lumen_get_activity_detail',
        arguments: { activityId: sel.id },
      });
      if (res?.structuredContent && state.selected?.id === sel.id) {
        state.selectedDetail = res.structuredContent;
        renderInspector();
      }
    } catch {
      // Keep base snapshot details
    }
  }
}

function renderInspector() {
  const container = els.tabDetails;
  if (!state.selected || !state.snapshot) {
    container.innerHTML = '<div class="empty-selection">Selecione o projeto no centro, um agente (lua) ou uma skill (sat&eacute;lite) para ver os detalhes</div>';
    return;
  }

  const snap = state.snapshot;
  if (state.selected.kind === 'activity') {
    const act = snap.activities.find((a) => a.id === state.selected.id) || state.project?.data;
    if (!act) return;
    const coreBeam = state.project?.coreBeam || null;
    const coreState = coreBeam ? formatBehaviorLabel(coreBeam.behavior) : formatActivityState(act.state);
    const events = (state.selectedDetail?.events || snap.events.filter((e) => state.project?.activityIds?.has(e.conversationId))).slice(0, 20);

    container.innerHTML = `
      <div class="detail-card">
        <div class="detail-header">
          <div class="entity-meta">
            <span class="meta-dot meta-dot-${escapeHtml(coreBeam?.behavior || 'activity')}" aria-hidden="true"></span>
            <span>Projeto + Antigravity Core &middot; ${escapeHtml(coreState)}</span>
          </div>
          <div class="detail-title">${escapeHtml(state.project?.label || act.title)}</div>
          <div class="detail-sub">${coreBeam ? `&Uacute;ltima a&ccedil;&atilde;o do Core: ${escapeHtml(coreBeam.lastAction)} (${formatAgo(coreBeam.lastAt)})` : `${escapeHtml(act.title)} &middot; Atualizado ${formatAgo(act.lastActiveAt)}`}</div>
        </div>
        <div class="kv-grid">
          <div class="kv-box"><span class="kv-label">Intera&ccedil;&otilde;es Core</span><strong class="kv-value">${coreBeam ? coreBeam.count : act.stepCount}</strong></div>
          <div class="kv-box"><span class="kv-label">Em &oacute;rbita</span><strong class="kv-value">${state.orbits.length}</strong></div>
          <div class="kv-box"><span class="kv-label">Tokens gastos</span><strong class="kv-value">${act.totalTokens ? act.totalTokens.toLocaleString('pt-BR') : '&mdash;'}</strong></div>
          <div class="kv-box"><span class="kv-label">Modelo</span><strong class="kv-value">${escapeHtml(act.modelLabel || act.models?.[0] || '\u2014')}</strong></div>
        </div>
        <div class="detail-section">
          <div class="section-label">Agentes e skills em &oacute;rbita</div>
          <div class="mini-list">
            ${state.orbits.length ? state.orbits.map((o) => `
              <button type="button" class="mini-item mini-item-link" data-jump-kind="${escapeHtml(o.sourceKind)}" data-jump-id="${escapeHtml(o.sourceId)}">
                <div class="mini-top"><span>${escapeHtml(o.sourceName)}</span><span class="mini-count">${o.count}x</span></div>
                <div class="mini-meta">${escapeHtml(formatBehaviorLabel(o.behavior))} &middot; ${escapeHtml(o.lastAction)} &middot; ${formatAgo(o.lastAt)}</div>
              </button>
            `).join('') : '<div class="detail-sub">Nenhum emissor em &oacute;rbita</div>'}
          </div>
        </div>
        <div class="detail-section">
          <div class="section-label">Eventos recentes</div>
          <div class="mini-list">
            ${events.length ? events.slice(0, 10).map((ev) => `
              <div class="mini-item">
                <div class="mini-top"><span>${escapeHtml(ev.entityName)}</span><span class="mini-count">${formatAgo(ev.ts)}</span></div>
                <div class="mini-meta">${escapeHtml(ev.action)} &middot; ${escapeHtml(ev.source)}</div>
              </div>
            `).join('') : '<div class="detail-sub">Nenhum evento recente</div>'}
          </div>
        </div>
      </div>
    `;
  } else if (state.selected.kind === 'beam') {
    const orbit = state.orbitById.get(state.selected.id);
    if (!orbit) return;
    const kindLbl = formatKindLabel(orbit.sourceKind, orbit.isSubagent, orbit.isMatrixHub, orbit.matrixLevel);
    const targetLbl = orbit.targetEntityName || orbit.targetProcess || state.project?.label || orbit.targetId;
    container.innerHTML = `
      <div class="detail-card">
        <div class="detail-header">
          <div class="entity-meta">
            <span class="meta-dot meta-dot-${escapeHtml(orbit.behavior || 'agent_stable')}" aria-hidden="true"></span>
            <span>${escapeHtml(kindLbl)} &middot; ${escapeHtml(formatBehaviorLabel(orbit.behavior))}</span>
          </div>
          <div class="detail-title">${escapeHtml(orbit.sourceName)} &rarr; ${escapeHtml(targetLbl)}</div>
          <div class="detail-sub">&Uacute;ltima a&ccedil;&atilde;o: ${escapeHtml(orbit.lastAction)} (${formatAgo(orbit.lastAt)})</div>
        </div>
        <div class="kv-grid">
          <div class="kv-box"><span class="kv-label">Tipo</span><strong class="kv-value">${escapeHtml(kindLbl)}</strong></div>
          <div class="kv-box"><span class="kv-label">Estado</span><strong class="kv-value">${escapeHtml(formatBehaviorLabel(orbit.behavior))}</strong></div>
          <div class="kv-box"><span class="kv-label">${orbit.isMatrixAgent ? 'Alvo / Processo' : 'Intera\u00e7\u00f5es'}</span><strong class="kv-value">${orbit.isMatrixAgent ? escapeHtml(targetLbl) : orbit.count}</strong></div>
          <div class="kv-box"><span class="kv-label">${orbit.isMatrixAgent ? 'Origem' : 'Ferramenta'}</span><strong class="kv-value">${orbit.isMatrixAgent ? `${getGovHubLabel(orbit.parentPluginId)} Hub` : escapeHtml(orbit.lastTool || '\u2014')}</strong></div>
        </div>
      </div>
    `;
  } else {
    const ent = snap.entities.find((e) => e.id === state.selected.id);
    if (!ent) return;
    const orbit = state.orbits.find((o) => o.sourceId === ent.id);
    const isHub = Boolean(ent.isMatrixHub || orbit?.isMatrixHub || isGovPluginId(ent.id));
    const matrixLevel = ent.matrixLevel ?? orbit?.matrixLevel ?? null;
    const isMatrixAgent = Boolean(orbit?.isMatrixAgent || isGovPluginId(ent.parentPluginId));
    const govHubLabel = `${getGovHubLabel(ent.parentPluginId || orbit?.parentPluginId || ent.id)} Hub`;
    const behavior = orbit?.behavior || (ent.kind === 'agent' ? 'agent_stable' : 'skill_stable');
    const isSub = Boolean(orbit?.isSubagent) || (ent.kind === 'agent' && ent.id !== 'agent:antigravity-core');
    const kindLbl = formatKindLabel(ent.kind, isSub, isHub, matrixLevel, ent.id);
    const deployedAgents = isHub ? state.orbits.filter((o) => o.isMatrixAgent) : [];

    container.innerHTML = `
      <div class="detail-card">
        <div class="detail-header">
          <div class="entity-meta">
            <span class="meta-dot meta-dot-${escapeHtml(isHub ? 'agent_stable' : behavior)}" aria-hidden="true"></span>
            <span>${escapeHtml(kindLbl)} &middot; ${isHub ? `${deployedAgents.length} agentes ativos` : escapeHtml(formatBehaviorLabel(behavior))}</span>
          </div>
          <div class="detail-title">${escapeHtml(ent.name)}</div>
          <div class="detail-sub">${escapeHtml(ent.description || 'Sem descri\u00e7\u00e3o')}</div>
        </div>
        <div class="kv-grid">
          <div class="kv-box"><span class="kv-label">Origem</span><strong class="kv-value">${escapeHtml(isMatrixAgent ? govHubLabel : ent.source)}</strong></div>
          <div class="kv-box"><span class="kv-label">Intera&ccedil;&otilde;es</span><strong class="kv-value">${orbit?.count ?? ent.hits}</strong></div>
          <div class="kv-box"><span class="kv-label">${isMatrixAgent ? 'Alvo / Processo' : 'Skills / Agentes'}</span><strong class="kv-value">${isMatrixAgent ? escapeHtml(orbit?.targetEntityName || orbit?.targetProcess || '\u2014') : `${ent.skillsCount} / ${ent.agentsCount}`}</strong></div>
          <div class="kv-box"><span class="kv-label">${isMatrixAgent ? 'N\u00edvel' : 'MCP / Hooks'}</span><strong class="kv-value">${isMatrixAgent ? `N\u00edvel ${matrixLevel ?? 3}` : `${ent.mcpServers?.length || 0} / ${ent.hasHooks ? 'sim' : 'n\u00e3o'}`}</strong></div>
        </div>
        ${isHub ? `
          <div class="detail-section">
            <div class="section-label">Agentes L0-L3 em opera&ccedil;&atilde;o</div>
            <div class="mini-list">
              ${deployedAgents.length ? deployedAgents.map((o) => `
                <button type="button" class="mini-item mini-item-link" data-jump-kind="${escapeHtml(o.sourceKind)}" data-jump-id="${escapeHtml(o.sourceId)}">
                  <div class="mini-top"><span>L${o.matrixLevel ?? 3} &middot; ${escapeHtml(o.sourceName)}</span><span class="mini-count">${escapeHtml(formatBehaviorLabel(o.behavior))}</span></div>
                  <div class="mini-meta">${escapeHtml(o.targetEntityName || o.targetProcess || o.lastAction)} &middot; ${formatAgo(o.lastAt)}</div>
                </button>
              `).join('') : '<div class="detail-sub">Nenhum agente MATRIX ativo</div>'}
            </div>
          </div>
        ` : ''}
      </div>
    `;
  }

  container.querySelectorAll('[data-jump-id]').forEach((el) => {
    el.addEventListener('click', () => {
      selectNode({ kind: el.dataset.jumpKind, id: el.dataset.jumpId });
    });
  });
}

function renderFeed() {
  const events = (state.snapshot?.events || []).filter((ev) => !state.project || state.project.activityIds.has(ev.conversationId));
  if (events.length === 0) {
    els.feedList.innerHTML = '<div class="empty-selection">Nenhum evento capturado no projeto</div>';
    return;
  }
  const actMap = new Map((state.snapshot?.activities || []).map((a) => [a.id, a.title]));
  els.feedList.innerHTML = events.slice(0, 40).map((ev) => `
    <div class="feed-item${ev.status === 'error' ? ' error' : ''}">
      <div class="feed-head">
        <span>${escapeHtml(ev.entityName)} &rarr; ${escapeHtml(ev.action)}</span>
        <span class="feed-time">${formatAgo(ev.ts)}</span>
      </div>
      <div class="feed-sub">${escapeHtml(actMap.get(ev.conversationId) || ev.conversationId.slice(0, 8))}</div>
    </div>
  `).join('');
}

function switchTab(tabName) {
  document.querySelectorAll('.tab-btn').forEach((b) => {
    const active = b.dataset.tab === tabName;
    b.classList.toggle('active', active);
    b.setAttribute('aria-selected', String(active));
  });
  els.tabDetails.classList.toggle('active', tabName === 'details');
  els.tabFeed.classList.toggle('active', tabName === 'feed');
}

async function pollSnapshot() {
  if (state.paused || state.inFlight) return;
  state.inFlight = true;
  try {
    const res = await app.callServerTool({
      name: 'lumen_get_snapshot',
      arguments: { windowMinutes: state.windowMinutes, maxActivities: 14 },
    });
    if (res?.structuredContent) ingestSnapshot(res.structuredContent);
  } catch {
    // Keep last good snapshot
  } finally {
    state.inFlight = false;
  }
}

function resizeCanvas() {
  const rect = els.stage.getBoundingClientRect();
  viewW = Math.max(240, rect.width);
  viewH = Math.max(200, rect.height);
  dpr = Math.min(window.devicePixelRatio || 1, 2);
  els.canvas.width = Math.floor(viewW * dpr);
  els.canvas.height = Math.floor(viewH * dpr);
  rebuildGraph();
}

function bindEvents() {
  new ResizeObserver(resizeCanvas).observe(els.stage);

  els.searchInput.addEventListener('input', (e) => {
    state.search = e.target.value.trim().toLowerCase();
    rebuildGraph();
  });

  document.querySelectorAll('[data-filter-kind]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.filterKind = btn.dataset.filterKind;
      document.querySelectorAll('[data-filter-kind]').forEach((b) => b.classList.toggle('active', b === btn));
      rebuildGraph();
    });
  });

  els.windowSelect.addEventListener('change', (e) => {
    state.windowMinutes = Number(e.target.value);
    pollSnapshot();
  });

  els.toggleCoreBtn.addEventListener('click', () => {
    state.showFrameworkCore = !state.showFrameworkCore;
    els.toggleCoreBtn.classList.toggle('active', state.showFrameworkCore);
    els.toggleCoreBtn.setAttribute('aria-pressed', String(state.showFrameworkCore));
    if (state.showFrameworkCore) state.spawnProgress.clear();
    rebuildGraph();
  });

  els.toggleDemoBtn.addEventListener('click', () => {
    state.demoMode = !state.demoMode;
    els.toggleDemoBtn.classList.toggle('active', state.demoMode);
    els.toggleDemoBtn.setAttribute('aria-pressed', String(state.demoMode));
    setStatus(state.demoMode ? 'Demo' : (state.paused ? 'Pausado' : 'Ao vivo'), state.demoMode ? 'demo' : (state.paused ? '' : 'live'));
    if (state.demoMode) state.spawnProgress.clear();
    rebuildGraph();
  });

  els.togglePauseBtn.addEventListener('click', () => {
    state.paused = !state.paused;
    els.togglePauseBtn.classList.toggle('active', !state.paused);
    els.togglePauseBtn.setAttribute('aria-pressed', String(!state.paused));
    els.togglePauseBtn.textContent = state.paused ? 'Pausado' : 'Ao vivo';
    if (!state.demoMode) setStatus(state.paused ? 'Pausado' : 'Ao vivo', state.paused ? '' : 'live');
    if (!state.paused) pollSnapshot();
  });

  els.resetCamBtn.addEventListener('click', () => {
    state.userMovedCamera = false;
    fitCameraToScene();
  });

  els.toggleDrawerBtn.addEventListener('click', () => {
    const collapsed = els.drawer.classList.toggle('collapsed');
    els.toggleDrawerBtn.classList.toggle('active', !collapsed);
    els.toggleDrawerBtn.setAttribute('aria-pressed', String(!collapsed));
  });

  document.querySelectorAll('.tab-btn').forEach((btn) => {
    btn.addEventListener('click', () => switchTab(btn.dataset.tab));
  });

  els.canvas.addEventListener('mousedown', (e) => {
    const rect = els.canvas.getBoundingClientRect();
    state.drag = {
      startX: e.clientX - rect.left,
      startY: e.clientY - rect.top,
      camX: state.camera.x,
      camY: state.camera.y,
      moved: false,
    };
  });

  window.addEventListener('mousemove', (e) => {
    const rect = els.canvas.getBoundingClientRect();
    const sx = e.clientX - rect.left;
    const sy = e.clientY - rect.top;

    if (state.drag) {
      const dx = sx - state.drag.startX;
      const dy = sy - state.drag.startY;
      if (Math.hypot(dx, dy) > 3) state.drag.moved = true;
      state.userMovedCamera = true;
      state.camera.x = state.drag.camX + dx;
      state.camera.y = state.drag.camY + dy;
      return;
    }

    if (sx >= 0 && sy >= 0 && sx <= rect.width && sy <= rect.height) {
      state.hovered = hitTest(sx, sy);
      els.canvas.style.cursor = state.hovered ? 'pointer' : 'grab';
    }
  });

  window.addEventListener('mouseup', (e) => {
    if (!state.drag) return;
    const wasMoved = state.drag.moved;
    const rect = els.canvas.getBoundingClientRect();
    const sx = e.clientX - rect.left;
    const sy = e.clientY - rect.top;
    state.drag = null;

    if (!wasMoved) {
      const hit = hitTest(sx, sy);
      if (hit?.type === 'project' && state.project) {
        selectNode({ kind: 'activity', id: state.project.id });
      } else if (hit?.type === 'orbitNode') {
        selectNode({ kind: hit.orbit.sourceKind, id: hit.orbit.sourceId });
      } else if (hit?.type === 'orbitTrack') {
        selectNode({ kind: 'beam', id: hit.orbit.id });
      } else {
        state.selected = null;
        renderTokenMonitor();
        renderInspector();
      }
    }
  });

  els.canvas.addEventListener('wheel', (e) => {
    e.preventDefault();
    state.userMovedCamera = true;
    const factor = e.deltaY < 0 ? 1.1 : 0.9;
    state.camera.zoom = Math.max(0.45, Math.min(2.6, state.camera.zoom * factor));
  }, { passive: false });
}

async function init() {
  bindEvents();
  resizeCanvas();
  requestAnimationFrame(drawFrame);

  try {
    await app.connect();
    applyHostContext(app.getHostContext());
    await pollSnapshot();
    setInterval(pollSnapshot, 1500);
  } catch {
    setStatus('Modo local', '');
  }
}

init();
