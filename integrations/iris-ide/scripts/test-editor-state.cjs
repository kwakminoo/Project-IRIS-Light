'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const ts = require('typescript');
const source = ts.createSourceFile('frontend.ts', fs.readFileSync(path.join(
    __dirname, '../src/browser/iris-ide-frontend-contribution.ts'), 'utf8'), ts.ScriptTarget.Latest, true);
const declaration = source.statements.find(node => ts.isClassDeclaration(node));
const methods = declaration.members.filter(node => ['infoFromWidget', 'editorInfos'].includes(node.name?.getText(source)))
    .map(node => node.getText(source)).join('\n');
const Handlers = vm.runInNewContext(ts.transpile(`class Handlers { ${methods} }; Handlers`,
    { target: ts.ScriptTarget.ES2020 }), { FileUri: { fsPath: uri => uri.toString() } });
const handlers = new Handlers();
const uri = { toString: () => 'file:///App.tsx', path: { toString: () => '/App.tsx' } };
const closing = { editor: { uri, get cursor() { throw new TypeError('getPosition is null'); }, selection: null } };
const active = { editor: { uri, cursor: { line: 2, character: 4 }, selection: null, document: { dirty: false } } };
handlers.editorManager = { all: [closing, active], currentEditor: active };
assert.equal(handlers.infoFromWidget(closing), null);
assert.equal(handlers.editorInfos().length, 1);
assert.equal(handlers.editorInfos()[0].line, 3);
assert.equal(handlers.editorInfos()[0].column, 5);
console.log('PASS: disposed/transitional editor cannot interrupt active editor state');
