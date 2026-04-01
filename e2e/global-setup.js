import fs from 'fs';
import path from 'path';

const projectRoot = path.resolve(process.cwd(), '..');
const tempDir = path.join(projectRoot, 'e2e', '.tmp');
const sourceCsv = path.join(projectRoot, 'Comics.csv');
const sourceJson = path.join(projectRoot, 'comics_data.json');
const tempCsv = path.join(tempDir, 'Comics.csv');
const tempJson = path.join(tempDir, 'comics_data.json');

export default async function globalSetup() {
  console.log('\nPreparing isolated e2e data files...\n');

  try {
    fs.mkdirSync(tempDir, { recursive: true });
    fs.copyFileSync(sourceCsv, tempCsv);
    fs.copyFileSync(sourceJson, tempJson);
    console.log('✓ Copied Comics.csv and comics_data.json into e2e/.tmp\n');
  } catch (error) {
    console.log(`⚠️ E2E setup warning: ${error.message}\n`);
  }
}
