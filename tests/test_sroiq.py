"""Isolated OWL DL entailment tests for the HIKMAH SROIQ(D) extension.

The Java helper loads the ontology, removes SWRL rules only in memory because
HermiT 1.4.3 does not support SWRL built-ins, and adds disposable ABox facts.
No test individual is written to the production ontology.
"""
from __future__ import annotations

import os
from datetime import date
from pathlib import Path
import subprocess
import tempfile
import unittest

from rdflib import XSD

from audit.audit_sroiq import locate_owlapi
from engine.zakat import ZakatError, build_zakat_rdf, day
from tests.test_zakat import base


ROOT = Path(__file__).resolve().parent.parent


JAVA_SOURCE = r"""
import java.io.File;
import java.util.HashSet;
import java.util.Set;
import org.semanticweb.HermiT.Configuration;
import org.semanticweb.HermiT.Reasoner;
import org.semanticweb.owlapi.apibinding.OWLManager;
import org.semanticweb.owlapi.model.*;
import org.semanticweb.owlapi.reasoner.OWLReasoner;
import org.semanticweb.owlapi.rdf.rdfxml.parser.RDFXMLParserFactory;

public class HikmahSroiqInference {
  private static final String K = "http://kbr.quran.expert/ontology#";

  private static OWLNamedIndividual individual(OWLDataFactory df, String name) {
    return df.getOWLNamedIndividual(IRI.create("urn:hikmah:sroiq-test#" + name));
  }

  private static OWLReasoner reasoner(OWLOntology ontology) {
    Configuration configuration = new Configuration();
    return new Reasoner.ReasonerFactory().createReasoner(ontology, configuration);
  }

  private static Set<OWLAxiom> owlOnly(OWLOntology source) {
    Set<OWLAxiom> result = new HashSet<>();
    for (OWLAxiom axiom : source.getAxioms())
      if (!(axiom instanceof SWRLRule)) result.add(axiom);
    return result;
  }

  public static void main(String[] args) throws Exception {
    OWLOntologyManager loader = OWLManager.createOWLOntologyManager();
    HashSet<org.semanticweb.owlapi.io.OWLParserFactory> parsers = new HashSet<>();
    parsers.add(new RDFXMLParserFactory());
    loader.setOntologyParsers(parsers);
    OWLOntology source = loader.loadOntologyFromOntologyDocument(new File(args[0]));
    Set<OWLAxiom> base = owlOnly(source);

    OWLOntologyManager manager = OWLManager.createOWLOntologyManager();
    OWLOntology ontology = manager.createOntology(base);
    OWLDataFactory df = manager.getOWLDataFactory();

    OWLObjectProperty subKategori = df.getOWLObjectProperty(IRI.create(K + "subKategoriAset"));
    OWLObjectProperty memilikiAset = df.getOWLObjectProperty(IRI.create(K + "memilikiAset"));
    OWLObjectProperty melibatkanAset = df.getOWLObjectProperty(IRI.create(K + "melibatkanAset"));
    OWLObjectProperty asetMilikKasus = df.getOWLObjectProperty(IRI.create(K + "asetMilikKasus"));
    OWLObjectProperty alokasiKepada = df.getOWLObjectProperty(IRI.create(K + "alokasiKepada"));
    OWLObjectProperty alokasiAset = df.getOWLObjectProperty(IRI.create(K + "alokasiAset"));
    OWLObjectProperty menerimaAlokasiAset = df.getOWLObjectProperty(IRI.create(K + "menerimaAlokasiAset"));
    OWLObjectProperty memilikiPewaris = df.getOWLObjectProperty(IRI.create(K + "memilikiPewaris"));
    OWLDataProperty nilaiRupiah = df.getOWLDataProperty(IRI.create(K + "nilaiRupiah"));

    OWLNamedIndividual emas = individual(df, "KategoriEmas");
    OWLNamedIndividual logam = individual(df, "KategoriLogam");
    OWLNamedIndividual zakat = individual(df, "KategoriAsetZakat");
    OWLNamedIndividual kasus = individual(df, "Kasus001");
    OWLNamedIndividual aset = individual(df, "Rumah001");
    OWLNamedIndividual alokasi = individual(df, "Alokasi001");
    OWLNamedIndividual ahli = individual(df, "AhliWaris001");
    OWLNamedIndividual kasusSatu = individual(df, "KasusSatuPewaris");
    OWLNamedIndividual pewarisSatu = individual(df, "Pewaris001");

    manager.addAxiom(ontology, df.getOWLObjectPropertyAssertionAxiom(subKategori, emas, logam));
    manager.addAxiom(ontology, df.getOWLObjectPropertyAssertionAxiom(subKategori, logam, zakat));
    manager.addAxiom(ontology, df.getOWLObjectPropertyAssertionAxiom(memilikiAset, kasus, aset));
    manager.addAxiom(ontology, df.getOWLObjectPropertyAssertionAxiom(alokasiKepada, alokasi, ahli));
    manager.addAxiom(ontology, df.getOWLObjectPropertyAssertionAxiom(alokasiAset, alokasi, aset));
    manager.addAxiom(ontology, df.getOWLClassAssertionAxiom(df.getOWLClass(IRI.create(K + "Aset")), aset));
    manager.addAxiom(ontology, df.getOWLDataPropertyAssertionAxiom(
        nilaiRupiah, aset, df.getOWLLiteral(
            "80000000.00", df.getOWLDatatype(IRI.create("http://www.w3.org/2001/XMLSchema#decimal")))));
    manager.addAxiom(ontology, df.getOWLClassAssertionAxiom(
        df.getOWLClass(IRI.create(K + "KasusWarisan")), kasusSatu));
    manager.addAxiom(ontology, df.getOWLClassAssertionAxiom(
        df.getOWLClass(IRI.create(K + "Pewaris")), pewarisSatu));
    manager.addAxiom(ontology, df.getOWLObjectPropertyAssertionAxiom(
        memilikiPewaris, kasusSatu, pewarisSatu));

    OWLReasoner r = reasoner(ontology);
    System.out.println("BASE_CONSISTENT=" + r.isConsistent());
    System.out.println("S=" + r.isEntailed(df.getOWLObjectPropertyAssertionAxiom(subKategori, emas, zakat)));
    System.out.println("R_SUBPROPERTY=" + r.isEntailed(df.getOWLObjectPropertyAssertionAxiom(melibatkanAset, kasus, aset)));
    System.out.println("R_CHAIN=" + r.isEntailed(df.getOWLObjectPropertyAssertionAxiom(menerimaAlokasiAset, ahli, aset)));
    System.out.println("O=" + r.isEntailed(df.getOWLClassAssertionAxiom(
        df.getOWLClass(IRI.create(K + "PedomanZakatMal")),
        df.getOWLNamedIndividual(IRI.create(K + "Ayat_002_043")))));
    System.out.println("I=" + r.isEntailed(df.getOWLObjectPropertyAssertionAxiom(asetMilikKasus, aset, kasus)));
    System.out.println("Q_ONE_CONSISTENT=" + r.isConsistent());
    System.out.println("D=" + r.isEntailed(df.getOWLClassAssertionAxiom(
        df.getOWLClass(IRI.create(K + "AsetBernilaiPositif")), aset)));
    r.dispose();

    OWLOntologyManager missingManager = OWLManager.createOWLOntologyManager();
    OWLOntology missing = missingManager.createOntology(base);
    OWLDataFactory missingDf = missingManager.getOWLDataFactory();
    missingManager.addAxiom(missing, missingDf.getOWLClassAssertionAxiom(
        missingDf.getOWLClass(IRI.create(K + "KasusWarisan")), individual(missingDf, "KasusTanpaPewaris")));
    OWLReasoner missingReasoner = reasoner(missing);
    System.out.println("Q_MISSING_CONSISTENT=" + missingReasoner.isConsistent());
    missingReasoner.dispose();

    OWLOntologyManager twoManager = OWLManager.createOWLOntologyManager();
    OWLOntology two = twoManager.createOntology(base);
    OWLDataFactory twoDf = twoManager.getOWLDataFactory();
    OWLNamedIndividual kasusDua = individual(twoDf, "KasusDuaPewaris");
    OWLNamedIndividual pewarisA = individual(twoDf, "PewarisA");
    OWLNamedIndividual pewarisB = individual(twoDf, "PewarisB");
    OWLObjectProperty twoMemilikiPewaris = twoDf.getOWLObjectProperty(IRI.create(K + "memilikiPewaris"));
    twoManager.addAxiom(two, twoDf.getOWLClassAssertionAxiom(twoDf.getOWLClass(IRI.create(K + "KasusWarisan")), kasusDua));
    twoManager.addAxiom(two, twoDf.getOWLClassAssertionAxiom(twoDf.getOWLClass(IRI.create(K + "Pewaris")), pewarisA));
    twoManager.addAxiom(two, twoDf.getOWLClassAssertionAxiom(twoDf.getOWLClass(IRI.create(K + "Pewaris")), pewarisB));
    twoManager.addAxiom(two, twoDf.getOWLObjectPropertyAssertionAxiom(twoMemilikiPewaris, kasusDua, pewarisA));
    twoManager.addAxiom(two, twoDf.getOWLObjectPropertyAssertionAxiom(twoMemilikiPewaris, kasusDua, pewarisB));
    twoManager.addAxiom(two, twoDf.getOWLDifferentIndividualsAxiom(pewarisA, pewarisB));
    OWLReasoner twoReasoner = reasoner(two);
    System.out.println("Q_TWO_DISTINCT_INCONSISTENT=" + (!twoReasoner.isConsistent()));
    twoReasoner.dispose();
  }
}
"""


def protege_classpath() -> str:
    owlapi, hermit = locate_owlapi()
    if not owlapi or not hermit:
        raise unittest.SkipTest("OWLAPI/HermiT dari Protégé 5.6.9 tidak ditemukan")
    protege_root = owlapi.parent.parent
    jars = [owlapi]
    jars.extend(sorted((protege_root / "bundles").glob("*.jar")))
    jars.extend(sorted((protege_root / "plugins").glob("rdf-library-*.jar")))
    jars.append(hermit)
    temp_root = Path.home() / "AppData" / "Local" / "Temp" / "opencode"
    for pattern in ("caffeine-*.jar", "hppcrt-*.jar", "xz-*.jar", "automaton-*.jar"):
        jars.extend(temp_root.glob(pattern))
    return os.pathsep.join(str(jar) for jar in jars if jar.exists())


class SroiqDlInference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ontology = Path(os.environ.get("HIKMAH_ONTOLOGY", ROOT / "quran_kbr_keuangan_islam_swrl.owl")).resolve()
        classpath = protege_classpath()
        cls.temp = tempfile.TemporaryDirectory(prefix="hikmah_sroiq_")
        source = Path(cls.temp.name) / "HikmahSroiqInference.java"
        source.write_text(JAVA_SOURCE, encoding="utf-8")
        compile_result = subprocess.run(
            ["javac", "-cp", classpath, str(source)], capture_output=True, text=True, timeout=120
        )
        if compile_result.returncode:
            raise AssertionError(compile_result.stderr)
        run_result = subprocess.run(
            ["java", "-cp", classpath + os.pathsep + cls.temp.name, "HikmahSroiqInference", str(ontology)],
            capture_output=True, text=True, timeout=120,
        )
        if run_result.returncode:
            raise AssertionError(run_result.stderr or run_result.stdout)
        cls.actual = dict(line.split("=", 1) for line in run_result.stdout.splitlines() if "=" in line)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def assert_true(self, marker):
        self.assertEqual(self.actual.get(marker), "true", self.actual)

    def test_s_transitive_role(self):
        self.assert_true("S")

    def test_r_subproperty_and_chain(self):
        self.assert_true("R_SUBPROPERTY")
        self.assert_true("R_CHAIN")

    def test_o_nominal(self):
        self.assert_true("O")

    def test_i_inverse_role(self):
        self.assert_true("I")

    def test_q_qualified_cardinality_and_owa(self):
        self.assert_true("Q_ONE_CONSISTENT")
        self.assert_true("Q_TWO_DISTINCT_INCONSISTENT")
        self.assert_true("Q_MISSING_CONSISTENT")

    def test_d_datatype_restriction(self):
        self.assert_true("D")


class CalendarDatatypeMigration(unittest.TestCase):
    def test_runtime_dates_are_validated_calendar_strings(self):
        graph = build_zakat_rdf(base(), "urn:hikmah:case:" + ("a" * 32))
        date_predicates = {
            "http://kbr.quran.expert/ontology#tanggalPerhitungan",
            "http://kbr.quran.expert/ontology#tanggalMulaiMilik",
        }
        literals = [value for _, predicate, value in graph if str(predicate) in date_predicates]
        self.assertEqual(len(literals), 2)
        self.assertTrue(all(value.datatype == XSD.string for value in literals))

    def test_iso_calendar_boundaries_remain_strict(self):
        self.assertEqual(day("2024-02-29", "tanggal"), date(2024, 2, 29))
        with self.assertRaises(ZakatError):
            day("2023-02-29", "tanggal")
        with self.assertRaises(ZakatError):
            day("2026-11-19T00:00:00", "tanggal")


if __name__ == "__main__":
    unittest.main(verbosity=2)
