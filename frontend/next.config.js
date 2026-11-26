const path = require('path');
const fs = require('fs');

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  images: {
    unoptimized: true,
  },
  webpack: (config) => {
    // Resolve magic-string directly to CommonJS to avoid ESM require() errors
    const possibleCjs = [
      path.resolve(__dirname, 'node_modules/magic-string/dist/index.cjs'),
      path.resolve(__dirname, '../node_modules/magic-string/dist/index.cjs')
    ];
    for (const p of possibleCjs) {
      if (fs.existsSync(p)) {
        config.resolve.alias['magic-string'] = p;
        break;
      }
    }
    return config;
  },
};

module.exports = nextConfig;
