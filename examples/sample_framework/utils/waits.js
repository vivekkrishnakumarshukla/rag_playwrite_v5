async function waitForNetworkIdle(page) {
  await page.waitForLoadState('networkidle');
}

module.exports = { waitForNetworkIdle };
