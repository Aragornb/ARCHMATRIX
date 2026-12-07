import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import {
  CallToolRequestSchema,
  ListResourcesRequestSchema,
  ListToolsRequestSchema,
  ReadResourceRequestSchema,
} from '@modelcontextprotocol/sdk/types.js';
import { createTelemetryEngine } from './telemetry.mjs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const PLUGIN_ROOT = path.resolve(__dirname, '..');

const APP_URI = 'ui://lumen-monitor/app.html';
const RESOURCE_MIME_TYPE = 'text/html;profile=mcp-app';

function parseArgs(argv) {
  let dataDir = process.env.PLUGIN_DATA || '';
  for (let i = 0; i < argv.length; i += 1) {
    if (argv[i] === '--data-dir' && argv[i + 1]) {
      dataDir = argv[i + 1];
      i += 1;
    } else if (argv[i].startsWith('--data-dir=')) {
      dataDir = argv[i].slice('--data-dir='.length);
    }
  }
  return { dataDir: dataDir || undefined };
}

function readAppHtml() {
  const candidates = [
    process.env.LUMEN_APP_HTML,
    path.join(__dirname, 'app.html'),
    path.join(PLUGIN_ROOT, 'dist', 'app.html'),
  ].filter(Boolean);

  for (const p of candidates) {
    if (fs.existsSync(p)) {
      return fs.readFileSync(p, 'utf8');
    }
  }

  return '<!doctype html><html><body><p>Lumen Monitor UI bundle not found. Run npm run build.</p></body></html>';
}

const { dataDir } = parseArgs(process.argv.slice(2));
const telemetry = createTelemetryEngine({ dataDir });

const server = new Server(
  {
    name: 'lumen-monitor',
    version: '1.0.0',
  },
  {
    capabilities: {
      tools: {},
      resources: {},
    },
  },
);

server.setRequestHandler(ListResourcesRequestSchema, async () => ({
  resources: [
    {
      uri: APP_URI,
      name: 'Lumen Monitor UI',
      description: 'Optical interactive visualizer for Antigravity agents, plugins, and activity beams.',
      mimeType: RESOURCE_MIME_TYPE,
      _meta: {
        ui: {
          prefersBorder: false,
        },
      },
    },
  ],
}));

server.setRequestHandler(ReadResourceRequestSchema, async (request) => {
  if (request.params.uri !== APP_URI) {
    throw new Error(`Resource not found: ${request.params.uri}`);
  }
  return {
    contents: [
      {
        uri: APP_URI,
        mimeType: RESOURCE_MIME_TYPE,
        text: readAppHtml(),
        _meta: {
          ui: {
            prefersBorder: false,
          },
        },
      },
    ],
  };
});

server.setRequestHandler(ListToolsRequestSchema, async () => ({
  tools: [
    {
      name: 'open_lumen_monitor',
      title: 'Lumen Monitor',
      description: 'Abre o visualizador optico interativo de agentes, plugins e faixos de luz das atividades no Antigravity.',
      inputSchema: {
        type: 'object',
        properties: {
          windowMinutes: {
            type: 'number',
            description: 'Janela de tempo em minutos (5, 60, 1440, ou 0 para tudo). Padrao: 0 (Tudo).',
          },
          focusActivityId: {
            type: 'string',
            description: 'ID opcional de uma atividade/conversa para destacar ao abrir.',
          },
        },
        additionalProperties: false,
      },
      _meta: {
        ui: {
          resourceUri: APP_URI,
        },
        'com.google.antigravity/ui': {
          entrypoints: [
            { type: 'aux_pane', title: 'Lumen Monitor' },
            { type: 'global', title: 'Lumen Monitor' },
          ],
        },
      },
    },
    {
      name: 'lumen_get_snapshot',
      title: 'Lumen Monitor Snapshot',
      description: 'Retorna o snapshot em tempo real de atividades, agentes, plugins e faixos de luz.',
      inputSchema: {
        type: 'object',
        properties: {
          windowMinutes: { type: 'number' },
          maxActivities: { type: 'number' },
        },
        additionalProperties: false,
      },
      _meta: {
        ui: {
          visibility: ['app'],
        },
      },
    },
    {
      name: 'lumen_get_activity_detail',
      title: 'Lumen Activity Detail',
      description: 'Retorna detalhes e timeline de faixos de uma atividade especifica.',
      inputSchema: {
        type: 'object',
        properties: {
          activityId: { type: 'string' },
        },
        required: ['activityId'],
        additionalProperties: false,
      },
      _meta: {
        ui: {
          visibility: ['app'],
        },
      },
    },
  ],
}));

server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args = {} } = request.params;

  if (name === 'open_lumen_monitor') {
    const windowMinutes = args.windowMinutes === undefined ? 0 : Number(args.windowMinutes);
    const snapshot = telemetry.getSnapshot({ windowMinutes });
    const summaryText = `Lumen Monitor ativo: ${snapshot.stats.activitiesCount} atividades (${snapshot.stats.runningCount} em execucao), ${snapshot.stats.totalAgents} agentes, ${snapshot.stats.totalPlugins} plugins e ${snapshot.stats.beamsCount} faixos de luz registrados.`;
    return {
      content: [{ type: 'text', text: summaryText }],
      structuredContent: {
        ...snapshot,
        focusActivityId: args.focusActivityId ? String(args.focusActivityId) : null,
      },
    };
  }

  if (name === 'lumen_get_snapshot') {
    const windowMinutes = args.windowMinutes === undefined ? 0 : Number(args.windowMinutes);
    const maxActivities = args.maxActivities === undefined ? 14 : Number(args.maxActivities);
    const snapshot = telemetry.getSnapshot({ windowMinutes, maxActivities });
    return {
      content: [{ type: 'text', text: 'OK' }],
      structuredContent: snapshot,
    };
  }

  if (name === 'lumen_get_activity_detail') {
    const activityId = String(args.activityId || '');
    const detail = telemetry.getActivityDetail(activityId);
    return {
      content: [{ type: 'text', text: detail.activity ? detail.activity.title : 'Activity not found' }],
      structuredContent: detail,
    };
  }

  throw new Error(`Unknown tool: ${name}`);
});

const transport = new StdioServerTransport();
await server.connect(transport);
