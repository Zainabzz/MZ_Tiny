"""
Run MZ Tiny tests.

Each test has:
    name.tiny       Tiny source code
    name.expected   Expected output or error message

Error tests also have:
    name.exit       Expected exit code: 1

Successful tests default to exit code 0.

Run with:
    python test.py
"""

import subprocess
import sys
from pathlib import Path


def normalize(text):
    """Allow Windows/Linux newlines and an optional final newline."""
    return text.replace("\r\n", "\n").rstrip("\n")


def main():
    project_folder = Path(__file__).resolve().parent
    tests_folder = project_folder / "tests"
    runner = project_folder / "tiny.py"

    test_files = sorted(tests_folder.glob("*.tiny"))

    if not test_files:
        print("No .tiny test programs found in the tests folder.")
        return 1

    passed = 0

    for source_file in test_files:
        expected_file = source_file.with_suffix(".expected")
        exit_file = source_file.with_suffix(".exit")

        try:
            expected_output = expected_file.read_text(
                encoding="utf-8-sig"
            )

            expected_exit = 0
            if exit_file.exists():
                expected_exit = int(
                    exit_file.read_text(
                        encoding="utf-8-sig"
                    ).strip()
                )

        except (OSError, UnicodeError, ValueError) as error:
            print(f"FAIL {source_file.name}")
            print(f"  Cannot read test expectations: {error}")
            continue

        try:
            result = subprocess.run(
                [
                    sys.executable,
                    str(runner),
                    str(source_file),
                ],
                cwd=project_folder,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                encoding="utf-8",
                errors="replace",
                timeout=10,
            )

        except subprocess.TimeoutExpired:
            print(f"FAIL {source_file.name}")
            print("  Program exceeded the 10-second test timeout.")
            continue

        except OSError as error:
            print(f"FAIL {source_file.name}")
            print(f"  Could not start the program: {error}")
            continue

        output_matches = (
            normalize(result.stdout) == normalize(expected_output)
        )
        exit_matches = result.returncode == expected_exit

        if output_matches and exit_matches:
            passed += 1
            print(f"PASS {source_file.name}")
        else:
            print(f"FAIL {source_file.name}")
            print(f"  Expected exit code: {expected_exit}")
            print(f"  Actual exit code:   {result.returncode}")

            if not output_matches:
                print("  Expected output:")
                print(expected_output.rstrip("\n"))
                print("  Actual output:")
                print(result.stdout.rstrip("\n"))

    print(f"\n{passed} of {len(test_files)} tests passed.")
    return 0 if passed == len(test_files) else 1


if __name__ == "__main__":
    sys.exit(main())