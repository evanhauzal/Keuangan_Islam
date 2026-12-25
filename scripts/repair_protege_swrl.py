"""Make the four WR64B/WR65 rules readable by Protégé 5.2's OWLAPI/SWRLTab.

Older OWLAPI intermittently loses a SWRL body represented as references to
named RDF list/atom nodes, even though RDFLib and Jena read that graph fine.
Write these four bodies as nested anonymous SWRL AtomLists, keeping their names
as rdfs:labels and leaving all other ontology statements untouched.
"""
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from rdflib import BNode, Graph, Literal, Namespace, RDF, RDFS, URIRef
from rdflib.collection import Collection


ROOT = Path(__file__).resolve().parent.parent
OWL_FILE = ROOT / 'HIKMAH_SROIQD_Warisan_Tahap2.owl'
SWRL = Namespace('http://www.w3.org/2003/11/swrl#')
TARGETS = (
    'WR64B_HakFinalCucuLakiLakiPenggantiTunggalKHI',
    'WR64B_HakFinalCucuPerempuanPenggantiTunggalKHI',
    'WR65A_HijabCucuLakiLakiGarisPutraOlehAyahHidup',
    'WR65B_HijabCucuPerempuanGarisPutraOlehAyahHidup',
)


def add_term(element, predicate, value):
    namespace, local = str(predicate).rsplit('#', 1)
    child = ET.SubElement(element, '{%s#}%s' % (namespace, local))
    if isinstance(value, Literal):
        if value.language:
            child.set('{http://www.w3.org/XML/1998/namespace}lang', value.language)
        elif value.datatype:
            child.set('{%s}datatype' % RDF, str(value.datatype))
        child.text = str(value)
    elif isinstance(value, URIRef):
        child.set('{%s}resource' % RDF, str(value))
    else:
        raise ValueError('Term tak dikenal: ' + repr(value))
    return child


def add_list(graph, element, items, list_type, atom_list=False):
    node = ET.SubElement(element, '{%s}Description' % RDF)
    add_term(node, RDF.type, list_type)
    first = ET.SubElement(node, '{%s}first' % RDF)
    value = items[0]
    if atom_list:
        atom = ET.SubElement(first, '{%s}Description' % RDF)
        for predicate, obj in sorted(graph.predicate_objects(value), key=lambda item: str(item[0])):
            if predicate == SWRL.arguments:
                add_list(graph, ET.SubElement(atom, '{%s}arguments' % SWRL),
                         list(Collection(graph, obj)), RDF.List)
            else:
                add_term(atom, predicate, obj)
    else:
        add_term(node, RDF.first, value)
        node.remove(first)
    rest = ET.SubElement(node, '{%s}rest' % RDF)
    if len(items) == 1:
        rest.set('{%s}resource' % RDF, str(RDF.nil))
    else:
        add_list(graph, rest, items[1:], list_type, atom_list)


def fragment(graph, rule, label):
    element = ET.Element('{%s}Description' % RDF)
    add_term(element, RDF.type, SWRL.Imp)
    add_term(element, RDFS.label, Literal(label))
    for side in (SWRL.body, SWRL.head):
        root = graph.value(rule, side)
        if root is None:
            raise ValueError('Daftar atom hilang: ' + label)
        items = list(Collection(graph, root))
        if not items:
            raise ValueError('Daftar atom kosong: ' + label)
        add_list(graph, ET.SubElement(element, '{%s}%s' % (SWRL, str(side).split('#')[-1])),
                 items, SWRL.AtomList, atom_list=True)
    return ET.tostring(element, encoding='unicode')


def repair(text):
    graph = Graph().parse(data=text, format='xml')
    fragments = []
    for label in TARGETS:
        rules = [r for r in graph.subjects(RDFS.label, Literal(label))
                 if (r, RDF.type, SWRL.Imp) in graph]
        if len(rules) != 1:
            raise ValueError(f'Aturan {label} tidak tunggal atau sudah diperbaiki')
        rule = rules[0]
        if isinstance(rule, BNode):
            raise ValueError('Perbaikan sebagian tidak didukung: ' + label)
        fragments.append(fragment(graph, rule, label))
        pattern = (r'(<rdf:Description\b[^>]*rdf:about="' + re.escape(str(rule)) +
                   r'"[^>]*>)(.*?)(</rdf:Description>)')
        match = re.search(pattern, text, flags=re.S)
        if not match:
            raise ValueError('Blok RDF tidak ditemukan: ' + label)
        old = match.group(0)
        new = re.sub(r'\s*<rdf:type rdf:resource="http://www\.w3\.org/2003/11/swrl#Imp"\s*/>',
                     '', old, count=1)
        if old == new:
            raise ValueError('Tipe aturan SWRL tidak ditemukan: ' + label)
        text = text[:match.start()] + new + text[match.end():]
    if text.count('</rdf:RDF>') != 1:
        raise ValueError('Penutup RDF tidak tunggal')
    text = text.replace('</rdf:RDF>', '\n'.join(fragments) + '\n</rdf:RDF>')
    result = Graph().parse(data=text, format='xml')
    if len(set(result.subjects(RDF.type, SWRL.Imp))) != len(set(graph.subjects(RDF.type, SWRL.Imp))):
        raise ValueError('Jumlah aturan SWRL berubah: %s -> %s' % (
            len(set(graph.subjects(RDF.type, SWRL.Imp))),
            len(set(result.subjects(RDF.type, SWRL.Imp)))))
    return text


def migration_present(generated, active, repaired_labels):
    """The original named rules are represented by equivalent anonymous rules."""
    missing = generated - active
    if not missing:
        return True
    expected = {(r, RDF.type, SWRL.Imp)
                for label in repaired_labels
                for r in generated.subjects(RDFS.label, Literal(label))}
    if set(missing) != expected or len(expected) != len(repaired_labels):
        return False
    for label in repaired_labels:
        rules = [r for r in active.subjects(RDFS.label, Literal(label))
                 if isinstance(r, BNode) and (r, RDF.type, SWRL.Imp) in active]
        if len(rules) != 1:
            return False
        if any(not list(Collection(active, active.value(rules[0], side)))
               for side in (SWRL.body, SWRL.head)):
            return False
    return True


def main():
    text = OWL_FILE.read_text(encoding='utf-8')
    graph = Graph().parse(data=text, format='xml')
    if all(any(isinstance(r, BNode) and (r, RDF.type, SWRL.Imp) in graph
               for r in graph.subjects(RDFS.label, Literal(label))) for label in TARGETS):
        print('SWRL Protégé sudah diperbaiki.')
        return
    OWL_FILE.write_text(repair(text), encoding='utf-8')
    print('Empat aturan WR64B/WR65 diserialisasi ulang untuk Protégé 5.2.')


if __name__ == '__main__':
    main()
