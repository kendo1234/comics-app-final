import { test, expect } from '../fixtures/test.js';

test.describe('Comics App - Home Page', () => {
  test('should load the home page and display the title', async ({ page, indexPage }) => {
    await indexPage.goto();
    await indexPage.verifyPageLoaded();
    const title = await indexPage.getPageTitle();
    expect(title).toContain('Comic Collection Manager');
  });

  test('should display the comics table with data', async ({ page, indexPage }) => {
    await indexPage.goto();
    await indexPage.verifyPageLoaded();
    const comicCount = await indexPage.getComicCount();
    expect(comicCount).toBeGreaterThan(0);
  });

  test('should have add comic button visible', async ({ indexPage }) => {
    await indexPage.goto();
    const addButton = indexPage.page.locator('a:has-text("Add New Comic")');
    await expect(addButton).toBeVisible();
  });

  test('should display comic titles in the table', async ({ indexPage }) => {
    await indexPage.goto();
    const titles = await indexPage.getVisibleComicTitles();
    expect(titles.length).toBeGreaterThan(0);
    titles.forEach(title => {
      expect(title).toBeTruthy();
    });
  });
});
