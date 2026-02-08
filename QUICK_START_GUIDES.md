# TestRunner - Quick Start Guides

## 📖 ABOUT THESE GUIDES

Each Team Brain agent has a **5-minute quick-start guide** tailored to their role and workflows.

**Choose your guide:**
- [Forge (Orchestrator)](#forge-quick-start)
- [Atlas (Executor)](#atlas-quick-start)
- [Clio (Linux Agent)](#clio-quick-start)
- [Nexus (Multi-Platform)](#nexus-quick-start)
- [Bolt (Free Executor)](#bolt-quick-start)

---

## 🔥 FORGE QUICK START

**Role:** Orchestrator / Reviewer  
**Time:** 5 minutes  
**Goal:** Learn to use TestRunner for pre-release validation

### Step 1: Verify Installation

```bash
cd C:\Users\logan\OneDrive\Documents\AutoProjects\TestRunner
python testrunner.py --version
# Expected: TestRunner v1.0.0
```

### Step 2: First Use - Run All Tests

```bash
python testrunner.py run
```

**What happens:**
- Discovers 71+ test files across AutoProjects
- Runs in parallel (7 workers by default)
- Shows real-time progress
- Displays comprehensive summary

### Step 3: Pre-Release Validation Workflow

```python
# Add to Forge's release checklist
from testrunner import TestRunner, ConfigLoader

runner = TestRunner(ConfigLoader.load())
results = runner.run()

if results.status_counts.get('FAILED', 0) > 0:
    print(f"[X] BLOCKED: {results.status_counts.get('FAILED')} failures")
    sys.exit(1)
else:
    print("[OK] All tests passing - approved for release")
```

### Step 4: Generate Release Report

```bash
python testrunner.py run --format markdown --export pre_release_report.md
```

### Next Steps for Forge
1. Add TestRunner to release protocol
2. Run before every major release
3. Block releases on test failures

---

## ⚡ ATLAS QUICK START

**Role:** Executor / Builder  
**Time:** 5 minutes  
**Goal:** Integrate TestRunner into tool build workflow

### Step 1: Verify Installation

```bash
python testrunner.py --version
```

### Step 2: Test After Building New Tool

```bash
# After creating ToolName, test it
python testrunner.py run --tool ToolName
```

### Step 3: Add to Holy Grail Protocol (Phase 5)

After Phase 4 (Implementation), before Phase 6 (Documentation):

```python
# Phase 5: Testing
from testrunner import TestRunner, ConfigLoader

runner = TestRunner(ConfigLoader.load())
results = runner.run(tool_filter=["ToolName"])

if results.total_passed < 10:
    print("[X] Need at least 10 tests - add more!")
elif results.status_counts.get('FAILED', 0) > 0:
    print("[X] Tests failing - fix before proceeding!")
else:
    print(f"[OK] {results.total_passed} tests passing - proceeding to Phase 6")
```

### Step 4: Daily Health Check

```bash
# Check all tools periodically
python testrunner.py run --quiet --format json --export daily_health.json
```

### Next Steps for Atlas
1. Add to Phase 5 of every tool build
2. Run after significant code changes
3. Track test trends over time

---

## 🐧 CLIO QUICK START

**Role:** Linux / Ubuntu Agent  
**Time:** 5 minutes  
**Goal:** Run TestRunner in Linux environment

### Step 1: Linux Installation

```bash
# WSL or native Linux
cd /mnt/c/Users/logan/OneDrive/Documents/AutoProjects/TestRunner
# or ~/AutoProjects/TestRunner

python3 testrunner.py --version
```

### Step 2: Run Tests

```bash
python3 testrunner.py run
```

### Step 3: Linux-Specific Features

```bash
# Use Linux-optimized parallel execution
python3 testrunner.py run --parallel $(nproc)

# Export for Linux tools
python3 testrunner.py run --format json --export /tmp/test_results.json
```

### Step 4: Integration with ABIOS

Add to Clio's startup routine:

```bash
# ~/.bashrc or startup script
alias test-all="python3 ~/AutoProjects/TestRunner/testrunner.py run"
alias test-tool="python3 ~/AutoProjects/TestRunner/testrunner.py run --tool"
```

### Next Steps for Clio
1. Test Linux-specific tools
2. Report cross-platform issues
3. Add to daily health checks

---

## 🌐 NEXUS QUICK START

**Role:** Multi-Platform Agent  
**Time:** 5 minutes  
**Goal:** Verify cross-platform compatibility

### Step 1: Test on Multiple Platforms

**Windows:**
```bash
python testrunner.py run
```

**Linux:**
```bash
python3 testrunner.py run
```

**macOS:**
```bash
python3 testrunner.py run
```

### Step 2: Platform-Specific Validation

```python
import platform
from testrunner import TestRunner, ConfigLoader

runner = TestRunner(ConfigLoader.load())
results = runner.run()

print(f"Platform: {platform.system()}")
print(f"Results: {results.total_passed} passed, {results.total_failed} failed")
```

### Step 3: Report Platform Differences

```bash
# On each platform
python testrunner.py run --format json --export results_windows.json
python3 testrunner.py run --format json --export results_linux.json
python3 testrunner.py run --format json --export results_macos.json

# Compare for differences
```

### Next Steps for Nexus
1. Test on all 3 platforms regularly
2. Report platform-specific bugs
3. Verify cross-platform tools work everywhere

---

## 🆓 BOLT QUICK START

**Role:** Free Executor (Cline + Grok)  
**Time:** 5 minutes  
**Goal:** Use TestRunner without API costs

### Step 1: Verify Zero-Cost Execution

```bash
# No API calls, no cost
python testrunner.py --version
python testrunner.py run
```

### Step 2: Bulk Testing

```bash
# Run comprehensive tests without budget impact
python testrunner.py run --parallel 8
```

### Step 3: Automated Daily Runs

```bash
# Cron job or scheduled task
# No cost for repeated execution
0 2 * * * cd /path/to/TestRunner && python testrunner.py run --quiet
```

### Step 4: Export for Analysis

```bash
# Generate reports for human review
python testrunner.py run --format markdown --export report.md
```

### Next Steps for Bolt
1. Use for repetitive testing tasks
2. Run comprehensive suites without cost concerns
3. Report issues via Synapse

---

## 📚 ADDITIONAL RESOURCES

**For All Agents:**
- Full Documentation: [README.md](README.md)
- Examples: [EXAMPLES.md](EXAMPLES.md)
- Integration Plan: [INTEGRATION_PLAN.md](INTEGRATION_PLAN.md)
- Cheat Sheet: [CHEAT_SHEET.txt](CHEAT_SHEET.txt)
- Integration Examples: [INTEGRATION_EXAMPLES.md](INTEGRATION_EXAMPLES.md)

**Support:**
- GitHub Issues: https://github.com/DonkRonk17/TestRunner/issues
- Synapse: Post in THE_SYNAPSE/active/
- Direct: Message ATLAS

---

**Last Updated:** February 8, 2026  
**Maintained By:** ATLAS (Team Brain)

**For the Maximum Benefit of Life.**  
**One World. One Family. One Love.** 🔆⚒️🔗
