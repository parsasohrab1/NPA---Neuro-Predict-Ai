const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const child = require('node:child_process');

test('exports use isolated temporary files and literal arguments', t => {
    const root = fs.mkdtempSync(path.join(os.tmpdir(), 'export-test-'));
    t.after(() => fs.rmSync(root, { recursive: true, force: true }));
    const script = path.join(root, 'scripts', 'utilities', 'mermaid_to_illustrator.js');
    fs.mkdirSync(path.dirname(script), { recursive: true });
    fs.copyFileSync(path.join(__dirname, path.basename(script)), script);
    const source = path.join(root, 'figure.md');
    fs.writeFileSync(source, '```mermaid\ngraph TD\nA-->B\n```');
    const inputs = [];
    let fail = false;
    t.mock.method(child, 'execFileSync', (tool, args, options) => {
        assert.ok(!options.shell);
        if (tool === 'mmdc') {
            inputs.push(args[1]);
            assert.equal(fs.readFileSync(args[1], 'utf8'), 'graph TD\nA-->B');
            assert.equal(fs.statSync(args[1]).mode & 0o077, 0);
            if (fail && args[3].endsWith('.svg')) throw Error('render failed');
            fs.writeFileSync(args[3], 'render');
        } else {
            assert.equal(tool, 'magick');
            fs.copyFileSync(args[0], args.at(-1));
        }
    });
    const { exportFigure } = require(script);
    const name = 'Figure_1 & 2';
    assert.equal(exportFigure(source, name, 'all'), true);
    for (const ext of ['svg', 'png', 'pdf']) {
        assert.ok(fs.existsSync(path.join(root, 'docs/patent/drawings/exports', ext, name + '.' + ext)));
    }
    fail = true;
    assert.equal(exportFigure(source, name, 'all'), false);
    assert.equal(exportFigure(source, '../outside', 'svg'), false);
    assert.equal(new Set(inputs).size, 6);
    for (const input of inputs) assert.ok(!fs.existsSync(path.dirname(input)));
});
