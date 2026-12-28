const { defineConfig } = require("@playwright/test");
module.exports = defineConfig({
  testDir: "./e2e", timeout: 90000, workers: 3, fullyParallel: true,
  use: {baseURL: process.env.WEB_URL || "http://127.0.0.1:3101"},
  projects: ["chromium","firefox","webkit"].map(browserName => ({name:browserName,use:{browserName, ...(browserName === "chromium" && process.env.CHROME_CHANNEL ? {channel:process.env.CHROME_CHANNEL} : {})}})),
});
