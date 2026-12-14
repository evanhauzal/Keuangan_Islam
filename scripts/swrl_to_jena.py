"""Terjemahkan subset SWRL dalam OWL menjadi aturan Generic Rule Reasoner.

Tidak menjalankan SWRL; atom atau built-in yang tidak didukung adalah error.
"""
from pathlib import Path
import argparse
import json
import re
import sys

from rdflib import Graph, Literal, Namespace, RDF, RDFS, URIRef, OWL
from rdflib.collection import Collection

ROOT = Path(__file__).resolve().parent.parent
SWRL = Namespace("http://www.w3.org/2003/11/swrl#")
SWRLB = Namespace("http://www.w3.org/2003/11/swrlb#")
BUILTINS = {SWRLB.greaterThan: "greaterThan", SWRLB.greaterThanOrEqual: "ge", SWRLB.equal: "equal"}


class TranslationError(ValueError):
    pass


def one(g, subject, predicate):
    values = list(g.objects(subject, predicate))
    if len(values) != 1:
        raise TranslationError(f"{subject}: expected exactly one {predicate}, found {len(values)}")
    return values[0]


def rdf_list(g, node):
    # Explicitly check structure and cycles: malformed lists must never be skipped.
    result, seen = [], set()
    while node != RDF.nil:
        if node in seen:
            raise TranslationError(f"Cyclic RDF list at {node}")
        seen.add(node)
        result.append(one(g, node, RDF.first))
        node = one(g, node, RDF.rest)
    return result


def convert(g, rule):
    names = list(g.objects(rule, RDFS.label))
    if len(names) != 1 or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", str(names[0])):
        raise TranslationError(f"{rule}: rule must have one safe rdfs:label")
    name = str(names[0])
    varnames = {}
    classes = set(g.subjects(RDF.type, OWL.Class))
    object_properties = set(g.subjects(RDF.type, OWL.ObjectProperty))
    data_properties = set(g.subjects(RDF.type, OWL.DatatypeProperty))

    def term(node):
        if (node, RDF.type, SWRL.Variable) in g:
            local = re.split(r"[#/]", str(node))[-1]
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", local):
                raise TranslationError(f"Invalid variable URI {node}")
            if local in varnames and varnames[local] != node:
                raise TranslationError(f"Variable name collision: {node} and {varnames[local]}")
            varnames[local] = node
            return '?' + local, {node}
        if isinstance(node, URIRef):
            return node.n3(), set()
        if isinstance(node, Literal):
            # Jena's rule parser expects ^^http://... rather than N-Triples'
            # ^^<http://...>. It does not implement full Turtle escaping.
            value = str(node)
            if node.language or any(c in value for c in ('"', "'", "\\", "\n", "\r")) or not value:
                raise TranslationError(f"Literal cannot be safely represented in Jena rule syntax: {node.n3()}")
            suffix = f"^^{node.datatype}" if node.datatype else ""
            return f'"{value}"{suffix}', set()
        raise TranslationError(f"Unsupported term: {node}")

    def atom(node):
        types = list(g.objects(node, RDF.type))
        if len(types) != 1:
            raise TranslationError(f"Atom {node} must have exactly one type: {types}")
        kind = types[0]
        if kind == SWRL.BuiltinAtom:
            op = one(g, node, SWRL.builtin)
            if op not in BUILTINS:
                raise TranslationError(f"Unsupported builtin {op}")
            args = rdf_list(g, one(g, node, SWRL.arguments))
            if len(args) != 2:
                raise TranslationError(f"Builtin {op} needs two arguments")
            rendered = [term(a) for a in args]
            return f"{BUILTINS[op]}({', '.join(x[0] for x in rendered)})", set().union(*(x[1] for x in rendered)), True
        if kind == SWRL.ClassAtom:
            predicate, args = RDF.type, [one(g, node, SWRL.argument1), one(g, node, SWRL.classPredicate)]
            if args[1] not in classes:
                raise TranslationError(f"{name}: undeclared class {args[1]}")
        elif kind in (SWRL.DatavaluedPropertyAtom, SWRL.IndividualPropertyAtom):
            predicate = one(g, node, SWRL.propertyPredicate)
            args = [one(g, node, SWRL.argument1), one(g, node, SWRL.argument2)]
            if predicate not in (data_properties if kind == SWRL.DatavaluedPropertyAtom else object_properties):
                raise TranslationError(f"{name}: undeclared or wrongly typed property {predicate}")
        else:
            raise TranslationError(f"Unsupported atom type {kind}")
        if not isinstance(predicate, URIRef):
            raise TranslationError(f"Predicate must be URI: {predicate}")
        a, b = (term(x) for x in args)
        return f"({a[0]} {predicate.n3()} {b[0]})", a[1] | b[1], False

    body = [atom(a) for a in rdf_list(g, one(g, rule, SWRL.body))]
    head = [atom(a) for a in rdf_list(g, one(g, rule, SWRL.head))]
    if not body or not head:
        raise TranslationError(f"{name}: empty body or head")
    if any(x[2] for x in head):
        raise TranslationError(f"{name}: builtin in head is unsupported")
    triples = [a for a in body if not a[2]]
    tests = [a for a in body if a[2]]
    bound = set().union(*(a[1] for a in triples))
    for text, variables, builtin in tests + head:
        if builtin and (text, variables, builtin) in head:
            raise TranslationError(f"{name}: builtin in head is unsupported")
        if not variables <= bound:
            raise TranslationError(f"{name}: unbound variables in {text}: {variables - bound}")
    lines = [f"[{name}:"] + ["    " + x[0] for x in triples + tests] + ["    ->"] + ["    " + x[0] for x in head] + ["]"]
    return name, "\n".join(lines)


def translate(source, output):
    print("[INFO] Loading OWL...")
    g = Graph().parse(source)
    print(f"[INFO] RDF triples: {len(g)}")
    rules = list(g.subjects(RDF.type, SWRL.Imp))
    print(f"[INFO] SWRL rules found: {len(rules)}")
    if not rules:
        raise TranslationError("No SWRL rules found")
    translated, failures = [], []
    for rule in rules:
        try:
            translated.append(convert(g, rule))
        except TranslationError as exc:
            failures.append({'rule': str(rule), 'label': str(g.value(rule, RDFS.label)), 'error': str(exc)})
    report = {'source': str(source), 'source_rules': len(rules), 'translated': len(translated), 'failures': failures}
    if failures:
        raise TranslationError(json.dumps(report, ensure_ascii=False, indent=2))
    translated.sort()
    if len({name for name, _ in translated}) != len(translated):
        raise TranslationError("Duplicate rule labels")
    # Write only after all rules pass validation.
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("# Generated from SWRL; do not edit by hand.\n\n" + "\n\n".join(text for _, text in translated) + "\n", encoding="utf-8")
    for name, _ in translated:
        print(f"[OK] Translating {name}")
    print(f"[OK] {len(translated)} SWRL rules successfully translated.")
    print(f"[OK] Output: {output}")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'HIKMAH_SROIQD_Warisan_Tahap2.owl')
    parser.add_argument('--output', type=Path, default=ROOT / 'jena' / 'reasoning.rules')
    args = parser.parse_args()
    translate(args.source.resolve(), args.output.resolve())


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"[ERROR] Translation failed: {exc}", file=sys.stderr)
        sys.exit(1)
