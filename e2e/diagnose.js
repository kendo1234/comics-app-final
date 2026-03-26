import { chromium } from '@playwright/test';
import fs from 'fs';

async function diagnoseTestComics() {
  console.log('\n🔍 DIAGNOSTIC: Checking for test comics in database\n');
  
  try {
    const dataFile = '/Users/kendo/Desktop/dev_stuff/ComicsApp/comics_data.json';
    const data = JSON.parse(fs.readFileSync(dataFile, 'utf-8'));
    
    const testComics = data.filter(comic => comic.title.toLowerCase().includes('test'));
    
    console.log(`📊 Total test comics in database: ${testComics.length}\n`);
    
    if (testComics.length > 0) {
      console.log('Test comic details:');
      testComics.forEach((comic, idx) => {
        console.log(`  ${idx + 1}. Title: "${comic.title}"`);
        console.log(`     Writer: "${comic.writer}"`);
        console.log(`     Artist: "${comic.artist}"`);
        console.log('');
      });
    } else {
      console.log('✅ No test comics found in database\n');
      return;
    }

    console.log('  🌐 Checking UI visibility...');
    const browser = await chromium.launch();
    const page = await browser.newPage();
    await page.goto('http://localhost:5001', { waitUntil: 'networkidle' });

    const visibleTitles = await page.locator('table tbody tr td:first-child').allTextContents();
    const visibleTestComics = visibleTitles.filter(t => t.toLowerCase().includes('test'));
    
    console.log(`  UI visible on page 1: ${visibleTestComics.length} test comic(s)`);
    visibleTestComics.forEach((title, idx) => {
      console.log(`    ${idx + 1}. "${title.trim()}"`);
    });

    await browser.close();
    
  } catch (error) {
    console.error('❌ Error during diagnosis:', error.message);
  }
}

diagnoseTestComics();
