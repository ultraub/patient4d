// Generates src/generated.ts from schemas/patient4d.schema.json.
//   node scripts/generate.mjs           write
//   node scripts/generate.mjs --check   exit 1 if the committed file is out of date (CI)
import { readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { compile } from 'json-schema-to-typescript';

const root = fileURLToPath(new URL('..', import.meta.url));
const schema = JSON.parse(await readFile(`${root}schemas/patient4d.schema.json`, 'utf8'));
const out = `${root}src/generated.ts`;

const banner = `/* eslint-disable */
// GENERATED from schemas/patient4d.schema.json by scripts/generate.mjs.
// Do not edit. Change the schema, then run: npm run contracts:generate
export const SCHEMA_VERSION = ${JSON.stringify(schema['x-schemaVersion'])};
`;
const types = await compile({ ...schema, title: 'Patient4DContractsRoot' }, 'Patient4DContractsRoot', {
  unreachableDefinitions: true,
  additionalProperties: false,
  bannerComment: banner,
  style: { singleQuote: true, printWidth: 110 },
});

if (process.argv.includes('--check')) {
  const current = await readFile(out, 'utf8').catch(() => '');
  if (current !== types) {
    console.error('src/generated.ts is out of date. Run: npm run contracts:generate');
    process.exit(1);
  }
  console.log('contracts: generated types are up to date');
} else {
  await writeFile(out, types);
  console.log(`contracts: wrote ${out}`);
}
