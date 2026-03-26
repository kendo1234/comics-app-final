export class IndexPage {
  constructor(page) {
    this.page = page;
    this.pageTitle = page.locator('h1');
    this.comicRows = page.locator('table tbody tr');
    this.addComicButton = page.locator('a:has-text("Add New Comic")');
    this.searchInput = page.locator('input[placeholder*="Search"]');
    this.sortLinks = page.locator('th a');
  }

  async goto() {
    await this.page.goto('/');
  }

  async verifyPageLoaded() {
    await this.page.waitForLoadState('networkidle');
    await this.pageTitle.waitFor({ state: 'visible' });
  }

  async getPageTitle() {
    return await this.pageTitle.textContent();
  }

  async getComicCount() {
    return await this.comicRows.count();
  }

  async getVisibleComicTitles() {
    const titles = [];
    const rows = await this.comicRows.count();
    for (let i = 0; i < rows; i++) {
      const titleCell = this.comicRows.nth(i).locator('td').first();
      const title = await titleCell.textContent();
      titles.push(title?.trim() || '');
    }
    return titles;
  }

  async clickAddComicButton() {
    await this.addComicButton.click();
  }

  async searchForComic(searchTerm) {
    await this.searchInput.fill(searchTerm);
    await this.page.waitForLoadState('networkidle');
  }

  async editComicByTitle(comicTitle) {
    const row = this.comicRows.filter({ has: this.page.locator(`text=${comicTitle}`) });
    const editBtn = row.locator('a:has-text("Edit")');
    await editBtn.click();
  }

  async deleteComicByTitle(comicTitle) {
    const row = this.comicRows.filter({ has: this.page.locator(`text=${comicTitle}`) });
    const deleteBtn = row.locator('button:has-text("Delete")');
    await deleteBtn.click();
    await this.page.on('dialog', dialog => {
      dialog.accept();
    });
  }

  async hasComic(comicTitle) {
    const count = await this.page.locator(`text=${comicTitle}`).count();
    return count > 0;
  }

  async cleanupTestComics() {
    let deleted = 0;
    let attempts = 0;
    const maxAttempts = 100;

    while (attempts < maxAttempts && deleted < 50) {
      attempts++;
      
      try {
        await this.goto();
        await this.page.waitForLoadState('networkidle');
        await this.page.waitForTimeout(500);

        const rows = await this.comicRows.count();

        if (rows === 0) {
          break;
        }

        let foundTestComic = false;

        for (let i = 0; i < rows; i++) {
          const row = this.comicRows.nth(i);
          const titleCell = row.locator('td').first();
          const titleText = await titleCell.textContent();
          const title = titleText?.trim() || '';

          if (title.toLowerCase().includes('test')) {
            console.log(`  Found: "${title}"`);
            foundTestComic = true;
            
            await row.scrollIntoViewIfNeeded();
            await this.page.waitForLoadState('networkidle');
            await this.page.waitForTimeout(300);
            
            const deleteBtn = row.locator('button:has-text("Delete")');
            await deleteBtn.click({ force: true });

            try {
              const dialog = await this.page.waitForEvent('dialog', { timeout: 10000 });
              await dialog.accept();
            } catch (e) {
              //
            }

            await this.page.waitForLoadState('networkidle');
            await this.page.waitForTimeout(500);
            deleted++;
            break;
          }
        }

        if (!foundTestComic) {
          break;
        }
      } catch (e) {
        console.log(`Error in cleanup: ${e.message}`);
        break;
      }
    }

    return deleted;
  }
}
