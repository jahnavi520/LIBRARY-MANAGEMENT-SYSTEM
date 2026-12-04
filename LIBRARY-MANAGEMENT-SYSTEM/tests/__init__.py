import unittest
import sys
from pathlib import Path

def run_all_tests() -> bool:
    """Run all unit test cases in tests directory."""
    test_loader = unittest.TestLoader()
    test_dir = Path(__file__).resolve().parent
    suite = test_loader.discover(start_dir=str(test_dir), pattern="test_*.py")

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
