"""Split shell text into commands, each a list of words with their line numbers.

This reads text; it does not evaluate it. Quotes are removed, comments, here-document
bodies and redirections are dropped, and the commands inside ``$(...)``, backticks and
parentheses are returned as commands of their own. Variables stay as written.

A ``\\r`` counts as a space that ends a source line: it stands for a line break that
was folded away before the shell saw the text (a YAML folded scalar).
"""

import re
from typing import NamedTuple


class Word(NamedTuple):
    text: str
    line: int


_REDIRECT = re.compile(r"&>>|&>|<<<|<<-|<<|>>|>&|<&|>\||<>|>|<")


class _Command:
    """The command being read: its finished words and the one in progress."""

    def __init__(self) -> None:
        self.words: list[Word] = []
        self.parts: list[str] | None = None
        self.line = 0
        self.redirect = ""  # the operator whose target is the next word

    def add(self, text: str, line: int) -> None:
        if self.parts is None:
            self.parts, self.line = [], line
        self.parts.append(text)


class _Lexer:
    def __init__(self, text: str, line: int) -> None:
        self.text = text
        self.pos = 0
        self.line = line
        self.commands: list[list[Word]] = []
        self.heredocs: list[tuple[str, bool]] = []  # (delimiter, strips tabs)

    def read(self, closer: str = "") -> None:
        """Read commands up to ``closer`` (consumed) or the end of the text."""
        command = _Command()
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char == closer:
                self.pos += 1
                break
            self._step(command, char)
        self._end_command(command)

    def _step(self, command: _Command, char: str) -> None:
        if char in " \t\r":
            self._end_word(command)
            self.line += char == "\r"
            self.pos += 1
        elif char == "\n":
            self._newline(command)
        elif self.text.startswith("((", self.pos):
            self._skip_arithmetic()
        elif char == "#" and command.parts is None:
            end = self.text.find("\n", self.pos)
            self.pos = len(self.text) if end < 0 else end
        elif char in "<>" or self.text.startswith("&>", self.pos):
            self._redirect(command)
        elif char in ";|&()":
            self._end_command(command)
            self.pos += 1
            if char == "(":
                self.read(")")
        else:
            self._word_part(command, char)

    def _word_part(self, command: _Command, char: str) -> None:
        line = self.line
        if char == "\\":
            escaped = self.text[self.pos + 1 : self.pos + 2]
            self.pos += 2
            if escaped == "\n":
                self.line += 1
            else:
                command.add(escaped, line)
        elif char == "'":
            command.add(self._single_quoted(), line)
        elif char == '"':
            command.add(self._double_quoted(), line)
        elif self._substitution():
            command.add("$()", line)
        else:
            command.add(char, line)
            self.pos += 1

    def _substitution(self) -> bool:
        """Read a ``$(...)`` or backtick substitution starting here, if there is one."""
        if self.text.startswith("$((", self.pos):
            self.pos += 1
            self._skip_arithmetic()
            return True
        for opener, closer in (("$(", ")"), ("`", "`")):
            if self.text.startswith(opener, self.pos):
                self.pos += len(opener)
                self.read(closer)
                return True
        return False

    def _skip_arithmetic(self) -> None:
        """Skip ``((...))``, where ``<<`` is a shift and not a here-document."""
        depth = 0
        while self.pos < len(self.text):
            char = self.text[self.pos]
            depth += {"(": 1, ")": -1}.get(char, 0)
            self.line += char in "\n\r"
            self.pos += 1
            if depth == 0:
                return

    def _single_quoted(self) -> str:
        end = self.text.find("'", self.pos + 1)
        end = len(self.text) if end < 0 else end
        body = self.text[self.pos + 1 : end]
        self.pos = end + 1
        self.line += body.count("\n") + body.count("\r")
        return body

    def _double_quoted(self) -> str:
        parts: list[str] = []
        self.pos += 1
        while self.pos < len(self.text) and self.text[self.pos] != '"':
            if self.text[self.pos] == "\\":
                escaped = self.text[self.pos + 1 : self.pos + 2]
                self.line += escaped == "\n"
                parts.append("" if escaped == "\n" else escaped)
                self.pos += 2
            elif self._substitution():
                parts.append("$()")
            else:
                self.line += self.text[self.pos] in "\n\r"
                parts.append(self.text[self.pos])
                self.pos += 1
        self.pos += 1
        return "".join(parts)

    def _redirect(self, command: _Command) -> None:
        match = _REDIRECT.match(self.text, self.pos)
        assert match
        if command.parts is not None and "".join(command.parts).isdigit():
            command.parts = None  # the file descriptor in ``2>``
        self._end_word(command)
        self.pos = match.end()
        # ``>(...)`` is a process substitution, not a target word.
        if not self.text.startswith("(", self.pos):
            command.redirect = match[0]

    def _newline(self, command: _Command) -> None:
        self._end_command(command)
        self.pos += 1
        self.line += 1
        for delimiter, strips_tabs in self.heredocs:
            self._skip_heredoc(delimiter, strips_tabs)
        self.heredocs.clear()

    def _skip_heredoc(self, delimiter: str, strips_tabs: bool) -> None:
        while self.pos < len(self.text):
            end = self.text.find("\n", self.pos)
            end = len(self.text) if end < 0 else end
            body = self.text[self.pos : end]
            self.pos = end + 1
            self.line += 1
            if (body.lstrip("\t") if strips_tabs else body) == delimiter:
                return

    def _end_word(self, command: _Command) -> None:
        if command.parts is None:
            return
        text = "".join(command.parts)
        command.parts = None
        if command.redirect in ("<<", "<<-"):
            self.heredocs.append((text, command.redirect == "<<-"))
        elif not command.redirect:
            command.words.append(Word(text, command.line))
        command.redirect = ""

    def _end_command(self, command: _Command) -> None:
        self._end_word(command)
        if command.words:
            self.commands.append(command.words)
        command.words, command.redirect = [], ""


def commands(text: str, line: int = 1) -> list[list[Word]]:
    """The commands in ``text``, whose first line is numbered ``line``."""
    lexer = _Lexer(text, line)
    lexer.read()
    return lexer.commands
