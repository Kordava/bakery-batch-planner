# Bakery Batch Planner

A baker can choose one batch before demand is known. In the synthetic example, demand is 50 or 100. The best expected profit comes from baking 100, while requiring at least 80 profit in each scenario changes the choice to 60.

[Run and verify the demo](#run-and-verify-the-demo)

## Run and verify the demo

Verified on Linux with CPython 3.12.3, pip 24.0, and setuptools 80.9.0. The build interpreter needs setuptools 68 or newer. The installed command uses only the Python standard library.

Open Bash in the checkout root and install a wheel into a temporary environment. The commands below run the installed CLI from outside the checkout.

```bash
PROJECT="$(pwd)"
RUN_DIR="$(mktemp -d)"
python3.12 -m pip wheel --no-build-isolation --no-deps --wheel-dir "$RUN_DIR" .
python3.12 -m venv "$RUN_DIR/venv"
. "$RUN_DIR/venv/bin/activate"
python -m pip install --no-index --no-deps "$RUN_DIR"/*.whl
cd "$RUN_DIR"
```

```bash
bakery-batch-planner "$PROJECT/examples/demand.json" > unconstrained.json
bakery-batch-planner "$PROJECT/examples/demand.json" --minimum-profit 80 > constrained.json
python -c 'import json; from decimal import Decimal as D; a,b=[json.load(open(p)) for p in ("unconstrained.json","constrained.json")]; assert [(r["batch"],D(r["expected_profit"]),D(r["worst_profit"])) for r in (a,b)] == [(100,120,0),(60,104,80)]; print("Batch and profits match for both plans")'
if bakery-batch-planner "$PROJECT/examples/demand.json" --minimum-profit 101 > infeasible.json; then exit 1; else test "$?" -eq 1; fi
python -c 'import json; assert json.load(open("infeasible.json")) == {"status": "infeasible"}'
```

Supply one product, at most 10,000 units of capacity, and between one and 100 demand scenarios. Positive scenario weights with up to six decimal places sum to exactly one. Prices, costs, and the optional floor support two decimal places. Unsold units earn no revenue. Output money fields are exact decimal strings. The command exits with status 1 when no batch meets the floor.

## Engineering decision

Planning independently for each demand scenario assumes the baker already knows demand. The planner evaluates each single integer batch across all scenarios, filters by worst-case profit, and maximizes expected profit. A tie selects the smaller batch.

See the [implementation](src/bakery_batch_planner.py) and the [regression tests](tests/test_cli.py).

## Run the tests

Run the full suite from the same temporary directory with its environment active.

```bash
python -m unittest discover -s "$PROJECT/tests" -v
```
