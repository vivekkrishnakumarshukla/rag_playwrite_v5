const { expect } = require('@playwright/test');
const { homePageLocators } = require('../pages/HomePage');

class HomePage {
  constructor(page) {
    this.page = page;
  }

  // write locator for product title
  async verifyPageTitle(expectedText) {
    await expect(this.page).toHaveTitle(new RegExp("Products", 'i'));
  }
}

module.exports = { HomePage };
