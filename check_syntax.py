import ast

with open('api/v1/endpoints/catalogos.py', 'r', encoding='utf-8') as f:
    source = f.read()

try:
    ast.parse(source)
    print('Syntax OK')
except SyntaxError as e:
    print(f'SyntaxError: {e.msg} at line {e.lineno}, offset {e.offset}')
    with open('api/v1/endpoints/catalogos.py', 'r', encoding='utf-8') as f:
        lines = f.readlines()
    if e.lineno <= len(lines):
        print(f'Line {e.lineno}: {repr(lines[e.lineno-1])}')