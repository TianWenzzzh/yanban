import { createServer } from "node:http";
import { readFile } from "node:fs/promises";

const port = Number(process.argv[2] ?? "18741");
if (!Number.isInteger(port) || port < 0 || port > 65_535) throw new Error("Invalid port");
const dist = new URL("./dist/", import.meta.url);
const mime = { html: "text/html; charset=utf-8", js: "text/javascript; charset=utf-8", css: "text/css; charset=utf-8" };
await readFile(new URL("index.html", dist));

const server = createServer(async (request, response) => {
  if (request.method !== "GET" && request.method !== "HEAD") {
    response.writeHead(405, { Allow: "GET, HEAD" }).end();
    return;
  }
  const pathname = new URL(request.url ?? "/", "http://127.0.0.1").pathname;
  const match = /^\/assets\/[a-z0-9_-]+(?:\.[a-z0-9_-]+)*\.(js|css)$/iu.exec(pathname);
  if (pathname !== "/" && !match) {
    response.writeHead(404).end();
    return;
  }
  try {
    const bytes = await readFile(new URL(pathname === "/" ? "index.html" : pathname.slice(1), dist));
    response.writeHead(200, { "Content-Type": mime[match?.[1] || "html"], "Content-Length": bytes.length });
    response.end(request.method === "HEAD" ? undefined : bytes);
  } catch (error) {
    response.writeHead(error.code === "ENOENT" ? 404 : 500).end();
  }
});
server.listen(port, "127.0.0.1", () => console.log(`http://127.0.0.1:${server.address().port}/?page=sample`));
