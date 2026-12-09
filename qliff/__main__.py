"""
`python -m qliff status` (and the `qliff` console script): the machine facts that decide qliff's speed. `qliff tune`
measures this machine's best speed settings and saves them for later runs.
"""

import sys


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args == ["tune"]:
        from ._tune import tune

        return 0 if tune() else 1

    if args != ["status"]:
        print("usage: qliff status | qliff tune", file=sys.stderr)

        return 2

    from ._status import status

    print(status())

    return 0


if __name__ == "__main__":
    sys.exit(main())
