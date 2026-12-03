const fs = require('fs');
const path = require('path');
const ts = require(path.join(process.env.USERPROFILE, '.iris-light/runtimes/iris-ide/plugins/vscode.typescript-language-features/extension/deps/typescript/lib/typescript.js'));
const evidence = JSON.parse(fs.readFileSync(path.join(__dirname, 'product-react-extraction.json'), 'utf8'));
const root = path.join(evidence.sandbox, 'workspace');
const rows = evidence.files.filter(row => /\.tsx?$/.test(row.path)).map(row => {
  const filename = path.join(root, row.path);
  const text = fs.readFileSync(filename, 'utf8');
  const output = ts.transpileModule(text, { fileName: filename, reportDiagnostics: true,
    compilerOptions: { jsx: ts.JsxEmit.ReactJSX, target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ESNext } });
  const imports = [...text.matchAll(/(?:from\s+|import\s*)["']([^"']+)["']/g)].map(match => match[1]);
  return { path: row.path, syntax_errors: (output.diagnostics || []).filter(d => d.category === ts.DiagnosticCategory.Error)
    .map(d => ts.flattenDiagnosticMessageText(d.messageText, '\n')), imports,
    missing_relative_imports: imports.filter(name => name.startsWith('.') &&
      !['', '.ts', '.tsx', '.js', '.css', '/index.ts', '/index.tsx'].some(ext => fs.existsSync(path.resolve(path.dirname(filename), name + ext)))) };
});
const result = { syntax: rows.every(row => !row.syntax_errors.length) ? 'PASS' : 'FAIL', rows,
  typecheck: 'NOT_RUN: generated project has no package manifest or TypeScript config',
  build: 'NOT_RUN: package.json and index.html missing; no dependency installation',
  completeness: 'PARTIAL: four files do not establish all 71 pages implemented; no additional document retrieval was called' };
fs.writeFileSync(path.join(__dirname, 'react-output-validation.json'), JSON.stringify(result, null, 2));
console.log(JSON.stringify(result));
