import { defineConfig } from "astro/config";

// Static output: every page is plain HTML; 3D is progressive enhancement.
export default defineConfig({
  site: process.env.SITE_URL || "https://example.com",
  output: "static",
  trailingSlash: "always",
  build: { inlineStylesheets: "auto" },
});
