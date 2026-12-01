import argparse
import os


class Args:
    def __init__(self, argv: list[str] | None = None):
        parser = argparse.ArgumentParser(
            description="TONTO (Textual Ontology Language) syntactic and semantic analyzer"
        )
        parser.add_argument("source_path", help="Path to a .tonto source file or directory")
        parser.add_argument(
            "--no-color",
            action="store_true",
            help="Disable colored output",
        )
        args = parser.parse_args(argv)
        self.source_path: str = args.source_path
        self.no_color: bool = args.no_color or "NO_COLOR" in os.environ
