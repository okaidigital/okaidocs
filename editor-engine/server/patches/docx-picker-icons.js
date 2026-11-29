'use strict';

const { createHash } = require('node:crypto');
const { readFileSync, writeFileSync } = require('node:fs');
const { join } = require('node:path');

const engineRoot = process.argv[2];
const wordApp = join(engineRoot, 'web-apps/apps/documenteditor/main/app.js');

function replaceExpected(bundle, source, pattern, replacement, expected) {
  const matches = [...source.matchAll(pattern)].length;
  if (matches !== expected) {
    throw new Error(`${bundle}: expected ${expected} matches for ${pattern}, found ${matches}`);
  }
  return source.replace(pattern, replacement);
}

// Euro-Office/web-apps#320. Reuse the existing sprite symbols in the native pickers.
let word = readFileSync(wordApp, 'utf8');
word = replaceExpected(
  wordApp,
  word,
  /<div id="<%= id %>" class="item-pagenumber options__icon options__icon-huge <%= iconname %>"><\/div>/g,
  '<div id="<%= id %>" class="item-pagenumber"><svg class="icon uni-scale options__icon" style="width: 40px; height: 40px;"><use href="#<%= iconname %>"></use></svg></div>',
  1,
);
word = replaceExpected(
  wordApp,
  word,
  /<img src="data:image\/gif;base64,R0lGODlhAQABAID\/AMDAwAAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw==" class="combo-wrap-item options__icon options__icon-huge <%= icon %>" ?/g,
  '<svg class="icon uni-scale options__icon combo-wrap-item"><use href="#<%= icon %>"></use></svg>',
  3,
);

writeFileSync(wordApp, word);
console.log(createHash('sha256').update(word).digest('hex').slice(0, 32));
