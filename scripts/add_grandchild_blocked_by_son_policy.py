"""Closed KHI/Faraid policy: paternal grandchild blocked by a living parent son.

When a paternal-line grandchild's recorded father (AnakLakiLakiPewaris) is alive
at the time of death, both KHI Pasal 185 (which applies only when the parent
predeceased the decedent) and classical faraid agree that the grandchild is
blocked. Cases where the grandchild's parent predeceased while an uncle is alive
remain NEEDS_EXPERT_REVIEW because KHI Pasal 185 vs classical faraid differs.
"""
from xml.etree import ElementTree as ET

from rdflib import Graph, Literal, Namespace, OWL, RDF, XSD

if __package__:
    from .add_f01_khi_policy import K, OWL_FILE, rule
else:
    from add_f01_khi_policy import K, OWL_FILE, rule


T = Namespace('urn:hikmah:grandchild-blocked-by-living-son:')
V = Namespace('urn:swrl:var#')
SWRL = Namespace('http://www.w3.org/2003/11/swrl#')
YES = Literal(True, datatype=XSD.boolean)
NO = Literal(False, datatype=XSD.boolean)
ONE = Literal(1, datatype=XSD.integer)
TWO = Literal(2, datatype=XSD.integer)
REFERENCE = 'https://bphn.go.id/data/documents/perkawinan.pdf'
SOURCE = 'KHI Pasal 174 & 185 (orang tua penghubung masih hidup); QS An-Nisa 4:11; Hadis Bukhari 6732'


def build():
    graph = Graph()
    graph.bind('kbr', K)
    for var in ('grandchild', 'parent'):
        graph.add((V[var], RDF.type, SWRL.Variable))

    decision_cls = 'KeputusanFinalHijabCucuGarisPutraOlehAnakLakiLaki'
    subject = K[decision_cls]
    graph.add((subject, RDF.type, OWL.Class))
    for predicate, value in (
        (K.jenisKeputusanHukum, 'BLOCKED'),
        (K.statusKeputusan, 'FINAL'),
        (K.profilKeputusanRadd, 'KHI_REVIEW'),
        (K.idKelompokKeputusan, 'cucu_garis_putra'),
        (K.labelPenerima, 'Cucu garis putra (terhalang anak laki-laki)'),
        (K.kodeAturan, 'WR65'),
        (K.dasarHukumKHI, SOURCE),
        (K.rujukanKebijakan, REFERENCE),
    ):
        graph.add((subject, predicate, Literal(value)))
    for role in ('cucu_laki_laki_garis_putra', 'cucu_perempuan_garis_putra'):
        graph.add((subject, K.peranKeluargaFinal, Literal(role)))
    graph.add((subject, K.ketentuan, Literal(
        'Cucu garis putra terhalang final apabila orang tua penghubungnya '
        '(anak laki-laki pewaris) masih hidup saat pewaris wafat dan seluruh '
        'syarat cakupan telah terverifikasi.', lang='id')))

    common = [
        ('class', 'KasusWarisDalamCakupan', None),
        ('class', 'AnakLakiLakiAshabah', None),
        ('data', 'rosterKandidatSinkron', YES),
        ('data', 'faktaKeluargaLengkap', YES),
        ('data', 'kondisiGenerasiCucuTerverifikasi', YES),
        ('data', 'adaHartaBersama', NO),
        ('data', 'adaWasiatTerverifikasi', NO),
        ('data', 'jumlahAnakLakiLaki', '?n'),
        ('builtin', 'greaterThanOrEqual', ('?n', ONE)),
    ]

    for suffix, cls in (
        ('WR65A_HijabCucuLakiLakiGarisPutraOlehAyahHidup', 'CucuLakiLakiDariAnakLakiLaki'),
        ('WR65B_HijabCucuPerempuanGarisPutraOlehAyahHidup', 'CucuPerempuanDariAnakLakiLaki'),
    ):
        body = common + [
            ('object', 'memilikiKerabatKandidat', 'case', 'grandchild'),
            ('class', cls, 'grandchild'),
            ('class', 'TerhalangOlehAnakLakiLaki', 'grandchild'),
            ('data', 'generasiKeturunan', TWO, 'grandchild'),
            ('data', 'hidupSaatPewarisWafat', YES, 'grandchild'),
            ('data', 'hubunganKeluargaTerverifikasi', YES, 'grandchild'),
            ('object', 'melaluiAnakTercatat', 'grandchild', 'parent'),
            ('class', 'AnakLakiLakiPewaris', 'parent'),
            ('data', 'hidupSaatPewarisWafat', YES, 'parent'),
            ('data', 'hubunganKeluargaTerverifikasi', YES, 'parent'),
        ]
        rule(graph, suffix, body, decision_cls, head_var='grandchild', owner=T)

    return graph


def main():
    text = OWL_FILE.read_text(encoding='utf-8')
    if __package__:
        from .repair_protege_swrl import migration_present
    else:
        from repair_protege_swrl import migration_present
    generated, active = build(), Graph().parse(OWL_FILE)
    if migration_present(generated, active, (
            'WR65A_HijabCucuLakiLakiGarisPutraOlehAyahHidup',
            'WR65B_HijabCucuPerempuanGarisPutraOlehAyahHidup')):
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
