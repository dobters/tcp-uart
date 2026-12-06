default:
    @just --list

install:
    uv sync --locked
    uv run --locked pre-commit install

check: lint typecheck config-check test-host

lint:
    uv run --locked ruff check
    uv run --locked ruff format --check
    uv run --locked yamllint .
    uv run --locked clang-format --dry-run --Werror components/*/*.cpp components/*/*.h

typecheck:
    uv run --locked ty check

config-check:
    uv run --locked bash tests/ci

test: config-check test-host

test-host:
    uv run --locked bash tests/host-run

firmware config="tests/compile.yaml":
    uv run --locked esphome compile "{{config}}"

tidy-firmware database:
    uv run --locked python scripts/tidy_firmware.py "{{database}}"
