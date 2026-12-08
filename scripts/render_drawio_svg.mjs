#!/usr/bin/env node
/**
 * Render .drawio (mxgraph.aws4) diagrams to clean, pure-vector .svg files
 * using the bundled offline draw.io engine in @next-ai-drawio/mcp-server
 * + local headless Google Chrome.
 *
 * Usage:
 *   node scripts/render_drawio_svg.mjs              # render all entries in drawio/diagrams.json
 *   node scripts/render_drawio_svg.mjs 13-stage-1   # render matching stem(s) only
 */
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const TOOLS = path.join(ROOT, "_tools/drawio-renderer");
const DRAWIO_STATIC = path.join(
  TOOLS,
  "node_modules/@next-ai-drawio/mcp-server/dist/drawio"
);
const require = createRequire(path.join(TOOLS, "package.json"));
const puppeteer = require("puppeteer-core");

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".gif": "image/gif",
  ".json": "application/json",
  ".xml": "application/xml",
  ".txt": "text/plain; charset=utf-8",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
};

const HOST_HTML = `<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><title>drawio-render-host</title></head>
<body style="margin:0;padding:0;overflow:hidden;">
<iframe id="drawio" src="/index.html?embed=1&proto=json&spin=0&ui=min&libraries=1&noExitBtn=1&noSaveBtn=1" style="width:1600px;height:1200px;border:0;"></iframe>
<script>
  const iframe = document.getElementById('drawio');
  let initResolve;
  window.__ready = new Promise((r) => { initResolve = r; });
  let pendingLoad = null;
  let pendingExport = null;

  window.addEventListener('message', (evt) => {
    if (!evt.data || typeof evt.data !== 'string') return;
    let msg;
    try { msg = JSON.parse(evt.data); } catch { return; }
    if (msg.event === 'init') {
      initResolve();
    } else if (msg.event === 'load' && pendingLoad) {
      const fn = pendingLoad;
      pendingLoad = null;
      fn(msg);
    } else if (msg.event === 'export' && pendingExport) {
      const fn = pendingExport;
      pendingExport = null;
      fn(msg);
    }
  });

  window.__renderXmlToSvg = async (xml) => {
    await window.__ready;
    await new Promise((resolve, reject) => {
      const t = setTimeout(() => reject(new Error('draw.io load timeout')), 20000);
      pendingLoad = () => { clearTimeout(t); resolve(); };
      iframe.contentWindow.postMessage(JSON.stringify({ action: 'load', xml }), '*');
    });
    // Wait two frames so custom aws4 stencils finish layout
    await new Promise((r) => setTimeout(r, 150));
    const res = await new Promise((resolve, reject) => {
      const t = setTimeout(() => reject(new Error('draw.io export timeout')), 25000);
      pendingExport = (msg) => { clearTimeout(t); resolve(msg); };
      iframe.contentWindow.postMessage(JSON.stringify({
        action: 'export',
        format: 'svg',
        border: 20,
        background: '#ffffff',
        embedImages: true,
        scale: 1
      }), '*');
    });
    return res.data;
  };
</script>
</body>
</html>`;

function startServer() {
  return new Promise((resolve, reject) => {
    const server = http.createServer((req, res) => {
      const urlPath = (req.url || "/").split("?")[0];
      if (urlPath === "/__host__.html") {
        res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
        res.end(HOST_HTML);
        return;
      }
      const rel = urlPath === "/" ? "index.html" : urlPath.replace(/^\/+/, "");
      const filePath = path.join(DRAWIO_STATIC, rel);
      if (!filePath.startsWith(DRAWIO_STATIC) || !fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
        res.writeHead(404);
        res.end("Not Found");
        return;
      }
      const ext = path.extname(filePath).toLowerCase();
      res.writeHead(200, { "Content-Type": MIME[ext] || "application/octet-stream" });
      fs.createReadStream(filePath).pipe(res);
    });
    server.on("error", reject);
    server.listen(0, "127.0.0.1", () => {
      resolve({ server, port: server.address().port });
    });
  });
}

function decodeHtmlEntities(s) {
  return s
    .replace(/&nbsp;/g, " ")
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'");
}

function escapeXml(s) {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

/**
 * Sanitize draw.io SVG so Typst, rsvg-convert, Pandoc EPUB3, and browsers all render
 * 100% pure vector graphics with crisp CJK/Latin <text> and zero foreignObject warnings.
 */
function sanitizeSvg(svg) {
  // 1. Remove XML declaration if present, normalize root
  let out = svg.replace(/^<\?xml[^>]*\?>\s*/i, "");

  // 2. Remove draw.io's trailing "Text is not SVG - cannot display" warning switch
  out = out.replace(
    /<switch>\s*<g requiredFeatures="http:\/\/www\.w3\.org\/TR\/SVG11\/feature#Extensibility"\/>\s*<a[^>]*>[\s\S]*?Text is not SVG[\s\S]*?<\/a>\s*<\/switch>/gi,
    ""
  );

  // 3. Unwrap every <switch><foreignObject>...</foreignObject><text>...</text></switch>
  out = out.replace(
    /<switch>\s*<foreignObject\b([\s\S]*?)<\/foreignObject>\s*(<text\b[\s\S]*?<\/text>)\s*<\/switch>/gi,
    (_m, foBody, textEl) => {
      // If draw.io emitted [Object] or truncated text in fallback, extract clean lines from foreignObject
      if (textEl.includes("[Object]") || textEl.includes("...")) {
        const inner = foBody.replace(/^[^>]*>/, "");
        const rawText = inner
          .replace(/<br\s*\/?>/gi, "\n")
          .replace(/<\/div>\s*<div[^>]*>/gi, "\n")
          .replace(/<[^>]+>/g, "");
        const lines = decodeHtmlEntities(rawText)
          .split(/\r?\n/)
          .map((l) => l.trim())
          .filter(Boolean);
        if (lines.length > 0) {
          const xMatch = textEl.match(/\bx="([^"]+)"/);
          const yMatch = textEl.match(/\by="([^"]+)"/);
          const x = xMatch ? xMatch[1] : "0";
          const y = parseFloat(yMatch ? yMatch[1] : "0");
          const fsMatch = textEl.match(/font-size="(\d+(?:\.\d+)?)/);
          const fontSize = fsMatch ? parseFloat(fsMatch[1]) : 11;
          const lh = Math.round(fontSize * 1.28);
          const openTag = textEl.match(/^<text\b[^>]*>/)[0];
          const tspans = lines
            .map((line, i) => `<tspan x="${x}" y="${Math.round(y + i * lh)}">${escapeXml(line)}</tspan>`)
            .join("");
          return `${openTag}${tspans}</text>`;
        }
      }
      return textEl;
    }
  );

  // 4. Strip any remaining foreignObject defensively
  out = out.replace(/<foreignObject\b[\s\S]*?<\/foreignObject>/gi, "");

  // 5. Remove CSS light-dark(...) inline styles so non-browser SVG engines use exact hex fill/stroke
  out = out.replace(/\sstyle="[^"]*light-dark\([^"]*"/gi, "");
  out = out.replace(/\scolor-scheme:\s*light dark;?/gi, "");

  // 6. Upgrade Helvetica font-family to CJK-safe stack
  out = out.replace(
    /font-family="[^"]*Helvetica[^"]*"/gi,
    'font-family="PingFang SC, Noto Sans CJK SC, Heiti SC, Helvetica, Arial, sans-serif"'
  );

  // 7. Ensure clean white background rectangle for PDF/EPUB consistency
  const vbMatch = out.match(/viewBox="([^"]+)"/);
  if (vbMatch) {
    const [vx, vy, vw, vh] = vbMatch[1].trim().split(/\s+/);
    const bgRect = `<rect x="${vx}" y="${vy}" width="${vw}" height="${vh}" fill="#ffffff"/>`;
    if (out.includes("<defs/>")) {
      out = out.replace("<defs/>", `<defs/>${bgRect}`);
    } else if (out.includes("</defs>")) {
      out = out.replace("</defs>", `</defs>${bgRect}`);
    } else {
      out = out.replace(/(<svg\b[^>]*>)/, `$1${bgRect}`);
    }
  }

  return out;
}

async function main() {
  const filterArgs = process.argv.slice(2);
  const manifestPath = path.join(ROOT, "drawio/diagrams.json");
  if (!fs.existsSync(manifestPath)) {
    console.error("Missing drawio/diagrams.json");
    process.exit(1);
  }
  const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
  const entries = manifest.diagrams.filter((d) => {
    if (filterArgs.length === 0) return true;
    return filterArgs.some((f) => d.source.includes(f));
  });
  if (entries.length === 0) {
    console.log("No matching diagrams to render.");
    return;
  }

  const { server, port } = await startServer();
  const browser = await puppeteer.launch({
    executablePath: process.env.CHROME_PATH || (process.platform === "darwin"
      ? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
      : "/usr/bin/google-chrome"),
    headless: "new",
    args: ["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
  });

  try {
    const page = await browser.newPage();
    await page.setViewport({ width: 1600, height: 1200 });
    await page.goto(`http://127.0.0.1:${port}/__host__.html`, {
      waitUntil: "networkidle0",
      timeout: 30000,
    });

    for (const item of entries) {
      const srcPath = path.join(ROOT, "drawio", item.source);
      if (!fs.existsSync(srcPath)) {
        throw new Error(`Missing drawio source: ${srcPath}`);
      }
      const xml = fs.readFileSync(srcPath, "utf8");
      const dataUri = await page.evaluate((x) => window.__renderXmlToSvg(x), xml);
      if (!dataUri || !dataUri.startsWith("data:image/svg+xml;base64,")) {
        throw new Error(`Unexpected export payload for ${item.source}`);
      }
      const rawSvg = Buffer.from(
        dataUri.slice("data:image/svg+xml;base64,".length),
        "base64"
      ).toString("utf8");
      const cleanSvg = sanitizeSvg(rawSvg);

      if (cleanSvg.includes("<foreignObject") || cleanSvg.includes("Text is not SVG")) {
        throw new Error(`Sanitization failed for ${item.source}`);
      }

      for (const relTarget of item.outputs) {
        const outPath = path.join(ROOT, relTarget);
        fs.mkdirSync(path.dirname(outPath), { recursive: true });
        fs.writeFileSync(outPath, cleanSvg, "utf8");
      }
      console.log(`Rendered ${item.source} -> ${item.outputs.join(", ")} (${cleanSvg.length} bytes)`);
    }
  } finally {
    await browser.close();
    server.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
