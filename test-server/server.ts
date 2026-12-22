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
  // Paths of the test web server TS (SDD Section 2) for the target URL check
  if (url.pathname === "/ok") {
    res.writeHead(200, { "content-type": "text/html; charset=utf-8" });
    res.end("<!doctype html><title>TS ok</title><h1>OK</h1><p>The target URL check passes here.</p>");
    return;
  }
  if (url.pathname === "/missing") {
    res.writeHead(404, { "content-type": "text/plain; charset=utf-8" });
    res.end("Page not found");
    return;
  }
  if (url.pathname === "/error") {
    res.writeHead(500, { "content-type": "text/plain; charset=utf-8" });
    res.end("Internal server error");
    return;
  }
  if (url.pathname === "/slow") {
    const delay = Number(process.env.SLOW_MS ?? 35_000); // after the 30-second limit
    const timer = setTimeout(() => {
      res.writeHead(200, { "content-type": "text/plain; charset=utf-8" });
      res.end("Too late");
    }, delay);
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
