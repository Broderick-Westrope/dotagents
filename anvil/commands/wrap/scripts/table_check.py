#!/usr/bin/env python3
"""Report Markdown table rows whose cell count differs from their table's header.

A health check runs it on every register it edited. Escaped pipes (\\|) don't split cells.

  table_check.py <file>...
"""

import re
import sys


def main():
    if len(sys.argv) < 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    bad = 0
    for path in sys.argv[1:]:
        header = None
        with open(path) as handle:
            for number, line in enumerate(handle, 1):
                if not line.startswith("|"):
                    header = None
                    continue
                cells = len(re.split(r"(?<!\\)\|", line.strip())) - 2
                if header is None:
                    header = cells
                elif cells != header and not line.startswith("|---"):
                    bad += 1
                    print("{}:{}: {} cells, header has {}: {}".format(path, number, cells, header, line[:80].rstrip()))
    print("{} malformed rows".format(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
