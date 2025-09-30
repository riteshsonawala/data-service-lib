import os
from setuptools import setup, find_packages

setup(
    name="data-service-lib",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "boto3>=1.26.0",
        "pyathena>=3.0.0",
        "psycopg2-binary>=2.9.0",
        "pandas>=2.0.0",
        "pydantic>=2.0.0",
        "typing-extensions>=4.0.0",
    ],
    python_requires=">=3.8",
    author="Your Organization",
    description="A library for simplified data access across multiple data sources",
    long_description=open("README.md").read() if os.path.exists("README.md") else "",
    long_description_content_type="text/markdown",
)