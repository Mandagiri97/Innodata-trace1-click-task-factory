#!/bin/bash
# Oracle solution: apply the reference patch to the repository.
set -e
cd /app
git apply /solution/solution.patch
