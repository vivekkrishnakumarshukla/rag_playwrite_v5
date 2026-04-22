class CustomReporter {
  onBegin(config, suite) {
    console.log(`Starting suite with ${suite.allTests().length} tests`);
  }

  onTestEnd(test, result) {
    console.log(`${test.title}: ${result.status}`);
  }

  onEnd() {
    console.log('Execution completed');
  }
}

module.exports = CustomReporter;
