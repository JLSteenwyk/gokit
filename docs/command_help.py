"""Render the real argument parser without executing commands at build time."""

import argparse

from docutils import nodes
from docutils.parsers.rst import Directive

from gokit.cli.main import build_parser


class CommandHelp(Directive):
    required_arguments = 1

    def run(self):
        parser = build_parser()
        commands = next(action for action in parser._actions
                        if isinstance(action, argparse._SubParsersAction))
        help_text = commands.choices[self.arguments[0]].format_help()
        return [nodes.literal_block(help_text, help_text, language="text")]


def setup(app):
    app.add_directive("command-help", CommandHelp)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
