const fs = require('fs');
const path = require('path');

function patchMagicStringIn(dir) {
  try {
    const pkgPath = path.join(dir, 'package.json');
    const mjsPath = path.join(dir, 'dist', 'index.mjs');
    const cjsPath = path.join(dir, 'dist', 'index.cjs');

    if (!fs.existsSync(pkgPath)) return false;

    // Check if mjs or cjs exists
    if (fs.existsSync(mjsPath)) {
      let content = fs.readFileSync(mjsPath, 'utf8');
      
      // Convert ESM import/export to CommonJS
      content = content.replace(
        /import\s*\{\s*encode\s*,\s*encodeRangeMappings\s*\}\s*from\s*["']@jridgewell\/sourcemap-codec["'];?/g,
        'const { encode, encodeRangeMappings } = require("@jridgewell/sourcemap-codec");'
      );
      content = content.replace(
        /export\s*\{\s*Bundle\s*,\s*MagicString\s*,\s*MagicString\s*as\s*default\s*,\s*MagicStringError\s*,\s*SourceMap\s*\};?/g,
        'module.exports = MagicString;\nmodule.exports.default = MagicString;\nmodule.exports.Bundle = Bundle;\nmodule.exports.MagicString = MagicString;\nmodule.exports.MagicStringError = MagicStringError;\nmodule.exports.SourceMap = SourceMap;'
      );
      fs.writeFileSync(cjsPath, content, 'utf8');

      // Update package.json to point to index.cjs for all resolvers
      const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf8'));
      pkg.main = './dist/index.cjs';
      pkg.module = './dist/index.cjs';
      pkg.exports = {
        '.': {
          require: './dist/index.cjs',
          import: './dist/index.cjs',
          default: './dist/index.cjs'
        },
        './package.json': './package.json'
      };
      fs.writeFileSync(pkgPath, JSON.stringify(pkg, null, 2), 'utf8');
      console.log(`✓ Successfully patched magic-string in: ${dir}`);
      return true;
    }
  } catch (err) {
    console.error(`Warning patching ${dir}:`, err.message);
  }
  return false;
}

// Search multiple possible node_modules locations (local frontend, monorepo root, cwd)
const candidateDirs = [
  path.join(__dirname, '..', 'node_modules', 'magic-string'),
  path.join(__dirname, '..', '..', 'node_modules', 'magic-string'),
  path.join(process.cwd(), 'node_modules', 'magic-string'),
  path.join(process.cwd(), 'frontend', 'node_modules', 'magic-string')
];

let patchedCount = 0;
for (const cand of candidateDirs) {
  if (fs.existsSync(cand)) {
    if (patchMagicStringIn(cand)) {
      patchedCount++;
    }
  }
}

if (patchedCount === 0) {
  try {
    const resolvedPkg = require.resolve('magic-string/package.json', { paths: [__dirname, process.cwd(), path.join(__dirname, '..')] });
    patchMagicStringIn(path.dirname(resolvedPkg));
  } catch (e) {
    console.log('Note: magic-string not found yet (will patch upon install).');
  }
}
