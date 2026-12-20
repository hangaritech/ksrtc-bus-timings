import express from "express";
import cors from "cors";
import compression from "compression";
import path from "node:path";
import fs from "node:fs";
import { fileURLToPath } from "node:url";
import searchRouter from "./routes/search.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const app = express();
const PORT = Number(process.env.PORT) || 3001;

app.use(cors());
app.use(compression());
app.use(express.json());

app.get("/api/health", (req, res) => {
  res.json({ status: "ok", service: "ksrtc-search-api" });
});

app.use("/api", searchRouter);

// Serve built React frontend in production if client/dist exists
const distDir = path.resolve(__dirname, "..", "client", "dist");
if (fs.existsSync(distDir)) {
  app.use(express.static(distDir));
  app.get("*", (req, res, next) => {
    if (req.path.startsWith("/api")) return next();
    res.sendFile(path.join(distDir, "index.html"));
  });
}

app.listen(PORT, () => {
  console.log(`KSRTC Search API running at http://localhost:${PORT}`);
});
