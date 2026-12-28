
#!/bin/bash

set -o pipefail

PROJECT_ROOT="$(pwd)"
TIMESTAMP="$(date '+%Y%m%d_%H%M%S')"
LOG_DIR="${PROJECT_ROOT}/logs/test-results/${TIMESTAMP}"

mkdir -p "${LOG_DIR}"

SUMMARY_FILE="${LOG_DIR}/validation_summary.txt"

echo "==========================================" | tee "${SUMMARY_FILE}"
echo "RAG Platform - Full Validation" | tee -a "${SUMMARY_FILE}"
echo "Timestamp: ${TIMESTAMP}" | tee -a "${SUMMARY_FILE}"
echo "Project: ${PROJECT_ROOT}" | tee -a "${SUMMARY_FILE}"
echo "==========================================" | tee -a "${SUMMARY_FILE}"

run_check() {
    CHECK_NAME="$1"
    LOG_FILE="$2"
    shift 2

    echo ""
    echo "Running: ${CHECK_NAME}"
    echo "Log: ${LOG_FILE}"


    "$@" 2>&1 | tee "${LOG_FILE}"
    EXIT_CODE=${PIPESTATUS[0]}

    if [ "${EXIT_CODE}" -eq 0 ]; then
        RESULT="PASS"
    else
        RESULT="FAIL"
    fi

    echo "${CHECK_NAME}: ${RESULT} (exit code: ${EXIT_CODE})" \
        | tee -a "${SUMMARY_FILE}"

    echo ""
}

# 1. Full pytest regression suite
run_check \
    "Full Pytest Regression" \
    "${LOG_DIR}/pytest.log" \
    uv run pytest -v --junitxml="${LOG_DIR}/pytest-results.xml"

# 2. Ruff linting
run_check \
    "Ruff Lint" \
    "${LOG_DIR}/ruff.log" \
    uv run ruff check src tests

# 3. Mypy type checking
run_check \
    "Mypy Type Checking" \
    "${LOG_DIR}/mypy.log" \
    uv run mypy src

echo ""
echo "==========================================" | tee -a "${SUMMARY_FILE}"
echo "Validation completed." | tee -a "${SUMMARY_FILE}"
echo "Results directory: ${LOG_DIR}" | tee -a "${SUMMARY_FILE}"
echo "==========================================" | tee -a "${SUMMARY_FILE}"

if grep -q "FAIL" "${SUMMARY_FILE}"; then
    exit 1
fi

exit 0
