"""Closed KHI 185 policy: one verified paternal grandchild, sole living heir.

The deceased son must remain in the factual roster as the child's recorded
parent. This does not decide multiple replacement branches or maternal lines.
"""
from xml.etree import ElementTree as ET

from rdflib import Graph, Literal, Namespace, OWL, RDF, XSD

if __package__:
    from .add_f01_khi_policy import K, OWL_FILE, rule
else:
    from add_f01_khi_policy import K, OWL_FILE, rule


T = Namespace('urn:hikmah:sole-grandchild-khi:')
V = Namespace('urn:swrl:var#')
SWRL = Namespace('http://www.w3.org/2003/11/swrl#')
YES = Literal(True, datatype=XSD.boolean)
NO = Literal(False, datatype=XSD.boolean)
ZERO = Literal(0, datatype=XSD.integer)
ONE = Literal(1, datatype=XSD.integer)
REFERENCE = 'https://bphn.go.id/data/documents/perkawinan.pdf'


def build():
    graph = Graph()
    graph.bind('kbr', K)
    for var in ('grandchild', 'parent'):
        graph.add((V[var], RDF.type, SWRL.Variable))
    common = [('class', 'KasusWarisDalamCakupan', None),
              ('data', 'rosterKandidatSinkron', YES),
              ('data', 'faktaKeluargaLengkap', YES),
              ('data', 'kondisiGenerasiCucuTerverifikasi', YES),
              ('data', 'kondisiNenekSudahDiverifikasi', YES),
              ('data', 'ayahHidup', NO), ('data', 'ibuHidup', NO),
              ('data', 'kakekDariAyahHidup', NO),
              ('data', 'adaHartaBersama', NO), ('data', 'adaWasiatTerverifikasi', NO)]
    for field in ('jumlahNenekPenerimaLayak', 'jumlahIstri', 'jumlahSuami',
                  'jumlahAnak', 'jumlahAnakLakiLaki', 'jumlahAnakPerempuan',
                  'jumlahSaudaraKandungLakiLaki', 'jumlahSaudaraKandungPerempuan',
                  'jumlahSaudaraSeayahLakiLaki', 'jumlahSaudaraSeayahPerempuan',
                  'jumlahSaudaraSeibuTotal'):
        common.append(('data', field, ZERO))
    for sex, role, cls, count in (
            ('LakiLaki', 'cucu_laki_laki_garis_putra',
             'CucuLakiLakiDariAnakLakiLaki', 'jumlahCucuLakiLakiGarisPutra'),
            ('Perempuan', 'cucu_perempuan_garis_putra',
             'CucuPerempuanDariAnakLakiLaki', 'jumlahCucuPerempuanGarisPutra')):
        case = 'KasusCucu' + sex + 'PenggantiTunggalKHI'
        other = 'jumlahCucuPerempuanGarisPutra' if sex == 'LakiLaki' else 'jumlahCucuLakiLakiGarisPutra'
        body = common + [('data', count, ONE), ('data', other, ZERO),
                         ('object', 'memilikiKerabatKandidat', 'case', 'grandchild'),
                         ('class', cls, 'grandchild'),
                         ('data', 'generasiKeturunan', Literal(2, datatype=XSD.integer), 'grandchild'),
                         ('data', 'hidupSaatPewarisWafat', YES, 'grandchild'),
                         ('data', 'hubunganKeluargaTerverifikasi', YES, 'grandchild'),
                         ('object', 'melaluiAnakTercatat', 'grandchild', 'parent'),
                         ('class', 'AnakLakiLakiPewaris', 'parent'),
                         ('data', 'hidupSaatPewarisWafat', NO, 'parent'),
                         ('data', 'hubunganKeluargaTerverifikasi', YES, 'parent')]
        graph.add((K[case], RDF.type, OWL.Class))
        graph.add((K[case], K.dasarHukumKHI, Literal('KHI Pasal 185')))
        rule(graph, 'WR64A_' + case, body, case, owner=T)
        entitlement = 'HakFinalCucu' + sex + 'PenggantiTunggalKHI'
        subject = K[entitlement]
        graph.add((subject, RDF.type, OWL.Class))
        for predicate, value in ((K.jenisKeputusanHukum, 'FIXED'),
                                 (K.statusKeputusan, 'FINAL'),
                                 (K.profilKeputusanRadd, 'KHI_REVIEW'),
                                 (K.idKelompokKeputusan, role),
                                 (K.peranKeluargaFinal, role),
                                 (K.kodeAturan, 'WR64'),
                                 (K.dasarHukumKHI, 'KHI Pasal 185: pengganti anak pewaris yang wafat lebih dahulu'),
                                 (K.rujukanKebijakan, REFERENCE)):
            graph.add((subject, predicate, Literal(value)))
        graph.add((subject, K.pembilangBagianHukum, Literal(1, datatype=XSD.integer)))
        graph.add((subject, K.penyebutBagianHukum, Literal(1, datatype=XSD.integer)))
        graph.add((subject, K.memerlukanKelasKasus, K[case]))
        rule(graph, 'WR64B_' + entitlement,
             [('class', case, None),
              ('object', 'memilikiKerabatKandidat', 'case', 'grandchild'),
              ('class', cls, 'grandchild')], entitlement, head_var='grandchild', owner=T)
    return graph


def main():
    text = OWL_FILE.read_text(encoding='utf-8')
    if __package__:
        from .repair_protege_swrl import migration_present
    else:
        from repair_protege_swrl import migration_present
    generated, active = build(), Graph().parse(OWL_FILE)
    if migration_present(generated, active, (
            'WR64B_HakFinalCucuLakiLakiPenggantiTunggalKHI',
            'WR64B_HakFinalCucuPerempuanPenggantiTunggalKHI')):
        return
    missing = generated - active
    if not missing:
        return
    root = ET.fromstring(missing.serialize(format='xml'))
    fragment = '\n'.join(ET.tostring(element, encoding='unicode').strip() for element in root)
    end = '</rdf:RDF>'
    if text.count(end) != 1:
        raise ValueError('Penutup RDF/XML tidak tunggal')
    OWL_FILE.write_text(text.replace(end, fragment + '\n' + end), encoding='utf-8')
    Graph().parse(OWL_FILE)


if __name__ == '__main__':
    main()
