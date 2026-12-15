#!/usr/bin/env python3
"""Generate or validate the Clash/Mihomo provider fragment."""

from __future__ import annotations

from common import common_parser, run_generator


def main() -> int:
    parser = common_parser(__doc__ or "Build Clash configuration")
    return run_generator("clash", parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
