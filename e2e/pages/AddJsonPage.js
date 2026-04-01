export class AddJsonPage {
    constructor(page) {
        this.page = page;
        this.pageTitle = page.locator('h1');
    }

    async goto() {
        await this.page.goto('/add-json');
    }

    async verifyPageLoaded() {
        await this.pageTitle.waitFor({ state: 'visible' });
    }   

}