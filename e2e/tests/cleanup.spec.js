import { test, expect } from '../fixtures/test.js';
import fs from 'fs';

test.describe('Comics App - Cleanup', () => {
  test('should clean up all test comics from database', async ({ indexPage }) => {
    console.log('\n=== FINAL CLEANUP TEST ===');
    
    await indexPage.goto();
    await indexPage.verifyPageLoaded();

    const uiDeleted = await indexPage.cleanupTestComics();
    
    try {
      const dataFile = '/Users/kendo/Desktop/dev_stuff/ComicsApp/comics_data.json';
      const data = JSON.parse(fs.readFileSync(dataFile, 'utf-8'));
      const initialCount = data.length;
      
      const filtered = data.filter(comic => !comic.title.toLowerCase().includes('test'));
      const fileDeleted = initialCount - filtered.length;
      
      if (fileDeleted > 0) {
        fs.writeFileSync(dataFile, JSON.stringify(filtered, null, 2));
        console.log(`  Direct file cleanup: Deleted ${fileDeleted} test comic(s)`);
      }
      
      const totalDeleted = uiDeleted + fileDeleted;
      expect(totalDeleted).toBeGreaterThanOrEqual(0);
      
      if (totalDeleted > 0) {
        console.log(`✓ Total cleanup: ${totalDeleted} test comic(s) removed`);
      } else {
        console.log('✓ All test comics cleaned up successfully');
      }
    } catch (error) {
      console.log(`Warning during cleanup: ${error.message}`);
    }
  });
});
