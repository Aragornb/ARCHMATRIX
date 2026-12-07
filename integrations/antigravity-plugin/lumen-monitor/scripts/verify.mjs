import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StdioClientTransport } from '@modelcontextprotocol/sdk/client/stdio.js';
import { createTelemetryEngine } from '../dist/telemetry.mjs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');

// 1. Validate manifests
const pluginJson = JSON.parse(fs.readFileSync(path.join(ROOT, 'plugin.json'), 'utf8'));
const allowedKeys = new Set(['name', 'displayName', 'version', 'description', 'logo', 'suggestedPrompts', 'author', 'homepage', 'repository', 'disabled']);
for (const k of Object.keys(pluginJson)) {
  assert.ok(allowedKeys.has(k), `Unexpected key in plugin.json: ${k}`);
}
assert.equal(pluginJson.name, 'lumen-monitor');
assert.ok(fs.existsSync(path.join(ROOT, pluginJson.logo)), 'logo.svg missing');

const mcpConfig = JSON.parse(fs.readFileSync(path.join(ROOT, 'mcp_config.json'), 'utf8'));
assert.ok(mcpConfig.mcpServers?.monitor, 'mcpServers.monitor missing');

const hooksJson = JSON.parse(fs.readFileSync(path.join(ROOT, 'hooks.json'), 'utf8'));
assert.ok(!hooksJson['lumen-telemetry'].PreToolUse, 'PreToolUse must not be registered');
assert.ok(hooksJson['lumen-telemetry'].PostToolUse, 'PostToolUse must be registered');

// 2. Validate self-contained HTML
const appHtml = fs.readFileSync(path.join(ROOT, 'dist', 'app.html'), 'utf8');
const htmlBytes = Buffer.byteLength(appHtml, 'utf8');
assert.ok(htmlBytes > 10_000 && htmlBytes < 10 * 1024 * 1024, `Unexpected app.html size: ${htmlBytes}`);
assert.ok(!/<script[^>]+src=/i.test(appHtml), 'External script tag found in app.html');
assert.ok(!/<link[^>]+rel=["']stylesheet["']/i.test(appHtml), 'External stylesheet found in app.html');

// 3. Test passive telemetry hook & CommandLine sanitization
const tmpDataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'lumen-verify-'));
try {
  const hookScript = path.join(ROOT, 'hooks', 'telemetry.mjs');
  const sensitiveMarker = 'PRIVATE_COMMAND_ARG_SHOULD_NOT_BE_LOGGED';
  const payload1 = JSON.stringify({
    hookEventName: 'PostToolUse',
    conversationId: 'conv-verify-001',
    modelName: 'gemini-4-neon-high',
    stepIdx: 3,
    toolCall: {
      id: 'tc_1',
      name: 'run_command',
      args: { CommandLine: `echo ${sensitiveMarker}` },
    },
  });
  const out1 = execFileSync(process.execPath, [hookScript], {
    input: payload1,
    env: { ...process.env, PLUGIN_DATA: tmpDataDir },
    encoding: 'utf8',
  });
  assert.equal(out1.trim(), '{}', 'Hook must emit {}');

  const payload2 = JSON.stringify({
    hookEventName: 'PostToolUse',
    conversationId: 'conv-verify-001',
    stepIdx: 4,
    toolCall: {
      id: 'tc_2',
      name: 'call_mcp_tool',
      args: { ServerName: 'vercel-plugin_vercel', ToolName: 'list_projects' },
    },
  });
  const out2 = execFileSync(process.execPath, [hookScript], {
    input: payload2,
    env: { ...process.env, PLUGIN_DATA: tmpDataDir },
    encoding: 'utf8',
  });
  assert.equal(out2.trim(), '{}', 'Hook must emit {}');

  const streamContent = fs.readFileSync(path.join(tmpDataDir, 'activity-stream.jsonl'), 'utf8');
  assert.ok(!streamContent.includes(sensitiveMarker), 'CommandLine argument leaked in telemetry log!');
  assert.ok(!streamContent.includes('CommandLine'), 'CommandLine key leaked in telemetry log!');
  assert.ok(streamContent.includes('vercel-plugin_vercel'), 'Expected MCP server name in telemetry log');

  // 4. Test real MCP server over stdio
  const transport = new StdioClientTransport({
    command: process.execPath,
    args: [path.join(ROOT, 'dist', 'server.mjs'), '--data-dir', tmpDataDir],
    stderr: 'pipe',
  });
  const client = new Client({ name: 'lumen-verify', version: '1.0.0' }, {});
  await client.connect(transport);

  const resList = await client.listResources();
  const uiRes = resList.resources.find((r) => r.uri === 'ui://lumen-monitor/app.html');
  assert.ok(uiRes, 'UI resource not listed');
  assert.equal(uiRes.mimeType, 'text/html;profile=mcp-app');

  const readRes = await client.readResource({ uri: 'ui://lumen-monitor/app.html' });
  assert.equal(readRes.contents[0].mimeType, 'text/html;profile=mcp-app');
  assert.ok(readRes.contents[0].text.includes('Lumen Monitor'));

  const toolList = await client.listTools();
  const openTool = toolList.tools.find((t) => t.name === 'open_lumen_monitor');
  assert.ok(openTool, 'open_lumen_monitor tool missing');
  assert.equal(openTool._meta?.ui?.resourceUri, 'ui://lumen-monitor/app.html');
  const entrypoints = openTool._meta?.['com.google.antigravity/ui']?.entrypoints || [];
  assert.ok(entrypoints.some((e) => e.type === 'aux_pane'), 'aux_pane entrypoint missing');
  assert.ok(entrypoints.some((e) => e.type === 'global'), 'global entrypoint missing');

  const snapTool = toolList.tools.find((t) => t.name === 'lumen_get_snapshot');
  assert.deepEqual(snapTool._meta?.ui?.visibility, ['app']);

  const openResult = await client.callTool({ name: 'open_lumen_monitor', arguments: {} });
  const sc = openResult.structuredContent;
  assert.ok(sc, 'structuredContent missing from open_lumen_monitor');
  assert.ok(Buffer.byteLength(JSON.stringify(openResult), 'utf8') < 1024 * 1024, 'open_lumen_monitor payload exceeds 1 MiB');
  assert.ok(Array.isArray(sc.activities), 'Expected activities array');
  assert.ok(Array.isArray(sc.entities) && sc.entities.length >= 5, 'Expected built-in core entities');
  assert.ok(sc.entities.some((e) => e.id === 'agent:antigravity-core'), 'Expected antigravity-core agent');

  const snapResult = await client.callTool({ name: 'lumen_get_snapshot', arguments: { windowMinutes: 0 } });
  assert.ok(snapResult.structuredContent.stats.beamsCount >= 0);

  if (sc.activities.length > 0) {
    const firstId = sc.activities[0].id;
    const detailResult = await client.callTool({ name: 'lumen_get_activity_detail', arguments: { activityId: firstId } });
    assert.equal(detailResult.structuredContent.activityId, firstId);
  }

  await client.close();

  // 5. Verify Ponytail optimization & zero duplicate skills/agents per task/folder
  assert.ok(appHtml.includes('hub:governance'), 'Expected canonical hub:governance deduplication in dist/app.html');
  const appSrc = fs.readFileSync(path.join(ROOT, 'src', 'ui', 'app.js'), 'utf8');
  assert.ok(appSrc.includes('canonicalTaskKey'), 'Expected canonicalTaskKey in src/ui/app.js');
  assert.ok(appSrc.includes('pushOrbit('), 'Expected shared pushOrbit helper in src/ui/app.js');
  const simHome = fs.mkdtempSync(path.join(os.tmpdir(), 'lumen-dedup-'));
  try {
    const simConfigDir = path.join(simHome, '.gemini', 'config');
    const simAppDataDir = path.join(simHome, '.gemini', 'antigravity');
    const simDataDir = path.join(simAppDataDir, 'plugin_data', 'lumen-monitor');
    const simConvId = 'conv-dedup-1';

    const writePlugin = (dir, manifest, subPath, content) => {
      const base = path.join(simConfigDir, 'plugins', dir);
      fs.mkdirSync(path.dirname(path.join(base, subPath)), { recursive: true });
      fs.writeFileSync(path.join(base, 'plugin.json'), JSON.stringify(manifest), 'utf8');
      fs.writeFileSync(path.join(base, subPath), content, 'utf8');
    };

    writePlugin(
      'ponytail',
      { name: 'ponytail', displayName: 'Ponytail' },
      'skills/ponytail/SKILL.md',
      '---\nname: ponytail\n---\n',
    );
    writePlugin(
      'archmatrix-governance',
      { name: 'archmatrix-governance', displayName: 'ARCHMATRIX Governance Bridge' },
      'agents/neo.md',
      '---\nname: Neo\ndescription: Level 0\n---\n',
    );
    writePlugin(
      'matrix-governance',
      { name: 'matrix-governance', displayName: 'MATRIX Governance Bridge' },
      'agents/neo.md',
      '---\nname: neo\ndescription: Legacy Level 0\n---\n',
    );

    const logDir = path.join(simAppDataDir, 'brain', simConvId, '.system_generated', 'logs');
    fs.mkdirSync(logDir, { recursive: true });
    const nowIso = new Date().toISOString();
    const skillPath = path.join(simConfigDir, 'plugins', 'ponytail', 'skills', 'ponytail', 'SKILL.md');
    fs.writeFileSync(
      path.join(logDir, 'transcript.jsonl'),
      [
        JSON.stringify({
          ts: nowIso,
          type: 'tool_call',
          name: 'read_file',
          args: { Path: skillPath },
        }),
        JSON.stringify({
          ts: nowIso,
          type: 'tool_call',
          name: 'invoke_subagent',
          args: { TypeName: 'Neo', Role: 'Security' },
        }),
      ].join('\n') + '\n',
      'utf8',
    );

    execFileSync(process.execPath, [hookScript], {
      input: JSON.stringify({
        hookEventName: 'PostToolUse',
        conversationId: simConvId,
        toolCall: { id: 'tc_p1', name: 'read_file', args: { Path: skillPath } },
      }),
      env: { ...process.env, PLUGIN_DATA: simDataDir },
      encoding: 'utf8',
    });

    for (const govDir of ['archmatrix-governance', 'matrix-governance']) {
      const govData = path.join(simAppDataDir, 'plugin_data', govDir);
      fs.mkdirSync(govData, { recursive: true });
      fs.writeFileSync(
        path.join(govData, 'tank_audit.jsonl'),
        JSON.stringify({ ts: nowIso, event: 'PreInvocation', conversationId: simConvId, domainController: 'cypher', section: 'general' }) + '\n',
        'utf8',
      );
    }

    const simEngine = createTelemetryEngine({
      homeDir: simHome,
      configDir: simConfigDir,
      appDataDir: simAppDataDir,
      dataDir: simDataDir,
    });
    const simSnap = simEngine.getSnapshot({ windowMinutes: 0 });
    const convBeams = simSnap.beams.filter((b) => b.targetId === simConvId);
    const ponytailBeams = convBeams.filter((b) => String(b.sourceId).includes('ponytail'));
    assert.equal(ponytailBeams.length, 1, `Expected 1 ponytail beam, got: ${JSON.stringify(ponytailBeams)}`);
    assert.equal(ponytailBeams[0].sourceId, 'plugin:ponytail');
    const neoBeams = convBeams.filter((b) => String(b.sourceId).toLowerCase() === 'agent:neo');
    assert.equal(neoBeams.length, 1, `Expected 1 Neo beam, got: ${JSON.stringify(neoBeams)}`);
    const hubBeams = convBeams.filter((b) => b.isMatrixHub);
    assert.equal(hubBeams.length, 1, `Expected 1 governance hub beam, got: ${JSON.stringify(hubBeams)}`);
    assert.equal(hubBeams[0].sourceId, 'plugin:archmatrix-governance');
  } finally {
    fs.rmSync(simHome, { recursive: true, force: true });
  }

  console.log('VERIFICATION PASSED:', {
    htmlBytes,
    activitiesCount: sc.stats.activitiesCount,
    runningCount: sc.stats.runningCount,
    totalAgents: sc.stats.totalAgents,
    totalPlugins: sc.stats.totalPlugins,
    beamsCount: sc.stats.beamsCount,
  });
} finally {
  fs.rmSync(tmpDataDir, { recursive: true, force: true });
}
