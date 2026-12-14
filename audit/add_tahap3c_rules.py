"""Append three auditable SWRL rules to the active RDF/XML without rewriting legacy nodes.

Run once after saving a backup; idempotent. References:
KHI 178(2), 193 and the interpretation at
https://pa-jakartatimur.go.id/kewarisan-ayah-dalam-perspektip-khi
"""
from pathlib import Path
from xml.etree import ElementTree as ET

from rdflib import BNode, Graph, Literal, Namespace, RDF, RDFS, URIRef, OWL, XSD
from rdflib.collection import Collection

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'HIKMAH_SROIQD_Warisan_Tahap2.owl'
K = Namespace('http://kbr.quran.expert/ontology#')
S = Namespace('http://www.w3.org/2003/11/swrl#')
VAR = URIRef('urn:swrl:var#t3c')
REFERENCE = 'https://pa-jakartatimur.go.id/kewarisan-ayah-dalam-perspektip-khi'


def main():
    source = Graph().parse(SOURCE)
    if (K.KasusUmariyatainKHI, RDF.type, OWL.Class) in source:
        print('Tahap 3C already present; no changes')
        return
    new = Graph()
    new.add((VAR, RDF.type, S.Variable))
    new.add((K.dasarHukumKHI, RDF.type, OWL.DatatypeProperty))
    new.add((K.rujukanKebijakan, RDF.type, OWL.DatatypeProperty))
    for name, article, explanation in (
        ('KasusUmariyatainKHI', 'KHI 178(2)', 'Ayah menerima sisa hanya bersama ibu dan satu janda atau duda tanpa keturunan.'),
        ('RaddKHI193TanpaPasangan', 'KHI 193', 'Sisa dibagi berimbang kepada penerima furudh terinferensi; pasangan tidak hadir.'),
    ):
        cls = K[name]
        new.add((cls, RDF.type, OWL.Class))
        new.add((cls, K.dasarHukumKHI, Literal(article)))
        new.add((cls, K.rujukanKebijakan, Literal(REFERENCE, datatype=XSD.anyURI)))
        new.add((cls, RDFS.comment, Literal(explanation + ' Rujukan: ' + REFERENCE, lang='id')))
    for cls, recipient in (('PenerimaRaddIbu', 'Ibu'),
                           ('PenerimaRaddAnakPerempuan', 'Anak perempuan')):
        new.add((K[cls], K.penerimaKelompokHukum, Literal(recipient)))

    def class_atom(name):
        node = BNode()
        new.add((node, RDF.type, S.ClassAtom))
        new.add((node, S.classPredicate, K[name]))
        new.add((node, S.argument1, VAR))
        return node

    def property_atom(name, value):
        node = BNode()
        new.add((node, RDF.type, S.DatavaluedPropertyAtom))
        new.add((node, S.propertyPredicate, K[name]))
        new.add((node, S.argument1, VAR))
        new.add((node, S.argument2, Literal(value, datatype=XSD.nonNegativeInteger)))
        return node

    def add_rule(name, premises, conclusion):
        rule = URIRef('urn:hikmah:rule:' + name)
        new.add((rule, RDF.type, S.Imp))
        new.add((rule, RDFS.label, Literal(name)))
        new.add((rule, RDFS.comment, Literal(REFERENCE, datatype=XSD.anyURI)))
        body, head = BNode(), BNode()
        Collection(new, body, premises)
        Collection(new, head, [class_atom(conclusion)])
        new.add((rule, S.body, body))
        new.add((rule, S.head, head))

    add_rule('WR49A_UmariyatainSuamiKHI', [class_atom('IbuSepertigaSisaSuami'),
             class_atom('AyahPenerimaSisa')], 'KasusUmariyatainKHI')
    add_rule('WR49B_UmariyatainIstriKHI', [class_atom('IbuSepertigaSisaIstri'),
             class_atom('AyahPenerimaSisa'), property_atom('jumlahIstri', 1)], 'KasusUmariyatainKHI')
    add_rule('WR50_RaddKHI193TanpaPasangan', [class_atom('RaddLayak'),
             property_atom('jumlahIstri', 0), property_atom('jumlahSuami', 0)],
             'RaddKHI193TanpaPasangan')
    # Serialise every top-level RDF description independently so its namespace
    # declarations remain in scope after insertion into the existing RDF/XML.
    xml = ET.fromstring(new.serialize(format='xml'))
    fragment = '\n'.join(ET.tostring(item, encoding='unicode') for item in xml)
    original = SOURCE.read_text(encoding='utf-8')
    if original.count('</rdf:RDF>') != 1:
        raise ValueError('Unexpected RDF/XML structure; source unchanged')
    SOURCE.write_text(original.replace('</rdf:RDF>', fragment + '\n</rdf:RDF>'), encoding='utf-8')
    loaded = Graph().parse(SOURCE)
    if len(list(loaded.subjects(RDF.type, S.Imp))) != len(list(source.subjects(RDF.type, S.Imp))) + 3:
        raise ValueError('New SWRL rule count mismatch; compare with saved backup')
    print(f'Added 3 SWRL rules: {len(loaded)} RDF triples')


if __name__ == '__main__':
    main()
