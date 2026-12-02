import copy
import unittest
import plan


class PlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree, cls.mapping, cls.joined = plan.inputs()
        cls.result = plan.build(cls.tree, cls.mapping, cls.joined)
        cls.rows = cls.result['records']

    def test_real_plan(self):
        self.assertEqual(len(self.tree), 442)
        self.assertEqual(len(self.rows), 298)
        self.assertFalse(self.result['passed'])
        self.assertEqual(self.result['status'], 'INCOMPLETE')
        self.assertTrue(self.result['topological_order_is_plan_only'])
        self.assertIn('generator variables and full ninth patch/jobs AST not established', self.result['unresolved'])
        self.assertIn('compiler, resource directory, stdio.h and transitive header paths and bytes not authenticated', self.result['unresolved'])
        self.assertIn('linker inputs, linker script, runtime libraries, objcopy and tool bytes not established', self.result['unresolved'])
        graph = self.result['graph']
        pos = {node: i for i, node in enumerate(self.result['topological_order'])}
        self.assertEqual(set(pos), set(graph))
        for node, dependencies in graph.items():
            for dep in dependencies:
                self.assertLess(pos[dep], pos[node])
        expected_missing = {'missing:compiler-and-resource-dir', 'missing:generator-variables',
                            'missing:full-header-closure'}
        for row in self.rows:
            self.assertEqual(set(row['missing_dependencies']), expected_missing)
        for mode in ('c', 'cpp'):
            self.assertTrue({'missing:linker-script-and-input-semantics',
                             'missing:linker-and-runtime'} <= set(graph['link:' + mode]))

    def test_duplicate(self):
        rows = copy.deepcopy(self.rows)
        rows.append(copy.deepcopy(rows[0]))
        with self.assertRaisesRegex(ValueError, 'duplicate unit'):
            plan.validate_records(self.tree, self.mapping, rows)

    def test_overlap_line(self):
        rows = copy.deepcopy(self.rows)
        rows[1]['line'] = rows[0]['line']
        with self.assertRaisesRegex(ValueError, 'overlapping receipt line'):
            plan.validate_records(self.tree, self.mapping, rows)

    def test_overlap_object(self):
        rows = copy.deepcopy(self.rows)
        first = rows[0]
        other = next(r for r in rows[1:] if r['mode'] == first['mode'])
        other['object'] = first['object']
        with self.assertRaisesRegex(ValueError, 'overlapping object'):
            plan.validate_records(self.tree, self.mapping, rows)

    def test_unknown_file(self):
        rows = copy.deepcopy(self.rows)
        rows[0]['source'] = 'src/not-in-tree.c'
        with self.assertRaisesRegex(ValueError, 'unknown or mismatched source'):
            plan.validate_records(self.tree, self.mapping, rows)

    def test_real_graph_cycle_rejected(self):
        original = copy.deepcopy(self.result['graph'])
        graph = copy.deepcopy(original)
        node = next(n for n in sorted(graph) if n.startswith('object:'))
        dep = next(d for d in graph[node] if d.startswith('tree:'))
        self.assertIn(dep, graph[node])
        self.assertIn(dep, graph)
        self.assertNotIn(node, graph[dep])
        graph[dep].append(node)
        # The cycle blocks its members and every node transitively depending on them.
        blocked = {node, dep}
        while True:
            downstream = {n for n, deps in graph.items() if set(deps) & blocked}
            if downstream <= blocked:
                break
            blocked.update(downstream)
        with self.assertRaises(ValueError) as caught:
            plan.topo(graph)
        self.assertEqual(str(caught.exception), 'dependency cycle: ' + str(sorted(blocked)))
        self.assertEqual(self.result['graph'], original)

    def test_real_graph_dangling_dependency_rejected(self):
        original = copy.deepcopy(self.result['graph'])
        graph = copy.deepcopy(original)
        node = next(n for n in sorted(graph) if n.startswith('object:'))
        missing = 'missing:test-nonexistent-prerequisite'
        self.assertNotIn(missing, graph)
        graph[node].append(missing)
        with self.assertRaises(ValueError) as caught:
            plan.topo(graph)
        self.assertEqual(str(caught.exception),
                         'unknown graph dependency: ' + node + ': ' + str([missing]))
        self.assertEqual(self.result['graph'], original)

    def test_missing_and_graph_guards(self):
        with self.assertRaisesRegex(ValueError, 'missing records'):
            plan.validate_records(self.tree, self.mapping, self.rows[1:])
        with self.assertRaisesRegex(ValueError, 'unknown graph dependency'):
            plan.topo({'a': {'b'}})
        with self.assertRaisesRegex(ValueError, 'dependency cycle'):
            plan.topo({'a': {'b'}, 'b': {'a'}})


if __name__ == '__main__':
    unittest.main()
