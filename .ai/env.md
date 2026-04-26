# Conda Environment Setup

## Environment

- **Environment name**: `py3.12`
- **Python version**: 3.12+
- **Conda version**: 26.1.1

## Activate

```bash
conda activate py3.12
```

## Install Dependencies

```bash
# Install project in editable mode (core dependencies)
pip install -e .

# Install project with dev dependencies (pytest, pytest-cov)
pip install -e ".[dev]"
```

## Core Dependencies

| Package | Version Constraint |
|---------|--------------------|
| langgraph | >=0.2.0 |
| langchain-core | >=0.3.0 |

## Dev Dependencies

| Package | Version Constraint |
|---------|--------------------|
| pytest | >=8.0 |
| pytest-cov | >=5.0 |

## Run Tests

```bash
python3 -m pytest tests/ -v
```