import { chromium } from '@playwright/test';

async function checkTestComics() {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  
  try {
    console.log('🔍 Checking for test comics in database...\n');
    await page.goto('http://localhost:5001');
    await page.waitForLoadState('networkidle');

    const titleCells = await page.locator('table tbody tr td:first-child').allTextContents();
    
    console.log(`Total comics visible on page 1: ${titleCells.length}\n`);
    
    const testComics = titleCells.filter(title => title.toLowerCase().includes('test'));
    
    if (testComics.length > 0) {
      console.log(`❌ FOUND ${testComics.length} TEST COMIC(S):`);
      testComics.forEach((comic, idx) => {
        console.log(`  ${idx + 1}. "${comic.trim()}"`);
      });
    } else {
      console.log('✅ No test comics found on page 1');
    }

    console.log('\n📊 First 10 comics on the page:');
    titleCells.slice(0, 10).forEach((title, idx) => {
      console.log(`  ${idx + 1}. "${title.trim()}"`);
    });
    
  } finally {
    await browser.close();
  }
}

checkTestComics();
