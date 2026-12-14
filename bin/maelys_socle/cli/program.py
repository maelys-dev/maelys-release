# SPDX-License-Identifier: MPL-2.0
"""The program: maelys_cli's, with the private environment validated before any handler runs."""
from __future__ import annotations

import maelys_cli as cli
from maelys_cli import Invocation

from .. import host


class SocleProgram(cli.Program):
    """Validate the private environment inside the contract, before any handler."""

    def _value_candidates(self, value: dict) -> list:
        # The pinned framework treats "completion" as a matched command before
        # checking its child pattern. Offer the child word at the shell operand,
        # both through __complete and in the generated shell tables.
        candidates = super()._value_candidates(value)
        if value is self.command_by_id("completion")["operands"][0]:
            return [*candidates, self.command_by_id("completion.install")["pattern"][1]]
        return candidates

    def parse(self, argv: list) -> tuple[Invocation, dict]:
        invocation, command = super().parse(argv)

        def checked(invocation: Invocation):
            host.HOST._self_test()
            return command["handler"](invocation)

        return invocation, {**command, "handler": checked}
