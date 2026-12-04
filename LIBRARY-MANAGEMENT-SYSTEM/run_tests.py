import sys
from tests import run_all_tests

if __name__ == "__main__":
    print("=" * 70)
    print("RUNNING CAMPUSSOLVE LIBRARY APPLICATION UNIT TESTS")
    print("=" * 70)
    success = run_all_tests()
    print("=" * 70)
    if success:
        print("ALL TESTS PASSED SUCCESSFULLY! (100% PASS RATE)")
    else:
        print("TEST FAILURES DETECTED!")
    print("=" * 70)
    sys.exit(0 if success else 1)
