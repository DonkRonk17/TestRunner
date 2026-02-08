#!/usr/bin/env python3
"""
Setup script for TestRunner.

Install with: pip install -e .
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README for long description
readme_file = Path(__file__).parent / "README.md"
long_description = readme_file.read_text(encoding="utf-8") if readme_file.exists() else ""

setup(
    name="testrunner",
    version="1.0.0",
    description="Universal test runner for Team Brain tools",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="ATLAS (Team Brain)",
    author_email="logan@metaphy.com",
    url="https://github.com/DonkRonk17/TestRunner",
    py_modules=["testrunner"],
    python_requires=">=3.8",
    entry_points={
        "console_scripts": [
            "testrunner=testrunner:main",
        ],
    },
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Software Development :: Testing",
    ],
    keywords="testing test-runner parallel automation team-brain",
)
