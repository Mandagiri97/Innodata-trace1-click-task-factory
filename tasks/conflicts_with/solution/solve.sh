#!/bin/bash
# Oracle solution: apply the reference patch to the repository.
set -e
cd /app
git apply --whitespace=nowarn/solution/solution.patch
