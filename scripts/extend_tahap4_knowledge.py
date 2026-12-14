"""Idempotently add the Tahap 4 decision vocabulary and reusable SWRL rules.

The active OWL file remains the source of legal knowledge.  This migration is
kept as a reproducible description of the RDF/XML changes; generated Jena
rules are still produced only by ``scripts/swrl_to_jena.py``.
"""
from pathlib import Path

from rdflib import Graph, Literal, Namespace, RDF, RDFS, URIRef, XSD, OWL


ROOT = Path(__file__).resolve().parent.parent
OWL_FILE = ROOT / "HIKMAH_SROIQD_Warisan_Tahap2.owl"
K = Namespace("http://kbr.quran.expert/ontology#")
SWRL = Namespace("http://www.w3.org/2003/11/swrl#")
SWRLB = Namespace("http://www.w3.org/2003/11/swrlb#")
T4 = Namespace("urn:hikmah:tahap4:")
V = Namespace("urn:hikmah:tahap4:variables#")
KHI_SOURCE = "KHI Buku II Pasal 176-182, 192-193"
KHI_REFERENCE = "https://bphn.go.id/data/documents/perkawinan.pdf"


def clear_previous(graph):
    """Remove only resources owned by this migration before rebuilding them."""
    owned = {node for triple in graph for node in triple
             if isinstance(node, URIRef) and str(node).startswith(str(T4))}
    for node in owned:
        graph.remove((node, None, None))
        graph.remove((None, None, node))


def declare_vocabulary(graph):
    # This property predates Tahap 4 as an OWL datatype property. A prior
    # interrupted migration may have added an illegal annotation-property pun.
    graph.remove((K.peranKeluargaFinal, RDF.type, OWL.AnnotationProperty))
    for name in ("jenisKeputusanHukum", "statusKeputusan", "idKelompokKeputusan",
                 "idKelompokResidu", "labelPenerima",
                 "bobotKeputusan", "memerlukanKelasKasus", "propertiJumlahPenerima"):
        graph.add((K[name], RDF.type, OWL.AnnotationProperty))
    for name in ("jumlahAyah", "jumlahIbu"):
        graph.add((K[name], RDF.type, OWL.DatatypeProperty))
        graph.add((K[name], RDFS.range, XSD.nonNegativeInteger))
    for name in ("rosterKandidatSinkron",):
        graph.add((K[name], RDF.type, OWL.DatatypeProperty))
        graph.add((K[name], RDFS.range, XSD.boolean))


def metadata(graph, class_name, *, kind, group=None, pool=None, role=None,
             label=None, count_property=None, weight=None, code=None,
             source=None, reference=None, requires=None):
    cls = K[class_name]
    graph.add((cls, RDF.type, OWL.Class))
    graph.set((cls, K.jenisKeputusanHukum, Literal(kind)))
    graph.set((cls, K.statusKeputusan, Literal("FINAL")))
    if group:
        graph.set((cls, K.idKelompokKeputusan, Literal(group)))
    if pool:
        graph.set((cls, K.idKelompokResidu, Literal(pool)))
    if role:
        graph.set((cls, K.peranKeluargaFinal, Literal(role)))
    if label:
        graph.set((cls, K.labelPenerima, Literal(label)))
    if count_property:
        graph.set((cls, K.propertiJumlahPenerima, K[count_property]))
    if weight is not None:
        graph.set((cls, K.bobotKeputusan, Literal(weight, datatype=XSD.positiveInteger)))
    if code:
        graph.set((cls, K.kodeAturan, Literal(code)))
    if source:
        graph.set((cls, K.dasarHukumKHI, Literal(source)))
    if reference:
        graph.set((cls, K.rujukanKebijakan, Literal(reference)))
    if requires:
        graph.set((cls, K.memerlukanKelasKasus, K[requires]))


def class_atom(graph, rule_name, index, predicate, variable):
    atom = T4[f"{rule_name}:atom:{index}"]
    graph.add((atom, RDF.type, SWRL.ClassAtom))
    graph.add((atom, SWRL.classPredicate, K[predicate]))
    graph.add((atom, SWRL.argument1, V[variable]))
    return atom


def data_atom(graph, rule_name, index, predicate, variable, value):
    atom = T4[f"{rule_name}:atom:{index}"]
    graph.add((atom, RDF.type, SWRL.DatavaluedPropertyAtom))
    graph.add((atom, SWRL.propertyPredicate, K[predicate]))
    graph.add((atom, SWRL.argument1, V[variable]))
    graph.add((atom, SWRL.argument2, value if isinstance(value, (URIRef, Literal)) else V[value]))
    return atom


def object_atom(graph, rule_name, index, predicate, left, right):
    atom = T4[f"{rule_name}:atom:{index}"]
    graph.add((atom, RDF.type, SWRL.IndividualPropertyAtom))
    graph.add((atom, SWRL.propertyPredicate, K[predicate]))
    graph.add((atom, SWRL.argument1, V[left]))
    graph.add((atom, SWRL.argument2, V[right]))
    return atom


def builtin_atom(graph, rule_name, index, builtin, left, right):
    atom = T4[f"{rule_name}:atom:{index}"]
    graph.add((atom, RDF.type, SWRL.BuiltinAtom))
    graph.add((atom, SWRL.builtin, SWRLB[builtin]))
    head = T4[f"{rule_name}:builtin:{index}:list:0"]
    tail = T4[f"{rule_name}:builtin:{index}:list:1"]
    graph.add((head, RDF.first, V[left]))
    graph.add((head, RDF.rest, tail))
    graph.add((tail, RDF.first, right if isinstance(right, Literal) else V[right]))
    graph.add((tail, RDF.rest, RDF.nil))
    graph.add((atom, SWRL.arguments, head))
    return atom


def rdf_list(graph, rule_name, side, members):
    if not members:
        return RDF.nil
    nodes = [T4[f"{rule_name}:{side}:list:{i}"] for i in range(len(members))]
    for index, (node, member) in enumerate(zip(nodes, members)):
        graph.add((node, RDF.first, member))
        graph.add((node, RDF.rest, nodes[index + 1] if index + 1 < len(nodes) else RDF.nil))
    return nodes[0]


def add_rule(graph, name, body_specs, head_class):
    rule = T4[f"rule:{name}"]
    graph.add((rule, RDF.type, SWRL.Imp))
    graph.add((rule, RDFS.label, Literal(name)))
    atoms = []
    for index, spec in enumerate(body_specs):
        kind, values = spec[0], spec[1:]
        if kind == "class":
            atoms.append(class_atom(graph, name, index, *values))
        elif kind == "data":
            atoms.append(data_atom(graph, name, index, *values))
        elif kind == "object":
            atoms.append(object_atom(graph, name, index, *values))
        elif kind == "builtin":
            atoms.append(builtin_atom(graph, name, index, *values))
        else:
            raise ValueError(f"Unknown atom kind {kind}")
    head = class_atom(graph, name, len(body_specs), head_class, "case")
    # Person-level rules explicitly use ``person`` as the head argument.
    if head_class.startswith(("SaudaraKandungPerempuanAshabahBilGhair4",
                              "SaudaraSeayahPerempuanAshabahBilGhair4",
                              "HakFinalSaudara")):
        graph.set((head, SWRL.argument1, V["person"]))
    graph.add((rule, SWRL.body, rdf_list(graph, name, "body", atoms)))
    graph.add((rule, SWRL.head, rdf_list(graph, name, "head", [head])))


def common_sibling_case(kind):
    zero = Literal(0, datatype=XSD.integer)
    false = Literal(False, datatype=XSD.boolean)
    true = Literal(True, datatype=XSD.boolean)
    specs = [
        ("class", "KasusWarisan", "case"),
        ("data", "faktaSilsilahLengkap", "case", true),
        ("data", "rosterKandidatSinkron", "case", true),
        ("data", "ayahHidup", "case", false),
        ("data", "ibuHidup", "case", false),
        ("data", "kakekDariAyahHidup", "case", false),
        ("data", "adaHartaBersama", "case", false),
        ("data", "adaWasiatTerverifikasi", "case", false),
        ("data", "kondisiNenekSudahDiverifikasi", "case", true),
        ("data", "jumlahNenekPenerimaLayak", "case", zero),
    ]
    for prop in ("jumlahAnak", "jumlahAnakLakiLaki", "jumlahAnakPerempuan",
                 "jumlahIstri", "jumlahSuami", "jumlahCucuLakiLakiGarisPutra",
                 "jumlahCucuPerempuanGarisPutra", "jumlahSaudaraSeibuTotal"):
        specs.append(("data", prop, "case", zero))
    if kind == "kandung":
        specs += [("data", "jumlahSaudaraSeayahLakiLaki", "case", zero),
                  ("data", "jumlahSaudaraSeayahPerempuan", "case", zero),
                  ("data", "jumlahSaudaraKandungLakiLaki", "case", V["count"]),
                  ("builtin", "greaterThanOrEqual", "count", Literal(1, datatype=XSD.integer)),
                  ("data", "jumlahSaudaraKandungPerempuan", "case", V["femaleCount"]),
                  ("builtin", "greaterThanOrEqual", "femaleCount", Literal(1, datatype=XSD.integer))]
    else:
        specs += [("data", "jumlahSaudaraKandungLakiLaki", "case", zero),
                  ("data", "jumlahSaudaraKandungPerempuan", "case", zero),
                  ("data", "jumlahSaudaraSeayahLakiLaki", "case", V["count"]),
                  ("builtin", "greaterThanOrEqual", "count", Literal(1, datatype=XSD.integer)),
                  ("data", "jumlahSaudaraSeayahPerempuan", "case", V["femaleCount"]),
                  ("builtin", "greaterThanOrEqual", "femaleCount", Literal(1, datatype=XSD.integer))]
    return specs


def add_metadata(graph):
    fixed = {
        "BagianIstriSeperdelapan": ("istri", "Istri", "jumlahIstri"),
        "BagianIstriSeperempat": ("istri", "Istri", "jumlahIstri"),
        "BagianSuamiSeperempat": ("suami", "Suami", "jumlahSuami"),
        "BagianSuamiSetengah": ("suami", "Suami", "jumlahSuami"),
        "BagianIbuSeperenam": ("ibu", "Ibu", "jumlahIbu"),
        "BagianDasarAyahSeperenam": ("ayah", "Ayah", "jumlahAyah"),
        "BagianAnakPerempuanTunggal": ("anak_perempuan", "Anak perempuan", "jumlahAnakPerempuan"),
        "BagianAnakPerempuanDuaPertiga": ("anak_perempuan", "Anak perempuan", "jumlahAnakPerempuan"),
        "BagianIbuSepertiga": ("ibu", "Ibu", "jumlahIbu"),
    }
    for class_name, (role, label, count) in fixed.items():
        metadata(graph, class_name, kind="FIXED", group=role, role=role,
                 label=label, count_property=count)
    for class_name in ("IbuSepertigaSisaSuami", "IbuSepertigaSisaIstri"):
        metadata(graph, class_name, kind="REMAINDER_FRACTION", group="ibu", role="ibu",
                 label="Ibu", count_property="jumlahIbu", requires="KasusUmariyatainKHI")
    metadata(graph, "AulLayak", kind="AUL")
    metadata(graph, "RaddKHI193TanpaPasangan", kind="RADD", code="WR50")
    metadata(graph, "PenerimaRaddIbu", kind="RADD_RECIPIENT", group="ibu")
    metadata(graph, "PenerimaRaddAnakPerempuan", kind="RADD_RECIPIENT", group="anak_perempuan")
    for class_name in ("SaudaraKandungTerhalangOlehAnakLakiLaki",
                       "SaudaraKandungTerhalangOlehAyah"):
        metadata(graph, class_name, kind="BLOCKED", group="saudara_kandung",
                 label="Saudara kandung", count_property="jumlahSaudaraKandung")

    # Existing Tahap 3E final rights now use the same backend-neutral contract.
    for class_name, group, label in (
        ("HakFinalSaudaraSeibuKolektif3E", "saudara_seibu", "Saudara seibu"),
        ("HakFinalSaudariKandung3E", "saudara_kandung_perempuan", "Saudari kandung"),
        ("HakFinalNenekKolektif3E", "nenek", "Nenek"),
    ):
        metadata(graph, class_name, kind="FIXED", group=group, label=label)

    for class_name, role, label, count, weight in (
        ("HakFinalResiduAnakLakiLaki4", "anak_laki_laki", "Anak laki-laki", "jumlahAnakLakiLaki", 2),
        ("HakFinalResiduAnakPerempuan4", "anak_perempuan", "Anak perempuan", "jumlahAnakPerempuan", 1),
    ):
        metadata(graph, class_name, kind="RESIDUE_WEIGHTED", group=role,
                 pool="ashabah_anak", role=role, label=label, count_property=count,
                 weight=weight, code="WR07", source="KHI Pasal 176",
                 reference=KHI_REFERENCE)
    metadata(graph, "HakFinalResiduAyahUmariyatain4", kind="RESIDUE_SINGLE",
             group="ayah", role="ayah", label="Ayah", count_property="jumlahAyah",
             code="WR12", source="KHI Pasal 178 ayat (2)", reference=KHI_REFERENCE,
             requires="KasusUmariyatainKHI")

    sibling_meta = (
        ("HakFinalSaudaraKandungLakiLaki4", "ashabah_kandung", "saudara_kandung_laki_laki", "Saudara kandung laki-laki", 2, "WR59"),
        ("HakFinalSaudaraKandungPerempuan4", "ashabah_kandung", "saudara_kandung_perempuan", "Saudara kandung perempuan", 1, "WR59"),
        ("HakFinalSaudaraSeayahLakiLaki4", "ashabah_seayah", "saudara_seayah_laki_laki", "Saudara seayah laki-laki", 2, "WR60"),
        ("HakFinalSaudaraSeayahPerempuan4", "ashabah_seayah", "saudara_seayah_perempuan", "Saudara seayah perempuan", 1, "WR60"),
    )
    for class_name, pool, role, label, weight, code in sibling_meta:
        metadata(graph, class_name, kind="RESIDUE_WEIGHTED", group=role, pool=pool,
                 role=role, label=label, weight=weight, code=code,
                 source="KHI Pasal 182", reference=KHI_REFERENCE)
    for cls in ("KasusSaudaraKandungAshabahFinal4", "KasusSaudaraSeayahAshabahFinal4",
                "SaudaraKandungPerempuanAshabahBilGhair4",
                "SaudaraSeayahPerempuanAshabahBilGhair4"):
        graph.add((K[cls], RDF.type, OWL.Class))


def add_rules(graph):
    true = Literal(True, datatype=XSD.boolean)
    one = Literal(1, datatype=XSD.integer)
    add_rule(graph, "WR57A_FinalResiduAnakLakiLaki", [
        ("class", "KasusWarisDalamCakupan", "case"),
        ("class", "AnakLakiLakiAshabah", "case"),
        ("data", "faktaKeluargaLengkap", "case", true),
        ("data", "jumlahAnakLakiLaki", "case", V["count"]),
        ("builtin", "greaterThanOrEqual", "count", one),
    ], "HakFinalResiduAnakLakiLaki4")
    add_rule(graph, "WR57B_FinalResiduAnakPerempuan", [
        ("class", "KasusWarisDalamCakupan", "case"),
        ("class", "AnakLakiLakiAshabah", "case"),
        ("data", "faktaKeluargaLengkap", "case", true),
        ("data", "jumlahAnakPerempuan", "case", V["count"]),
        ("builtin", "greaterThanOrEqual", "count", one),
    ], "HakFinalResiduAnakPerempuan4")
    add_rule(graph, "WR58_FinalResiduAyahUmariyatain", [
        ("class", "KasusUmariyatainKHI", "case"),
    ], "HakFinalResiduAyahUmariyatain4")

    add_rule(graph, "WR59A_KasusSaudaraKandungAshabahFinal", common_sibling_case("kandung"),
             "KasusSaudaraKandungAshabahFinal4")
    add_rule(graph, "WR60A_KasusSaudaraSeayahAshabahFinal", common_sibling_case("seayah"),
             "KasusSaudaraSeayahAshabahFinal4")
    for code, marker, base, candidate, final in (
        ("WR59B", "KasusSaudaraKandungAshabahFinal4", "SaudaraKandungPerempuan", "SaudaraKandungPerempuanAshabahBilGhair4", None),
        ("WR60B", "KasusSaudaraSeayahAshabahFinal4", "SaudaraSeayahPerempuan", "SaudaraSeayahPerempuanAshabahBilGhair4", None),
    ):
        add_rule(graph, code + "_KelayakanBilGhair", [
            ("class", marker, "case"),
            ("object", "memilikiKerabatKandidat", "case", "person"),
            ("class", base, "person"),
        ], candidate)
    for code, marker, base, final in (
        ("WR59C", "KasusSaudaraKandungAshabahFinal4", "SaudaraKandungLakiLakiAshabahBinafsihi", "HakFinalSaudaraKandungLakiLaki4"),
        ("WR59D", "KasusSaudaraKandungAshabahFinal4", "SaudaraKandungPerempuanAshabahBilGhair4", "HakFinalSaudaraKandungPerempuan4"),
        ("WR60C", "KasusSaudaraSeayahAshabahFinal4", "SaudaraSeayahLakiLakiAshabahBinafsihi", "HakFinalSaudaraSeayahLakiLaki4"),
        ("WR60D", "KasusSaudaraSeayahAshabahFinal4", "SaudaraSeayahPerempuanAshabahBilGhair4", "HakFinalSaudaraSeayahPerempuan4"),
    ):
        add_rule(graph, code + "_HakFinal", [
            ("class", marker, "case"),
            ("object", "memilikiKerabatKandidat", "case", "person"),
            ("class", base, "person"),
        ], final)


def main():
    graph = Graph().parse(OWL_FILE)
    clear_previous(graph)
    for variable in ("case", "person", "count", "femaleCount"):
        graph.add((V[variable], RDF.type, SWRL.Variable))
    declare_vocabulary(graph)
    add_metadata(graph)
    add_rules(graph)
    graph.serialize(OWL_FILE, format="xml")
    print(f"[OK] Tahap 4 knowledge written to {OWL_FILE} ({len(graph)} triples)")


if __name__ == "__main__":
    main()
