import type { NextConfig } from "next";

// Static export: scripts/install.mjs copies out/ into sentra_ats (www/login.html + public/login), so Frappe serves it
// at /login on every site and the files at /assets/sentra_ats/login.
export const ASSET_BASE = "/assets/sentra_ats/login";

const nextConfig: NextConfig = {
  output: "export",
  outputFileTracingRoot: __dirname,
  assetPrefix: ASSET_BASE,
  images: { unoptimized: true },
};

export default nextConfig;
