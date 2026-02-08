# TestRunner - Usage Examples

Quick navigation:
- [Example 1: Basic Usage](#example-1-basic-usage)
- [Example 2: Run Specific Tool](#example-2-run-specific-tool)
- [Example 3: Parallel Execution](#example-3-parallel-execution)
- [Example 4: Export to JSON](#example-4-export-to-json)
- [Example 5: Filter Multiple Tools](#example-5-filter-multiple-tools)
- [Example 6: Adjust Timeout](#example-6-adjust-timeout)
- [Example 7: CI/CD Integration](#example-7-cicd-integration)
- [Example 8: Quiet Mode](#example-8-quiet-mode)
- [Example 9: Configuration File](#example-9-configuration-file)
- [Example 10: Python API Usage](#example-10-python-api-usage)

---

## Example 1: Basic Usage

**Scenario:** First time using TestRunner

**Steps:**
```bash
# Check version
python testrunner.py --version

# Run all tests with defaults
python testrunner.py run
```

**Expected Output:**
```
Discovering tests...
Found 71 test files
Running with 7 workers...

[1/71] [OK] AgentHealth/test_agenthealth.py (1.23s)
[2/71] [OK] ConfigManager/test_configmanager.py (0.85s)
...
[71/71] [OK] VideoAnalysis/test_videoanalysis.py (2.14s)

======================================================================
TEST RUNNER RESULTS
======================================================================
Total Test Files: 71
  [OK] Passed: 71
Total Individual Tests:
  [OK] Passed: 1,259
Total Duration: 45.67s
======================================================================
```

**What You Learned:**
- How to verify installation
- Basic command syntax
- Default parallel execution behavior

---

## Example 2: Run Specific Tool

**Scenario:** Only test ConfigManager

**Steps:**
```bash
python testrunner.py run --tool ConfigManager
```

**Expected Output:**
```
Discovering tests...
Found 1 test files
Running with 7 workers...

[1/1] [OK] ConfigManager/test_configmanager.py (0.85s)

======================================================================
TEST RUNNER RESULTS
======================================================================
Total Test Files: 1
  [OK] Passed: 1
Total Individual Tests:
  [OK] Passed: 40
Total Duration: 0.85s
======================================================================
```

**What You Learned:**
- How to filter tests by tool name
- Faster iteration when debugging one tool

---

## Example 3: Parallel Execution

**Scenario:** Control number of parallel workers

**Steps:**
```bash
# Serial execution (one at a time)
python testrunner.py run --parallel 1

# 4 parallel workers
python testrunner.py run --parallel 4

# Maximum parallel (all CPUs)
python testrunner.py run --parallel 16
```

**Comparison:**
```
Workers=1: 120.5s total (serial)
Workers=4: 32.8s total (4x speedup)
Workers=8: 18.2s total (6.6x speedup)
```

**What You Learned:**
- Parallel execution significantly reduces runtime
- Diminishing returns beyond CPU count
- Serial mode useful for debugging

---

## Example 4: Export to JSON

**Scenario:** Export results for automation

**Steps:**
```bash
python testrunner.py run --format json --export results.json
```

**Output File (results.json):**
```json
{
  "total_tests": 71,
  "total_passed": 1259,
  "total_failed": 0,
  "total_duration": 45.67,
  "status_counts": {
    "PASSED": 71
  },
  "tool_summary": {
    "AgentHealth": {
      "passed": 45,
      "failed": 0,
      "duration": 2.14
    },
    "ConfigManager": {
      "passed": 40,
      "failed": 0,
      "duration": 0.85
    }
  }
}
```

**What You Learned:**
- How to export machine-readable results
- JSON structure for programmatic processing

---

## Example 5: Filter Multiple Tools

**Scenario:** Test several related tools

**Steps:**
```bash
python testrunner.py run --tool AgentHealth ConfigManager TokenTracker
```

**Expected Output:**
```
Discovering tests...
Found 3 test files
Running with 7 workers...

[1/3] [OK] AgentHealth/test_agenthealth.py (2.14s)
[2/3] [OK] ConfigManager/test_configmanager.py (0.85s)
[3/3] [OK] TokenTracker/test_tokentracker.py (1.42s)

======================================================================
TEST RUNNER RESULTS
======================================================================
Total Test Files: 3
  [OK] Passed: 3
Total Individual Tests:
  [OK] Passed: 137
Total Duration: 4.41s
======================================================================
```

**What You Learned:**
- Multiple tool names can be specified
- Useful for testing related components together

---

## Example 6: Adjust Timeout

**Scenario:** Some tests are slow, need longer timeout

**Steps:**
```bash
# Increase timeout to 10 minutes
python testrunner.py run --timeout 600
```

**Expected Output:**
```
[1/71] [OK] SlowTool/test_slowtool.py (485.32s)
                                         ↑
                             (Would have timed out at 300s)
```

**What You Learned:**
- Default timeout is 300s (5 minutes)
- Can be increased for slow tests
- Prevents hanging tests from blocking forever

---

## Example 7: CI/CD Integration

**Scenario:** Run tests in GitHub Actions

**Steps:**

Create `.github/workflows/test.yml`:

```yaml
name: Test All Tools

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v2
    
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: '3.9'
    
    - name: Run TestRunner
      run: |
        cd TestRunner
        python testrunner.py run --format json --export results.json
    
    - name: Upload results
      uses: actions/upload-artifact@v2
      if: always()
      with:
        name: test-results
        path: TestRunner/results.json
```

**What You Learned:**
- TestRunner works in CI/CD pipelines
- Exit code indicates pass/fail for automation
- Results can be archived as artifacts

---

## Example 8: Quiet Mode

**Scenario:** Only show final results, not progress

**Steps:**
```bash
python testrunner.py run --quiet
```

**Expected Output:**
```
======================================================================
TEST RUNNER RESULTS
======================================================================
Total Test Files: 71
  [OK] Passed: 71
Total Individual Tests:
  [OK] Passed: 1,259
Total Duration: 45.67s
======================================================================
```

(No per-test progress output)

**What You Learned:**
- Quiet mode suppresses progress
- Useful for scripts/automation
- Final summary still shown

---

## Example 9: Configuration File

**Scenario:** Set permanent preferences

**Steps:**

Create `~/.testrunnerrc`:

```json
{
  "parallel_workers": 4,
  "timeout_seconds": 600,
  "output_format": "json",
  "export_path": "./test_results"
}
```

Then run:

```bash
# Uses config file settings automatically
python testrunner.py run
```

**What You Learned:**
- Config file avoids repeating CLI flags
- CLI args override config settings
- Stored in home directory for global effect

---

## Example 10: Python API Usage

**Scenario:** Use TestRunner in your own Python scripts

**Steps:**

```python
from testrunner import TestRunner, ConfigLoader, ReportGenerator

# Load configuration
config = ConfigLoader.load()

# Create runner
runner = TestRunner(config)

# Run tests
results = runner.run(tool_filter=["ConfigManager"], verbose=True)

# Generate custom report
if results.status_counts.get('FAILED', 0) > 0:
    print("FAILURES DETECTED!")
    for failure in results.failed_tests:
        print(f"  - {failure.test_file.tool_name}: {failure.failed_count} failures")

# Export
report = ReportGenerator.generate(results, "markdown")
with open("custom_report.md", "w") as f:
    f.write(report)
```

**What You Learned:**
- TestRunner can be imported and used as a library
- Full programmatic control over test execution
- Custom report generation and processing

---

## Additional Resources

- **[README.md](README.md)** - Full documentation
- **[CHEAT_SHEET.txt](CHEAT_SHEET.txt)** - Quick command reference
- **[INTEGRATION_PLAN.md](INTEGRATION_PLAN.md)** - Integration with other tools
- **[GitHub](https://github.com/DonkRonk17/TestRunner)** - Source code and issues
