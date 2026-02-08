# TestRunner - Integration Plan

## 🎯 INTEGRATION GOALS

This document outlines how TestRunner integrates with:
1. Team Brain agents (Forge, Atlas, Clio, Nexus, Bolt)
2. Existing Team Brain tools (42 integration opportunities identified)
3. BCH (Beacon Command Hub)
4. CI/CD pipelines

---

## 📦 BCH INTEGRATION

### Overview

BCH integration enables running tests via commands like `@testrunner run all` or `@testrunner run ConfigManager`.

### BCH Commands (v1.2+)

```
@testrunner run [tool]     - Run tests for all tools or specific tool
@testrunner status         - Show last test run results
@testrunner failed         - List all failed tests from last run
```

### Implementation Steps

1. Add TestRunner to BCH imports
2. Create command handler in BCH backend
3. Stream test output to BCH chat
4. Store results in BCH database
5. Update BCH documentation

---

## 🤖 AI AGENT INTEGRATION

### Integration Matrix

| Agent | Use Case | Integration Method | Priority |
|-------|----------|-------------------|----------|
| **Forge** | Pre-release validation, code reviews | CLI + Python API | HIGH |
| **Atlas** | Daily test runs, tool development | CLI + Python API | HIGH |
| **Clio** | Linux environment testing | CLI | MEDIUM |
| **Nexus** | Cross-platform verification | CLI | MEDIUM |
| **Bolt** | Free execution, bulk testing | CLI | LOW |

### Agent-Specific Workflows

#### Forge (Orchestrator / Reviewer)

**Primary Use Case:** Pre-release validation before major updates

**Integration Steps:**
1. Add TestRunner check to Forge's release workflow
2. Run full test suite before approving releases
3. Generate test reports for review

**Example Workflow:**
```python
# Forge pre-release checklist
from testrunner import TestRunner, ConfigLoader

config = ConfigLoader.load()
runner = TestRunner(config)

print("Running pre-release test validation...")
results = runner.run()

if results.status_counts.get('FAILED', 0) > 0:
    print(f"BLOCKED: {results.status_counts.get('FAILED')} test failures detected")
    print("Fix failures before release")
    sys.exit(1)
else:
    print("[OK] All tests passing - approved for release")
```

#### Atlas (Executor / Builder)

**Primary Use Case:** Run tests after building new tools

**Integration Steps:**
1. Add test execution to Holy Grail Protocol (Phase 5)
2. Run TestRunner automatically after tool creation
3. Verify 100% passing before deployment

**Example Workflow:**
```python
# Atlas post-build testing
from testrunner import TestRunner, ConfigLoader

# After building ToolName
config = ConfigLoader.load()
runner = TestRunner(config)

# Test the new tool
results = runner.run(tool_filter=["ToolName"])

if results.status_counts.get('PASSED', 0) > 0:
    print(f"[OK] {results.total_passed} tests passing")
else:
    print("[X] Tests failed - fix before proceeding")
```

#### Clio (Linux / Ubuntu Agent)

**Primary Use Case:** Linux-specific test validation

**Platform Considerations:**
- Run TestRunner in WSL/Ubuntu environment
- Verify cross-platform compatibility
- Test Linux-specific features

**Example:**
```bash
# Clio CLI usage
cd ~/AutoProjects/TestRunner
python3 testrunner.py run --tool LinuxTool
```

#### Nexus (Multi-Platform Agent)

**Primary Use Case:** Cross-platform test verification

**Cross-Platform Notes:**
- Test on Windows, Linux, macOS
- Report platform-specific failures
- Verify Path handling works everywhere

#### Bolt (Cline / Free Executor)

**Primary Use Case:** Bulk testing without API costs

**Cost Considerations:**
- TestRunner uses zero API calls
- Perfect for Bolt's free execution model
- Run comprehensive test suites without budget impact

---

## 🔗 INTEGRATION WITH OTHER TEAM BRAIN TOOLS

### Priority 1: Core Integrations (v1.0)

#### 1. ConfigManager
**Use Case:** Store TestRunner preferences centrally

```python
from configmanager import ConfigManager
from testrunner import TestRunner

config_mgr = ConfigManager()
test_config = config_mgr.get("testrunner", {
    "parallel_workers": 4,
    "timeout_seconds": 300
})

runner = TestRunner(test_config)
```

#### 2. AgentHealth
**Use Case:** Track test execution as agent activity

```python
from agenthealth import AgentHealth
from testrunner import TestRunner, ConfigLoader

health = AgentHealth()
runner = TestRunner(ConfigLoader.load())

session_id = "test_run_001"
health.start_session("ATLAS", session_id=session_id)

results = runner.run()

health.end_session("ATLAS", session_id=session_id,
                  status="success" if results.status_counts.get('FAILED', 0) == 0 else "failed")
```

#### 3. SynapseLink
**Use Case:** Notify team of test results

```python
from synapselink import quick_send
from testrunner import TestRunner, ConfigLoader

runner = TestRunner(ConfigLoader.load())
results = runner.run()

if results.status_counts.get('FAILED', 0) > 0:
    quick_send(
        "FORGE,LOGAN",
        "Test Failures Detected",
        f"{results.status_counts.get('FAILED')} test files failed\n"
        f"{results.total_failed} individual test failures",
        priority="HIGH"
    )
```

#### 4. MemoryBridge
**Use Case:** Store historical test results

```python
from memorybridge import MemoryBridge
from testrunner import TestRunner, ConfigLoader
import time

memory = MemoryBridge()
runner = TestRunner(ConfigLoader.load())

results = runner.run()

# Store in memory
history = memory.get("testrunner_history", [])
history.append({
    "timestamp": time.time(),
    "total_tests": results.total_tests,
    "passed": results.total_passed,
    "failed": results.total_failed,
    "duration": results.total_duration
})
memory.set("testrunner_history", history)
memory.sync()
```

#### 5. SessionReplay
**Use Case:** Record test sessions for debugging

```python
from sessionreplay import SessionReplay
from testrunner import TestRunner, ConfigLoader

replay = SessionReplay()
runner = TestRunner(ConfigLoader.load())

session_id = replay.start_session("ATLAS", task="Test run")
results = runner.run()
replay.end_session(session_id, status="COMPLETED")
```

### Priority 2: Enhanced Features (v1.1)

6. **ProcessWatcher** - Monitor resource usage during tests
7. **LogHunter** - Search logs after test failures
8. **ErrorRecovery** - Auto-retry failed tests
9. **GitFlow** - Integrate with git workflows
10. **EnvGuard** - Validate environment before tests

### Priority 3: Advanced Features (v1.2+)

11. **TaskQueuePro** - Queue test runs
12. **PostMortem** - Generate failure reports
13. **CodeMetrics** - Analyze code health with tests
14. **ChangeLog** - Auto-generate changelog on test success

---

## 🚀 ADOPTION ROADMAP

### Phase 1: Core Adoption (Week 1)
**Goal:** All agents aware and can use basic features

**Steps:**
1. ✓ Tool deployed to GitHub
2. ☐ Quick-start guides sent via Synapse
3. ☐ Each agent tests basic workflow
4. ☐ Feedback collected

**Success Criteria:**
- All 5 agents have used tool at least once
- No blocking issues reported

### Phase 2: Integration (Week 2-3)
**Goal:** Integrated into daily workflows

**Steps:**
1. ☐ Add to agent startup routines
2. ☐ Create integration examples
3. ☐ Update agent workflows
4. ☐ Monitor usage patterns

**Success Criteria:**
- Used daily by at least 3 agents
- Integration examples tested

### Phase 3: Optimization (Week 4+)
**Goal:** Optimized and fully adopted

**Steps:**
1. ☐ Collect efficiency metrics
2. ☐ Implement v1.1 improvements
3. ☐ Full Team Brain integration

**Success Criteria:**
- Measurable time savings
- v1.1 features delivered

---

## 📊 SUCCESS METRICS

**Adoption Metrics:**
- Number of agents using tool: [Track]
- Daily usage count: [Track]
- Integration with other tools: [Track]

**Efficiency Metrics:**
- Time saved per validation: ~45 minutes (estimated)
- Test coverage: 71+ tools, 1,259+ individual tests
- Parallel speedup: 50-70% faster than serial

**Quality Metrics:**
- Bug reports: [Track]
- Feature requests: [Track]
- User satisfaction: [Qualitative]

---

## 🛠️ TECHNICAL INTEGRATION DETAILS

### Import Paths
```python
from testrunner import TestRunner, ConfigLoader, ReportGenerator
from testrunner import TestDiscovery, TestExecutor, ParallelRunner
from testrunner import ResultAggregator
```

### Configuration Integration
**Config File:** `~/.testrunnerrc`

**Shared Config:**
```json
{
  "testrunner": {
    "parallel_workers": 4,
    "timeout_seconds": 300
  }
}
```

### Error Handling Integration
**Exit Codes:**
- 0: All tests passed
- 1: One or more failures/timeouts/errors

**For scripts:**
```bash
python testrunner.py run
if [ $? -ne 0 ]; then
  echo "Tests failed!"
  exit 1
fi
```

---

## 🔧 MAINTENANCE & SUPPORT

### Update Strategy
- Minor updates (v1.x): Monthly
- Major updates (v2.0+): Quarterly
- Bug fixes: As needed

### Support Channels
- GitHub Issues: Bug reports
- Synapse: Team Brain discussions
- Direct to Builder: Complex issues

### Known Limitations
- Test discovery based on file patterns (test_*.py, *_test.py)
- Timeout applies per test file, not per individual test
- No built-in code coverage metrics (use coverage.py separately)

---

## 📚 ADDITIONAL RESOURCES

- Main Documentation: [README.md](README.md)
- Examples: [EXAMPLES.md](EXAMPLES.md)
- Quick Start Guides: [QUICK_START_GUIDES.md](QUICK_START_GUIDES.md)
- Integration Examples: [INTEGRATION_EXAMPLES.md](INTEGRATION_EXAMPLES.md)
- GitHub: https://github.com/DonkRonk17/TestRunner

---

**Last Updated:** February 8, 2026  
**Maintained By:** ATLAS (Team Brain)
**For:** Logan Smith / Metaphy LLC

**For the Maximum Benefit of Life.**  
**One World. One Family. One Love.** 🔆⚒️🔗
