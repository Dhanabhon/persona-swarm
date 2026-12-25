"""CLI entry point for validate-config."""

import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from swarm import main

if __name__ == "__main__":
    raise SystemExit(main("validate-config"))
