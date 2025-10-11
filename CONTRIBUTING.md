# Contributing to Smart Crop Detection Framework

Thank you for your interest in contributing! This document provides guidelines for contributing to the project.

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/yourusername/smart-crop-detection.git`
3. Create a branch: `git checkout -b feature/your-feature-name`
4. Make your changes
5. Run tests: `pytest tests/`
6. Commit your changes: `git commit -m "Add your feature"`
7. Push to your fork: `git push origin feature/your-feature-name`
8. Create a Pull Request

## Development Setup

```bash
# Install development dependencies
pip install -r requirements.txt
pip install pytest pytest-cov black flake8 mypy

# Install pre-commit hooks
pre-commit install
```

## Code Style

- Follow PEP 8 guidelines
- Use Black for code formatting: `black .`
- Use flake8 for linting: `flake8 .`
- Use type hints where appropriate
- Add docstrings to all functions and classes

## Testing

- Write tests for new features
- Ensure all tests pass before submitting PR
- Aim for >80% code coverage
- Run tests: `pytest tests/ -v --cov=.`

## Pull Request Guidelines

1. **Title**: Use descriptive titles (e.g., "Add NDVI calculation for multispectral images")
2. **Description**: Explain what changes you made and why
3. **Tests**: Include tests for new functionality
4. **Documentation**: Update README.md or docs if needed
5. **Commits**: Use clear, concise commit messages

## Areas for Contribution

### High Priority
- Additional crop types for classification
- New pest/disease detection classes
- Performance optimizations
- Documentation improvements
- Test coverage

### Features
- Additional vegetation indices (SAVI, EVI2, etc.)
- Weather data integration
- Soil analysis features
- Yield prediction models
- Mobile app development

### Improvements
- UI/UX enhancements
- API documentation
- Deployment guides
- Tutorial notebooks
- Benchmark datasets

## Reporting Issues

When reporting issues, please include:
- Clear description of the problem
- Steps to reproduce
- Expected vs actual behavior
- System information (OS, Python version, etc.)
- Error messages and logs
- Screenshots if applicable

## Code Review Process

1. Maintainers will review your PR within 1-2 weeks
2. Address any requested changes
3. Once approved, your PR will be merged
4. Your contribution will be acknowledged in the release notes

## Community Guidelines

- Be respectful and inclusive
- Help others learn and grow
- Provide constructive feedback
- Follow the Code of Conduct

## Questions?

- Open an issue for questions
- Join our Discord/Slack community
- Email: support@crop-detection.ai

Thank you for contributing!
