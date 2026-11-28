#!/bin/bash
# Mutation test: break the solution in small ways; the tests must fail each time.
source ~/innodata-factory/.clickenv/bin/activate
CLICK=~/innodata-factory/click
TASK=~/innodata-factory/tasks/click-feature-1
cd "$CLICK" && git checkout -q -- . && git apply "$TASK/solution/solution.patch" || exit 1

run_mutant() {
  local name="$1" file="$2" expr="$3"
  cp "$file" /tmp/mutant_backup
  sed -i "$expr" "$file"
  if cmp -s "$file" /tmp/mutant_backup; then
    echo "SKIPPED  $name (edit changed nothing)"
    return
  fi
  if (cd "$TASK" && pytest -q -p no:cacheprovider tests/test_feature.py >/tmp/mutant.log 2>&1); then
    echo "SURVIVED $name  <-- tests did not notice"
  else
    echo "KILLED   $name -> $(tail -1 /tmp/mutant.log)"
  fi
  cp /tmp/mutant_backup "$file"
}

T=src/click/types.py
run_mutant "1 float instead of exact decimal" $T 's#decimal.Decimal(text)#decimal.Decimal(float(text))#'
run_mutant "2 NaN and infinity allowed"       $T 's# or not result.is_finite()##'
run_mutant "3 wrong exception caught"         $T 's#except decimal.InvalidOperation:#except ValueError:#'
run_mutant "4 error message changed"          $T 's#is not a valid decimal.#is not a valid number.#'
run_mutant "5 Decimal passthrough removed"    $T 's#if isinstance(value, decimal.Decimal):#if False:#'
run_mutant "6 wrong type name"                $T 's#name = "decimal"#name = "number"#'
run_mutant "7 not exported from click"        src/click/__init__.py '/import DECIMAL as DECIMAL/d'

cp $T /tmp/mutant_backup
sed -i 's#^import abc$#import abc\nimport decimal#' $T
if pytest -q -p no:cacheprovider tests/test_imports.py >/tmp/m8.log 2>&1; then
  echo "SURVIVED 8 top-level import decimal  <-- regression test did not notice"
else
  echo "KILLED   8 top-level import decimal (by click's own test_imports) -> $(tail -1 /tmp/m8.log)"
fi
cp /tmp/mutant_backup $T

git checkout -q -- .
echo "click folder restored: [$(git status --short)]"
