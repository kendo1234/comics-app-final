import fs from 'fs';
import path from 'path';

const dataFile = '/Users/kendo/Desktop/dev_stuff/ComicsApp/comics_data.json';

async function cleanupTestComicsFromFile() {
  try {
    console.log('Cleaning up test comics from JSON file...\n');
    
    const data = JSON.parse(fs.readFileSync(dataFile, 'utf-8'));
    const initialCount = data.length;
    
    const filtered = data.filter(comic => !comic.title.toLowerCase().includes('test'));
    const deleted = initialCount - filtered.length;
    
    if (deleted > 0) {
      fs.writeFileSync(dataFile, JSON.stringify(filtered, null, 2));
      console.log(`✅ Deleted ${deleted} test comic(s)`);
      console.log(`   Remaining: ${filtered.length} comics`);
    } else {
      console.log('✅ No test comics found');
    }
    
    return deleted;
  } catch (error) {
    console.error('❌ Error during cleanup:', error.message);
    return 0;
  }
}

cleanupTestComicsFromFile();
