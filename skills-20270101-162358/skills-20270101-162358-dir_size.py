#!/usr/bin/env python3
import argparse
import os
import stat
import sys


def main():
    parser = argparse.ArgumentParser(description="Report the total size of files in a directory.")
    parser.add_argument("directory", help="directory to scan recursively")
    args = parser.parse_args()

    try:
        if not stat.S_ISDIR(os.stat(args.directory).st_mode):
            print(f"Error: not a directory: {args.directory}", file=sys.stderr)
            return 1

        def raise_error(error):
            raise error

        total = 0
        for root, _, files in os.walk(args.directory, onerror=raise_error):
            for name in files:
                info = os.stat(os.path.join(root, name), follow_symlinks=False)
                if stat.S_ISREG(info.st_mode):
                    total += info.st_size
    except FileNotFoundError as error:
        print(f"Error: path not found: {error.filename}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"Total size: {total} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
