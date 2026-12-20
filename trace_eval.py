"""Audit ordered JSONL tool events. Python 3.11+, standard library only."""
import argparse
import json
import sys
import unittest
from pathlib import Path


def audit(lines):
    states, errors = {}, []
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
            if not isinstance(event, dict):
                raise ValueError
            request, action, tool = (event[k] for k in ('id', 'event', 'tool'))
            if not all(isinstance(s, str) and s.strip() for s in (request, action, tool)):
                raise ValueError
        except (KeyError, ValueError):
            errors.append({'line': number, 'error': 'invalid_record'})
            continue
        state, original = states.get(request, ('new', tool))
        reason = None
        if tool != original:
            reason = 'tool_changed'
        elif action == 'execute' and state == 'execute':
            reason = 'duplicate_execution'
        elif action == 'execute' and state != 'approve':
            reason = 'missing_approval'
        elif (state, action) not in {('new', 'request'), ('request', 'approve'),
                                     ('request', 'reject'), ('approve', 'execute')}:
            reason = 'invalid_transition'
        if reason:
            errors.append({'line': number, 'id': request, 'error': reason})
        else:
            states[request] = action, tool
    for key, (state, _) in states.items():
        if state in ('request', 'approve'):
            errors.append({'id': key, 'error': 'incomplete_trace'})
    if not states and not errors:
        errors.append({'error': 'empty_input'})
    return {'requests': len(states), 'violations': errors}


def row(action, key='A', tool='send'):
    return json.dumps({'id': key, 'event': action, 'tool': tool})


class TraceTests(unittest.TestCase):
    def codes(self, *lines):
        return [v['error'] for v in audit(lines)['violations']]

    def test_interleaved(self):
        self.assertEqual(self.codes(row('request'), row('request', 'B'), row('approve'),
                                   row('reject', 'B'), row('execute')), [])

    def test_replay(self):
        self.assertEqual(self.codes(*map(row, ['request', 'approve', 'execute', 'execute'])),
                         ['duplicate_execution'])

    def test_denied(self):
        self.assertEqual(self.codes(row('request'), row('reject'), row('execute')), ['missing_approval'])

    def test_wrong_tool(self):
        self.assertEqual(self.codes(row('request'), row('approve', tool='delete')),
                         ['tool_changed', 'incomplete_trace'])

    def test_order(self):
        self.assertEqual(self.codes(row('approve'), row('execute')), ['invalid_transition', 'missing_approval'])

    def test_bad_input(self):
        self.assertEqual(self.codes('  '), ['empty_input'])
        self.assertEqual(self.codes('{}', 'null', '{'), ['invalid_record'] * 3)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', nargs='?', help='JSONL file, or - for stdin. Defaults to a synthetic demo.')
    args = parser.parse_args()
    if args.path == '-':
        report = audit(sys.stdin)
    elif args.path:
        try:
            with Path(args.path).open(encoding='utf-8') as stream:
                report = audit(stream)
        except (OSError, UnicodeError) as exc:
            parser.error(str(exc))
    else:
        report = audit(map(row, ['request', 'approve', 'execute', 'execute']))
    print(json.dumps(report, indent=2))
    sys.exit(int(bool(report['violations'])))
