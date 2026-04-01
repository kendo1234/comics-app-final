import { test as base, expect } from '@playwright/test';
import { IndexPage } from '../pages/IndexPage.js';
import { AddComicPage } from '../pages/AddComicPage.js';
import { AddJsonPage } from '../pages/AddJsonPage.js';
import { EditComicPage } from '../pages/EditComicPage.js';

export const test = base.extend({
  indexPage: async ({ page }, use) => {
    const indexPage = new IndexPage(page);
    await use(indexPage);
  },

  addComicPage: async ({ page }, use) => {
    const addComicPage = new AddComicPage(page);
    await use(addComicPage);
  },

  editComicPage: async ({ page }, use) => {
    const editComicPage = new EditComicPage(page);
    await use(editComicPage);
  },

  addJsonPage: async ({ page }, use) => {
    const addJsonPage = new AddJsonPage(page);
    await use(addJsonPage);
  },
});

export { expect };
