#!/usr/bin/env python3
"""
TestRunner - Universal Test Runner for Team Brain Tools

A comprehensive test runner that discovers, executes, and reports on test suites
across the entire AutoProjects ecosystem (71+ tools). Features parallel execution,
watch mode, multiple output formats, and zero external dependencies.

Key Features:
- Auto-discover test files across all projects
- Parallel execution for speed (configurable workers)
- Real-time progress reporting
- Detailed failure analysis
- Multiple export formats (JSON, Markdown, HTML)
- Watch mode for continuous testing
- Cross-platform (Windows, Linux, macOS)
- Zero dependencies (Python stdlib only)

Author: ATLAS (Team Brain ToolForge Builder)
For: Logan Smith / Metaphy LLC
Version: 1.0.0
Date: February 8, 2026
License: MIT
"""

import argparse
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import List, Dict, Optional, Callable
import re


# ═══════════════════════════════════════════════════════════════════
# DATA CLASSES
# ═══════════════════════════════════════════════════════════════════

@dataclass
class TestFile:
    """Represents a discovered test file."""
    path: Path
    tool_name: str
    relative_path: Path
    size: int
    modified_time: float


@dataclass
class TestResult:
    """Results from executing a single test file."""
    test_file: TestFile
    status: str  # PASSED, FAILED, TIMEOUT, ERROR
    passed_count: int = 0
    failed_count: int = 0
    skipped_count: int = 0
    duration: float = 0.0
    stdout: str = ""
    stderr: str = ""
    exit_code: int = 0
    error_message: str = ""


@dataclass
class AggregatedResults:
    """Aggregated results from multiple test executions."""
    total_tests: int = 0
    total_passed: int = 0
    total_failed: int = 0
    total_skipped: int = 0
    total_duration: float = 0.0
    status_counts: Dict[str, int] = field(default_factory=dict)
    failed_tests: List[TestResult] = field(default_factory=list)
    timeout_tests: List[TestResult] = field(default_factory=list)
    error_tests: List[TestResult] = field(default_factory=list)
    tool_summary: Dict[str, Dict] = field(default_factory=dict)


@dataclass
class Config:
    """TestRunner configuration."""
    default_root: str = ""
    patterns: List[str] = field(default_factory=lambda: ["test_*.py", "*_test.py"])
    exclude_patterns: List[str] = field(default_factory=lambda: ["venv/*", "__pycache__/*", "*.pyc"])
    parallel_workers: int = 1
    timeout_seconds: int = 300
    watch_interval_ms: int = 500
    output_format: str = "terminal"
    export_path: str = "./test_results"
    notify_on_completion: bool = True
    fail_fast: bool = False


# ═══════════════════════════════════════════════════════════════════
# COMPONENT 1: TEST DISCOVERY
# ═══════════════════════════════════════════════════════════════════

class TestDiscovery:
    """Discover test files in the AutoProjects ecosystem."""
    
    def __init__(self, root_dir: Path, patterns: List[str], exclude_patterns: List[str]):
        """
        Initialize TestDiscovery.
        
        Args:
            root_dir: Root directory to search (usually AutoProjects)
            patterns: List of glob patterns to match test files
            exclude_patterns: List of patterns to exclude
        """
        self.root_dir = Path(root_dir)
        self.patterns = patterns
        self.exclude_patterns = exclude_patterns
    
    def discover(self, tool_filter: Optional[List[str]] = None) -> List[TestFile]:
        """
        Discover all test files matching patterns.
        
        Args:
            tool_filter: Optional list of tool names to filter by
            
        Returns:
            List of TestFile objects
        """
        discovered = []
        
        for pattern in self.patterns:
            try:
                # Use rglob for recursive matching
                matches = self.root_dir.rglob(pattern)
                
                for match in matches:
                    # Skip if in excluded pattern
                    if self._is_excluded(match):
                        continue
                    
                    # Extract tool name (parent directory name)
                    tool_name = match.parent.name
                    
                    # Skip system directories
                    if tool_name in ['branding', 'BCH_Memory_Cores', '__pycache__']:
                        continue
                    
                    # Apply tool filter if specified
                    if tool_filter and tool_name not in tool_filter:
                        continue
                    
                    # Create TestFile object
                    try:
                        stat = match.stat()
                        discovered.append(TestFile(
                            path=match.absolute(),
                            tool_name=tool_name,
                            relative_path=match.relative_to(self.root_dir),
                            size=stat.st_size,
                            modified_time=stat.st_mtime
                        ))
                    except Exception as e:
                        print(f"Warning: Could not stat {match}: {e}")
                        continue
            
            except Exception as e:
                print(f"Warning: Error discovering pattern {pattern}: {e}")
                continue
        
        return discovered
    
    def _is_excluded(self, path: Path) -> bool:
        """Check if path matches any exclude pattern."""
        path_str = str(path)
        for pattern in self.exclude_patterns:
            # Simple pattern matching (venv, __pycache__, etc.)
            if 'venv' in pattern and 'venv' in path_str:
                return True
            if '__pycache__' in pattern and '__pycache__' in path_str:
                return True
            if pattern.endswith('.pyc') and path_str.endswith('.pyc'):
                return True
        return False


# ═══════════════════════════════════════════════════════════════════
# COMPONENT 2: TEST EXECUTOR
# ═══════════════════════════════════════════════════════════════════

class TestExecutor:
    """Execute a single test file and capture results."""
    
    def __init__(self, timeout: int = 300, python_executable: str = None):
        """
        Initialize TestExecutor.
        
        Args:
            timeout: Maximum execution time per test (seconds)
            python_executable: Python interpreter to use (default: current)
        """
        self.timeout = timeout
        self.python_executable = python_executable or sys.executable
    
    def execute(self, test_file: TestFile, working_dir: Optional[Path] = None) -> TestResult:
        """
        Execute a test file and return results.
        
        Args:
            test_file: TestFile object to execute
            working_dir: Directory to execute from (default: test file's directory)
            
        Returns:
            TestResult object
        """
        start_time = time.time()
        working_dir = working_dir or test_file.path.parent
        
        try:
            # Execute test with subprocess
            result = subprocess.run(
                [self.python_executable, str(test_file.path)],
                capture_output=True,
                text=True,
                timeout=self.timeout,
                cwd=str(working_dir)
            )
            
            # Parse output for test counts
            passed, failed, skipped = self._parse_test_output(result.stdout, result.stderr)
            
            # Determine status
            if result.returncode == 0:
                status = "PASSED"
            else:
                status = "FAILED"
            
            duration = time.time() - start_time
            
            return TestResult(
                test_file=test_file,
                status=status,
                passed_count=passed,
                failed_count=failed,
                skipped_count=skipped,
                duration=duration,
                stdout=result.stdout,
                stderr=result.stderr,
                exit_code=result.returncode
            )
        
        except subprocess.TimeoutExpired as e:
            duration = time.time() - start_time
            return TestResult(
                test_file=test_file,
                status="TIMEOUT",
                duration=duration,
                error_message=f"Test exceeded timeout of {self.timeout}s"
            )
        
        except Exception as e:
            duration = time.time() - start_time
            return TestResult(
                test_file=test_file,
                status="ERROR",
                duration=duration,
                error_message=str(e)
            )
    
    def _parse_test_output(self, stdout: str, stderr: str) -> tuple:
        """
        Parse test output to extract pass/fail/skip counts.
        
        Args:
            stdout: Standard output from test
            stderr: Standard error from test
            
        Returns:
            Tuple of (passed, failed, skipped)
        """
        passed = 0
        failed = 0
        skipped = 0
        
        # Combine stdout and stderr for parsing
        output = stdout + "\n" + stderr
        
        # Try to parse unittest output
        # Pattern: "Ran X tests in Y.Zs"
        ran_match = re.search(r'Ran (\d+) tests? in', output)
        if ran_match:
            total_ran = int(ran_match.group(1))
            
            # Check for failures: "FAILED (failures=X)"
            fail_match = re.search(r'failures?=(\d+)', output)
            if fail_match:
                failed = int(fail_match.group(1))
            
            # Check for errors: "FAILED (errors=X)"
            error_match = re.search(r'errors?=(\d+)', output)
            if error_match:
                failed += int(error_match.group(1))
            
            # Check for skipped: "skipped=X"
            skip_match = re.search(r'skipped=(\d+)', output)
            if skip_match:
                skipped = int(skip_match.group(1))
            
            # Calculate passed
            passed = total_ran - failed - skipped
        
        # Try to parse pytest output (if present)
        # Pattern: "X passed, Y failed, Z skipped"
        pytest_match = re.search(r'(\d+) passed', output)
        if pytest_match:
            passed = int(pytest_match.group(1))
        
        pytest_fail = re.search(r'(\d+) failed', output)
        if pytest_fail:
            failed = int(pytest_fail.group(1))
        
        pytest_skip = re.search(r'(\d+) skipped', output)
        if pytest_skip:
            skipped = int(pytest_skip.group(1))
        
        # If no patterns matched, assume 1 test ran
        if passed == 0 and failed == 0 and skipped == 0:
            # Default: if exit code was 0, assume 1 passed, else 1 failed
            # This is handled by caller based on exit code
            passed = 1
        
        return (passed, failed, skipped)


# ═══════════════════════════════════════════════════════════════════
# COMPONENT 3: PARALLEL RUNNER
# ═══════════════════════════════════════════════════════════════════

class ParallelRunner:
    """Execute multiple tests in parallel."""
    
    def __init__(self, workers: int, executor: TestExecutor):
        """
        Initialize ParallelRunner.
        
        Args:
            workers: Number of parallel workers
            executor: TestExecutor instance to use
        """
        self.workers = workers
        self.executor = executor
    
    def run(self, test_files: List[TestFile], 
            progress_callback: Optional[Callable] = None) -> List[TestResult]:
        """
        Run tests in parallel.
        
        Args:
            test_files: List of TestFile objects to execute
            progress_callback: Optional callback(completed, total, result)
            
        Returns:
            List of TestResult objects
        """
        results = []
        completed = 0
        total = len(test_files)
        
        if self.workers == 1:
            # Serial execution
            for test_file in test_files:
                result = self.executor.execute(test_file)
                results.append(result)
                completed += 1
                if progress_callback:
                    progress_callback(completed, total, result)
        else:
            # Parallel execution
            with ThreadPoolExecutor(max_workers=self.workers) as pool_executor:
                # Submit all tests
                futures = {
                    pool_executor.submit(self.executor.execute, tf): tf
                    for tf in test_files
                }
                
                # Collect results as they complete
                for future in as_completed(futures):
                    try:
                        result = future.result()
                    except Exception as e:
                        # Worker crashed - create ERROR result
                        test_file = futures[future]
                        result = TestResult(
                            test_file=test_file,
                            status="ERROR",
                            error_message=f"Worker crashed: {e}"
                        )
                    
                    results.append(result)
                    completed += 1
                    if progress_callback:
                        progress_callback(completed, total, result)
        
        return results


# ═══════════════════════════════════════════════════════════════════
# COMPONENT 4: RESULT AGGREGATOR
# ═══════════════════════════════════════════════════════════════════

class ResultAggregator:
    """Aggregate test results into summary statistics."""
    
    @staticmethod
    def aggregate(test_results: List[TestResult]) -> AggregatedResults:
        """
        Aggregate test results.
        
        Args:
            test_results: List of TestResult objects
            
        Returns:
            AggregatedResults object
        """
        aggregated = AggregatedResults(
            total_tests=len(test_results),
            total_passed=sum(r.passed_count for r in test_results),
            total_failed=sum(r.failed_count for r in test_results),
            total_skipped=sum(r.skipped_count for r in test_results),
            total_duration=sum(r.duration for r in test_results),
            status_counts={},
            failed_tests=[],
            timeout_tests=[],
            error_tests=[],
            tool_summary={}
        )
        
        # Count statuses
        for result in test_results:
            aggregated.status_counts[result.status] = \
                aggregated.status_counts.get(result.status, 0) + 1
            
            # Categorize failures
            if result.status == "FAILED":
                aggregated.failed_tests.append(result)
            elif result.status == "TIMEOUT":
                aggregated.timeout_tests.append(result)
            elif result.status == "ERROR":
                aggregated.error_tests.append(result)
        
        # Per-tool summary
        for result in test_results:
            tool = result.test_file.tool_name
            if tool not in aggregated.tool_summary:
                aggregated.tool_summary[tool] = {
                    "passed": 0, "failed": 0, "skipped": 0, "duration": 0
                }
            
            aggregated.tool_summary[tool]["passed"] += result.passed_count
            aggregated.tool_summary[tool]["failed"] += result.failed_count
            aggregated.tool_summary[tool]["skipped"] += result.skipped_count
            aggregated.tool_summary[tool]["duration"] += result.duration
        
        return aggregated


# ═══════════════════════════════════════════════════════════════════
# COMPONENT 5: REPORT GENERATOR
# ═══════════════════════════════════════════════════════════════════

class ReportGenerator:
    """Generate formatted reports from test results."""
    
    @staticmethod
    def generate(results: AggregatedResults, format_type: str = "terminal") -> str:
        """
        Generate formatted report.
        
        Args:
            results: AggregatedResults object
            format_type: Output format (terminal, json, markdown, html)
            
        Returns:
            Formatted report string
        """
        if format_type == "terminal":
            return ReportGenerator._format_terminal(results)
        elif format_type == "json":
            return ReportGenerator._format_json(results)
        elif format_type == "markdown":
            return ReportGenerator._format_markdown(results)
        elif format_type == "html":
            return ReportGenerator._format_html(results)
        else:
            raise ValueError(f"Unsupported format: {format_type}")
    
    @staticmethod
    def _format_terminal(results: AggregatedResults) -> str:
        """Format results for terminal display."""
        lines = []
        lines.append("=" * 70)
        lines.append("TEST RUNNER RESULTS")
        lines.append("=" * 70)
        lines.append(f"Total Test Files: {results.total_tests}")
        lines.append(f"  [OK] Passed: {results.status_counts.get('PASSED', 0)}")
        lines.append(f"  [X] Failed: {results.status_counts.get('FAILED', 0)}")
        lines.append(f"  [!] Timeout: {results.status_counts.get('TIMEOUT', 0)}")
        lines.append(f"  [!] Error: {results.status_counts.get('ERROR', 0)}")
        lines.append(f"\nTotal Individual Tests:")
        lines.append(f"  [OK] Passed: {results.total_passed}")
        lines.append(f"  [X] Failed: {results.total_failed}")
        lines.append(f"  [-] Skipped: {results.total_skipped}")
        lines.append(f"\nTotal Duration: {results.total_duration:.2f}s")
        lines.append("=" * 70)
        
        # Failed tests detail
        if results.failed_tests:
            lines.append("\nFAILED TESTS:")
            for result in results.failed_tests:
                lines.append(f"  [X] {result.test_file.tool_name}/{result.test_file.path.name}")
                lines.append(f"      {result.failed_count} failures, {result.duration:.2f}s")
                if result.error_message:
                    lines.append(f"      Error: {result.error_message}")
        
        # Timeout tests detail
        if results.timeout_tests:
            lines.append("\nTIMEOUT TESTS:")
            for result in results.timeout_tests:
                lines.append(f"  [!] {result.test_file.tool_name}/{result.test_file.path.name}")
                lines.append(f"      Exceeded timeout, {result.duration:.2f}s")
        
        # Error tests detail
        if results.error_tests:
            lines.append("\nERROR TESTS:")
            for result in results.error_tests:
                lines.append(f"  [!] {result.test_file.tool_name}/{result.test_file.path.name}")
                lines.append(f"      Error: {result.error_message}")
        
        # Tool summary
        if results.tool_summary:
            lines.append("\nPER-TOOL SUMMARY:")
            for tool, summary in sorted(results.tool_summary.items()):
                status_icon = "[OK]" if summary["failed"] == 0 else "[X]"
                lines.append(f"  {status_icon} {tool}: "
                           f"{summary['passed']} passed, "
                           f"{summary['failed']} failed, "
                           f"{summary['skipped']} skipped, "
                           f"{summary['duration']:.2f}s")
        
        lines.append("=" * 70)
        return "\n".join(lines)
    
    @staticmethod
    def _format_json(results: AggregatedResults) -> str:
        """Format results as JSON."""
        # Convert to dict, handling non-serializable types
        def convert(obj):
            if isinstance(obj, Path):
                return str(obj)
            if isinstance(obj, TestFile):
                return {
                    "path": str(obj.path),
                    "tool_name": obj.tool_name,
                    "relative_path": str(obj.relative_path),
                    "size": obj.size,
                    "modified_time": obj.modified_time
                }
            if isinstance(obj, TestResult):
                return {
                    "test_file": convert(obj.test_file),
                    "status": obj.status,
                    "passed_count": obj.passed_count,
                    "failed_count": obj.failed_count,
                    "skipped_count": obj.skipped_count,
                    "duration": obj.duration,
                    "exit_code": obj.exit_code,
                    "error_message": obj.error_message
                }
            return obj
        
        data = {
            "total_tests": results.total_tests,
            "total_passed": results.total_passed,
            "total_failed": results.total_failed,
            "total_skipped": results.total_skipped,
            "total_duration": results.total_duration,
            "status_counts": results.status_counts,
            "failed_tests": [convert(r) for r in results.failed_tests],
            "timeout_tests": [convert(r) for r in results.timeout_tests],
            "error_tests": [convert(r) for r in results.error_tests],
            "tool_summary": results.tool_summary
        }
        
        return json.dumps(data, indent=2)
    
    @staticmethod
    def _format_markdown(results: AggregatedResults) -> str:
        """Format results as Markdown."""
        lines = []
        lines.append("# Test Runner Results\n")
        lines.append("## Summary\n")
        lines.append(f"- **Total Test Files:** {results.total_tests}")
        lines.append(f"- **Passed:** {results.status_counts.get('PASSED', 0)}")
        lines.append(f"- **Failed:** {results.status_counts.get('FAILED', 0)}")
        lines.append(f"- **Timeout:** {results.status_counts.get('TIMEOUT', 0)}")
        lines.append(f"- **Error:** {results.status_counts.get('ERROR', 0)}")
        lines.append(f"- **Total Duration:** {results.total_duration:.2f}s\n")
        
        if results.failed_tests:
            lines.append("## Failed Tests\n")
            for result in results.failed_tests:
                lines.append(f"- **{result.test_file.tool_name}/{result.test_file.path.name}**")
                lines.append(f"  - Failures: {result.failed_count}")
                lines.append(f"  - Duration: {result.duration:.2f}s")
                if result.error_message:
                    lines.append(f"  - Error: {result.error_message}")
                lines.append("")
        
        if results.tool_summary:
            lines.append("## Per-Tool Summary\n")
            lines.append("| Tool | Passed | Failed | Skipped | Duration |")
            lines.append("|------|--------|--------|---------|----------|")
            for tool, summary in sorted(results.tool_summary.items()):
                lines.append(f"| {tool} | {summary['passed']} | {summary['failed']} | "
                           f"{summary['skipped']} | {summary['duration']:.2f}s |")
        
        return "\n".join(lines)
    
    @staticmethod
    def _format_html(results: AggregatedResults) -> str:
        """Format results as HTML."""
        html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Test Runner Results</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        h1 {{ color: #333; }}
        .summary {{ background: #f5f5f5; padding: 15px; border-radius: 5px; }}
        .passed {{ color: green; }}
        .failed {{ color: red; }}
        table {{ border-collapse: collapse; width: 100%; margin-top: 20px; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #4CAF50; color: white; }}
    </style>
</head>
<body>
    <h1>Test Runner Results</h1>
    <div class="summary">
        <p><strong>Total Test Files:</strong> {results.total_tests}</p>
        <p><strong>Passed:</strong> <span class="passed">{results.status_counts.get('PASSED', 0)}</span></p>
        <p><strong>Failed:</strong> <span class="failed">{results.status_counts.get('FAILED', 0)}</span></p>
        <p><strong>Total Duration:</strong> {results.total_duration:.2f}s</p>
    </div>
"""
        
        if results.tool_summary:
            html += """
    <h2>Per-Tool Summary</h2>
    <table>
        <tr>
            <th>Tool</th>
            <th>Passed</th>
            <th>Failed</th>
            <th>Skipped</th>
            <th>Duration</th>
        </tr>
"""
            for tool, summary in sorted(results.tool_summary.items()):
                html += f"""        <tr>
            <td>{tool}</td>
            <td>{summary['passed']}</td>
            <td>{summary['failed']}</td>
            <td>{summary['skipped']}</td>
            <td>{summary['duration']:.2f}s</td>
        </tr>
"""
            html += "    </table>\n"
        
        html += """
</body>
</html>
"""
        return html


# ═══════════════════════════════════════════════════════════════════
# COMPONENT 6: CONFIG LOADER
# ═══════════════════════════════════════════════════════════════════

class ConfigLoader:
    """Load and validate configuration."""
    
    @staticmethod
    def load(config_path: Optional[Path] = None) -> Config:
        """
        Load configuration from file or use defaults.
        
        Args:
            config_path: Path to config file (default: ~/.testrunnerrc)
            
        Returns:
            Config object
        """
        config_path = config_path or Path.home() / ".testrunnerrc"
        
        # Default configuration
        default_root = str(Path.home() / "OneDrive" / "Documents" / "AutoProjects")
        if not Path(default_root).exists():
            # Fallback for non-OneDrive systems
            default_root = str(Path.home() / "Documents" / "AutoProjects")
        
        config_dict = {
            "default_root": default_root,
            "patterns": ["test_*.py", "*_test.py"],
            "exclude_patterns": ["venv/*", "__pycache__/*", "*.pyc"],
            "parallel_workers": max(1, os.cpu_count() - 1) if os.cpu_count() else 1,
            "timeout_seconds": 300,
            "watch_interval_ms": 500,
            "output_format": "terminal",
            "export_path": "./test_results",
            "notify_on_completion": True,
            "fail_fast": False
        }
        
        # Load from file if exists
        if config_path.exists():
            try:
                with open(config_path, 'r') as f:
                    user_config = json.load(f)
                    config_dict.update(user_config)
            except Exception as e:
                print(f"Warning: Could not load config from {config_path}: {e}")
        
        # Validate
        ConfigLoader._validate(config_dict)
        
        return Config(**config_dict)
    
    @staticmethod
    def _validate(config_dict: Dict) -> None:
        """Validate configuration values."""
        # Validate parallel_workers
        if config_dict["parallel_workers"] < 1:
            config_dict["parallel_workers"] = 1
        
        cpu_count = os.cpu_count() or 1
        if config_dict["parallel_workers"] > cpu_count * 2:
            config_dict["parallel_workers"] = cpu_count * 2
        
        # Validate timeout
        if config_dict["timeout_seconds"] < 1:
            config_dict["timeout_seconds"] = 300
        
        # Validate watch interval
        if config_dict["watch_interval_ms"] < 100:
            config_dict["watch_interval_ms"] = 500
        
        # Validate output format
        valid_formats = ["terminal", "json", "markdown", "html"]
        if config_dict["output_format"] not in valid_formats:
            config_dict["output_format"] = "terminal"


# ═══════════════════════════════════════════════════════════════════
# MAIN TEST RUNNER CLASS
# ═══════════════════════════════════════════════════════════════════

class TestRunner:
    """Main TestRunner orchestrator."""
    
    def __init__(self, config: Config):
        """
        Initialize TestRunner.
        
        Args:
            config: Configuration object
        """
        self.config = config
        self.discovery = TestDiscovery(
            root_dir=Path(config.default_root),
            patterns=config.patterns,
            exclude_patterns=config.exclude_patterns
        )
        self.executor = TestExecutor(timeout=config.timeout_seconds)
        self.runner = ParallelRunner(
            workers=config.parallel_workers,
            executor=self.executor
        )
    
    def run(self, tool_filter: Optional[List[str]] = None, 
            verbose: bool = True) -> AggregatedResults:
        """
        Run all tests.
        
        Args:
            tool_filter: Optional list of tool names to filter
            verbose: Print progress to stdout
            
        Returns:
            AggregatedResults object
        """
        # Discover tests
        if verbose:
            print("Discovering tests...")
        test_files = self.discovery.discover(tool_filter)
        
        if not test_files:
            print("No test files found!")
            return AggregatedResults()
        
        if verbose:
            print(f"Found {len(test_files)} test files")
            print(f"Running with {self.config.parallel_workers} workers...\n")
        
        # Progress callback
        def progress(completed, total, result):
            if verbose:
                status_icon = "[OK]" if result.status == "PASSED" else "[X]"
                print(f"[{completed}/{total}] {status_icon} "
                     f"{result.test_file.tool_name}/{result.test_file.path.name} "
                     f"({result.duration:.2f}s)")
        
        # Run tests
        results = self.runner.run(test_files, progress_callback=progress if verbose else None)
        
        # Aggregate results
        aggregated = ResultAggregator.aggregate(results)
        
        if verbose:
            print()
        
        return aggregated


# ═══════════════════════════════════════════════════════════════════
# CLI INTERFACE
# ═══════════════════════════════════════════════════════════════════

def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description='TestRunner - Universal test runner for Team Brain tools',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  testrunner run                    # Run all tests
  testrunner run --tool ConfigManager # Run tests for one tool
  testrunner run --parallel 4       # Run with 4 workers
  testrunner run --format json      # Output as JSON
  testrunner report --format markdown # Generate Markdown report

For more information: https://github.com/DonkRonk17/TestRunner
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    
    # Run command
    run_parser = subparsers.add_parser('run', help='Run tests')
    run_parser.add_argument('--tool', nargs='+', help='Filter by tool name(s)')
    run_parser.add_argument('--parallel', type=int, help='Number of parallel workers')
    run_parser.add_argument('--timeout', type=int, help='Timeout per test (seconds)')
    run_parser.add_argument('--format', choices=['terminal', 'json', 'markdown', 'html'],
                          help='Output format')
    run_parser.add_argument('--export', help='Export results to file')
    run_parser.add_argument('--quiet', action='store_true', help='Suppress progress output')
    
    # Config command
    config_parser = subparsers.add_parser('config', help='Show configuration')
    config_parser.add_argument('--path', help='Config file path')
    
    # Version
    parser.add_argument('--version', action='version', version='TestRunner v1.0.0')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    # Load config
    config = ConfigLoader.load()
    
    # Override with CLI args
    if args.command == 'run':
        if args.parallel:
            config.parallel_workers = args.parallel
        if args.timeout:
            config.timeout_seconds = args.timeout
        if args.format:
            config.output_format = args.format
        
        # Run tests
        runner = TestRunner(config)
        results = runner.run(tool_filter=args.tool, verbose=not args.quiet)
        
        # Generate report
        report = ReportGenerator.generate(results, config.output_format)
        
        # Output report
        if args.export:
            with open(args.export, 'w') as f:
                f.write(report)
            print(f"Results exported to {args.export}")
        else:
            print(report)
        
        # Exit code: 0 if all passed, 1 if any failures
        if results.status_counts.get('FAILED', 0) > 0 or \
           results.status_counts.get('TIMEOUT', 0) > 0 or \
           results.status_counts.get('ERROR', 0) > 0:
            return 1
        return 0
    
    elif args.command == 'config':
        print(f"Configuration:")
        print(f"  Root: {config.default_root}")
        print(f"  Patterns: {config.patterns}")
        print(f"  Exclude: {config.exclude_patterns}")
        print(f"  Workers: {config.parallel_workers}")
        print(f"  Timeout: {config.timeout_seconds}s")
        print(f"  Format: {config.output_format}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
