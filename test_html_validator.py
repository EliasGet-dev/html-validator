import unittest

from html_validator import Stack, validate

VALID = "Valid HTML under the assignment rules"


def page(body_lines):
    lines = ["<!DOCTYPE html>", "<html>", "<head><title>T</title></head>", "<body>"]
    return "\n".join(lines + body_lines + ["</body>", "</html>"]) + "\n"


RICH_VALID = """<!-- comment -->
<!doctype HTML>
<HTML>
<HEAD><TITLE>Demo</TITLE><meta charset="utf-8"></HEAD>
<BODY>
  text &lt; 3
  <p title="3 > 2" class='x'>Hi <em>there</em><br>and<br/></p>
  <img src="a.png"><input type="text" disabled><hr />
  <DIV><P>mixed case</p></Div>
</BODY>
</HTML>
"""

CASES = [
    ("valid page", RICH_VALID, None),
    ("wrong close order", page(["<p><em>text</p>"]),
     "Line 5: Expected </em>, found </p>"),
    ("unclosed tag", "<!DOCTYPE html>\n<html>\n<head></head>\n<body>\n",
     "Line 4: Unclosed <body>: no matching </body> before the end of the file"),
    ("stray closing tag", page(["<p>x</p>"]) + "</p>\n",
     "Line 8: Unexpected </p>: there is no open tag to close"),
    ("void element closed", page(["<br></br>"]),
     "Line 5: </br> is not allowed: <br> is a void element and has no closing tag"),
    ("self-closing div", page(["<div/>"]),
     "Line 5: <div/> is not allowed: <div> is an ordinary element and needs an explicit </div>"),
    ("missing doctype", "<html>\n<head></head>\n<body></body>\n</html>\n",
     "Line 1: Missing <!DOCTYPE html> before <html>"),
    ("body before head", "<!DOCTYPE html>\n<html>\n<body></body>\n<head></head>\n</html>\n",
     "Line 3: Expected <head> as the first child of <html>, found <body>"),
    ("missing body", "<!DOCTYPE html>\n<html>\n<head></head>\n</html>\n",
     "Line 4: <html> is missing its <body> after <head>"),
    ("text outside root", page(["<p>x</p>"]) + "oops\n",
     "Line 8: Text outside the <html> root is not allowed"),
    ("empty file", "",
     "Line 1: Missing <!DOCTYPE html> and <html> root: the file contains no HTML document"),
    ("unterminated comment", page(["<!-- never closed"]),
     "Line 5: Unterminated comment: no closing -->"),
    ("unquoted attribute", page(["<p class=big>x</p>"]),
     "Line 5: Attribute 'class' in <p> needs a value in single or double quotes"),
    ("literal less-than", page(["<p>1 < 2</p>"]),
     "Line 5: Literal '<' in text; write &lt; instead"),
    ("line count across multi-line tag", page(["<p", 'class="a">text', "</div>"]),
     "Line 7: Expected </p>, found </div>"),
]


class ValidatorTests(unittest.TestCase):
    def test_cases(self):
        for label, source, expected in CASES:
            with self.subTest(label):
                ok, message = validate(source)
                self.assertEqual(ok, expected is None)
                self.assertEqual(message, VALID if expected is None else expected)


class StackTests(unittest.TestCase):
    def test_lifo_and_empty(self):
        s = Stack()
        self.assertTrue(s.is_empty())
        s.push("html", 1)
        s.push("body", 4)
        self.assertEqual(s.peek().name, "body")
        self.assertEqual(s.pop().name, "body")
        self.assertEqual(s.pop().name, "html")
        with self.assertRaises(IndexError):
            s.pop()


if __name__ == "__main__":
    unittest.main()