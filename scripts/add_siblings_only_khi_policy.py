"""Closed KHI 181/182/193 decisions for siblings-only individual rosters.

One sibling line at a time: full or paternal brothers-only, sisters-only,
or maternal siblings (both genders share the collective pool). Mixed full /
paternal siblings are handled by the existing Tahap 4 bil-ghair decisions.
"""
from pathlib import Path
from xml.etree import ElementTree as ET

from rdflib import Graph, Literal, Namespace, OWL, RDF, XSD

if __package__:
    from .add_f01_khi_policy import K, OWL_FILE, rule
else:
    from add_f01_khi_policy import K, OWL_FILE, rule


T = Namespace('urn:hikmah:sibling-only-khi:')
V = Namespace('urn:swrl:var#')
SWRL = Namespace('http://www.w3.org/2003/11/swrl#')
REFERENCE = 'https://pa-jakartatimur.go.id/kewarisan-ayah-dalam-perspektip-khi'
ZERO = Literal(0, datatype=XSD.integer)
ONE = Literal(1, datatype=XSD.integer)
YES = Literal(True, datatype=XSD.boolean)
NO = Literal(False, datatype=XSD.boolean)


def decision(graph, name, kind, case, article, group=None, role=None, count=None, fraction=None, roles=()):
    cls = K[name]
    graph.add((cls, RDF.type, OWL.Class))
    for predicate, value in ((K.jenisKeputusanHukum, kind), (K.statusKeputusan, 'FINAL'),
                             (K.profilKeputusanRadd, 'KHI_REVIEW'), (K.kodeAturan, 'WR63'),
                             (K.dasarHukumKHI, article), (K.rujukanKebijakan, REFERENCE)):
        graph.add((cls, predicate, Literal(value)))
    graph.add((cls, K.memerlukanKelasKasus, K[case]))
    if group:
        graph.add((cls, K.idKelompokKeputusan, Literal(group)))
    for relation in roles or ((role,) if role else ()):
        graph.add((cls, K.peranKeluargaFinal, Literal(relation)))
    if count:
        graph.add((cls, K.propertiJumlahPenerima, K[count]))
    if fraction:
        for prop, value in ((K.pembilangBagianHukum, fraction[0]),
                            (K.penyebutBagianHukum, fraction[1])):
            graph.add((cls, prop, Literal(value, datatype=XSD.integer)))


def build():
    graph = Graph()
    graph.bind('kbr', K)
    graph.add((V.person, RDF.type, SWRL.Variable))
    # Each branch is closed over every known count; absence of a sibling
    # marker alone cannot establish that other heirs were not recorded.
    common = [('class', 'KasusWarisDalamCakupan', None),
              ('data', 'rosterKandidatSinkron', YES),
              ('data', 'faktaKeluargaLengkap', YES),
              ('data', 'kondisiNenekSudahDiverifikasi', YES),
              ('data', 'kakekDariAyahHidup', NO),
              ('data', 'ayahHidup', NO), ('data', 'ibuHidup', NO),
              ('data', 'adaHartaBersama', NO), ('data', 'adaWasiatTerverifikasi', NO)]
    for field in ('jumlahNenekPenerimaLayak', 'jumlahIstri', 'jumlahSuami',
                  'jumlahAnak', 'jumlahAnakLakiLaki', 'jumlahAnakPerempuan',
                  'jumlahCucuLakiLakiGarisPutra', 'jumlahCucuPerempuanGarisPutra'):
        common.append(('data', field, ZERO))

    counts = ('jumlahSaudaraKandungLakiLaki', 'jumlahSaudaraKandungPerempuan',
              'jumlahSaudaraSeayahLakiLaki', 'jumlahSaudaraSeayahPerempuan',
              'jumlahSaudaraSeibuTotal')
    for line, stem, label in (('kandung', 'Kandung', 'Kandung'),
                              ('seayah', 'Seayah', 'Seayah')):
        for gender, suffix in (('LakiLaki', 'laki_laki'),
                               ('Perempuan', 'perempuan')):
            count_field = 'jumlahSaudara' + stem + gender
            relation = 'saudara_' + line + '_' + suffix
            case = 'KasusSaudara' + label + gender + 'SajaKHI'
            body = common + [('data', key, ZERO) for key in counts if key != count_field]
            body += [('data', count_field, '?n'),
                     ('builtin', 'greaterThan', ('?n', ZERO))]
            rule(graph, 'WR63A_' + case, body, case, owner=T)
            graph.add((K[case], RDF.type, OWL.Class))
            graph.add((K[case], K.dasarHukumKHI, Literal('KHI Pasal 182, 193')))
            if gender == 'LakiLaki':
                entitlement = 'HakFinalSaudara' + label + 'LakiSajaKHI'
                decision(graph, entitlement, 'RESIDUE_SINGLE', case, 'KHI Pasal 182',
                         relation, relation, count_field)
                rule(graph, 'WR63B_' + entitlement,
                     [('class', case, None)], entitlement, owner=T)
            else:
                for minimum, fraction, quantity in (('Tunggal', (1, 2), 1),
                                                     ('Jamak', (2, 3), 2)):
                    subset = case + minimum
                    graph.add((K[subset], RDF.type, OWL.Class))
                    body_qty = [('class', case, None), ('data', count_field, '?n')]
                    body_qty.append(('builtin', 'equal' if quantity == 1 else 'greaterThan',
                                     ('?n', ONE)))
                    rule(graph, 'WR63B_' + subset, body_qty, subset, owner=T)
                    entitlement = 'HakFinalSaudara' + label + 'Perempuan' + minimum + 'KHI'
                    decision(graph, entitlement, 'FIXED', subset, 'KHI Pasal 182',
                             relation, relation, count_field, fraction)
                    rule(graph, 'WR63C_' + entitlement,
                         [('class', subset, None)], entitlement, owner=T)
                    radd = 'RaddSaudara' + label + 'Perempuan' + minimum + 'KHI'
                    decision(graph, radd, 'RADD', subset, 'KHI Pasal 193')
                    rule(graph, 'WR63D_' + radd,
                         [('class', subset, None), ('data', 'bagianTetapSelesai', YES),
                          ('data', 'pembilangBagianTetap', '?p'),
                          ('data', 'penyebutBagianTetap', '?q'),
                          ('builtin', 'greaterThan', ('?q', '?p'))], radd, owner=T)
                    recipient = 'PenerimaRaddSaudara' + label + 'Perempuan' + minimum + 'KHI'
                    decision(graph, recipient, 'RADD_RECIPIENT', subset, 'KHI Pasal 193', relation)
                    rule(graph, 'WR63E_' + recipient,
                         [('class', radd, None)], recipient, owner=T)

    case = 'KasusSaudaraSeibuSajaKHI'
    body = common + [('data', key, ZERO) for key in counts[:-1]]
    body += [('data', 'jumlahSaudaraSeibuTotal', '?n'),
             ('builtin', 'greaterThan', ('?n', ZERO))]
    rule(graph, 'WR63A_' + case, body, case, owner=T)
    graph.add((K[case], RDF.type, OWL.Class))
    graph.add((K[case], K.dasarHukumKHI, Literal('KHI Pasal 181, 193')))
    for minimum, fraction, quantity in (('Tunggal', (1, 6), 1), ('Jamak', (1, 3), 2)):
        subset = case + minimum
        graph.add((K[subset], RDF.type, OWL.Class))
        rule(graph, 'WR63B_' + subset,
             [('class', case, None), ('data', 'jumlahSaudaraSeibuTotal', '?n'),
              ('builtin', 'equal' if quantity == 1 else 'greaterThan', ('?n', ONE))],
             subset, owner=T)
        entitlement = 'HakFinalSaudaraSeibu' + minimum + 'KHI'
        decision(graph, entitlement, 'FIXED', subset, 'KHI Pasal 181',
                 'saudara_seibu', fraction=fraction,
                 roles=('saudara_seibu_laki_laki', 'saudara_seibu_perempuan'))
        # Relative decision: both male and female siblings enter one collective pool.
        rule(graph, 'WR63C_' + entitlement,
             [('class', subset, None), ('object', 'memilikiKerabatKandidat', 'case', 'person'),
              ('class', 'SaudaraSeibuPewaris', 'person'),
              ('data', 'hidupSaatPewarisWafat', YES, 'person'),
              ('data', 'hubunganKeluargaTerverifikasi', YES, 'person')],
             entitlement, head_var='person', owner=T)
        radd = 'RaddSaudaraSeibu' + minimum + 'KHI'
        decision(graph, radd, 'RADD', subset, 'KHI Pasal 193')
        rule(graph, 'WR63D_' + radd,
             [('class', subset, None), ('data', 'bagianTetapSelesai', YES),
              ('data', 'pembilangBagianTetap', '?p'),
              ('data', 'penyebutBagianTetap', '?q'),
              ('builtin', 'greaterThan', ('?q', '?p'))], radd, owner=T)
        recipient = 'PenerimaRaddSaudaraSeibu' + minimum + 'KHI'
        decision(graph, recipient, 'RADD_RECIPIENT', subset, 'KHI Pasal 193', 'saudara_seibu')
        rule(graph, 'WR63E_' + recipient,
             [('class', radd, None)], recipient, owner=T)
    return graph


def main():
    text = OWL_FILE.read_text(encoding='utf-8')
    existing = Graph().parse(OWL_FILE)
    missing = build() - existing
    if not missing:
        return
    root = ET.fromstring(missing.serialize(format='xml'))
    fragment = '\n'.join(ET.tostring(element, encoding='unicode').strip() for element in root)
    end = '</rdf:RDF>'
    if text.count(end) != 1:
        raise ValueError('RDF/XML penutup tidak tunggal')
    OWL_FILE.write_text(text.replace(end, fragment + '\n' + end), encoding='utf-8')
    Graph().parse(OWL_FILE)


if __name__ == '__main__':
    main()
