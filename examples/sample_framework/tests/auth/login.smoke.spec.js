const { test } = require('../../testFixtures/base.fixture');
const { LoginPage } = require('../../pageObjects/LoginPage');

test('manual smoke login', async ({ app }) => {
  const loginPage = new LoginPage(app.page);
  await loginPage.open(process.env.BASE_URL);
  await loginPage.enterUsername('standard_user');
  await loginPage.enterPassword('secret_sauce');
  await loginPage.clickLoginButton();
  await loginPage.verifyProductsTitle('Products');
});
