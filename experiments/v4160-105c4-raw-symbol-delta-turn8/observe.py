"""Fail-closed placeholder: raw symbol observation is not implemented."""
import json
import sys

print(json.dumps({'passed': False, 'symbol_check': False,
                  'error': 'not implemented: build, raw symtab observation and mutation tests'}))
sys.exit(1)
