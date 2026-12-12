// Loads playwright-core (installed once into a cache dir by scripts/playwright) and finds a Chromium.
const fs = require("fs");
const os = require("os");
const path = require("path");
const { createRequire } = require("module");

const cache = process.env.SHOTS_CACHE || path.join(os.homedir(), ".cache", "listing-watch-shots");
const { chromium } = createRequire(path.join(cache, "package.json"))("playwright-core");

function executablePath() {
  const candidates = [process.env.CHROMIUM_PATH, "/usr/bin/chromium", "/usr/bin/chromium-browser", "/usr/bin/google-chrome"];
  const found = candidates.find((c) => c && fs.existsSync(c));
  if (!found) throw new Error("No Chromium found: set CHROMIUM_PATH");
  return found;
}

module.exports = { launch: () => chromium.launch({ executablePath: executablePath(), args: ["--no-sandbox"] }) };
