#!/usr/bin/env python3
"""
Comprehensive test suite for TestRunner.

Tests cover:
- Core functionality (discovery, execution, aggregation)
- Edge cases (empty results, failures, timeouts)
- Integration scenarios (parallel execution, formats)
- Error handling

Run: python test_testrunner.py
"""

import unittest
import sys
from pathlib import Path
import json
import tempfile
import shutil

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from testrunner import (
    TestFile, TestResult, AggregatedResults, Config,
    TestDiscovery, TestExecutor, ParallelRunner,
    ResultAggregator, ReportGenerator, ConfigLoader
)


# ═══════════════════════════════════════════════════════════════════
# CORE FUNCTIONALITY TESTS
# ═══════════════════════════════════════════════════════════════════

class TestTestDiscovery(unittest.TestCase):
    """Test TestDiscovery component."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create temp directory with test structure
        self.temp_dir = Path(tempfile.mkdtemp())
        
        # Create mock AutoProjects structure
        (self.temp_dir / "ToolA").mkdir()
        (self.temp_dir / "ToolA" / "test_toola.py").touch()
        (self.temp_dir / "ToolB").mkdir()
        (self.temp_dir / "ToolB" / "test_toolb.py").touch()
        (self.temp_dir / "ToolC").mkdir()
        (self.temp_dir / "ToolC" / "toolc_test.py").touch()
        
        # Create excluded directory
        (self.temp_dir / "ToolA" / "venv").mkdir()
        (self.temp_dir / "ToolA" / "venv" / "test_excluded.py").touch()
    
    def tearDown(self):
        """Clean up temp directory."""
        shutil.rmtree(self.temp_dir)
    
    def test_discover_all_tests(self):
        """Test discovering all test files."""
        discovery = TestDiscovery(
            root_dir=self.temp_dir,
            patterns=["test_*.py", "*_test.py"],
            exclude_patterns=["venv/*"]
        )
        
        tests = discovery.discover()
        self.assertEqual(len(tests), 3)  # ToolA, ToolB, ToolC (excluding venv)
    
    def test_discover_with_filter(self):
        """Test discovering tests with tool filter."""
        discovery = TestDiscovery(
            root_dir=self.temp_dir,
            patterns=["test_*.py", "*_test.py"],
            exclude_patterns=["venv/*"]
        )
        
        tests = discovery.discover(tool_filter=["ToolA"])
        self.assertEqual(len(tests), 1)
        self.assertEqual(tests[0].tool_name, "ToolA")
    
    def test_discover_excludes_venv(self):
        """Test that venv directories are excluded."""
        discovery = TestDiscovery(
            root_dir=self.temp_dir,
            patterns=["test_*.py"],
            exclude_patterns=["venv/*"]
        )
        
        tests = discovery.discover()
        
        # Should not find test_excluded.py in venv
        for test in tests:
            self.assertNotIn("venv", str(test.path))


class TestTestExecutor(unittest.TestCase):
    """Test TestExecutor component."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = Path(tempfile.mkdtemp())
        
        # Create a simple passing test
        self.passing_test = self.temp_dir / "test_passing.py"
        self.passing_test.write_text("""
import unittest

class TestPass(unittest.TestCase):
    def test_pass(self):
        self.assertTrue(True)

if __name__ == '__main__':
    unittest.main()
""")
        
        # Create a failing test
        self.failing_test = self.temp_dir / "test_failing.py"
        self.failing_test.write_text("""
import unittest

class TestFail(unittest.TestCase):
    def test_fail(self):
        self.assertTrue(False)

if __name__ == '__main__':
    unittest.main()
""")
        
        # Create a timeout test (long-running)
        self.timeout_test = self.temp_dir / "test_timeout.py"
        self.timeout_test.write_text("""
import time
time.sleep(60)  # Sleep longer than timeout
""")
    
    def tearDown(self):
        """Clean up temp directory."""
        shutil.rmtree(self.temp_dir)
    
    def test_execute_passing_test(self):
        """Test executing a passing test."""
        executor = TestExecutor(timeout=10)
        test_file = TestFile(
            path=self.passing_test,
            tool_name="TestTool",
            relative_path=Path("test_passing.py"),
            size=100,
            modified_time=0
        )
        
        result = executor.execute(test_file)
        
        self.assertEqual(result.status, "PASSED")
        self.assertEqual(result.exit_code, 0)
        self.assertGreater(result.duration, 0)
    
    def test_execute_failing_test(self):
        """Test executing a failing test."""
        executor = TestExecutor(timeout=10)
        test_file = TestFile(
            path=self.failing_test,
            tool_name="TestTool",
            relative_path=Path("test_failing.py"),
            size=100,
            modified_time=0
        )
        
        result = executor.execute(test_file)
        
        self.assertEqual(result.status, "FAILED")
        self.assertNotEqual(result.exit_code, 0)
    
    def test_execute_timeout(self):
        """Test timeout handling."""
        executor = TestExecutor(timeout=2)  # 2 second timeout
        test_file = TestFile(
            path=self.timeout_test,
            tool_name="TestTool",
            relative_path=Path("test_timeout.py"),
            size=100,
            modified_time=0
        )
        
        result = executor.execute(test_file)
        
        self.assertEqual(result.status, "TIMEOUT")
        self.assertIn("timeout", result.error_message.lower())


class TestParallelRunner(unittest.TestCase):
    """Test ParallelRunner component."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = Path(tempfile.mkdtemp())
        
        # Create multiple test files
        for i in range(5):
            test_file = self.temp_dir / f"test_{i}.py"
            test_file.write_text("""
import unittest

class TestDummy(unittest.TestCase):
    def test_dummy(self):
        self.assertTrue(True)

if __name__ == '__main__':
    unittest.main()
""")
    
    def tearDown(self):
        """Clean up temp directory."""
        shutil.rmtree(self.temp_dir)
    
    def test_parallel_execution(self):
        """Test parallel execution of multiple tests."""
        executor = TestExecutor(timeout=30)
        runner = ParallelRunner(workers=2, executor=executor)
        
        test_files = []
        for i in range(5):
            test_files.append(TestFile(
                path=self.temp_dir / f"test_{i}.py",
                tool_name="TestTool",
                relative_path=Path(f"test_{i}.py"),
                size=100,
                modified_time=0
            ))
        
        results = runner.run(test_files)
        
        self.assertEqual(len(results), 5)
        # All should pass
        self.assertTrue(all(r.status == "PASSED" for r in results))
    
    def test_serial_execution(self):
        """Test serial execution (workers=1)."""
        executor = TestExecutor(timeout=30)
        runner = ParallelRunner(workers=1, executor=executor)
        
        test_files = []
        for i in range(3):
            test_files.append(TestFile(
                path=self.temp_dir / f"test_{i}.py",
                tool_name="TestTool",
                relative_path=Path(f"test_{i}.py"),
                size=100,
                modified_time=0
            ))
        
        results = runner.run(test_files)
        
        self.assertEqual(len(results), 3)


class TestResultAggregator(unittest.TestCase):
    """Test ResultAggregator component."""
    
    def test_aggregate_empty_results(self):
        """Test aggregating empty results."""
        results = ResultAggregator.aggregate([])
        
        self.assertEqual(results.total_tests, 0)
        self.assertEqual(results.total_passed, 0)
        self.assertEqual(results.total_failed, 0)
    
    def test_aggregate_mixed_results(self):
        """Test aggregating mixed pass/fail results."""
        # Create mock test files
        test_file1 = TestFile(
            path=Path("test1.py"),
            tool_name="Tool1",
            relative_path=Path("test1.py"),
            size=100,
            modified_time=0
        )
        test_file2 = TestFile(
            path=Path("test2.py"),
            tool_name="Tool2",
            relative_path=Path("test2.py"),
            size=100,
            modified_time=0
        )
        
        # Create mock results
        result1 = TestResult(
            test_file=test_file1,
            status="PASSED",
            passed_count=5,
            failed_count=0,
            skipped_count=0,
            duration=1.5
        )
        result2 = TestResult(
            test_file=test_file2,
            status="FAILED",
            passed_count=3,
            failed_count=2,
            skipped_count=1,
            duration=2.0
        )
        
        aggregated = ResultAggregator.aggregate([result1, result2])
        
        self.assertEqual(aggregated.total_tests, 2)
        self.assertEqual(aggregated.total_passed, 8)
        self.assertEqual(aggregated.total_failed, 2)
        self.assertEqual(aggregated.total_skipped, 1)
        self.assertEqual(aggregated.total_duration, 3.5)
        self.assertEqual(aggregated.status_counts["PASSED"], 1)
        self.assertEqual(aggregated.status_counts["FAILED"], 1)
    
    def test_aggregate_tool_summary(self):
        """Test per-tool summary aggregation."""
        test_file1 = TestFile(
            path=Path("test1.py"),
            tool_name="ToolA",
            relative_path=Path("test1.py"),
            size=100,
            modified_time=0
        )
        test_file2 = TestFile(
            path=Path("test2.py"),
            tool_name="ToolA",
            relative_path=Path("test2.py"),
            size=100,
            modified_time=0
        )
        test_file3 = TestFile(
            path=Path("test3.py"),
            tool_name="ToolB",
            relative_path=Path("test3.py"),
            size=100,
            modified_time=0
        )
        
        result1 = TestResult(
            test_file=test_file1,
            status="PASSED",
            passed_count=5,
            duration=1.0
        )
        result2 = TestResult(
            test_file=test_file2,
            status="PASSED",
            passed_count=3,
            duration=1.5
        )
        result3 = TestResult(
            test_file=test_file3,
            status="FAILED",
            failed_count=2,
            duration=2.0
        )
        
        aggregated = ResultAggregator.aggregate([result1, result2, result3])
        
        self.assertIn("ToolA", aggregated.tool_summary)
        self.assertIn("ToolB", aggregated.tool_summary)
        self.assertEqual(aggregated.tool_summary["ToolA"]["passed"], 8)
        self.assertEqual(aggregated.tool_summary["ToolB"]["failed"], 2)


class TestReportGenerator(unittest.TestCase):
    """Test ReportGenerator component."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create mock aggregated results
        test_file = TestFile(
            path=Path("test.py"),
            tool_name="TestTool",
            relative_path=Path("test.py"),
            size=100,
            modified_time=0
        )
        
        result = TestResult(
            test_file=test_file,
            status="PASSED",
            passed_count=10,
            duration=1.5
        )
        
        self.results = ResultAggregator.aggregate([result])
    
    def test_format_terminal(self):
        """Test terminal format generation."""
        report = ReportGenerator.generate(self.results, "terminal")
        
        self.assertIn("TEST RUNNER RESULTS", report)
        self.assertIn("Total Test Files: 1", report)
        self.assertIn("Passed: 1", report)
    
    def test_format_json(self):
        """Test JSON format generation."""
        report = ReportGenerator.generate(self.results, "json")
        
        # Should be valid JSON
        data = json.loads(report)
        self.assertEqual(data["total_tests"], 1)
        self.assertEqual(data["total_passed"], 10)
    
    def test_format_markdown(self):
        """Test Markdown format generation."""
        report = ReportGenerator.generate(self.results, "markdown")
        
        self.assertIn("# Test Runner Results", report)
        self.assertIn("## Summary", report)
        self.assertIn("**Total Test Files:** 1", report)
    
    def test_format_html(self):
        """Test HTML format generation."""
        report = ReportGenerator.generate(self.results, "html")
        
        self.assertIn("<!DOCTYPE html>", report)
        self.assertIn("<h1>Test Runner Results</h1>", report)
        self.assertIn("Total Test Files:", report)


class TestConfigLoader(unittest.TestCase):
    """Test ConfigLoader component."""
    
    def test_load_defaults(self):
        """Test loading default configuration."""
        config = ConfigLoader.load()
        
        self.assertIsNotNone(config.default_root)
        self.assertGreater(config.parallel_workers, 0)
        self.assertEqual(config.timeout_seconds, 300)
        self.assertIn("test_*.py", config.patterns)
    
    def test_load_from_file(self):
        """Test loading configuration from file."""
        temp_dir = Path(tempfile.mkdtemp())
        config_file = temp_dir / "testrunnerrc.json"
        
        # Write custom config
        config_data = {
            "parallel_workers": 2,
            "timeout_seconds": 120,
            "output_format": "json"
        }
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        config = ConfigLoader.load(config_file)
        
        self.assertEqual(config.parallel_workers, 2)
        self.assertEqual(config.timeout_seconds, 120)
        self.assertEqual(config.output_format, "json")
        
        # Cleanup
        shutil.rmtree(temp_dir)
    
    def test_validation(self):
        """Test configuration validation."""
        temp_dir = Path(tempfile.mkdtemp())
        config_file = temp_dir / "testrunnerrc.json"
        
        # Write invalid config
        config_data = {
            "parallel_workers": -1,  # Invalid
            "timeout_seconds": 0,  # Invalid
            "watch_interval_ms": 50  # Invalid (too low)
        }
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        config = ConfigLoader.load(config_file)
        
        # Should be corrected by validation
        self.assertGreaterEqual(config.parallel_workers, 1)
        self.assertGreater(config.timeout_seconds, 0)
        self.assertGreaterEqual(config.watch_interval_ms, 100)
        
        # Cleanup
        shutil.rmtree(temp_dir)


# ═══════════════════════════════════════════════════════════════════
# EDGE CASE TESTS
# ═══════════════════════════════════════════════════════════════════

class TestEdgeCases(unittest.TestCase):
    """Test edge cases and error conditions."""
    
    def test_empty_directory(self):
        """Test discovering tests in empty directory."""
        temp_dir = Path(tempfile.mkdtemp())
        
        discovery = TestDiscovery(
            root_dir=temp_dir,
            patterns=["test_*.py"],
            exclude_patterns=[]
        )
        
        tests = discovery.discover()
        self.assertEqual(len(tests), 0)
        
        shutil.rmtree(temp_dir)
    
    def test_nonexistent_test_file(self):
        """Test executing nonexistent test file."""
        executor = TestExecutor(timeout=10)
        test_file = TestFile(
            path=Path("/nonexistent/test.py"),
            tool_name="TestTool",
            relative_path=Path("test.py"),
            size=0,
            modified_time=0
        )
        
        result = executor.execute(test_file)
        
        # Should return ERROR status
        self.assertEqual(result.status, "ERROR")
        self.assertIn("error", result.error_message.lower())
    
    def test_malformed_test_file(self):
        """Test executing malformed test file (syntax error)."""
        temp_dir = Path(tempfile.mkdtemp())
        test_file_path = temp_dir / "test_malformed.py"
        
        # Write file with syntax error
        test_file_path.write_text("def broken( syntax error")
        
        executor = TestExecutor(timeout=10)
        test_file = TestFile(
            path=test_file_path,
            tool_name="TestTool",
            relative_path=Path("test_malformed.py"),
            size=100,
            modified_time=0
        )
        
        result = executor.execute(test_file)
        
        # Should fail or error
        self.assertIn(result.status, ["FAILED", "ERROR"])
        
        shutil.rmtree(temp_dir)


# ═══════════════════════════════════════════════════════════════════
# TEST RUNNER
# ═══════════════════════════════════════════════════════════════════

def run_tests():
    """Run all tests with nice output."""
    print("=" * 70)
    print("TESTING: TestRunner v1.0.0")
    print("=" * 70)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    suite.addTests(loader.loadTestsFromTestCase(TestTestDiscovery))
    suite.addTests(loader.loadTestsFromTestCase(TestTestExecutor))
    suite.addTests(loader.loadTestsFromTestCase(TestParallelRunner))
    suite.addTests(loader.loadTestsFromTestCase(TestResultAggregator))
    suite.addTests(loader.loadTestsFromTestCase(TestReportGenerator))
    suite.addTests(loader.loadTestsFromTestCase(TestConfigLoader))
    suite.addTests(loader.loadTestsFromTestCase(TestEdgeCases))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Summary
    print("\n" + "=" * 70)
    print(f"RESULTS: {result.testsRun} tests")
    print(f"[OK] Passed: {result.testsRun - len(result.failures) - len(result.errors)}")
    if result.failures:
        print(f"[X] Failed: {len(result.failures)}")
    if result.errors:
        print(f"[X] Errors: {len(result.errors)}")
    print("=" * 70)
    
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(run_tests())
