# HTML Validator

**Name:** Elias Getachew
**ID:** UGR/1737/17  
**Section:** 01

A small command-line HTML validator written in pure Python. It checks a file against a strict set of structural rules and reports the **first** problem it finds as `Line N: <message>`.

It was built for a Data Structures and Algorithms assignment and uses a hand-written linked-list stack for tag matching. No `html.parser`, no regular expressions: only basic string and file operations.

## How it works

The program has three layers:

1. **Tokenizer** reads the raw text one token at a time (text, opening tag, closing tag, comment, doctype) and tracks line numbers.
2. **Stack** is a custom singly linked-list stack (`push`, `pop`, `peek`, `is_empty`, all O(1)) that remembers every currently open tag.
3. **HTMLValidator** receives tokens one by one and enforces the rules, using the stack for last-in-first-out tag matching.

Tokens are produced lazily, so whichever problem appears first in the file is the one reported.

## Requirements

- Python 3.6+ (uses f-strings)
- No third-party dependencies

## Usage

```bash
python html_validator.py path/to/file.html
```

Example output:

```
Valid HTML under the assignment rules
```

```
Line 7: Expected </p>, found </div>
```

### Exit codes

| Code | Meaning                                         |
|------|-------------------------------------------------|
| 0    | File is valid                                   |
| 1    | A validation error was found                    |
| 2    | Bad usage, unreadable file, or not valid UTF-8  |

## Rules enforced

- A single `<!DOCTYPE html>` must come first (case-insensitive).
- The document must have exactly one `<html>` root, containing `<head>` followed by `<body>`.
- Every non-void tag must be closed in the correct order.
- Void elements (`br`, `hr`, `img`, `meta`, `link`, `input`) take no closing tag.
- Other elements may not be self-closing (`<div/>` is an error).
- Text is not allowed outside `<html>`, directly inside `<html>`, or directly inside `<head>`.
- Attribute values must be quoted (single or double); a `>` inside quotes is fine.
- A literal `<` in text must be written as `&lt;`.
- Comments are allowed anywhere; unterminated comments are errors.
- Tag and doctype names are case-insensitive.

## Running the tests

```bash
python -m unittest -v test_html_validator
```

The tests cover valid documents, tag-matching errors, document-structure errors, and malformed markup, and check the exact error message and line number for each case.

## Project structure

```
html_validator/
├── html_validator.py        # tokenizer, stack, validator, CLI
├── test_html_validator.py   # unit tests
└── README.md
```

## Using it as a library

```python
from html_validator import validate

ok, message = validate("<!DOCTYPE html>\n<html>\n<head></head>\n<body></body>\n</html>\n")
print(ok, message)   # True Valid HTML under the assignment rules
```
