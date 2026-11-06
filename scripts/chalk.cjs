// Hand-drawn (chalk) shapes for build.py, generated once at build time so every render is identical.
// Uses rough.js (MIT, vendor/rough.cjs.js). stdin: [{kind, args, opts}], stdout: [[{d, stroke, strokeWidth, fill}], ...]
const rough = require('./vendor/rough.cjs.js');
const gen = rough.generator();
let buf = '';
process.stdin.on('data', d => (buf += d));
process.stdin.on('end', () => {
  const out = JSON.parse(buf).map(s => {
    const f = gen[s.kind];
    if (!f) throw new Error('unknown shape ' + s.kind);
    return gen.toPaths(f.apply(gen, [...s.args, s.opts]));
  });
  process.stdout.write(JSON.stringify(out));
});
