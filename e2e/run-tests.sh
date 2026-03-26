#!/bin/bash

# Playwright Test Runner Script for ComicsApp E2E Tests

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}Comics App - Playwright E2E Test Suite${NC}\n"

# Parse arguments
if [ "$1" == "ui" ]; then
  echo "Starting Playwright in UI mode..."
  npx playwright test --ui
elif [ "$1" == "debug" ]; then
  echo "Starting Playwright in debug mode..."
  npx playwright test --debug
elif [ "$1" == "headed" ]; then
  echo "Running tests in headed mode (browser visible)..."
  npx playwright test --headed
elif [ "$1" == "report" ]; then
  echo "Opening test report..."
  npx playwright show-report
elif [ "$1" == "codegen" ]; then
  echo "Starting Codegen to record new tests..."
  echo "Recording against http://localhost:5000"
  npx playwright codegen http://localhost:5000
else
  echo "Running Playwright tests..."
  npx playwright test
fi

echo -e "\n${GREEN}Test run complete!${NC}"
