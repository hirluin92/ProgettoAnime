import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async rewrites() {
    // «Tre mondi» (partite in tempo reale): pagina compilata a parte e servita da public/live
    return [{ source: "/live", destination: "/live/index.html" }];
  },
};

export default nextConfig;
