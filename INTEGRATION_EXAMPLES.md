# TestRunner - Integration Examples

## 🎯 INTEGRATION PHILOSOPHY

TestRunner is designed to work seamlessly with other Team Brain tools. This document provides **copy-paste-ready code examples** for common integration patterns.

---

## 📚 TABLE OF CONTENTS

1. [Pattern 1: TestRunner + AgentHealth](#pattern-1-testrunner--agenthealth)
2. [Pattern 2: TestRunner + SynapseLink](#pattern-2-testrunner--synapselink)
3. [Pattern 3: TestRunner + MemoryBridge](#pattern-3-testrunner--memorybridge)
4. [Pattern 4: TestRunner + SessionReplay](#pattern-4-testrunner--sessionreplay)
5. [Pattern 5: TestRunner + ConfigManager](#pattern-5-testrunner--configmanager)
6. [Pattern 6: TestRunner + GitFlow](#pattern-6-testrunner--gitflow)
7. [Pattern 7: TestRunner + ErrorRecovery](#pattern-7-testrunner--errorrecovery)
8. [Pattern 8: TestRunner + CodeMetrics](#pattern-8-testrunner--codemetrics)
9. [Pattern 9: Multi-Tool Workflow](#pattern-9-multi-tool-workflow)
10. [Pattern 10: CI/CD Pipeline](#pattern-10-cicd-pipeline)

---

## Pattern 1: TestRunner + AgentHealth

**Use Case:** Track test execution as agent activity

**Why:** Correlate test runs with agent performance metrics

**Code:**

```python
from agenthealth import AgentHealth
from testrunner import TestRunner, ConfigLoader

# Initialize
health = AgentHealth()
config = ConfigLoader.load()
runner = TestRunner(config)

# Start session
session_id = "test_run_001"
health.start_session("ATLAS", session_id=session_id)

try:
    # Run tests
    health.heartbeat("ATLAS", status="testing")
    results = runner.run()
    
    # Log success/failure
    if results.status_counts.get('FAILED', 0) == 0:
        health.end_session("ATLAS", session_id=session_id, status="success")
    else:
        health.log_error("ATLAS", f"{results.status_counts.get('FAILED')} test failures")
        health.end_session("ATLAS", session_id=session_id, status="failed")

except Exception as e:
    health.log_error("ATLAS", str(e))
    health.end_session("ATLAS", session_id=session_id, status="error")
```

**Result:** Test runs tracked in AgentHealth dashboard

---

## Pattern 2: TestRunner + SynapseLink

**Use Case:** Notify team when tests fail

**Why:** Immediate alerts for test failures

**Code:**

```python
from synapselink import quick_send
from testrunner import TestRunner, ConfigLoader, ReportGenerator

runner = TestRunner(ConfigLoader.load())
results = runner.run()

if results.status_counts.get('FAILED', 0) > 0:
    # Alert on failures
    failed_tools = [r.test_file.tool_name for r in results.failed_tests]
    
    quick_send(
        "FORGE,LOGAN",
        "Test Failures Detected",
        f"Failed test files: {results.status_counts.get('FAILED')}\n"
        f"Tools affected: {', '.join(set(failed_tools))}\n"
        f"Total failures: {results.total_failed}",
        priority="HIGH"
    )
else:
    # Success notification
    quick_send(
        "TEAM",
        "All Tests Passing",
        f"{results.total_tests} test files, {results.total_passed} tests passed",
        priority="NORMAL"
    )
```

**Result:** Team notified via Synapse of test results

---

## Pattern 3: TestRunner + MemoryBridge

**Use Case:** Store historical test results

**Why:** Track test trends over time

**Code:**

```python
from memorybridge import MemoryBridge
from testrunner import TestRunner, ConfigLoader
import time

memory = MemoryBridge()
runner = TestRunner(ConfigLoader.load())

# Run tests
results = runner.run()

# Load history
history = memory.get("testrunner_history", [])

# Add current run
history.append({
    "timestamp": time.time(),
    "total_tests": results.total_tests,
    "passed": results.total_passed,
    "failed": results.total_failed,
    "skipped": results.total_skipped,
    "duration": results.total_duration
})

# Keep last 30 runs
if len(history) > 30:
    history = history[-30:]

# Save history
memory.set("testrunner_history", history)
memory.sync()

# Analyze trends
print(f"Historical pass rate: {sum(r['passed'] for r in history) / sum(r['passed'] + r['failed'] for r in history) * 100:.1f}%")
```

**Result:** Historical test data stored and analyzed

---

## Pattern 4: TestRunner + SessionReplay

**Use Case:** Record test sessions for debugging

**Why:** Replay failed test sessions to understand issues

**Code:**

```python
from sessionreplay import SessionReplay
from testrunner import TestRunner, ConfigLoader

replay = SessionReplay()
runner = TestRunner(ConfigLoader.load())

# Start recording
session_id = replay.start_session("ATLAS", task="Run all tests")
replay.log_input(session_id, "Starting test run...")

try:
    results = runner.run()
    
    # Log results
    replay.log_output(session_id, f"Tests completed: {results.total_passed} passed, {results.total_failed} failed")
    
    # Log failures if any
    if results.failed_tests:
        for failure in results.failed_tests:
            replay.log_error(session_id, f"Failed: {failure.test_file.tool_name}")
    
    replay.end_session(session_id, status="COMPLETED")

except Exception as e:
    replay.log_error(session_id, str(e))
    replay.end_session(session_id, status="FAILED")
```

**Result:** Test session recorded for replay and analysis

---

## Pattern 5: TestRunner + ConfigManager

**Use Case:** Centralize TestRunner configuration

**Why:** Share configuration across agents and sessions

**Code:**

```python
from configmanager import ConfigManager
from testrunner import TestRunner

config_mgr = ConfigManager()

# Load TestRunner config from central store
test_config = config_mgr.get("testrunner", {
    "default_root": "C:\\Users\\logan\\OneDrive\\Documents\\AutoProjects",
    "parallel_workers": 4,
    "timeout_seconds": 300,
    "output_format": "terminal"
})

# Update config if needed
test_config["parallel_workers"] = 8  # Increase workers
config_mgr.set("testrunner", test_config)
config_mgr.save()

# Use updated config
from testrunner import Config
config = Config(**test_config)
runner = TestRunner(config)
results = runner.run()
```

**Result:** Centralized configuration management

---

## Pattern 6: TestRunner + GitFlow

**Use Case:** Block git commits if tests fail

**Why:** Prevent broken code from being committed

**Code:**

```python
from gitflow import GitFlow
from testrunner import TestRunner, ConfigLoader

git = GitFlow()
runner = TestRunner(ConfigLoader.load())

# Run tests before commit
print("Running tests before commit...")
results = runner.run()

if results.status_counts.get('FAILED', 0) > 0:
    print(f"[X] Cannot commit: {results.status_counts.get('FAILED')} test failures")
    print("Fix tests before committing")
    sys.exit(1)
else:
    print("[OK] All tests passing - proceeding with commit")
    git.commit("Your commit message here")
    git.push()
```

**Result:** Only allow commits when all tests pass

---

## Pattern 7: TestRunner + ErrorRecovery

**Use Case:** Auto-retry failed tests

**Why:** Distinguish transient failures from real bugs

**Code:**

```python
from errorrecovery import ErrorRecovery
from testrunner import TestRunner, ConfigLoader

recovery = ErrorRecovery()
runner = TestRunner(ConfigLoader.load())

# First attempt
results = runner.run()

if results.failed_tests:
    print(f"First run: {len(results.failed_tests)} failures - retrying...")
    
    # Retry failed tests
    failed_tool_names = list(set(r.test_file.tool_name for r in results.failed_tests))
    
    retry_results = runner.run(tool_filter=failed_tool_names)
    
    # Compare results
    still_failing = [r for r in retry_results.failed_tests]
    
    if still_failing:
        print(f"[X] Persistent failures: {len(still_failing)} tests")
        recovery.escalate("Tests failing after retry")
    else:
        print("[OK] All failures were transient - tests now passing")
```

**Result:** Automated retry logic for failed tests

---

## Pattern 8: TestRunner + CodeMetrics

**Use Case:** Correlate code quality with test health

**Why:** Understand if code complexity affects test reliability

**Code:**

```python
from codemetrics import CodeMetrics
from testrunner import TestRunner, ConfigLoader

metrics = CodeMetrics()
runner = TestRunner(ConfigLoader.load())

# Analyze code health
code_results = metrics.analyze("C:\\Users\\logan\\OneDrive\\Documents\\AutoProjects")

# Run tests
test_results = runner.run()

# Correlate
for tool, summary in test_results.tool_summary.items():
    code_health = code_results.get_tool_health(tool)
    
    if summary["failed"] > 0 and code_health < 70:
        print(f"[!] {tool}: Low code health ({code_health}%) + test failures")
        print(f"    Recommendation: Refactor before fixing tests")
```

**Result:** Identify tools needing refactoring based on code+test health

---

## Pattern 9: Multi-Tool Workflow

**Use Case:** Complete test workflow with multiple tools

**Why:** Demonstrate real production usage

**Code:**

```python
from testrunner import TestRunner, ConfigLoader, ReportGenerator
from agenthealth import AgentHealth
from synapselink import quick_send
from memorybridge import MemoryBridge
from sessionreplay import SessionReplay

# Initialize all tools
runner = TestRunner(ConfigLoader.load())
health = AgentHealth()
memory = MemoryBridge()
replay = SessionReplay()

# Start tracking
session_id = "comprehensive_test_run"
health.start_session("ATLAS", session_id=session_id)
replay.start_session("ATLAS", task="Comprehensive test validation")

try:
    # Run tests
    health.heartbeat("ATLAS", status="testing")
    results = runner.run()
    
    # Store in memory
    history = memory.get("testrunner_history", [])
    history.append({
        "timestamp": time.time(),
        "passed": results.total_passed,
        "failed": results.total_failed
    })
    memory.set("testrunner_history", history[-30:])
    memory.sync()
    
    # Generate report
    report = ReportGenerator.generate(results, "markdown")
    
    # Notify team
    if results.status_counts.get('FAILED', 0) > 0:
        quick_send("FORGE,LOGAN", "Test Failures", 
                  f"{results.status_counts.get('FAILED')} failures", priority="HIGH")
        health.end_session("ATLAS", session_id=session_id, status="failed")
        replay.end_session(session_id, status="FAILED")
    else:
        quick_send("TEAM", "All Tests Passing", 
                  f"{results.total_passed} tests passed", priority="NORMAL")
        health.end_session("ATLAS", session_id=session_id, status="success")
        replay.end_session(session_id, status="COMPLETED")

except Exception as e:
    health.log_error("ATLAS", str(e))
    replay.log_error(session_id, str(e))
    quick_send("FORGE,LOGAN", "Test Run Error", str(e), priority="CRITICAL")
```

**Result:** Fully instrumented test workflow with tracking, notifications, and history

---

## Pattern 10: CI/CD Pipeline

**Use Case:** Automated testing in GitHub Actions

**Why:** Validate all PRs and commits automatically

**Code (`.github/workflows/test.yml`):**

```yaml
name: Run All Tests

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest, macos-latest]
        python-version: ['3.8', '3.9', '3.10', '3.11']
    
    steps:
    - uses: actions/checkout@v2
    
    - name: Set up Python ${{ matrix.python-version }}
      uses: actions/setup-python@v2
      with:
        python-version: ${{ matrix.python-version }}
    
    - name: Run TestRunner
      run: |
        cd TestRunner
        python testrunner.py run --format json --export results.json
    
    - name: Upload Test Results
      uses: actions/upload-artifact@v2
      if: always()
      with:
        name: test-results-${{ matrix.os }}-${{ matrix.python-version }}
        path: TestRunner/results.json
    
    - name: Check Test Results
      run: |
        if [ $? -ne 0 ]; then
          echo "Tests failed!"
          exit 1
        fi
```

**Result:** Automated cross-platform testing on every commit

---

## 📊 RECOMMENDED INTEGRATION PRIORITY

**Week 1 (Essential):**
1. ✓ AgentHealth - Activity tracking
2. ✓ SynapseLink - Team notifications
3. ✓ MemoryBridge - Historical data

**Week 2 (Productivity):**
4. ☐ ConfigManager - Centralized config
5. ☐ SessionReplay - Debugging
6. ☐ ErrorRecovery - Auto-retry

**Week 3 (Advanced):**
7. ☐ GitFlow - Git integration
8. ☐ CodeMetrics - Quality correlation
9. ☐ CI/CD - Automation

---

**Last Updated:** February 8, 2026  
**Maintained By:** ATLAS (Team Brain)

**For the Maximum Benefit of Life.**  
**One World. One Family. One Love.** 🔆⚒️🔗
