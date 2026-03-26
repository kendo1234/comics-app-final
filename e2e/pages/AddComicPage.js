export class AddComicPage {
  constructor(page) {
    this.page = page;
    this.pageTitle = page.locator('h1');
    this.titleInput = page.locator('input[name="title"]');
    this.writerInput = page.locator('input[name="writer"]');
    this.artistInput = page.locator('input[name="artist"]');
    this.volumeInput = page.locator('input[name="volume"]');
    this.submitButton = page.locator('button:has-text("Add Comic")');
    this.cancelButton = page.locator('a:has-text("Cancel")');
    this.successMessage = page.locator('.alert-success');
    this.errorMessage = page.locator('.alert-danger');
  }

  async goto() {
    await this.page.goto('/add');
  }

  async verifyPageLoaded() {
    await this.pageTitle.waitFor({ state: 'visible' });
  }

  async fillComicForm(comicData) {
    if (comicData.title) await this.titleInput.fill(comicData.title);
    if (comicData.writer) await this.writerInput.fill(comicData.writer);
    if (comicData.artist) await this.artistInput.fill(comicData.artist);
    if (comicData.volume) await this.volumeInput.fill(comicData.volume.toString());
  }

  async submitForm() {
    await this.submitButton.click();
  }

  async addComic(comicData) {
    await this.fillComicForm(comicData);
    await this.submitForm();
  }

  async hasSuccessMessage() {
    return await this.successMessage.isVisible();
  }

  async hasErrorMessage() {
    return await this.errorMessage.isVisible();
  }

  async getErrorMessage() {
    return await this.errorMessage.textContent();
  }

  async cancel() {
    await this.cancelButton.click();
  }
}
