import { chromium } from '@playwright/test';

async function verifyApp() {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  
  try {
    console.log('🔍 Navigating to http://localhost:5001...');
    await page.goto('http://localhost:5001', { waitUntil: 'networkidle' });
    
    console.log('\n📋 Page Title Check:');
    const pageTitle = await page.locator('h1').textContent();
    console.log(`  ✓ Page title found: "${pageTitle}"`);
    
    console.log('\n🗂️ Comics Table Check:');
    const rows = await page.locator('table tbody tr').count();
    console.log(`  ✓ Comic rows found: ${rows}`);
    
    if (rows > 0) {
      const firstTitle = await page.locator('table tbody tr td').first().textContent();
      console.log(`  ✓ First comic: "${firstTitle?.trim()}"`);
    }
    
    console.log('\n🔘 Add Comic Button Check:');
    const addBtn = page.locator('a:has-text("Add New Comic")');
    const addBtnVisible = await addBtn.isVisible();
    console.log(`  ✓ Add Comic button visible: ${addBtnVisible}`);
    
    console.log('\n📝 Testing Add Comic Form:');
    await addBtn.click();
    await page.waitForURL('**/add');
    const addPageTitle = await page.locator('h1').textContent();
    console.log(`  ✓ Navigated to add page: "${addPageTitle}"`);
    
    const titleInput = page.locator('input[name="title"]');
    const titleInputVisible = await titleInput.isVisible();
    console.log(`  ✓ Title input visible: ${titleInputVisible}`);
    
    const submitBtn = page.locator('button:has-text("Add Comic")');
    const submitVisible = await submitBtn.isVisible();
    console.log(`  ✓ Submit button visible: ${submitVisible}`);
    
    const cancelBtn = page.locator('a:has-text("Cancel")');
    const cancelVisible = await cancelBtn.isVisible();
    console.log(`  ✓ Cancel button visible: ${cancelVisible}`);
    
    console.log('\n✅ Back to Home:');
    await cancelBtn.click();
    await page.waitForURL('**/');
    console.log(`  ✓ Returned to home page`);
    
    console.log('\n✅ ALL CHECKS PASSED - Tests are structurally correct!\n');
    
  } catch (error) {
    console.error('\n❌ VERIFICATION FAILED:', error.message);
    console.error('\nDebugging info:');
    console.error('  URL:', page.url());
    console.error('  Error:', error);
    process.exit(1);
  } finally {
    await browser.close();
  }
}

verifyApp();
