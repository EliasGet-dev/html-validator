#!/usr/bin/env python3
"""
HTML File Validator  -  Data Structures and Algorithms assignment

The program works in three layers:

    1. Tokenizer      turns the raw text into tokens (text, open tag, close tag,
                      comment, doctype) and tracks line numbers.
    2. Stack          our own linked-list stack (push / pop / peek / is_empty)
                      that remembers every currently-open tag.
    3. HTMLValidator  receives tokens one at a time and checks the assignment
                      rules, using the stack for last-in-first-out tag matching.

"""

import sys


WHITESPACE = " \t\n\r\f"
LETTERS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
DIGITS = "0123456789"
VOID_ELEMENTS = ("br", "hr", "img", "meta", "link", "input")


def is_space(ch):
    return ch != "" and ch in WHITESPACE


def is_name_start(ch):
    return ch != "" and ch in LETTERS


def is_name_char(ch):
    return ch != "" and (ch in LETTERS or ch in DIGITS or ch == "-")


def is_attr_start(ch):
    return ch != "" and (ch in LETTERS or ch == "_" or ch == ":")


def is_attr_char(ch):
    return ch != "" and (ch in LETTERS or ch in DIGITS or ch in "-_:.")


class HTMLError(Exception):
    """A rule violation or malformed markup, tied to a line number."""

    def __init__(self, line, message):
        Exception.__init__(self, message)
        self.line = line
        self.message = message


class _Node:
    def __init__(self, name, line, below):
        self.name = name
        self.line = line
        self.below = below


class Stack:
    """LIFO stack of open tags.  Every operation is O(1)."""

    def __init__(self):
        self._top = None

    def is_empty(self):
        return self._top is None

    def push(self, name, line):
        self._top = _Node(name, line, self._top)

    def peek(self):
        if self._top is None:
            raise IndexError("peek from empty stack")
        return self._top

    def pop(self):
        if self._top is None:
            raise IndexError("pop from empty stack")
        node = self._top
        self._top = node.below
        return node


TEXT, OPEN, CLOSE, COMMENT, DOCTYPE = "TEXT", "OPEN", "CLOSE", "COMMENT", "DOCTYPE"


class Token:
    def __init__(self, kind, line, name="", text="", self_closing=False, attrs=None):
        self.kind = kind
        self.line = line
        self.name = name
        self.text = text
        self.self_closing = self_closing
        self.attrs = attrs or []


class Tokenizer:
    """
    Walks through the source once, left to right, handing out one token per
    call to next_token().
    """

    def __init__(self, source):
        self.src = source
        self.pos = 0
        self.line = 1


    def _char(self, i):
        """Character at index i, or "" if i is past the end of the file."""
        if 0 <= i < len(self.src):
            return self.src[i]
        return ""

    def _line_at(self, i):
        """Line number of index i (i must be >= self.pos)."""
        return self.line + self.src.count("\n", self.pos, i)

    def _advance_to(self, new_pos):
        """Consume everything up to new_pos, counting the newlines we skip."""
        self.line += self.src.count("\n", self.pos, new_pos)
        self.pos = new_pos


    def next_token(self):
        """Return the next Token, or None at the end of the file."""
        if self.pos >= len(self.src):
            return None

        if self.src[self.pos] != "<":
            return self._read_text()

        if self.src.startswith("<!--", self.pos):
            return self._read_comment()
        if self.src[self.pos:self.pos + 9].upper() == "<!DOCTYPE":
            return self._read_doctype()

        nxt = self._char(self.pos + 1)
        if nxt == "/":
            return self._read_closing_tag()
        if is_name_start(nxt):
            return self._read_opening_tag()
        if nxt == "":
            raise HTMLError(self.line, "Unfinished markup: the file ends right after '<'")
        if nxt == "!" or nxt == "?":
            raise HTMLError(self.line, "Unsupported markup '<" + nxt + "...'; "
                            "only comments and <!DOCTYPE html> are allowed")
        raise HTMLError(self.line, "Literal '<' in text; write &lt; instead")


    def _read_text(self):
        end = self.src.find("<", self.pos)
        if end == -1:
            end = len(self.src)
        text = self.src[self.pos:end]
        leading = len(text) - len(text.lstrip(WHITESPACE))
        line = self.line + text.count("\n", 0, leading)
        self._advance_to(end)
        return Token(TEXT, line, text=text)

    def _read_comment(self):
        start_line = self.line
        end = self.src.find("-->", self.pos + 4)
        if end == -1:
            raise HTMLError(start_line, "Unterminated comment: no closing -->")
        self._advance_to(end + 3)
        return Token(COMMENT, start_line)

    def _read_doctype(self):
        start_line = self.line
        end = self.src.find(">", self.pos)
        if end == -1:
            raise HTMLError(start_line, "Unterminated doctype: no closing >")
        inner = self.src[self.pos + 9:end]
        ok = (inner != "" and inner[0] in WHITESPACE
              and inner.strip(WHITESPACE).lower() == "html")
        if not ok:
            raise HTMLError(start_line, "Malformed doctype; expected <!DOCTYPE html>")
        self._advance_to(end + 1)
        return Token(DOCTYPE, start_line)

    def _read_closing_tag(self):
        line = self.line
        i = self.pos + 2
        if not is_name_start(self._char(i)):
            raise HTMLError(line, "Malformed closing tag: expected a tag name after '</'")
        j = i
        while is_name_char(self._char(j)):
            j += 1
        name = self.src[i:j].lower()
        while is_space(self._char(j)):
            j += 1
        ch = self._char(j)
        if ch == "":
            raise HTMLError(line, f"Unfinished closing tag </{name}: the file ends before '>'")
        if ch != ">":
            raise HTMLError(line, f"Malformed closing tag </{name}: unexpected character "
                            f"{ch!r} (closing tags cannot have attributes)")
        self._advance_to(j + 1)
        return Token(CLOSE, line, name=name)

    def _read_opening_tag(self):
        line = self.line
        src = self.src
        i = self.pos + 1
        j = i
        while is_name_char(self._char(j)):
            j += 1
        name = src[i:j].lower()
        i = j
        attrs = []
        self_closing = False

        while True:
            space_start = i
            while is_space(self._char(i)):
                i += 1
            had_space = i > space_start
            ch = self._char(i)

            if ch == "":
                raise HTMLError(line, f"Unfinished tag <{name}>: the file ends before '>'")
            if ch == ">":
                i += 1
                break
            if ch == "/":
                if self._char(i + 1) == ">":
                    self_closing = True
                    i += 2
                    break
                raise HTMLError(self._line_at(i), f"Malformed tag <{name}>: '/' must be followed directly by '>'")
            if ch == "<":
                raise HTMLError(line, f"Unfinished tag <{name}>: found '<' before the closing '>'")
            if not had_space:
                raise HTMLError(self._line_at(i), f"Malformed tag <{name}>: unexpected character {ch!r}")
            if not is_attr_start(ch):
                raise HTMLError(self._line_at(i), f"Malformed tag <{name}>: invalid attribute name "
                                f"starting with {ch!r}")

            k = i
            while is_attr_char(self._char(k)):
                k += 1
            attr_name = src[i:k].lower()
            i = k

            m = i
            while is_space(self._char(m)):
                m += 1
            if self._char(m) != "=":
                attrs.append((attr_name, None))
                continue
            m += 1
            while is_space(self._char(m)):
                m += 1
            quote = self._char(m)
            if quote == "":
                raise HTMLError(line, f"Unfinished tag <{name}>: the file ends before '>'")
            if quote != '"' and quote != "'":
                raise HTMLError(self._line_at(m), f"Attribute '{attr_name}' in <{name}> "
                                "needs a value in single or double quotes")
            close = src.find(quote, m + 1)
            if close == -1:
                raise HTMLError(self._line_at(m), f"Unterminated attribute value in <{name}>: "
                                f"missing closing {quote}")
            attrs.append((attr_name, src[m + 1:close]))
            i = close + 1

        self._advance_to(i)
        return Token(OPEN, line, name=name, self_closing=self_closing, attrs=attrs)


class HTMLValidator:
    """Applies the assignment rules to a stream of tokens."""

    def __init__(self):
        self.stack = Stack()
        self.doctype_seen = False
        self.root_seen = False
        self.root_closed = False
        self.html_children = 0

    def handle(self, token):
        if token.kind == TEXT:
            self._on_text(token)
        elif token.kind == OPEN:
            self._on_open(token)
        elif token.kind == CLOSE:
            self._on_close(token)
        elif token.kind == DOCTYPE:
            self._on_doctype(token)


    def _on_doctype(self, token):
        if self.doctype_seen:
            raise HTMLError(token.line, "Only one <!DOCTYPE html> is allowed")
        self.doctype_seen = True


    def _on_text(self, token):
        if token.text.strip(WHITESPACE) == "":
            return
        if self.stack.is_empty():
            raise HTMLError(token.line, "Text outside the <html> root is not allowed")
        parent = self.stack.peek().name
        if parent == "html":
            raise HTMLError(token.line, "Text is not allowed directly inside <html>; "
                            "put it inside <head> or <body> content")
        if parent == "head":
            raise HTMLError(token.line, "Text is not allowed directly inside <head>; "
                            "put it inside an element such as <title>")


    def _on_open(self, token):
        name, line = token.name, token.line

        if self.stack.is_empty():
            if self.root_closed:
                raise HTMLError(line, f"Unexpected <{name}> after </html>; "
                                "the document must have a single <html> root")
            if not self.doctype_seen:
                raise HTMLError(line, f"Missing <!DOCTYPE html> before <{name}>")
            if name != "html":
                raise HTMLError(line, f"Expected the <html> root element, found <{name}>")
            self.root_seen = True
        else:
            parent = self.stack.peek().name
            if name == "html":
                raise HTMLError(line, "<html> may only appear once, as the root element")
            if parent == "html":
                if self.html_children == 0 and name != "head":
                    raise HTMLError(line, f"Expected <head> as the first child of <html>, found <{name}>")
                if self.html_children == 1 and name != "body":
                    raise HTMLError(line, f"Expected <body> as the second child of <html>, found <{name}>")
                if self.html_children >= 2:
                    raise HTMLError(line, "<html> must have exactly two children "
                                    f"(<head> then <body>); found extra <{name}>")
                self.html_children += 1
            elif name == "head" or name == "body":
                raise HTMLError(line, f"<{name}> is only allowed as a direct child of <html>")

        if name in VOID_ELEMENTS:
            return
        if token.self_closing:
            raise HTMLError(line, f"<{name}/> is not allowed: <{name}> is an ordinary element "
                            f"and needs an explicit </{name}>")
        self.stack.push(name, line)


    def _on_close(self, token):
        name, line = token.name, token.line

        if name in VOID_ELEMENTS:
            raise HTMLError(line, f"</{name}> is not allowed: <{name}> is a void element "
                            "and has no closing tag")
        if self.stack.is_empty():
            raise HTMLError(line, f"Unexpected </{name}>: there is no open tag to close")

        top = self.stack.peek()
        if top.name != name:
            raise HTMLError(line, f"Expected </{top.name}>, found </{name}>")
        self.stack.pop()

        if name == "html":
            self.root_closed = True
            if self.html_children == 0:
                raise HTMLError(line, "<html> is missing its <head> and <body>")
            if self.html_children == 1:
                raise HTMLError(line, "<html> is missing its <body> after <head>")


    def finish(self, last_line):
        if not self.stack.is_empty():
            top = self.stack.peek()
            raise HTMLError(top.line, f"Unclosed <{top.name}>: no matching </{top.name}> "
                            "before the end of the file")
        if not self.root_seen:
            if not self.doctype_seen:
                raise HTMLError(last_line, "Missing <!DOCTYPE html> and <html> root: "
                                "the file contains no HTML document")
            raise HTMLError(last_line, "Missing <html> root element after the doctype")


def validate(source):
    """Return (True, success message) or (False, "Line N: problem")."""
    tokenizer = Tokenizer(source)
    validator = HTMLValidator()
    try:
        while True:
            token = tokenizer.next_token()
            if token is None:
                break
            validator.handle(token)
        last_line = tokenizer.line
        if source.endswith("\n") and last_line > 1:
            last_line -= 1
        validator.finish(last_line)
    except HTMLError as err:
        return False, f"Line {err.line}: {err.message}"
    return True, "Valid HTML under the assignment rules"


def main(argv):
    if len(argv) != 2:
        print("Usage: python html_validator.py <file.html>")
        return 2
    path = argv[1]

    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            source = f.read()
    except UnicodeDecodeError:
        print(f"Error: '{path}' is not valid UTF-8 text.")
        return 2
    except OSError as err:
        print(f"Error: cannot open '{path}': {err.strerror}.")
        return 2

    ok, message = validate(source)
    print(message)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
