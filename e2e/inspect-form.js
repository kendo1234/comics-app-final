import { chromium } from '@playwright/test';

async function inspectForm() {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  
  try {
    await page.goto('http://localhost:5001/add');
    
    const inputs = await page.locator('input').all();
    console.log('Form input fields found:');
    for (const input of inputs) {
      const name = await input.getAttribute('name');
      const label = await page.locator(`label[for="${await input.getAttribute('id')}"]`).textContent();
      console.log(`  - name="${name}" (label: ${label})`);
    }
    
  } finally {
    await browser.close();
  }
}

inspectForm();
