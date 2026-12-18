import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { extname, join, normalize } from "node:path";

const PORT = Number(process.env.PORT ?? 4000);
const ROOT = join(import.meta.dirname, "public");
const TYPES: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
};

createServer(async (req, res) => {
  const url = new URL(req.url ?? "/", "http://localhost");
  // Target URL check fixtures (SRS-FR-SET-08, SET-09): 200, 404 warning, 500 refused, 35 s timeout
  if (url.pathname === "/ok" || url.pathname === "/missing" || url.pathname === "/error") {
    const status = url.pathname === "/ok" ? 200 : url.pathname === "/missing" ? 404 : 500;
    res.writeHead(status, { "content-type": "text/plain; charset=utf-8" });
    res.end(status === 200 ? "OK" : status === 404 ? "Not found" : "Internal error");
    return;
  }
  if (url.pathname === "/slow") {
    const timer = setTimeout(() => {
      res.writeHead(200, { "content-type": "text/plain; charset=utf-8" });
      res.end("Slow OK");
    }, 35_000);
    req.on("close", () => clearTimeout(timer));
    return;
  }
  if (url.pathname === "/health") {
    res.writeHead(200, { "content-type": "application/json" });
    res.end(JSON.stringify({ status: "ok" }));
    return;
  }
  const path = normalize(url.pathname === "/" ? "/index.html" : url.pathname);
  try {
    const body = await readFile(join(ROOT, path));
    res.writeHead(200, { "content-type": TYPES[extname(path)] ?? "application/octet-stream" });
    res.end(body);
  } catch {
    res.writeHead(404, { "content-type": "text/plain; charset=utf-8" });
    res.end("Not found");
  }
}).listen(PORT, () => console.log(`test-server on http://localhost:${PORT}`));
