set windows-shell := ["powershell.exe", "-NoLogo", "-NonInteractive", "-Command"]

python := env_var_or_default("AURORAVIEW_TEST_PYTHON", "python")
core := env_var("AURORAVIEW_CORE_SOURCE")
dist := env_var_or_default("AURORAVIEW_DIST", "dist")

# Existing runtimes only. CI prepares development dependencies beforehand.
test:
    vx --no-auto-install --cache-mode offline uv@0.12.7 run --no-project --python "{{python}}" scripts/run_tests.py --core "{{core}}"

lint:
    vx --no-auto-install --cache-mode offline uv@0.12.7 run --no-project --python "{{python}}" -m ruff check src tests scripts examples

format-check:
    vx --no-auto-install --cache-mode offline uv@0.12.7 run --no-project --python "{{python}}" -m ruff format --check src tests scripts examples

check: lint format-check test

build:
    vx --no-auto-install --cache-mode offline uv@0.12.7 build --no-build-isolation --python "{{python}}" --sdist --wheel --out-dir "{{dist}}"

artifact-check:
    vx --no-auto-install --cache-mode offline uv@0.12.7 run --no-project --python "{{python}}" scripts/verify_artifacts.py --dist "{{dist}}"

install-smoke:
    vx --no-auto-install --cache-mode offline uv@0.12.7 run --no-project --python "{{python}}" scripts/installed_smoke.py --core "{{core}}" --dist "{{dist}}"

package-check: build artifact-check install-smoke

format:
    vx --no-auto-install --cache-mode offline uv@0.12.7 run --no-project --python "{{python}}" -m ruff format src tests scripts examples
    vx --no-auto-install --cache-mode offline uv@0.12.7 run --no-project --python "{{python}}" -m ruff check --fix src tests scripts examples

public-core-wheel := env_var_or_default("AURORAVIEW_PUBLIC_CORE_WHEEL", "")
public-core-sha := env_var_or_default("AURORAVIEW_PUBLIC_CORE_SHA256", "")
typing-wheel := env_var_or_default("AURORAVIEW_TYPING_WHEEL", "")
# Windows PowerShell drops an empty quoted argument to a native executable.
typing-arg := if typing-wheel == "" { "" } else { '--typing-wheel "' + typing-wheel + '"' }

# Separate published runtime gate; never inject source Core.
published-core-check:
    vx --no-auto-install --cache-mode offline uv@0.12.7 run --no-project --python "{{python}}" scripts/published_core_smoke.py --core-wheel "{{public-core-wheel}}" --core-sha256 "{{public-core-sha}}" {{typing-arg}} --dist "{{dist}}"
