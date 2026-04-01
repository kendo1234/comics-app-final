import { test, expect } from '../fixtures/test.js';

test.describe('Comics App - Add JSON', () => {
  test('should load the add-json page and display the title', async ({ addJsonPage }) => {
    await addJsonPage.goto();
    await addJsonPage.verifyPageLoaded();
  });
});
