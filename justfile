venv_path := justfile_directory() / ".venv"
set dotenv-load := true
os := os()
devcontainer := if env_var_or_default("USER", "nobody") == "vscode" {"true"} else {"false"}
# serve_host := if env_var_or_default("CODESPACES", "false") == "true" { "0.0.0.0" } else { "127.0.0.1" }
# serve_port := env_var_or_default("PORT", "12010")

@default:
	just --list

# Install dependencies
install:
	uv sync --dev

# Format code with ruff
format:
    uv run ruff format .

# Check code formatting with ruff
format-check:
    uv run ruff format --check .

# Fix linting issues automatically
lint-fix:
    uv run ruff check --fix .

# Type check with mypy
typecheck:
    uv run mypy data_post_processing/

# Update dependencies
update:
    uv sync --upgrade

clean:
    rm -rf .pytest_cache
    rm -rf htmlcov
    rm -rf .coverage
    rm -rf __pycache__
    find . -type d -name "__pycache__" -exec rm -rf {} +
    find . -type f -name "*.pyc" -delete

# Development shell with all dependencies available
shell:
    uv run python
