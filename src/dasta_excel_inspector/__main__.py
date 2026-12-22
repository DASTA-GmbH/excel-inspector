"""Print counts and locations, never cell contents."""
import json
import sys
from . import UnsupportedWorkbook, inspect_xlsx

def main():
    if len(sys.argv) != 2:
        print("Usage: dasta-excel-inspector FILE.xlsx", file=sys.stderr)
        return 2
    try:
        report = inspect_xlsx(sys.argv[1])
    except UnsupportedWorkbook:
        print("Incomplete inspection. Check the file format and limits.", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())
