// Usage: node scripts/shots.js <base-url> <out-dir> <page>...
// Shoots each page (see scripts/pages.json) in light and dark, at desktop and phone size, as the demo user.
const fs = require("fs");
const path = require("path");
const { launch } = require("./browser");

const pages = require("./pages.json");
const sizes = { desktop: { width: 1280, height: 800 }, phone: { width: 390, height: 844 } };
const schemes = ["light", "dark"];

async function main() {
  const [base, outDir, ...names] = process.argv.slice(2);
  fs.mkdirSync(outDir, { recursive: true });
  const browser = await launch();
  try {
    for (const [sizeName, viewport] of Object.entries(sizes)) {
      for (const scheme of schemes) {
        const context = await browser.newContext({ viewport, colorScheme: scheme });
        const page = await context.newPage();
        // Shoot the login page before signing in, then sign in for the rest.
        const ordered = [...names].sort((a, b) => (pages[b].auth === false) - (pages[a].auth === false));
        let signedIn = false;
        for (const name of ordered) {
          if (pages[name].auth !== false && !signedIn) {
            await page.goto(base + "/accounts/login/");
            await page.fill("input[name=username]", "demo");
            await page.fill("input[name=password]", "demo");
            await Promise.all([page.waitForNavigation(), page.click("button[type=submit], input[type=submit]")]);
            signedIn = true;
          }
          await page.goto(base + pages[name].path);
          await page.waitForLoadState("networkidle");
          await page.screenshot({ path: path.join(outDir, `${name}-${sizeName}-${scheme}.png`), fullPage: true });
        }
        await context.close();
      }
    }
  } finally {
    await browser.close();
  }
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
