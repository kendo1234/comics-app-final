import fs from 'fs';

export default async function globalSetup() {
  console.log('\n🧹 Pre-test cleanup: removing test comics...\n');
  
  try {
    const dataFile = '/Users/kendo/Desktop/dev_stuff/ComicsApp/comics_data.json';
    const data = JSON.parse(fs.readFileSync(dataFile, 'utf-8'));
    const initialCount = data.length;
    
    const filtered = data.filter(comic => !comic.title.toLowerCase().includes('test'));
    const deleted = initialCount - filtered.length;
    
    if (deleted > 0) {
      fs.writeFileSync(dataFile, JSON.stringify(filtered, null, 2));
      console.log(`✓ Removed ${deleted} test comic(s) from previous runs\n`);
    } else {
      console.log(`✓ No test comis from previous runs\n`);
    }
  } catch (error) {
    console.log(`⚠️ Cleanup warning: ${error.message}\n`);
  }
}

