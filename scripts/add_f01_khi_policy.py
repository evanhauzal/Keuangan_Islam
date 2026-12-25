"""Idempotent, case-scoped KHI ayah+ibu policy approved by the product owner.

Interprets KHI 177, 178(1), 193 as described by PA Jakarta Timur: initial
shares 1/3 each, then equal radd to 1/2 each. This is an application policy,
not an adjudication of an actual estate by a court.
"""
from pathlib import Path
from xml.etree import ElementTree as ET

from rdflib import Graph, Literal, Namespace, OWL, RDF, RDFS, XSD


ROOT = Path(__file__).resolve().parent.parent
OWL_FILE = ROOT / 'HIKMAH_SROIQD_Warisan_Tahap2.owl'
K = Namespace('http://kbr.quran.expert/ontology#')
SWRL = Namespace('http://www.w3.org/2003/11/swrl#')
SWRLB = Namespace('http://www.w3.org/2003/11/swrlb#')
F = Namespace('urn:hikmah:f01-khi:')
V = Namespace('urn:swrl:var#')  # SWRL translator recognizes this URI as a variable.
SOURCE = 'https://pa-jakartatimur.go.id/kewarisan-ayah-dalam-perspektip-khi'


def rdf_list(graph, name, side, members, owner=F):
    if not members:
        return RDF.nil
    nodes = [owner[f'{name}:{side}:{index}'] for index in range(len(members))]
    for index, (node, member) in enumerate(zip(nodes, members)):
        graph.add((node, RDF.first, member))
        graph.add((node, RDF.rest, nodes[index + 1] if index + 1 < len(nodes) else RDF.nil))
    return nodes[0]


def rule(graph, name, body, head, head_var='case', owner=F):
    uri = owner[f'rule:{name}']
    graph.add((uri, RDF.type, SWRL.Imp))
    graph.add((uri, RDFS.label, Literal(name)))
    atoms = []
    for index, spec in enumerate(body):
        kind, predicate, value, *rest = spec
        atom = owner[f'{name}:atom:{index}']
        if kind == 'class':
            graph.add((atom, RDF.type, SWRL.ClassAtom))
            graph.add((atom, SWRL.classPredicate, K[predicate]))
            graph.add((atom, SWRL.argument1, V[value] if value else V.case))
        elif kind == 'data':
            graph.add((atom, RDF.type, SWRL.DatavaluedPropertyAtom))
            graph.add((atom, SWRL.propertyPredicate, K[predicate]))
            graph.add((atom, SWRL.argument1, V[rest[0]] if rest else V.case))
            graph.add((atom, SWRL.argument2, V[value[1:]] if isinstance(value, str) and value.startswith('?') else value))
        elif kind == 'object':
            graph.add((atom, RDF.type, SWRL.IndividualPropertyAtom))
            graph.add((atom, SWRL.propertyPredicate, K[predicate]))
            graph.add((atom, SWRL.argument1, V[value]))
            graph.add((atom, SWRL.argument2, V[rest[0]]))
        elif kind == 'builtin':
            graph.add((atom, RDF.type, SWRL.BuiltinAtom))
            graph.add((atom, SWRL.builtin, SWRLB[predicate]))
            args = [V[item[1:]] if isinstance(item, str) and item.startswith('?') else item for item in value]
            graph.add((atom, SWRL.arguments, rdf_list(graph, name, f'builtin:{index}', args, owner)))
        else:
            raise ValueError('Atom SWRL tidak dikenal: ' + kind)
        atoms.append(atom)
    head_atom = owner[f'{name}:atom:{len(body)}']
    graph.add((head_atom, RDF.type, SWRL.ClassAtom))
    graph.add((head_atom, SWRL.classPredicate, K[head]))
    graph.add((head_atom, SWRL.argument1, V[head_var]))
    graph.add((uri, SWRL.body, rdf_list(graph, name, 'body', atoms, owner)))
    graph.add((uri, SWRL.head, rdf_list(graph, name, 'head', [head_atom], owner)))


def build():
    graph = Graph()
    graph.bind('kbr', K)
    graph.bind('swrl', SWRL)
    case = K.KasusAyahIbuSajaF01KHI
    graph.add((case, RDF.type, OWL.Class))
    graph.add((case, K.dasarHukumKHI, Literal('KHI Pasal 177, 178 ayat (1), 193')))
    graph.add((case, K.rujukanKebijakan, Literal(SOURCE)))
    graph.add((case, K.ketentuan, Literal(
        'Kebijakan aplikasi khusus ayah dan ibu saja: awal 1/3 masing-masing, '
        'sisa 1/3 dibagi berimbang (radd), hasil akhir 1/2 masing-masing.', lang='id')))

    def decision(name, kind, group=None, role=None, share=None, count=None, requires=True):
        cls = K[name]
        graph.add((cls, RDF.type, OWL.Class))
        for predicate, value in ((K.statusKeputusan, 'FINAL'),
                                 (K.jenisKeputusanHukum, kind),
                                 (K.profilKeputusanRadd, 'KHI_REVIEW'),
                                 (K.kodeAturan, 'WR62'),
                                 (K.dasarHukumKHI, 'KHI Pasal 177, 178 ayat (1), 193'),
                                 (K.rujukanKebijakan, SOURCE)):
            graph.add((cls, predicate, Literal(value)))
        if group:
            graph.add((cls, K.idKelompokKeputusan, Literal(group)))
        if role:
            graph.add((cls, K.peranKeluargaFinal, Literal(role)))
            graph.add((cls, K.labelPenerima, Literal('Ayah' if role == 'ayah' else 'Ibu')))
        if share:
            graph.add((cls, K.pembilangBagianHukum, Literal(share[0], datatype=XSD.integer)))
            graph.add((cls, K.penyebutBagianHukum, Literal(share[1], datatype=XSD.integer)))
        if count:
            graph.add((cls, K.propertiJumlahPenerima, K[count]))
        if requires:
            graph.add((cls, K.memerlukanKelasKasus, case))

    decision('BagianAyahSepertigaF01KHI', 'FIXED', 'ayah', 'ayah', (1, 3), 'jumlahAyah')
    decision('RaddAyahIbuF01KHI', 'RADD')
    decision('PenerimaRaddAyahF01KHI', 'RADD_RECIPIENT', 'ayah')
    decision('PenerimaRaddIbuF01KHI', 'RADD_RECIPIENT', 'ibu')

    yes = Literal(True, datatype=XSD.boolean)
    no = Literal(False, datatype=XSD.boolean)
    zero = Literal(0, datatype=XSD.integer)
    one = Literal(1, datatype=XSD.nonNegativeInteger)
    closed = [('class', 'KasusWarisDalamCakupan', None),
              ('class', 'BagianIbuSepertiga', None),
              ('data', 'faktaKeluargaLengkap', yes),
              ('data', 'rosterKandidatSinkron', yes),
              ('data', 'ayahHidup', yes), ('data', 'ibuHidup', yes),
              ('data', 'jumlahAyah', one), ('data', 'jumlahIbu', one),
              ('data', 'kakekDariAyahHidup', no),
              ('data', 'kondisiNenekSudahDiverifikasi', yes),
              ('data', 'adaHartaBersama', no), ('data', 'adaWasiatTerverifikasi', no)]
    for field in ('jumlahIstri', 'jumlahSuami', 'jumlahAnak',
                  'jumlahAnakLakiLaki', 'jumlahAnakPerempuan',
                  'jumlahCucuLakiLakiGarisPutra', 'jumlahCucuPerempuanGarisPutra',
                  'jumlahSaudaraKandungLakiLaki', 'jumlahSaudaraKandungPerempuan',
                  'jumlahSaudaraSeayahLakiLaki', 'jumlahSaudaraSeayahPerempuan',
                  'jumlahSaudaraSeibuTotal', 'jumlahNenekPenerimaLayak'):
        closed.append(('data', field, zero))
    rule(graph, 'WR62A_KasusAyahIbuSajaF01KHI', closed, 'KasusAyahIbuSajaF01KHI')
    rule(graph, 'WR62B_BagianAyahF01KHI', [('class', 'KasusAyahIbuSajaF01KHI', None)],
         'BagianAyahSepertigaF01KHI')
    radd = [('class', 'KasusAyahIbuSajaF01KHI', None),
            ('class', 'BagianAyahSepertigaF01KHI', None),
            ('class', 'BagianIbuSepertiga', None),
            ('data', 'bagianTetapSelesai', yes),
            ('data', 'pembilangBagianTetap', Literal(2, datatype=XSD.nonNegativeInteger)),
            ('data', 'penyebutBagianTetap', Literal(3, datatype=XSD.nonNegativeInteger))]
    rule(graph, 'WR62C_RaddF01KHI', radd, 'RaddAyahIbuF01KHI')
    for relation in ('Ayah', 'Ibu'):
        rule(graph, 'WR62D_PenerimaRadd' + relation + 'F01KHI',
             [('class', 'RaddAyahIbuF01KHI', None)],
             'PenerimaRadd' + relation + 'F01KHI')
    return graph


def main():
    text = OWL_FILE.read_text(encoding='utf-8')
    if 'urn:hikmah:f01-khi:rule:WR62A_KasusAyahIbuSajaF01KHI' in text:
        return
    xml = build().serialize(format='xml')
    root = ET.fromstring(xml)
    fragment = '\n'.join(ET.tostring(element, encoding='unicode').strip() for element in root)
    end = '</rdf:RDF>'
    if text.count(end) != 1:
        raise ValueError('Penutup RDF/XML ontologi tidak tunggal.')
    OWL_FILE.write_text(text.replace(end, fragment + '\n' + end), encoding='utf-8')
    Graph().parse(OWL_FILE)  # Fail immediately if the active OWL is malformed.


if __name__ == '__main__':
    main()
