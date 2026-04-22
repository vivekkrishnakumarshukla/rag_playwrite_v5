const { expect } = require('@playwright/test');
const { swagLabsPageLocators } = require('../pages/SwagLabsPage');

class SwagLabsPage {
  constructor(page) {
    this.page = page;
  }
}

module.exports = { SwagLabsPage };
