"""Compare two CSV files: text cells must be identical, numbers may differ by at most 1e-9.
The last digit of a floating-point result depends on the versions of Python and numpy.
Usage: python scripts/same_csv.py rebuilt.csv stored.csv   (exit code 0 if they agree)
"""
import csv, sys

TOL = 1e-9


def same(a, b, tol=TOL):
    with open(a, newline="", encoding="utf-8") as fa, open(b, newline="", encoding="utf-8") as fb:
        A, B = list(csv.reader(fa)), list(csv.reader(fb))
    if len(A) != len(B):
        return False
    for ra, rb in zip(A, B):
        if len(ra) != len(rb):
            return False
        for x, y in zip(ra, rb):
            if x != y:
                try:
                    if not abs(float(x) - float(y)) <= tol:
                        return False
                except ValueError:
                    return False
    return True


if __name__ == "__main__":
    sys.exit(0 if same(sys.argv[1], sys.argv[2]) else 1)
