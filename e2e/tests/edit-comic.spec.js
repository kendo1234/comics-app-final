import { test, expect } from '../fixtures/test.js';

test.describe('Comics App - Edit Comic', () => {
  test.beforeEach(async ({ indexPage }) => {
    await indexPage.goto();
  });

  test('should display first comic data in edit form', async ({ indexPage, editComicPage }) => {
    const firstEditLink = indexPage.page.locator('a:has-text("Edit")').first();
    const href = await firstEditLink.getAttribute('href');
    if (href) {
      await indexPage.page.goto(href);
      await editComicPage.verifyPageLoaded();
      const titleValue = await editComicPage.getTitleValue();
      expect(titleValue).toBeTruthy();
    }
  });

  test('should update comic field and submit', async ({ indexPage, editComicPage }) => {
    const firstEditLink = indexPage.page.locator('a:has-text("Edit")').first();
    const href = await firstEditLink.getAttribute('href');
    if (href) {
      await indexPage.page.goto(href);
      await editComicPage.verifyPageLoaded();
      const updatedTitle = 'Updated Comic - ' + Date.now();
      await editComicPage.updateComicField('title', updatedTitle);
      await editComicPage.submitForm();
      await editComicPage.page.waitForURL('/');
    }
  });

  test('should navigate back when cancel is clicked', async ({ indexPage, editComicPage }) => {
    const firstEditLink = indexPage.page.locator('a:has-text("Edit")').first();
    const href = await firstEditLink.getAttribute('href');
    if (href) {
      await indexPage.page.goto(href);
      await editComicPage.verifyPageLoaded();
      await editComicPage.cancel();
      await editComicPage.page.waitForURL('/');
    }
  });
});
