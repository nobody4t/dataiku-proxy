"""Setup script for dataiku-proxy package."""

from setuptools import setup, find_packages

with open("docs/README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="dataiku-proxy",
    version="1.0.0",
    author="Dataiku Proxy Team", 
    author_email="",
    description="Proxy that translates Anthropic API calls to Dataiku DSS LLM Mesh",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/your-org/dataiku-proxy",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Internet :: WWW/HTTP :: HTTP Servers",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-asyncio>=0.21.0",
            "pytest-cov>=4.0.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.0.0",
        ],
        "test": [
            "pytest>=7.0.0",
            "pytest-asyncio>=0.21.0",
            "httpx[test]>=0.25.0",
        ]
    },
    entry_points={
        "console_scripts": [
            "dataiku-proxy=dataiku_proxy.api.main:main",
        ],
    },
    include_package_data=True,
    package_data={
        "dataiku_proxy": ["*.json", "*.yaml", "*.yml"],
    },
)