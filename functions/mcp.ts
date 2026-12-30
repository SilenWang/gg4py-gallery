/**
 * functions/mcp.ts —— 只读 HTTP MCP 服务（SIL-1394，Stage 2）。
 *
 * 端点 `/mcp`（Cloudflare Pages Function，`onRequest`），按 MCP **2026-07-28 无状态**
 * 语义实现（issue「协议要求」逐条对应）：
 *
 * - 单 endpoint：每条 JSON-RPC 消息一次 `POST`，响应 JSON；无 session、无 GET 流、
 *   无 SSE 长连接（`GET /mcp` → 405 + `Allow: POST`；不接受批量数组）。
 * - `server/discover` 必做：返回协议版本、能力与服务端身份。
 * - 向后兼容（SIL-1408）：接受旧版客户端的 `initialize` 握手与
 *   `2024-11-05` / `2025-03-26` / `2025-06-18` / `2025-11-25` 版本头（单一来源
 *   `LEGACY_PROTOCOL_VERSIONS`）；`server/discover` 语义与 2026-07-28 口径不变。
 * - `MCP-Protocol-Version` / `Mcp-Method` / `Mcp-Name` 头：入站校验（与正文不一致、
 *   版本不受支持直接拒绝），出站一律回填。
 * - `OPTIONS` 按 Origin 白名单回 CORS；Origin 三态：白名单放行、无 Origin 的非浏览器
 *   客户端放行、其他 Origin 403。
 *
 * 为什么手写 JSON-RPC 而不是 Agents SDK / 官方 SDK：技术验证结论见 SIL-1394 完成评论
 * （Agents SDK v0.20.0 起支持 2026-07-28，但其 server 侧 peer 在本仓钉住的 wrangler
 * 4.171.0 年代是 2.0.0-beta.5，且依赖面大、版本漂移快；issue 允许「按规范直接实现」）。
 *
 * 6 个只读工具的数据只读 `dist/` 构建产物（`env.ASSETS.fetch()`）：
 * `data/gallery.json`、`data/guides.json`、`data/syntax.json`、`data/code/<id>.py`。
 * 按 id 白名单校验（只认 gallery 索引里的 id），不向路径拼接任何用户输入；
 * 服务端不执行代码、不渲染、不返回 SVG 原文 / IR 二进制。
 */

/** Pages Function 运行环境：ASSETS 绑定读 dist/ 产物（实现约束：静态资源一律走它）。 */
interface PagesEnv {
  ASSETS: { fetch(input: string | Request): Promise<Response> };
}

/** Pages Function 上下文（只取用得到的字段）。 */
interface PagesContext {
  request: Request;
  env: PagesEnv;
}

// ---------------------------------------------------------------------------
// 协议常量（2026-07-28 无状态）
// ---------------------------------------------------------------------------

const PROTOCOL_VERSION = "2026-07-28";
/** `server/discover` 对外宣称的支持集：2026-07-28 无状态语义不变（SIL-1408 边界）。 */
const SUPPORTED_PROTOCOL_VERSIONS: readonly string[] = [PROTOCOL_VERSION];
/** 默认 legacy 版本：`initialize` 未带 / 带未知 `protocolVersion` 时协商到它。 */
const DEFAULT_LEGACY_PROTOCOL_VERSION = "2025-06-18";
/** 向后兼容支持的 legacy Streamable HTTP 版本（SIL-1408，单一来源）。 */
const LEGACY_PROTOCOL_VERSIONS: readonly string[] = [
  "2024-11-05",
  "2025-03-26",
  DEFAULT_LEGACY_PROTOCOL_VERSION,
  "2025-11-25",
];
/** 入站接受的协议版本全集：`MCP-Protocol-Version` 头与 `_meta` 校验、400 报错口径。 */
const ACCEPTED_PROTOCOL_VERSIONS: readonly string[] = [
  PROTOCOL_VERSION,
  ...LEGACY_PROTOCOL_VERSIONS,
];
const SERVER_NAME = "gg4py-gallery";
const SERVER_VERSION = "1.0.0";

/** Origin 白名单（issue 协议要求）：另外两态——无 Origin 放行、其余 403。 */
const ALLOWED_ORIGINS: ReadonlySet<string> = new Set([
  "https://gg4py.link",
  "https://gg4py-gallery.pages.dev",
  "http://localhost:8788",
]);

/** search_cases 的条数口径：默认 8、上限 20。 */
const DEFAULT_SEARCH_LIMIT = 8;
const MAX_SEARCH_LIMIT = 20;

/** 服务端声明：服务端不执行代码，运行由 Agent 在本地完成。 */
const INSTRUCTIONS =
  "gg4py gallery 只读 MCP 服务（MCP 2026-07-28 无状态）：检索图库案例与族成图指南、" +
  "返回案例源码与要点。服务端不执行 gg4py 代码、不渲染、不执行用户代码；" +
  "所有运行由 Agent 在本地安装 gg4py（Python 3.12+）后完成。";

// ---------------------------------------------------------------------------
// JSON-RPC 基础设施
// ---------------------------------------------------------------------------

type RpcId = number | string | null;

interface RpcMessage {
  jsonrpc?: unknown;
  id?: RpcId;
  method?: unknown;
  params?: unknown;
  _meta?: unknown;
}

/** 工具级结构化错误：tools/call 捕获后转成 JSON-RPC error（-32602 + data.code）。 */
class ToolError extends Error {
  constructor(
    readonly code: string,
    message: string,
    readonly data?: Record<string, unknown>,
  ) {
    super(message);
    this.name = "ToolError";
  }
}

function rpcBody(id: RpcId, result: unknown): string {
  return JSON.stringify({ jsonrpc: "2.0", id, result: withServerMeta(result) });
}

function rpcErrorBody(id: RpcId, code: number, message: string, data?: unknown): string {
  return JSON.stringify({
    jsonrpc: "2.0",
    id,
    error: { code, message, ...(data === undefined ? {} : { data }) },
  });
}

/** 规范（SEP-2575）：服务端在每个 result 的 _meta 里自报身份。 */
function withServerMeta(result: unknown): unknown {
  if (result === null || typeof result !== "object" || Array.isArray(result)) {
    return result;
  }
  const record = result as Record<string, unknown>;
  return {
    ...record,
    _meta: {
      "io.modelcontextprotocol/serverInfo": { name: SERVER_NAME, version: SERVER_VERSION },
    },
  };
}

// ---------------------------------------------------------------------------
// 数据加载（全部经 env.ASSETS.fetch 读 dist/ 产物；isolate 内缓存）
// ---------------------------------------------------------------------------

interface BiLoc {
  zh: string;
  en: string;
}

interface GalleryCase {
  id: string;
  // SIL-1452：编号线上不逐案例落盘（打包进顶层 `nos`，站点加载时解码）；
  // MCP 的搜索 / 详情白名单也从不输出编号字段，故本接口不再声明 `no`。
  family: string;
  tags: string[];
  source: { label: string; url: string | null } | null;
  title: BiLoc;
  desc: BiLoc;
  insight: BiLoc;
  geoms: string[];
  needs: string[];
  codePath: string;
  thumb: string;
  size: number[];
  ci: boolean;
}

interface GalleryFamily {
  key: string;
  zh: string;
  en: string;
  count: number;
}

interface GalleryData {
  catalogVersion: string;
  source: { repository: string; rev: string; cases: number };
  families: GalleryFamily[];
  tags: Array<{ key: string; zh: string; en: string; count: number }>;
  cases: GalleryCase[];
}

/** guides.json 的族指南条目（字段名沿用 Stage 1 产物契约，snake_case 透传）。 */
interface GuideFamily {
  key: string;
  zh: string;
  en: string;
  summary: string;
  data_shape: string;
  required_columns: string[];
  required_aesthetics: string[];
  optional_aesthetics: string[];
  key_params: string[];
  pitfalls: string[];
  variants: string[];
  cases: Array<{ id: string; title: BiLoc; insight: BiLoc; geoms: string[]; needs: string[] }>;
}

interface GuidesData {
  catalogVersion: string;
  gg4pyRev: string;
  families: GuideFamily[];
}

/** syntax.json 是内核 docs/guide/manifest.json 的透传 + 构建期注入的每篇正文
 * `content`（build_guides.load_syntax）；document 字段以产物为准。 */
interface SyntaxData {
  catalogVersion: string;
  gg4pyRev: string;
  locale?: string;
  documents: Array<Record<string, unknown> & { id?: string }>;
}

interface LoadedData {
  gallery: GalleryData;
  guides: GuidesData;
  syntax: SyntaxData;
  caseById: Map<string, GalleryCase>;
  familyKeys: Set<string>;
  guideByFamily: Map<string, GuideFamily>;
  /** gg4pyRev 口径：dist/data/syntax.json（与 gallery/guides 同值，build 门禁校验）。 */
  rev: string;
  /** catalogVersion 口径：dist/data/gallery.json（三处同值）。 */
  catalogVersion: string;
}

let dataPromise: Promise<LoadedData> | null = null;
const codeCache = new Map<string, Promise<string>>();

async function fetchJson<T>(env: PagesEnv, request: Request, path: string): Promise<T> {
  const response = await env.ASSETS.fetch(new Request(new URL(path, request.url)));
  if (!response.ok) {
    throw new Error(`ASSETS fetch ${path} failed: HTTP ${response.status}`);
  }
  return (await response.json()) as T;
}

async function loadAll(env: PagesEnv, request: Request): Promise<LoadedData> {
  const [gallery, guides, syntax] = await Promise.all([
    fetchJson<GalleryData>(env, request, "/data/gallery.json"),
    fetchJson<GuidesData>(env, request, "/data/guides.json"),
    fetchJson<SyntaxData>(env, request, "/data/syntax.json"),
  ]);
  const caseById = new Map<string, GalleryCase>(
    gallery.cases.map((item) => [item.id, item] as [string, GalleryCase]),
  );
  return {
    gallery,
    guides,
    syntax,
    caseById,
    familyKeys: new Set(gallery.families.map((item) => item.key)),
    guideByFamily: new Map<string, GuideFamily>(
      guides.families.map((item) => [item.key, item] as [string, GuideFamily]),
    ),
    rev: syntax.gg4pyRev,
    catalogVersion: gallery.catalogVersion,
  };
}

function loadData(env: PagesEnv, request: Request): Promise<LoadedData> {
  dataPromise ??= loadAll(env, request).catch((error: unknown) => {
    // 加载失败不缓存（dist 还没 build 时本地 dev 常见），下个请求重试。
    dataPromise = null;
    throw error;
  });
  return dataPromise;
}

/** 案例源码：id 必须已通过 gallery 索引白名单，这里才允许拼路径。 */
function loadCode(env: PagesEnv, request: Request, caseId: string): Promise<string> {
  let entry = codeCache.get(caseId);
  if (!entry) {
    const url = new URL(`/data/code/${caseId}.py`, request.url);
    entry = env.ASSETS.fetch(new Request(url)).then(async (response) => {
      if (!response.ok) {
        throw new Error(`ASSETS fetch /data/code/${caseId}.py failed: HTTP ${response.status}`);
      }
      return response.text();
    });
    entry = entry.catch((error: unknown) => {
      codeCache.delete(caseId);
      throw error;
    });
    codeCache.set(caseId, entry);
  }
  return entry;
}

// ---------------------------------------------------------------------------
// 工具定义（恰好 6 个，全部只读；不得出现 render_* / validate_* / 写工具）
// ---------------------------------------------------------------------------

const READ_ONLY_ANNOTATIONS = {
  readOnlyHint: true,
  destructiveHint: false,
  idempotentHint: true,
  openWorldHint: false,
} as const;

interface ToolDefinition {
  name: string;
  description: string;
  inputSchema: Record<string, unknown>;
  annotations: typeof READ_ONLY_ANNOTATIONS;
}

const TOOL_DEFINITIONS: readonly ToolDefinition[] = [
  {
    name: "get_started",
    description:
      "gg4py 安装矩阵（各 extra、Python 3.12+、平台/字体依赖）、环境自检与标准工作流" +
      "（装环境 → 选图 → 看要点 → 取代码 → 本地运行）。服务端不执行代码，运行在本地完成。",
    inputSchema: { type: "object", properties: {}, additionalProperties: false },
    annotations: READ_ONLY_ANNOTATIONS,
  },
  {
    name: "get_syntax_guide",
    description:
      "钉住内核（GG4PY_REV）的安装 / 基本语法文档（上游 docs/guide/manifest.json，经 " +
      "dist/data/syntax.json）。不带参数返回文档目录；doc=<id> 返回单篇全文。",
    inputSchema: {
      type: "object",
      properties: {
        doc: {
          type: "string",
          description: "syntax manifest 里的文档 id（如 install / index）。省略则返回目录。",
        },
      },
      additionalProperties: false,
    },
    annotations: READ_ONLY_ANNOTATIONS,
  },
  {
    name: "list_families",
    description: "列出图库全部图形族：key、中英文名、case 数、指南覆盖状态（guideStatus）。",
    inputSchema: { type: "object", properties: {}, additionalProperties: false },
    annotations: READ_ONLY_ANNOTATIONS,
  },
  {
    name: "search_cases",
    description:
      "按关键词 / 族 / 标签检索图库案例。只返回精简摘要（id、title、family、desc、geoms、" +
      "needs、站点链接）；默认 8 条、上限 20 条。",
    inputSchema: {
      type: "object",
      properties: {
        query: {
          type: "string",
          description: "关键词（大小写不敏感），匹配 id、标题、描述、族、标签与 geoms。",
        },
        family: { type: "string", description: "族 key 精确过滤（见 list_families）。" },
        tag: { type: "string", description: "标签精确过滤。" },
        limit: {
          type: "integer",
          minimum: 1,
          maximum: MAX_SEARCH_LIMIT,
          description: `返回条数，默认 ${DEFAULT_SEARCH_LIMIT}，上限 ${MAX_SEARCH_LIMIT}（超出按上限截断）。`,
        },
      },
      additionalProperties: false,
    },
    annotations: READ_ONLY_ANNOTATIONS,
  },
  {
    name: "get_case",
    description:
      "单个案例的完整信息：完整源码（dist/data/code/<id>.py）、元数据、依赖、本地运行命令、" +
      "案例级成图要点、预览图 URL 与站点深链。不返回 SVG 原文 / IR 二进制。",
    inputSchema: {
      type: "object",
      properties: {
        id: { type: "string", description: "案例 id（可由 search_cases 获得）。" },
      },
      required: ["id"],
      additionalProperties: false,
    },
    annotations: READ_ONLY_ANNOTATIONS,
  },
  {
    name: "get_drawing_guide",
    description:
      "某族的成图指南：数据形态、必选/可选美学映射、关键参数、常见坑、代表变体案例。" +
      "未知或未覆盖的族返回可选族列表与 missing 说明。",
    inputSchema: {
      type: "object",
      properties: {
        family: { type: "string", description: "族 key（见 list_families），如 geom-col。" },
      },
      required: ["family"],
      additionalProperties: false,
    },
    annotations: READ_ONLY_ANNOTATIONS,
  },
];

const TOOL_BY_NAME = new Map<string, ToolDefinition>(
  TOOL_DEFINITIONS.map((tool) => [tool.name, tool] as [string, ToolDefinition]),
);

// ---------------------------------------------------------------------------
// 工具实现
// ---------------------------------------------------------------------------

interface ToolArgs {
  data: LoadedData;
  env: PagesEnv;
  request: Request;
  /** 站点 origin（由请求 URL 推出；预览图 / 深链按它拼）。 */
  origin: string;
}

function optionalString(
  args: Record<string, unknown>,
  key: string,
  tool: string,
): string | undefined {
  const value = args[key];
  if (value === undefined) return undefined;
  if (typeof value !== "string") {
    throw new ToolError("invalid_argument", `${tool}: "${key}" must be a string`, {
      tool,
      argument: key,
    });
  }
  return value;
}

function requireString(args: Record<string, unknown>, key: string, tool: string): string {
  const value = optionalString(args, key, tool);
  if (value === undefined || value.trim() === "") {
    throw new ToolError("invalid_argument", `${tool}: "${key}" is required and must be a non-empty string`, {
      tool,
      argument: key,
    });
  }
  return value.trim();
}

function searchLimit(args: Record<string, unknown>): number {
  const value = args["limit"];
  if (value === undefined) return DEFAULT_SEARCH_LIMIT;
  if (typeof value !== "number" || !Number.isInteger(value)) {
    throw new ToolError("invalid_argument", "search_cases: limit must be an integer", {
      tool: "search_cases",
      argument: "limit",
    });
  }
  if (value < 1) {
    throw new ToolError("invalid_argument", "search_cases: limit must be >= 1", {
      tool: "search_cases",
      argument: "limit",
    });
  }
  return Math.min(value, MAX_SEARCH_LIMIT);
}

function toolGetStarted({ data, origin }: ToolArgs): unknown {
  // 案例运行时预加载依赖的词表来自构建产物的 needs（build_data.needs_for），不手写。
  const caseNeeds = new Set<string>();
  for (const item of data.gallery.cases) {
    for (const need of item.needs) caseNeeds.add(need);
  }
  const installDoc = data.syntax.documents.find((doc) => doc["id"] === "install") ?? null;
  return {
    serverPolicy: INSTRUCTIONS,
    python: ">=3.12",
    platform:
      "Linux x86-64（桌面 / 服务端渲染；浏览器端走 Pyodide，见 get_syntax_guide doc=browser）",
    install: {
      // gg4py 真实的 pip extras 矩阵（派生自上游 install.md 正文，钉在 gg4pyRev 版本；
      // 全文见 installDoc.content）。
      extras: [
        {
          extra: null,
          command: "pip install gg4py",
          purpose:
            "语法 + IR：构图、.ggir.cbor / .ir.json 导出（核心依赖 numpy + contourpy + cbor2，不需要绘图库）",
        },
        {
          extra: "render",
          command: "pip install 'gg4py[render]'",
          purpose:
            "上述 + ggsave 出 PNG / SVG / PDF（skia-python + uharfbuzz）；带 ggsave 命令行入口",
        },
        {
          extra: "data",
          command: "pip install 'gg4py[data]'",
          purpose: "pandas / Arrow 输入适配（from_pandas、from_arrow）；dict 输入不需要",
        },
        {
          extra: "diff",
          command: "pip install 'gg4py[diff]'",
          purpose: "参考图与产物对比（gg4py.diff，需要 Pillow）",
        },
        {
          extra: "all",
          command: "pip install 'gg4py[all]'",
          purpose: "render + data + diff",
        },
      ],
      fonts: {
        latin: "任一无衬线字体即可（Debian/Ubuntu 例：sudo apt install fonts-dejavu-core）",
        cjk: "CJK 标签需要 CJK 字体（例：fonts-noto-cjk）；缺字体只在文本真含 CJK 时告警",
        emoji:
          "PNG 用彩色 Noto Color Emoji；SVG / PDF 把字形画成轮廓，需要单色的 fonts-noto-emoji，否则 emoji 从矢量输出省略并给 RuntimeWarning",
      },
      // search_cases / get_case 返回的 needs 是案例的 Pyodide 运行时预加载包，
      // 不是 pip extras——两者不要混（SIL-1394 审计修复：不占 extras 这个名字）。
      caseNeeds: [...caseNeeds].sort(),
      caseNeedsNote:
        "caseNeeds 是图库案例运行时预加载的包（Pyodide 环境），由 search_cases / get_case 的 needs 字段逐案返回；本地运行前按需安装。",
      installDoc,
      fullIndexHint:
        "完整安装 / 语法文档见 get_syntax_guide（doc=install 等）；installDoc.content 为安装文档全文。",
    },
    selfCheck: [
      "python --version 不低于 3.12；pip show gg4py 确认安装",
      "按 install.extras 矩阵装 gg4py：render 出图、data 为 pandas/Arrow 输入、diff 为参考图对比",
      "字体：按 install.fonts 准备拉丁 / CJK / emoji 字体（服务端不代装、不代跑）",
      "自检：import gg4py 后用 importlib.util.find_spec 逐个检查 skia / pandas / PIL，缺哪个 extra 报哪个",
    ],
    workflow: [
      { step: 1, action: "装环境", how: "按安装矩阵装 Python 3.12+、gg4py 所需 extras 与字体；详见 get_syntax_guide(doc=install)" },
      { step: 2, action: "选图", how: "search_cases（关键词 / 族 / 标签）或 list_families 选族" },
      { step: 3, action: "看要点", how: "get_drawing_guide 看族指南；get_case 看案例级 insight" },
      { step: 4, action: "取代码", how: "get_case 返回完整源码（data/code/<id>.py）" },
      { step: 5, action: "本地运行", how: "服务端不执行代码；把源码存到本地、装好 gg4py 与案例 needs 依赖后运行" },
    ],
    site: origin,
    catalogVersion: data.catalogVersion,
    gg4pyRev: data.rev,
  };
}

function toolGetSyntaxGuide(args: Record<string, unknown>, data: LoadedData): unknown {
  const docId = optionalString(args, "doc", "get_syntax_guide");
  if (docId === undefined) {
    return {
      documents: data.syntax.documents.map((doc) => ({
        id: doc["id"] ?? null,
        title: doc["title"] ?? null,
      })),
      total: data.syntax.documents.length,
      hint: "带 doc=<id> 再调用返回单篇全文（install 是安装文档）。",
      catalogVersion: data.catalogVersion,
      gg4pyRev: data.rev,
    };
  }
  const document = data.syntax.documents.find((doc) => doc["id"] === docId);
  if (!document) {
    throw new ToolError("unknown_syntax_doc", `get_syntax_guide: unknown doc "${docId}"`, {
      tool: "get_syntax_guide",
      doc: docId,
      availableDocs: data.syntax.documents.map((doc) => doc["id"] ?? null),
    });
  }
  return {
    document,
    catalogVersion: data.catalogVersion,
    gg4pyRev: data.rev,
  };
}

function toolListFamilies(data: LoadedData): unknown {
  const families = data.gallery.families.map((item) => ({
    key: item.key,
    zh: item.zh,
    en: item.en,
    caseCount: item.count,
    guideStatus: data.guideByFamily.has(item.key) ? "covered" : "missing",
  }));
  return {
    families,
    total: families.length,
    catalogVersion: data.catalogVersion,
    gg4pyRev: data.rev,
  };
}

function toolSearchCases(args: Record<string, unknown>, { data, origin }: ToolArgs): unknown {
  const query = (optionalString(args, "query", "search_cases") ?? "").trim().toLowerCase();
  const family = optionalString(args, "family", "search_cases");
  const tag = optionalString(args, "tag", "search_cases");
  const limit = searchLimit(args);

  if (family !== undefined && !data.familyKeys.has(family)) {
    throw new ToolError("unknown_family", `search_cases: unknown family "${family}"`, {
      tool: "search_cases",
      family,
      hint: "族 key 见 list_families",
      availableFamilies: [...data.familyKeys],
    });
  }

  const matched = data.gallery.cases.filter((item) => {
    if (family !== undefined && item.family !== family) return false;
    if (tag !== undefined && !item.tags.includes(tag)) return false;
    if (query === "") return true;
    const haystack = [
      item.id,
      item.title.zh,
      item.title.en,
      item.desc.zh,
      item.desc.en,
      item.family,
      ...item.tags,
      ...item.geoms,
    ]
      .join("\n")
      .toLowerCase();
    return haystack.includes(query);
  });

  const results = matched.slice(0, limit).map((item) => ({
    id: item.id,
    title: item.title,
    family: item.family,
    desc: item.desc,
    geoms: item.geoms,
    needs: item.needs,
    url: `${origin}/?case=${encodeURIComponent(item.id)}`,
  }));
  const payload: Record<string, unknown> = {
    results,
    total: matched.length,
    returned: results.length,
    limit,
    catalogVersion: data.catalogVersion,
    gg4pyRev: data.rev,
  };
  if (results.length === 0) {
    payload["hint"] =
      "没有命中案例：换一个更宽的关键词，或用 list_families 选族后按 family 过滤。";
  }
  return payload;
}

async function toolGetCase(
  args: Record<string, unknown>,
  { data, env, request, origin }: ToolArgs,
): Promise<unknown> {
  const id = requireString(args, "id", "get_case");
  const item = data.caseById.get(id);
  if (!item) {
    throw new ToolError("unknown_case_id", `get_case: unknown case id "${id}"`, {
      tool: "get_case",
      id,
      hint: "用 search_cases 或 list_families 找合法案例 id",
    });
  }
  // 白名单：id 命中 gallery 索引才允许取码；路径组件全部来自构建产物字段。
  const code = await loadCode(env, request, id);
  const installExtra = item.needs.includes("contourpy") ? " contourpy" : "";
  return {
    id: item.id,
    title: item.title,
    family: item.family,
    tags: item.tags,
    desc: item.desc,
    insight: item.insight,
    source: item.source,
    geoms: item.geoms,
    needs: item.needs,
    size: item.size,
    previewUrl: `${origin}/${item.thumb}`,
    deepLink: `${origin}/?case=${encodeURIComponent(item.id)}`,
    run: {
      python: ">=3.12",
      install: `pip install gg4py${installExtra}`,
      command: `python ${item.id}.py`,
      note: "服务端不执行代码；把 code 存成本地文件、装好 gg4py 后按 command 运行。",
    },
    codePath: item.codePath,
    code,
    catalogVersion: data.catalogVersion,
    gg4pyRev: data.rev,
  };
}

function toolGetDrawingGuide(args: Record<string, unknown>, data: LoadedData): unknown {
  const family = optionalString(args, "family", "get_drawing_guide");
  if (family === undefined) {
    return missingFamily(undefined, "family_required", data);
  }
  const guide = data.guideByFamily.get(family);
  if (!guide) {
    // 未覆盖与未知都按 issue 返回可选族列表 + missing 说明，不静默空结果。
    return missingFamily(
      family,
      data.familyKeys.has(family) ? "guide_not_covered" : "unknown_family",
      data,
    );
  }
  return {
    family: guide.key,
    zh: guide.zh,
    en: guide.en,
    summary: guide.summary,
    // 以下字段透传 guides.json 契约（Stage 1 数据口径，不改名）。
    data_shape: guide.data_shape,
    required_columns: guide.required_columns,
    required_aesthetics: guide.required_aesthetics,
    optional_aesthetics: guide.optional_aesthetics,
    key_params: guide.key_params,
    pitfalls: guide.pitfalls,
    variants: guide.variants,
    cases: guide.cases,
    catalogVersion: data.catalogVersion,
    gg4pyRev: data.rev,
  };
}

function missingFamily(
  family: string | undefined,
  reason: string,
  data: LoadedData,
): Record<string, unknown> {
  const availableFamilies = data.gallery.families.map((item) => ({
    key: item.key,
    zh: item.zh,
    en: item.en,
  }));
  return {
    family: family ?? null,
    missing: true,
    reason,
    note:
      reason === "unknown_family"
        ? "该族不在图库里；下面是全部可选族。"
        : reason === "guide_not_covered"
          ? "该族在图库里但暂无成图指南；下面是全部可选族。"
          : "缺少 family 参数；下面是全部可选族。",
    availableFamilies,
    hint: "用 availableFamilies 里的 key 再调用 get_drawing_guide。",
    catalogVersion: data.catalogVersion,
    gg4pyRev: data.rev,
  };
}

async function runTool(
  name: string,
  args: Record<string, unknown>,
  context: ToolArgs,
): Promise<unknown> {
  switch (name) {
    case "get_started":
      return toolGetStarted(context);
    case "get_syntax_guide":
      return toolGetSyntaxGuide(args, context.data);
    case "list_families":
      return toolListFamilies(context.data);
    case "search_cases":
      return toolSearchCases(args, context);
    case "get_case":
      return toolGetCase(args, context);
    case "get_drawing_guide":
      return toolGetDrawingGuide(args, context.data);
    default:
      // TOOL_BY_NAME 已挡在前面；到不了这里。
      throw new ToolError("unknown_tool", `unknown tool "${name}"`, { tool: name });
  }
}

// ---------------------------------------------------------------------------
// HTTP 层：路由、Origin、CORS、头校验、JSON-RPC 分发
// ---------------------------------------------------------------------------

const CORS_HEADERS = "Content-Type, MCP-Protocol-Version, Mcp-Method, Mcp-Name";

function baseHeaders(
  origin: string | null,
  toolName?: string,
  methodName?: string,
  protocolVersion: string = PROTOCOL_VERSION,
): Headers {
  const headers = new Headers({
    "Content-Type": "application/json",
    "MCP-Protocol-Version": protocolVersion,
    "Cache-Control": "no-store",
    Vary: "Origin",
  });
  if (methodName) headers.set("Mcp-Method", methodName);
  if (toolName) headers.set("Mcp-Name", toolName);
  if (origin !== null) headers.set("Access-Control-Allow-Origin", origin);
  return headers;
}

function handleOptions(request: Request): Response {
  const origin = request.headers.get("Origin");
  if (origin !== null && !ALLOWED_ORIGINS.has(origin)) {
    return new Response(null, { status: 403, headers: { Vary: "Origin" } });
  }
  const headers = new Headers({
    Allow: "POST, OPTIONS",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": CORS_HEADERS,
    "Access-Control-Max-Age": "86400",
    "MCP-Protocol-Version": PROTOCOL_VERSION,
    Vary: "Origin",
  });
  if (origin !== null) headers.set("Access-Control-Allow-Origin", origin);
  return new Response(null, { status: 204, headers });
}

function methodNotAllowed(): Response {
  return new Response(
    rpcErrorBody(null, -32600, "Method not allowed: /mcp accepts POST only (stateless MCP)"),
    { status: 405, headers: { Allow: "POST", "MCP-Protocol-Version": PROTOCOL_VERSION, Vary: "Origin" } },
  );
}

/** 请求 _meta（顶层或 params 内）里的协议版本校验；缺失视为不校验（头是主口径）。 */
function metaProtocolVersion(msg: RpcMessage): string | null {
  const candidates: unknown[] = [];
  const meta = msg["_meta"];
  if (meta !== null && typeof meta === "object" && !Array.isArray(meta)) {
    candidates.push((meta as Record<string, unknown>)["io.modelcontextprotocol/protocolVersion"]);
  }
  const params = msg["params"];
  if (params !== null && typeof params === "object" && !Array.isArray(params)) {
    const paramMeta = (params as Record<string, unknown>)["_meta"];
    if (paramMeta !== null && typeof paramMeta === "object" && !Array.isArray(paramMeta)) {
      candidates.push((paramMeta as Record<string, unknown>)["io.modelcontextprotocol/protocolVersion"]);
    }
  }
  for (const candidate of candidates) {
    if (typeof candidate === "string" && candidate !== "") return candidate;
  }
  return null;
}

export async function onRequest(context: PagesContext): Promise<Response> {
  const { request, env } = context;
  const method = request.method.toUpperCase();
  const origin = request.headers.get("Origin");

  // OPTIONS：按 Origin 白名单回 CORS 预检。
  if (method === "OPTIONS") return handleOptions(request);

  // 无 session / 无 GET 流 / 无 SSE：其他方法一律 405。
  if (method !== "POST") return methodNotAllowed();

  // 路径口径：只服务 /mcp（含尾斜杠归一）。
  const pathname = new URL(request.url).pathname;
  if (pathname !== "/mcp" && pathname !== "/mcp/") {
    return new Response(rpcErrorBody(null, -32600, `Not found: ${pathname}`), {
      status: 404,
      headers: baseHeaders(null),
    });
  }

  // Origin 三态：白名单放行、无 Origin 放行、其他 403。
  if (origin !== null && !ALLOWED_ORIGINS.has(origin)) {
    return new Response(
      rpcErrorBody(null, -32600, `Origin not allowed: ${origin}`),
      { status: 403, headers: { "MCP-Protocol-Version": PROTOCOL_VERSION, Vary: "Origin" } },
    );
  }

  // MCP-Protocol-Version 头校验（SIL-1408：2026-07-28 + legacy 版本都接受；回填在响应头统一做）。
  const headerVersion = request.headers.get("MCP-Protocol-Version");
  if (headerVersion !== null && headerVersion !== "" && !ACCEPTED_PROTOCOL_VERSIONS.includes(headerVersion)) {
    return new Response(
      rpcErrorBody(null, -32600, `Unsupported protocol version: ${headerVersion}`, {
        supported: [...ACCEPTED_PROTOCOL_VERSIONS],
      }),
      { status: 400, headers: baseHeaders(origin) },
    );
  }

  // 每条消息一次 POST：正文必须是单个 JSON-RPC 对象（不接受批量数组）。
  let msg: RpcMessage;
  try {
    const parsed: unknown = await request.json();
    if (Array.isArray(parsed)) {
      return new Response(
        rpcErrorBody(null, -32600, "Batch requests are not supported: one JSON-RPC message per POST"),
        { status: 400, headers: baseHeaders(origin) },
      );
    }
    if (parsed === null || typeof parsed !== "object") {
      return new Response(rpcErrorBody(null, -32600, "Invalid Request: expected a JSON-RPC object"), {
        status: 400,
        headers: baseHeaders(origin),
      });
    }
    msg = parsed as RpcMessage;
  } catch {
    return new Response(rpcErrorBody(null, -32700, "Parse error: body is not valid JSON"), {
      status: 400,
      headers: baseHeaders(origin),
    });
  }

  if (msg["jsonrpc"] !== "2.0" || typeof msg["method"] !== "string") {
    return new Response(
      rpcErrorBody(msg["id"] ?? null, -32600, "Invalid Request: jsonrpc must be \"2.0\" and method must be a string"),
      { status: 400, headers: baseHeaders(origin) },
    );
  }
  const rpcMethod = msg["method"];
  const rpcId: RpcId = msg["id"] === undefined ? null : (msg["id"] as RpcId);

  // 本次请求协商的协议版本（SIL-1408）：头优先（上面已保证在受支持集合内）；无头时
  // `initialize` 按 params.protocolVersion 协商 legacy 版本（未知回落默认 legacy）；
  // 其余方法一律 2026-07-28。响应头 `MCP-Protocol-Version` 回填它。
  let effectiveVersion = PROTOCOL_VERSION;
  if (headerVersion !== null && headerVersion !== "") {
    effectiveVersion = headerVersion;
  } else if (rpcMethod === "initialize") {
    const initParams = msg["params"];
    const requested =
      initParams !== null && typeof initParams === "object" && !Array.isArray(initParams)
        ? (initParams as Record<string, unknown>)["protocolVersion"]
        : undefined;
    effectiveVersion =
      typeof requested === "string" && LEGACY_PROTOCOL_VERSIONS.includes(requested)
        ? requested
        : DEFAULT_LEGACY_PROTOCOL_VERSION;
  }

  // Mcp-Method / Mcp-Name 头与正文一致性校验。
  const headerMethod = request.headers.get("Mcp-Method");
  if (headerMethod !== null && headerMethod !== "" && headerMethod !== rpcMethod) {
    return new Response(
      rpcErrorBody(rpcId, -32600, `Mcp-Method header (${headerMethod}) does not match body method (${rpcMethod})`),
      { status: 400, headers: baseHeaders(origin, undefined, rpcMethod, effectiveVersion) },
    );
  }

  let toolName: string | undefined;
  if (rpcMethod === "tools/call") {
    const params = msg["params"];
    const name =
      params !== null && typeof params === "object" && !Array.isArray(params)
        ? (params as Record<string, unknown>)["name"]
        : undefined;
    if (typeof name !== "string") {
      return new Response(
        rpcErrorBody(rpcId, -32602, "Invalid params: tools/call requires a string name"),
        { status: 200, headers: baseHeaders(origin, undefined, rpcMethod, effectiveVersion) },
      );
    }
    toolName = name;
    const headerName = request.headers.get("Mcp-Name");
    if (headerName !== null && headerName !== "" && headerName !== name) {
      return new Response(
        rpcErrorBody(rpcId, -32600, `Mcp-Name header (${headerName}) does not match params.name (${name})`),
        { status: 400, headers: baseHeaders(origin, name, rpcMethod, effectiveVersion) },
      );
    }
  }

  // 通知（无 id）：202 Accepted、无响应正文、不进分发（JSON-RPC 语义：通知没有响应）。
  if (msg["id"] === undefined) {
    return new Response(null, { status: 202, headers: baseHeaders(origin, toolName, rpcMethod, effectiveVersion) });
  }

  let data: LoadedData;
  try {
    data = await loadData(env, request);
  } catch (error) {
    console.error("mcp: failed to load dist/data", error);
    return new Response(
      rpcErrorBody(rpcId, -32603, `Internal error: dist data unavailable (${(error as Error).message})`),
      { status: 500, headers: baseHeaders(origin, toolName, rpcMethod, effectiveVersion) },
    );
  }

  // 请求 _meta 的协议版本校验（与头同口径；SIL-1408：legacy 版本同样接受）。
  const metaVersion = metaProtocolVersion(msg);
  if (metaVersion !== null && !ACCEPTED_PROTOCOL_VERSIONS.includes(metaVersion)) {
    return new Response(
      rpcErrorBody(rpcId, -32600, `Unsupported protocol version: ${metaVersion}`, {
        supported: [...ACCEPTED_PROTOCOL_VERSIONS],
      }),
      { status: 400, headers: baseHeaders(origin, toolName, rpcMethod, effectiveVersion) },
    );
  }

  const headers = baseHeaders(origin, toolName, rpcMethod, effectiveVersion);

  try {
    let result: unknown;
    switch (rpcMethod) {
      case "server/discover": {
        result = {
          protocolVersion: PROTOCOL_VERSION,
          supportedProtocolVersions: [...SUPPORTED_PROTOCOL_VERSIONS],
          serverInfo: { name: SERVER_NAME, version: SERVER_VERSION, title: "gg4py gallery" },
          capabilities: { tools: { listChanged: false } },
          instructions: `${INSTRUCTIONS} 当前规模：${data.gallery.cases.length} cases / ${data.gallery.families.length} families / ${data.syntax.documents.length} syntax documents。`,
          catalogVersion: data.catalogVersion,
          gg4pyRev: data.rev,
        };
        break;
      }
      case "tools/list": {
        result = {
          tools: TOOL_DEFINITIONS,
          catalogVersion: data.catalogVersion,
          gg4pyRev: data.rev,
        };
        break;
      }
      case "tools/call": {
        const params = msg["params"] as Record<string, unknown> | undefined;
        const name = toolName as string;
        if (!TOOL_BY_NAME.has(name)) {
          return new Response(
            rpcErrorBody(rpcId, -32602, `Unknown tool: ${name}`, {
              availableTools: TOOL_DEFINITIONS.map((tool) => tool.name),
            }),
            { status: 200, headers },
          );
        }
        const rawArgs = params === undefined ? undefined : params["arguments"];
        if (rawArgs !== undefined && (rawArgs === null || typeof rawArgs !== "object" || Array.isArray(rawArgs))) {
          return new Response(
            rpcErrorBody(rpcId, -32602, "Invalid params: arguments must be an object"),
            { status: 200, headers },
          );
        }
        const args = (rawArgs ?? {}) as Record<string, unknown>;
        const payload = await runTool(name, args, { data, env, request, origin: new URL(request.url).origin });
        result = { content: [{ type: "text", text: JSON.stringify(payload, null, 2) }] };
        break;
      }
      case "initialize": {
        // 旧版 Streamable HTTP 握手（SIL-1408）：只回协议层字段（不带 tools 列表），
        // 永不发 Mcp-Session-Id；protocolVersion 与响应头 MCP-Protocol-Version 同值
        //（同一个 effectiveVersion）。
        result = {
          protocolVersion: effectiveVersion,
          capabilities: { tools: { listChanged: false } },
          serverInfo: { name: SERVER_NAME, version: SERVER_VERSION, title: "gg4py gallery" },
          instructions: INSTRUCTIONS,
          catalogVersion: data.catalogVersion,
          gg4pyRev: data.rev,
        };
        break;
      }
      case "ping": {
        result = {};
        break;
      }
      default: {
        // 2026-07-28 无状态语义没有 initialize（发现入口是 server/discover）；
        // legacy 客户端的 initialize 在上面处理（SIL-1408），其余未知方法仍 -32601。
        return new Response(
          rpcErrorBody(rpcId, -32601, `Method not found: ${rpcMethod} (stateless MCP: start with server/discover)`),
          { status: 200, headers },
        );
      }
    }

    return new Response(rpcBody(rpcId, result), { status: 200, headers });
  } catch (error) {
    if (error instanceof ToolError) {
      return new Response(
        rpcErrorBody(rpcId, -32602, error.message, { code: error.code, ...error.data }),
        { status: 200, headers },
      );
    }
    console.error(`mcp: ${rpcMethod} failed`, error);
    return new Response(
      rpcErrorBody(rpcId, -32603, `Internal error: ${(error as Error).message}`),
      { status: 500, headers },
    );
  }
}