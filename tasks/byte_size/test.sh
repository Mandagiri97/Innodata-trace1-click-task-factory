#!/bin/bash
# Verifier entrypoint: run feature tests + regression suite, then compute reward.
set +e

mkdir -p /logs/verifier/pytest

cd /app || exit 0
export PYTHONPATH=/app/src${PYTHONPATH:+:$PYTHONPATH}

cp /tests/test_feature_*.py /app/tests/

timeout 800 python -m pytest -p no:cacheprovider -q \
  --junitxml=/logs/verifier/junit.xml tests \
  > /logs/verifier/pytest/log 2>&1

python3 /tests/grade.py \
  --junit /logs/verifier/junit.xml \
  --f2p /tests/fail_to_pass.json \
  --p2p /tests/pass_to_pass.json \
  --root /app \
  --out /logs/verifier

if [ ! -f /logs/verifier/reward.txt ]; then
    echo 0.0 > /logs/verifier/reward.txt
fi

exit 0