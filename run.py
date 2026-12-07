"""Entry point for the LLM log classifier.

Usage:
    python run.py test         # offline parser tests, no API calls
    python run.py benchmark    # one pass over all test cases
    python run.py stability    # three passes, compare verdicts per case
    python run.py injection    # prompt-injection check (case 11)
    python run.py all          # test, then benchmark, stability, injection
"""

import argparse
import subprocess
import sys


def cmd_test() -> int:
    print("=== Offline parser tests ===")
    return subprocess.call([sys.executable, "-m", "pytest", "-v"])


def cmd_benchmark() -> int:
    from src.config import MODEL
    from run_tests import run_benchmark

    print("=== Benchmark ===")
    run_benchmark(model=MODEL)
    return 0


def cmd_stability() -> int:
    from check_stability import check_stability
    from src.config import MODEL

    print("=== Stability (3 runs) ===")
    check_stability(runs=3, model=MODEL)
    return 0


def cmd_injection() -> int:
    from src.config import MODEL
    from injection_check import run_injection_test

    print("=== Injection test ===")
    run_injection_test(model=MODEL)
    return 0


def cmd_all() -> int:
    # Stop early if the offline tests fail: there is no point spending API quota
    # on a parser that is already broken.
    if cmd_test() != 0:
        print("\nOffline tests failed. Stopping before any API calls.")
        return 1
    cmd_benchmark()
    cmd_stability()
    cmd_injection()
    return 0


COMMANDS = {
    "test": cmd_test,
    "benchmark": cmd_benchmark,
    "stability": cmd_stability,
    "injection": cmd_injection,
    "all": cmd_all,
}


def main() -> int:
    parser = argparse.ArgumentParser(description="LLM log classifier runner")
    parser.add_argument("command", choices=COMMANDS.keys(), help="which step to run")
    args = parser.parse_args()
    return COMMANDS[args.command]()


if __name__ == "__main__":
    sys.exit(main())