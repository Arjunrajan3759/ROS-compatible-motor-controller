"""Small strict S-expression reader; no KiCad format-version assumptions."""
import re


def parse(text):
    tokens = re.finditer(r'\s+|;[^\n]*|\(|\)|"(?:\\.|[^"\\])*"|[^\s()";]+', text)
    stack, roots, end = [], [], 0
    for match in tokens:
        if match.start() != end:
            raise ValueError(f"Invalid syntax at character {end}")
        end = match.end()
        token = match.group()
        if token.isspace() or token.startswith(';'):
            continue
        if token == '(':
            node = []
            (stack[-1] if stack else roots).append(node)
            stack.append(node)
        elif token == ')':
            if not stack:
                raise ValueError("Unexpected closing parenthesis")
            stack.pop()
        else:
            if not stack:
                raise ValueError("Atom outside expression")
            if token.startswith('"'):
                token = re.sub(r'\\(.)', lambda m: {'n': '\n', 'r': '\r', 't': '\t'}.get(m[1], m[1]), token[1:-1])
            stack[-1].append(token)
    if end != len(text) or stack or len(roots) != 1:
        raise ValueError("Incomplete expression or multiple roots")
    return roots[0]


def children(node, name):
    return [x for x in node if isinstance(x, list) and x and x[0] == name]


def one(node, name):
    values = children(node, name)
    if len(values) != 1:
        raise ValueError(f"Expected one {name}, found {len(values)}")
    return values[0]


if __name__ == '__main__':
    try:
        assert parse('(root (value "a \\"quote\\""))')[0] == 'root'
        print('PASS: S-expression reader smoke check')
    except Exception as exc:
        print(f'FAIL: {exc}')
        raise SystemExit(1)
