import sys

from tontoc.args import Args
from tontoc.colors import Style
from tontoc.lib import analyze
from tontoc.reader import read_source


def handle_analyze(args: Args) -> int:
    color_enabled = not args.no_color
    try:
        sources = read_source(args.source_path)
    except (FileNotFoundError, IsADirectoryError, NotADirectoryError) as err:
        prefix = Style.BOLD(
            "error:", Style.BRIGHT_RED, enabled=sys.stderr.isatty() and color_enabled
        )
        print(f"{prefix} {err}", file=sys.stderr)
        return 1

    report = analyze(sources, color=sys.stdout.isatty() and color_enabled)
    print(report)
    return 0


def run(argv: list[str] | None = None) -> int:
    args = Args(argv)
    return handle_analyze(args)
