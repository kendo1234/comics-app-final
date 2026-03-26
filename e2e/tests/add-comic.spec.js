import { test, expect } from '../fixtures/test.js';

test.describe('Comics App - Add Comic', () => {
  test.beforeEach(async ({ indexPage }) => {
    await indexPage.goto();
  });

  test.afterEach(async ({ indexPage }) => {
    await indexPage.cleanupTestComics();
  });

  test('should navigate to add comic page', async ({ indexPage, addComicPage }) => {
    await indexPage.clickAddComicButton();
    await addComicPage.verifyPageLoaded();
    expect(addComicPage.page.url()).toContain('/add');
  });

  test('should fill and submit the add comic form', async ({ addComicPage }) => {
    await addComicPage.goto();
    await addComicPage.verifyPageLoaded();
    const testComic = {
      title: 'Test Comic ' + Date.now(),
      writer: 'Test Writer',
      artist: 'Test Artist',
      volume: '1',
    };
    await addComicPage.fillComicForm(testComic);
    await addComicPage.submitForm();
    await addComicPage.page.waitForURL('/');
  });

  test('should display error when submitting empty form', async ({ addComicPage }) => {
    await addComicPage.goto();
    await addComicPage.verifyPageLoaded();
    await addComicPage.submitForm();
    expect(addComicPage.page.url()).toContain('/add');
  });

  test('should cancel and return to home page', async ({ addComicPage }) => {
    await addComicPage.goto();
    await addComicPage.verifyPageLoaded();
    await addComicPage.cancel();
    await addComicPage.page.waitForURL('/');
  });
});
