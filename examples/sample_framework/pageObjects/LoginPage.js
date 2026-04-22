const { expect } = require('@playwright/test');
const { loginPageLocators } = require('../pages/LoginPage');
const { homePageLocators } = require('../pages/HomePage');

class LoginPage {
  constructor(page) {
    this.page = page;
  }

  async enterUsername(value) {
    await this.page.locator(loginPageLocators.usernameInput).fill(value);
  }

  async enterPassword(value) {
    await this.page.locator(loginPageLocators.passwordInput).fill(value);
  }

  
  async open(url) {
    await this.page.goto(url);
    await this.page.waitForLoadState('domcontentloaded');
  }

  async clickLoginButton() {
    await this.page.locator(loginPageLocators.loginButton).click();
  }

  async verifyProductsTitle(expectedText = 'Products') {
    await expect(this.page.locator(homePageLocators.productsTitle)).toHaveText(expectedText);
  }

  async clickNewButton() {
    await this.page.locator(loginPageLocators.loginButton).click();
  }
}

module.exports = { LoginPage };
