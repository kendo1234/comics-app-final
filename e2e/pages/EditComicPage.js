export class EditComicPage {
  constructor(page) {
    this.page = page;
    this.pageTitle = page.locator('h1');
    this.titleInput = page.locator('input[name="title"]');
    this.writerInput = page.locator('input[name="writer"]');
    this.artistInput = page.locator('input[name="artist"]');
    this.volumeInput = page.locator('input[name="volume"]');
    this.submitButton = page.locator('button:has-text("Update Comic")');
    this.cancelButton = page.locator('a:has-text("Cancel")');
    this.deleteButton = page.locator('button:has-text("Delete")');
    this.successMessage = page.locator('.alert-success');
    this.errorMessage = page.locator('.alert-danger');
  }

  async goto(comicId) {
    await this.page.goto(`/edit/${comicId}`);
  }

  async verifyPageLoaded() {
    await this.pageTitle.waitFor({ state: 'visible' });
  }

  async getTitleValue() {
    return await this.titleInput.inputValue();
  }

  async updateComicField(fieldName, value) {
    switch (fieldName) {
      case 'title':
        await this.titleInput.fill(value);
        break;
      case 'writer':
        await this.writerInput.fill(value);
        break;
      case 'artist':
        await this.artistInput.fill(value);
        break;
      case 'volume':
        await this.volumeInput.fill(value.toString());
        break;
      default:
        throw new Error(`Unknown field: ${fieldName}`);
    }
  }

  async submitForm() {
    await this.submitButton.click();
  }

  async hasSuccessMessage() {
    return await this.successMessage.isVisible();
  }

  async cancel() {
    await this.cancelButton.click();
  }

  async deleteComic() {
    await this.deleteButton.click();
    await this.page.on('dialog', dialog => {
      dialog.accept();
    });
  }
}
