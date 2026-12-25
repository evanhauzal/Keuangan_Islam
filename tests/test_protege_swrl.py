"""Guard the OWLAPI/SWRLTab compatibility repair for WR64B/WR65."""
import unittest

from rdflib import BNode, Graph, Literal, RDF, RDFS
from rdflib.collection import Collection

from scripts.repair_protege_swrl import OWL_FILE, SWRL, TARGETS, main


class ProtegeSWRL(unittest.TestCase):
    def test_all_rules_have_nonempty_bodies_and_heads(self):
        graph = Graph().parse(OWL_FILE)
        rules = set(graph.subjects(RDF.type, SWRL.Imp))
        self.assertEqual(len(rules), 146)
        for rule in rules:
            for side in (SWRL.body, SWRL.head):
                with self.subTest(rule=rule, side=side):
                    self.assertTrue(list(Collection(graph, graph.value(rule, side))))

    def test_repaired_rules_use_nested_anonymous_atom_lists(self):
        graph = Graph().parse(OWL_FILE)
        for name in TARGETS:
            with self.subTest(name=name):
                rules = [r for r in graph.subjects(RDFS.label, Literal(name))
                         if (r, RDF.type, SWRL.Imp) in graph]
                self.assertEqual(len(rules), 1)
                self.assertIsInstance(rules[0], BNode)
                for side in (SWRL.body, SWRL.head):
                    root = graph.value(rules[0], side)
                    self.assertIsInstance(root, BNode)
                    self.assertIn((root, RDF.type, SWRL.AtomList), graph)

    def test_repair_migration_is_idempotent(self):
        before = OWL_FILE.read_bytes()
        main()
        self.assertEqual(OWL_FILE.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
