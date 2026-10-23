# data-post-processing

Data post processor for DRAW data

## Quick Start

### Prerequisites

- Python 3.14+
- [UV](https://docs.astral.sh/uv/) package manager
- [Just](https://github.com/casey/just) task runner (optional)

### Installation

brew install just
brew install uv

just install

Mange db tables using alembic migrations:

uv run alembic upgrade head


### Development

<!-- uv run alembic revision -m "create test table"    -->

uv run main.py

### Configuration

### Testing

## License

See `./LICENSE`
