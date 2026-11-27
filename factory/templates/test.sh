#!/bin/bash
# Verifier: runs after the agent (or the nop/oracle agent) finishes. Always writes a reward.
set +e
mkdir -p /logs/verifier
cd /app || exit 0

# Put the feature tests next to click's own tests (they replace any same-named file).
cp /tests/test_feature_*.py /app/tests/

timeout 800 python -m pytest -p no:cacheprovider -q --junitxml=/logs/verifier/junit.xml tests \
  > /logs/verifier/pytest.log 2>&1

python3 /tests/grade.py --junit /logs/verifier/junit.xml \
  --f2p /tests/fail_to_pass.json --p2p /tests/pass_to_pass.json \
  --root /app --out /logs/verifier

[ -f /logs/verifier/reward.txt ] || echo 0.0 > /logs/verifier/reward.txt
exit 0