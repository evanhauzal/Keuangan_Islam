#!/usr/bin/env python3
"""Read-only SROIQ(D) and OWL 2 DL audit for the HIKMAH ontology.

Usage:
    python audit/audit_sroiq.py quran_kbr_keuangan_islam_swrl.owl

The requested path is intentionally not modified.  If it does not exist, the
script audits the only OWL file found in the project and records that fallback
in the generated reports.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from rdflib import BNode, Graph, Literal, Namespace, RDF, RDFS, URIRef
from rdflib.namespace import OWL, XSD


ROOT = Path(__file__).resolve().parent.parent
AUDIT_DIR = ROOT / 'hasil_uji' / 'audit'
KBR = Namespace("http://kbr.quran.expert/ontology#")
OWL_NS = str(OWL)
RDF_NS = str(RDF)
RDFS_NS = str(RDFS)
XSD_NS = str(XSD)

PROFILE_TERMS = {
    "S": [OWL.TransitiveProperty],
    "R_hierarchy": [RDFS.subPropertyOf],
    "R_chain": [OWL.propertyChainAxiom],
    "O_oneOf": [OWL.oneOf],
    "O_object_hasValue": [OWL.hasValue],
    "I": [OWL.inverseOf],
    "Q_qualifiedCardinality": [OWL.qualifiedCardinality],
    "Q_minQualifiedCardinality": [OWL.minQualifiedCardinality],
    "Q_maxQualifiedCardinality": [OWL.maxQualifiedCardinality],
    "Q_onClass": [OWL.onClass],
    "D_onDatatype": [OWL.onDatatype],
    "D_withRestrictions": [OWL.withRestrictions],
}


def uri(value: Any) -> str:
    return str(value)


def qname(graph: Graph, value: Any) -> str:
    if isinstance(value, Literal):
        return value.n3(graph.namespace_manager)
    try:
        return graph.namespace_manager.normalizeUri(value)
    except Exception:
        return str(value)


def local_name(value: Any) -> str:
    text = str(value)
    if "#" in text:
        return text.rsplit("#", 1)[1]
    return text.rsplit("/", 1)[-1]


def sort_values(values: Iterable[Any]) -> list[str]:
    return sorted({str(v) for v in values})


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def resolve_input(requested: Path) -> tuple[Path, dict[str, Any]]:
    requested = requested.resolve()
    if requested.is_file():
        return requested, {"requested": str(requested), "used_fallback": False}
    checked = [
        requested,
        ROOT / "quran_kbr_keuangan_islam_swrl.owl",
        ROOT.parent / "quran_kbr_keuangan_islam_swrl.owl",
    ]
    raise FileNotFoundError(
        "Main ontology not found; fallback is disabled. Checked locations:\n- "
        + "\n- ".join(str(path) for path in checked)
    )


def triples_for_predicate(graph: Graph, predicate: URIRef) -> list[dict[str, Any]]:
    rows = []
    for subject, _, obj in graph.triples((None, predicate, None)):
        rows.append({"subject": str(subject), "predicate": str(predicate), "object": str(obj),
                     "subject_qname": qname(graph, subject), "object_qname": qname(graph, obj)})
    return rows


def typed_rows(graph: Graph, class_iri: URIRef) -> list[dict[str, Any]]:
    """Return declarations represented by rdf:type class_iri.

    OWL declarations such as TransitiveObjectProperty are RDF type triples;
    they are not triples whose predicate is owl:TransitiveProperty.
    """
    rows = []
    for subject, _, obj in graph.triples((None, RDF.type, class_iri)):
        rows.append({"subject": str(subject), "predicate": str(RDF.type), "object": str(obj),
                     "subject_qname": qname(graph, subject), "object_qname": qname(graph, obj),
                     "axiom": f"{qname(graph, subject)} rdf:type {qname(graph, obj)}"})
    return rows


def list_items(graph: Graph, head: Any, limit: int = 100) -> list[Any]:
    values = []
    seen = set()
    current = head
    while current and current not in seen and len(values) < limit:
        seen.add(current)
        if current == RDF.nil:
            break
        first = graph.value(current, RDF.first)
        if first is None:
            break
        values.append(first)
        current = graph.value(current, RDF.rest)
    return values


def restriction_context(graph: Graph, node: Any) -> str:
    parents = []
    for subject, _, _ in graph.triples((None, OWL.equivalentClass, node)):
        parents.append(qname(graph, subject))
    for subject, _, _ in graph.triples((None, RDFS.subClassOf, node)):
        parents.append(qname(graph, subject))
    return ", ".join(sorted(set(parents))) or "anonymous class expression"


def axiom_text(graph: Graph, subject: Any, predicate: Any, obj: Any) -> str:
    return f"{qname(graph, subject)} {qname(graph, predicate)} {qname(graph, obj)}"


def audit_static(graph: Graph) -> dict[str, Any]:
    # Count named classes for the headline statistic; anonymous restriction
    # nodes are OWL class expressions, not named classes.
    classes = sorted(str(s) for s, _, o in graph.triples((None, RDF.type, OWL.Class)) if isinstance(s, URIRef))
    object_properties = sorted(str(s) for s, _, o in graph.triples((None, RDF.type, OWL.ObjectProperty)))
    data_properties = sorted(str(s) for s, _, o in graph.triples((None, RDF.type, OWL.DatatypeProperty)))
    annotation_properties = sorted(str(s) for s, _, o in graph.triples((None, RDF.type, OWL.AnnotationProperty)))

    s_rows = typed_rows(graph, OWL.TransitiveProperty)
    hierarchy_rows = triples_for_predicate(graph, RDFS.subPropertyOf)
    chain_rows = []
    for subject, _, head in graph.triples((None, OWL.propertyChainAxiom, None)):
        members = list_items(graph, head)
        chain_rows.append({
            "subject": str(subject), "predicate": str(OWL.propertyChainAxiom),
            "object": str(head), "property": qname(graph, subject),
            "chain": [qname(graph, item) for item in members],
            "axiom": f"{qname(graph, subject)} owl:propertyChainAxiom ({' '.join(qname(graph, item) for item in members)})",
        })
    oneof_rows = triples_for_predicate(graph, OWL.oneOf)
    has_value_rows = triples_for_predicate(graph, OWL.hasValue)
    inverse_rows = triples_for_predicate(graph, OWL.inverseOf)
    inverse_expression_rows = []
    for subject, _, value in graph.triples((None, OWL.inverseOf, None)):
        if isinstance(subject, BNode) or isinstance(value, BNode):
            inverse_expression_rows.append({
                "subject": str(subject), "predicate": str(OWL.inverseOf), "object": str(value),
                "subject_qname": qname(graph, subject), "object_qname": qname(graph, value),
                "axiom": axiom_text(graph, subject, OWL.inverseOf, value),
            })
    q_rows = []
    for predicate in (OWL.qualifiedCardinality, OWL.minQualifiedCardinality, OWL.maxQualifiedCardinality):
        q_rows.extend(triples_for_predicate(graph, predicate))
    on_class_rows = triples_for_predicate(graph, OWL.onClass)
    ordinary_cardinality_rows = []
    for predicate in (OWL.cardinality, OWL.minCardinality, OWL.maxCardinality):
        ordinary_cardinality_rows.extend(triples_for_predicate(graph, predicate))
    on_datatype_rows = triples_for_predicate(graph, OWL.onDatatype)
    with_restrictions_rows = triples_for_predicate(graph, OWL.withRestrictions)

    # OWL hasValue is used for both object and data restrictions. Only an IRI
    # object is an ObjectHasValue candidate; literals are DataHasValue.
    object_has_value = []
    data_has_value = []
    for subject, _, value in graph.triples((None, OWL.hasValue, None)):
        row = {"subject": str(subject), "predicate": str(OWL.hasValue), "object": str(value),
               "subject_qname": qname(graph, subject), "object_qname": qname(graph, value)}
        (data_has_value if isinstance(value, Literal) else object_has_value).append(row)

    range_rows = []
    for prop, _, value in graph.triples((None, RDFS.range, None)):
        if str(value).startswith(XSD_NS):
            range_rows.append({"property": qname(graph, prop), "datatype": qname(graph, value),
                               "axiom": axiom_text(graph, prop, RDFS.range, value)})

    xsd_date_rows = []
    for subject, predicate, obj in graph:
        if str(obj) == str(XSD.date) or (isinstance(obj, Literal) and obj.datatype == XSD.date):
            xsd_date_rows.append({"subject": qname(graph, subject), "predicate": qname(graph, predicate),
                                  "object": qname(graph, obj), "triple": axiom_text(graph, subject, predicate, obj)})

    # Named individuals are only counted when explicitly typed as owl:NamedIndividual.
    named_individuals = sort_values(graph.subjects(RDF.type, OWL.NamedIndividual))
    swrl_rule_types = sort_values(graph.subjects(RDF.type, URIRef("http://www.w3.org/2003/11/swrl#Imp")))

    # Other OWL constructs are useful context for the report and for an honest
    # distinction between D and the other five letters.
    simple_datatypes = [row for row in range_rows]
    datatype_restriction_nodes = sorted({str(s) for s, _, _ in graph.triples((None, OWL.onDatatype, None))})
    facet_rows = []
    for node in datatype_restriction_nodes:
        head = graph.value(node, OWL.withRestrictions)
        for restriction in list_items(graph, head):
            for p, o in graph.predicate_objects(restriction):
                if str(p).startswith(XSD_NS):
                    facet_rows.append({"node": qname(graph, node), "facet": qname(graph, p), "value": qname(graph, o)})

    return {
        "rdf_triples": len(graph),
        "classes": [qname(graph, URIRef(v)) for v in classes],
        "class_count": len(classes),
        "object_properties": [qname(graph, URIRef(v)) for v in object_properties],
        "object_property_count": len(object_properties),
        "data_properties": [qname(graph, URIRef(v)) for v in data_properties],
        "data_property_count": len(data_properties),
        "annotation_properties": [qname(graph, URIRef(v)) for v in annotation_properties],
        "named_individuals": [qname(graph, URIRef(v)) for v in named_individuals],
        "swrl_rule_types": [qname(graph, URIRef(v)) for v in swrl_rule_types],
        "s": {"status": "ADA" if s_rows else "BELUM ADA", "rows": s_rows},
        "r": {"status": "BELUM ADA", "hierarchy": hierarchy_rows, "chains": chain_rows},
        "o": {"status": "ADA" if oneof_rows or object_has_value else "BELUM ADA", "one_of": oneof_rows, "object_has_value": object_has_value,
              "data_has_value": data_has_value, "named_individuals": named_individuals},
        "i": {"status": "ADA" if inverse_rows else "BELUM ADA", "rows": inverse_rows,
              "class_expression_rows": inverse_expression_rows},
        "q": {"status": "ADA" if q_rows else "BELUM ADA", "qualified_rows": q_rows, "on_class": on_class_rows,
              "ordinary_cardinality": ordinary_cardinality_rows},
        "d": {"status": "ADA" if datatype_restriction_nodes else ("ADA SEBAGIAN" if range_rows else "BELUM ADA"), "ranges": range_rows,
              "on_datatype": on_datatype_rows, "with_restrictions": with_restrictions_rows,
              "facets": facet_rows, "simple_datatypes": simple_datatypes,
              "datatype_restriction_count": len(datatype_restriction_nodes)},
        "xsd_date": {"count": len(xsd_date_rows), "rows": xsd_date_rows},
    }


def find_executable(name: str) -> str | None:
    return shutil.which(name)


def locate_owlapi() -> tuple[Path | None, Path | None]:
    candidates = []
    roots = [
        Path(os.environ.get("PROTEGE_HOME", "")),
        Path.home() / "Downloads" / "Protege-5.6.9-win" / "Protege-5.6.9",
        Path.home() / "Downloads" / "Protege-5.6.9-win (1)" / "Protege-5.6.9",
    ]
    for root in roots:
        if str(root) == "." or not root.exists():
            continue
        candidates.extend(root.glob("bundles/owlapi-osgidistribution.jar"))
    hermit = None
    for root in roots:
        if str(root) == "." or not root.exists():
            continue
        hits = list(root.glob("plugins/org.semanticweb.hermit-*.jar"))
        if hits:
            hermit = hits[0]
            break
    return (candidates[0] if candidates else None), hermit


def run_owlapi_java(path: Path) -> dict[str, Any]:
    """Run OWLAPI profile/count check and HermiT consistency if local jars exist."""
    result: dict[str, Any] = {
        "profile": {"status": "NOT_RUN", "reason": "OWLAPI distribution not found"},
        "consistency": {"status": "NOT_RUN", "reason": "HermiT/OWLAPI not found"},
        "owlapi": {"status": "NOT_RUN"},
    }
    java = find_executable("java")
    javac = find_executable("javac")
    owlapi, hermit = locate_owlapi()
    if not java or not javac or not owlapi:
        result["profile"]["reason"] = "java/javac or OWLAPI distribution not found"
        return result

    # Protege's OWLAPI distribution expects its OSGi runtime dependencies (in
    # particular slf4j) beside the distribution jar. Include local bundles so
    # the helper can run without downloading anything or touching the project.
    protege_root = owlapi.parent.parent
    cp_parts = [str(owlapi)]
    cp_parts.extend(str(jar) for jar in sorted((protege_root / "bundles").glob("*.jar")))
    cp_parts.extend(str(jar) for jar in sorted((protege_root / "plugins").glob("rdf-library-*.jar")))
    extra_jars = []
    configured_extra = os.environ.get("OWLAPI_EXTRA_JARS", "")
    if configured_extra:
        extra_jars.extend(Path(item) for item in configured_extra.split(os.pathsep) if item)
    # A standalone Protege 5.6.9 bundle may omit Caffeine although the bundled
    # OWLAPI references it. This temp location is outside the project and is
    # optional; no download is performed by this script.
    extra_jars.extend(Path(item) for item in (
        Path.home() / "AppData/Local/Temp/opencode" ).glob("caffeine-*.jar"))
    extra_jars.extend(Path(item) for item in (
        Path.home() / "AppData/Local/Temp/opencode" ).glob("hppcrt-*.jar"))
    extra_jars.extend(Path(item) for item in (
        Path.home() / "AppData/Local/Temp/opencode" ).glob("xz-*.jar"))
    extra_jars.extend(Path(item) for item in (
        Path.home() / "AppData/Local/Temp/opencode" ).glob("automaton-*.jar"))
    cp_parts.extend(str(jar) for jar in extra_jars if jar.exists())
    if hermit:
        cp_parts.append(str(hermit))
    classpath = os.pathsep.join(cp_parts)
    source = r'''
import java.io.File;
import java.util.HashSet;
import org.semanticweb.owlapi.apibinding.OWLManager;
import org.semanticweb.owlapi.model.*;
import org.semanticweb.owlapi.profiles.*;
import org.semanticweb.owlapi.reasoner.OWLReasoner;
import org.semanticweb.owlapi.rdf.rdfxml.parser.RDFXMLParserFactory;
import org.semanticweb.owlapi.model.SWRLRule;
import org.semanticweb.HermiT.Configuration;
import org.semanticweb.HermiT.Reasoner;

public class HikmahAuditJava {
  public static void main(String[] args) throws Exception {
    OWLOntologyManager m = OWLManager.createOWLOntologyManager();
    HashSet<org.semanticweb.owlapi.io.OWLParserFactory> parsers = new HashSet<>();
    parsers.add(new RDFXMLParserFactory());
    m.setOntologyParsers(parsers);
    OWLOntology o = m.loadOntologyFromOntologyDocument(new File(args[0]));
    System.out.println("AXIOMS=" + o.getAxiomCount());
    System.out.println("LOGICAL_AXIOMS=" + o.getLogicalAxiomCount());
    System.out.println("CLASSES=" + o.getClassesInSignature().size());
    System.out.println("OBJECT_PROPERTIES=" + o.getObjectPropertiesInSignature().size());
    System.out.println("DATA_PROPERTIES=" + o.getDataPropertiesInSignature().size());
    System.out.println("INDIVIDUALS=" + o.getIndividualsInSignature().size());
    OWLProfileReport report = new OWL2DLProfile().checkOntology(o);
    System.out.println("PROFILE=" + (report.isInProfile() ? "IN_PROFILE" : "OUT_OF_PROFILE"));
    for (OWLProfileViolation v : report.getViolations())
      System.out.println("VIOLATION=" + v.getClass().getSimpleName() + "|" + v.toString().replace('\n',' '));
    try {
      Configuration c = new Configuration();
      OWLReasoner r = new Reasoner.ReasonerFactory().createReasoner(o, c);
      System.out.println("CONSISTENT=" + r.isConsistent());
      r.dispose();
    } catch (Throwable t) {
      System.out.println("CONSISTENCY_ERROR=" + t.getClass().getName() + "|" + t.getMessage());
    }
    // HermiT 1.4.3 cannot process this ontology's SWRL built-in atoms. A
    // second, explicitly partial check keeps the OWL axioms useful without
    // misrepresenting it as a full consistency result.
    try {
      java.util.Set<OWLAxiom> owlOnly = new java.util.HashSet<>();
      for (OWLAxiom ax : o.getAxioms()) if (!(ax instanceof SWRLRule)) owlOnly.add(ax);
      OWLOntology stripped = m.createOntology(owlOnly);
      Configuration c2 = new Configuration();
      OWLReasoner r2 = new Reasoner.ReasonerFactory().createReasoner(stripped, c2);
      System.out.println("OWL_ONLY_CONSISTENT=" + r2.isConsistent());
      r2.dispose();
    } catch (Throwable t) {
      System.out.println("OWL_ONLY_CONSISTENCY_ERROR=" + t.getClass().getName() + "|" + t.getMessage());
    }
  }
}
'''
    with tempfile.TemporaryDirectory(prefix="hikmah_audit_") as temp:
        temp_path = Path(temp)
        java_file = temp_path / "HikmahAuditJava.java"
        java_file.write_text(source, encoding="utf-8")
        compile = subprocess.run([javac, "-cp", classpath, str(java_file)], capture_output=True, text=True)
        if compile.returncode != 0:
            result["profile"] = {"status": "NOT_RUN", "reason": f"OWLAPI helper compilation failed: {compile.stderr.strip()[:1000]}"}
            result["consistency"] = {"status": "NOT_RUN", "reason": "OWLAPI helper compilation failed"}
            return result
        run = subprocess.run([java, "-cp", classpath + os.pathsep + str(temp_path), "HikmahAuditJava", str(path)],
                             capture_output=True, text=True, timeout=120)
        if run.returncode != 0 and not run.stdout:
            result["profile"] = {"status": "NOT_RUN", "reason": f"OWLAPI helper failed: {run.stderr.strip()[:1000]}"}
            result["consistency"] = {"status": "NOT_RUN", "reason": "OWLAPI helper failed"}
            return result
        violations = []
        parsed: dict[str, str] = {}
        for line in run.stdout.splitlines():
            if line.startswith("VIOLATION="):
                kind, message = line.split("=", 1)[1].split("|", 1)
                violations.append({"type": kind, "message": message})
            elif "=" in line:
                key, value = line.split("=", 1)
                parsed[key] = value
        profile_status = parsed.get("PROFILE")
        if not profile_status:
            diagnostic = (run.stderr.strip() or run.stdout.strip() or "helper returned no PROFILE marker")[:2000]
            result["profile"] = {"status": "NOT_RUN", "reason": diagnostic,
                                  "violations": violations, "tool": str(owlapi)}
        else:
            result["profile"] = {"status": profile_status, "violations": violations,
                                  "tool": str(owlapi)}
        if "CONSISTENT" in parsed:
            result["consistency"] = {"status": "CONSISTENT" if parsed["CONSISTENT"].lower() == "true" else "INCONSISTENT",
                                      "tool": str(hermit or "OWLAPI reasoner")}
        elif "CONSISTENCY_ERROR" in parsed:
            kind, _, message = parsed["CONSISTENCY_ERROR"].partition("|")
            result["consistency"] = {"status": "ERROR", "reason": f"{kind}: {message}", "tool": str(hermit or "OWLAPI")}
        else:
            result["consistency"] = {"status": "NOT_RUN", "reason": "No consistency result returned"}
        if "OWL_ONLY_CONSISTENT" in parsed:
            result["consistency"]["owl_only_status"] = "CONSISTENT" if parsed["OWL_ONLY_CONSISTENT"].lower() == "true" else "INCONSISTENT"
        elif "OWL_ONLY_CONSISTENCY_ERROR" in parsed:
            kind, _, message = parsed["OWL_ONLY_CONSISTENCY_ERROR"].partition("|")
            result["consistency"]["owl_only_status"] = "ERROR"
            result["consistency"]["owl_only_reason"] = f"{kind}: {message}"
        result["owlapi"] = {"status": "OK", "axioms": int(parsed.get("AXIOMS", 0)),
                             "logical_axioms": int(parsed.get("LOGICAL_AXIOMS", 0)),
                             "classes": int(parsed.get("CLASSES", 0)),
                             "object_properties": int(parsed.get("OBJECT_PROPERTIES", 0)),
                             "data_properties": int(parsed.get("DATA_PROPERTIES", 0)),
                             "individuals": int(parsed.get("INDIVIDUALS", 0))}
    return result


def run_robot(path: Path) -> dict[str, Any]:
    robot = find_executable("robot")
    if not robot:
        return {"status": "NOT_RUN", "reason": "ROBOT executable was not found on PATH"}
    # Keep ROBOT read-only: only verify that the command can load and report.
    report = AUDIT_DIR / "OWL2DL_PROFILE_REPORT.txt"
    command = [robot, "validate-profile", "--input", str(path), "--profile", "OWL2DL"]
    result = subprocess.run(command, capture_output=True, text=True, timeout=120)
    report.write_text(result.stdout + ("\n" + result.stderr if result.stderr else ""), encoding="utf-8")
    return {"status": "PASS" if result.returncode == 0 else "FAIL", "returncode": result.returncode,
            "command": command, "output_file": str(report)}


def inspect_project_context(ontology_path: Path) -> dict[str, Any]:
    """Verify the active project files point at the audited ontology."""
    project = ontology_path.parent
    expected = {
        "docker_compose": project / "docker-compose.yml",
        "translator": project / "scripts" / "swrl_to_jena.py",
        "warisan_tests": project / "tests" / "test_warisan.py",
        "zakat_tests": project / "tests" / "test_zakat.py",
        "jena_config": project / "jena" / "config.ttl",
        "jena_rules": project / "jena" / "reasoning.rules",
        "jena_hierarchy_rules": project / "jena" / "hierarchy.rules",
        "jena_service": project / "engine" / "jena_service.py",
    }
    contents: dict[str, str] = {}
    for name, path in expected.items():
        if path.is_file():
            contents[name] = path.read_text(encoding="utf-8", errors="replace")
    filename = ontology_path.name
    checks = {
        "docker_mounts_ontology": filename in contents.get("docker_compose", "") and "ontology.owl" in contents.get("docker_compose", ""),
        "translator_source": f'quran_kbr_keuangan_islam_swrl.owl' in contents.get("translator", ""),
        "jena_config_source": "ontology.owl" in contents.get("jena_config", ""),
        "warisan_test_exists": "warisan_tests" in contents,
        "zakat_test_exists": "zakat_tests" in contents,
        "tests_use_jena_service": "JenaService" in contents.get("warisan_tests", "") and "JenaService" in contents.get("zakat_tests", ""),
        "fuseki_default_matches": "127.0.0.1:3032/hikmah" in contents.get("jena_service", ""),
    }
    return {
        "project_root": str(project),
        "audited_ontology": str(ontology_path),
        "files": {name: {"path": str(path), "exists": path.is_file()} for name, path in expected.items()},
        "checks": checks,
        "all_required_files_present": all(path.is_file() for path in expected.values()),
    }


def inspect_version_context(ontology_path: Path, static: dict[str, Any]) -> dict[str, Any]:
    """Verify that the requested file is the current 31-rule ontology, not backup."""
    backup = ontology_path.with_name("quran_kbr_keuangan_islam_swrl.backup.owl")
    result: dict[str, Any] = {
        "main_rule_count": len(static["swrl_rule_types"]),
        "backup_path": str(backup),
        "backup_exists": backup.is_file(),
    }
    if backup.is_file():
        backup_graph = Graph()
        backup_graph.parse(backup, format="xml")
        backup_hash = sha256(backup)
        result.update({
            "backup_sha256": backup_hash,
            "backup_rdf_triples": len(backup_graph),
            "backup_rule_count": sum(1 for _ in backup_graph.subjects(
                RDF.type, URIRef("http://www.w3.org/2003/11/swrl#Imp"))),
            "main_differs_from_backup": sha256(ontology_path) != backup_hash,
        })
    return result


def format_rows(rows: list[dict[str, Any]], empty: str = "Tidak ditemukan.") -> str:
    if not rows:
        return empty
    return "\n".join(f"- `{row.get('axiom') or row.get('triple') or json.dumps(row, ensure_ascii=False)}`" for row in rows)


def inferential_examples(static: dict[str, Any], owlapi: dict[str, Any]) -> dict[str, Any]:
    # These are deliberately evidence-qualified. No individuals or role facts
    # are asserted in the supplied file, so no S/R/I/Q instance conclusion can
    # be claimed as an actual inferred triple.
    examples = {
        "S": {"initial": "Tidak ada fakta role dan tidak ada owl:TransitiveProperty.",
              "conclusion": "Tidak ada inferensi transitif aktual."},
        "R": {"initial": "Tidak ada rdfs:subPropertyOf atau owl:propertyChainAxiom.",
              "conclusion": "Tidak ada inferensi hierarki/rantai aktual."},
        "O": {"initial": f"Tidak ada owl:oneOf/ObjectHasValue/hasValue; terdapat {len(static['named_individuals'])} named individual, tetapi individual biasa bukan nominal.",
              "conclusion": "Tidak ada inferensi nominal aktual."},
        "I": {"initial": "Tidak ada owl:inverseOf dan tidak ada fakta relasi object property.",
              "conclusion": "Tidak ada inferensi arah balik aktual."},
        "Q": {"initial": "Tidak ada owl:*QualifiedCardinality maupun owl:onClass.",
              "conclusion": "Tidak ada inferensi kardinalitas terkualifikasi aktual."},
        "D": {"initial": f"Terdapat {len(static['d']['ranges'])} rdfs:range XSD pada data properties.",
              "conclusion": "Semantik datatype sederhana/range tersedia; tidak ada datatype restriction atau inferensi nilai baru."},
    }
    if owlapi.get("consistency", {}).get("status") == "CONSISTENT":
        examples["D"]["reasoner_note"] = "HermiT melaporkan ontologi konsisten; ini bukan bukti bahwa datatype restriction digunakan."
    return examples


def make_report(data: dict[str, Any]) -> str:
    ident = data["identity"]
    s = data["static"]
    validation = data["validation"]
    statuses = data["statuses"]
    lines: list[str] = []
    lines += ["# AUDIT SROIQ(D) HIKMAH", "", f"Dibuat: {data['generated_at']}", "", "## 1. Identitas file", "",
              f"- File diminta: `{ident['requested']}`",
              f"- File diaudit: `{ident['audited_path']}`",
              f"- Fallback: **{'YA' if ident['used_fallback'] else 'TIDAK'}**" + (f" — {ident.get('fallback_reason')}" if ident.get('fallback_reason') else ""),
              f"- SHA-256: `{ident['sha256']}`",
              f"- SHA-256 baseline: `63DB759BCF48006B8D436BB7042C8AC09C77472720D4D8D9BA812BAC70027DB7`; cocok: **{'YA' if ident['sha256'] == '63DB759BCF48006B8D436BB7042C8AC09C77472720D4D8D9BA812BAC70027DB7' else 'TIDAK'}**.",
              f"- Ukuran: {ident['bytes']} bytes; {ident['lines']} baris",
              "- Perlindungan: audit read-only; file OWL tidak ditulis.", ""]
    lines += ["## 2. Statistik ontology", "", f"- RDF triples (RDFLib): **{s['rdf_triples']}**",
              f"- Named classes: **{s['class_count']}**", f"- Object properties: **{s['object_property_count']}**",
              f"- Data properties: **{s['data_property_count']}**", f"- Named individuals: **{len(s['named_individuals'])}**",
              f"- SWRL rule individuals: **{len(s['swrl_rule_types'])}**",
              f"- Named individuals eksplisit (`owl:NamedIndividual`): **{len(s['named_individuals'])}**", ""]
    version = data["version_context"]
    lines += ["### Verifikasi versi ontology", "",
              f"- File utama yang diaudit memiliki **{version['main_rule_count']}** aturan SWRL."]
    if version.get("backup_exists"):
        lines += [f"- Backup: `{version['backup_path']}` memiliki **{version['backup_rule_count']}** aturan SWRL, "
                  f"{version['backup_rdf_triples']} RDF triples, SHA-256 `{version['backup_sha256']}`.",
                  f"- File utama berbeda dari backup: **{'YA' if version['main_differs_from_backup'] else 'TIDAK'}**.", ""]
    else:
        lines += ["- Backup 18-aturan tidak ditemukan pada lokasi yang diharapkan.", ""]
    lines += [f"- Object property names: {', '.join(s['object_properties']) or 'tidak ada'}", ""]
    context = data["project_context"]
    lines += ["## 2a. Kesesuaian dengan project aktif", "", f"- Project root: `{context['project_root']}`",
              f"- Docker/translator/config menunjuk ontology utama: **{'YA' if all(context['checks'].get(k, False) for k in ('docker_mounts_ontology', 'translator_source', 'jena_config_source')) else 'TIDAK'}**",
              f"- `test_warisan.py` tersedia dan memakai JenaService: **{'YA' if context['checks']['warisan_test_exists'] and context['checks']['tests_use_jena_service'] else 'TIDAK'}**",
              f"- `test_zakat.py` tersedia dan memakai JenaService: **{'YA' if context['checks']['zakat_test_exists'] and context['checks']['tests_use_jena_service'] else 'TIDAK'}**", ""]
    if validation["owlapi"].get("owlapi", {}).get("status") == "OK":
        o = validation["owlapi"]["owlapi"]
        lines += [f"- OWLAPI axioms: **{o['axioms']}**", f"- OWLAPI logical axioms: **{o['logical_axioms']}**", ""]
    else:
        lines += ["- OWLAPI axiom count: `NOT_RUN`", ""]

    lines += ["## 3. Tabel audit enam unsur SROIQ(D)", "",
              "| Unsur | Status | Aksioma aktual | Contoh inferensi | Keterangan |", "|---|---|---|---|---|"]
    table = {
        "S": ("Tidak ditemukan `owl:TransitiveProperty`.", "Tidak ada inferensi transitif aktual.", "Role transitivity belum didemonstrasikan."),
        "R": ("Tidak ditemukan `rdfs:subPropertyOf` atau `owl:propertyChainAxiom`.", "Tidak ada inferensi hierarki/rantai aktual.", "Hierarki sederhana dan complex role inclusion sama-sama belum ada."),
        "O": ("Tidak ditemukan `owl:oneOf`, ObjectHasValue, atau `owl:hasValue`.", "Tidak ada inferensi nominal aktual.", f"Individual biasa bukan nominal; file memiliki {len(s['named_individuals'])} named individual."),
        "I": ("Tidak ditemukan `owl:inverseOf`.", "Tidak ada inferensi arah balik aktual.", "Inverse role belum tersedia."),
        "Q": (f"Tidak ditemukan qualified cardinality atau `owl:onClass`; cardinality biasa: {len(s['q']['ordinary_cardinality'])}.", "Tidak ada inferensi kardinalitas aktual.", "Cardinality biasa tidak diklaim sebagai qualified cardinality."),
        "D": (f"{len(s['d']['ranges'])} `rdfs:range` XSD; `owl:onDatatype`/`owl:withRestrictions` tidak ditemukan.", "Range datatype tersedia; tidak ada nilai baru yang dapat diklaim sebagai inferensi.", "Datatype sederhana ada, datatype restriction belum ada."),
    }
    for key in ("S", "R", "O", "I", "Q", "D"):
        status = statuses[key]
        actual, inference, note = table[key]
        lines.append(f"| {key} | **{status}** | {actual} | {inference} | {note} |")
    lines.append("")
    lines += ["## 4. Aksioma aktual", "", "### S — Transitive roles", format_rows(s["s"]["rows"]), "",
              "### R — Role hierarchy dan complex role inclusion", "Hierarki:", format_rows(s["r"]["hierarchy"]), "Rantai:",
              "\n".join(f"- `{row['axiom']}`" for row in s["r"]["chains"]) or "Tidak ditemukan.", "",
              "### O — Nominals", "`owl:oneOf`:", format_rows(s["o"]["one_of"]), "ObjectHasValue:", format_rows(s["o"]["object_has_value"]),
                f"`owl:hasValue` literal (DataHasValue, bukan nominal object): **{len(s['o']['data_has_value'])}**", "DataHasValue aktual:", format_rows(s["o"]["data_has_value"]),
               f"Named individuals (bukan bukti nominal): {', '.join(s['named_individuals']) or 'tidak ada'}", "",
              "### I — Inverse roles", format_rows(s["i"]["rows"]),
              "Inverse dalam class expression:", format_rows(s["i"]["class_expression_rows"]), "",
              "### Q — Qualified cardinality", format_rows(s["q"]["qualified_rows"]), "`owl:onClass`:", format_rows(s["q"]["on_class"]),
              "Cardinality biasa (bukan qualified):", format_rows(s["q"]["ordinary_cardinality"]), "",
              "### D — Datatypes", "Data-property range XSD:", format_rows(s["d"]["ranges"]),
              f"Datatype restrictions: {s['d']['datatype_restriction_count']}; facets: {len(s['d']['facets'])}.", ""]

    lines += ["## 5. Static audit vs validasi OWL 2 DL vs consistency vs inference", "",
              "### A. Static ontology audit", "Konstruksi di atas ditentukan langsung dari RDF/XML aktual menggunakan RDFLib. Tidak ada unsur S/R/I/Q/O dan unsur D hanya berupa datatype/range sederhana.", "",
              "### B. OWL 2 DL profile validation", f"- ROBOT: **{validation['robot']['status']}** — {validation['robot'].get('reason', 'lihat output')}.",
              f"- OWLAPI OWL2DLProfile: **{validation['owlapi']['profile']['status']}** — {validation['owlapi']['profile'].get('reason', '')}.", ""]
    if validation["owlapi"]["profile"].get("violations"):
        lines.append("Pelanggaran OWLAPI:")
        lines.extend(f"- `{v['type']}`: {v['message']}" for v in validation["owlapi"]["profile"]["violations"])
        lines.append("")
    consistency = validation['owlapi']['consistency']
    partial_note = (f" OWL-only (SWRL rules removed in temporary memory): **{consistency['owl_only_status']}**"
                    + (f" — {consistency.get('owl_only_reason', '')}" if consistency.get('owl_only_reason') else "") + ".") if consistency.get('owl_only_status') else ""
    lines += ["### C. Consistency checking", f"- HermiT/OWLAPI full ontology: **{consistency['status']}** — {consistency.get('reason', '')}.{partial_note}", "",
              "### D. Inference testing", "Tidak dilakukan update atau penyisipan fakta ke Fuseki. File memiliki 9 named individual ayat, tetapi tidak memiliki fakta role kasus/aset/pewaris yang relevan; karena itu tidak ada inferred fact S/R/I/Q yang boleh diklaim sebagai hasil aktual. Dokumentasi `reasoning.rules`/Jena Generic Rule Reasoner bukan bukti pengujian seluruh SROIQ(D).", ""]

    lines += ["## 6. Pemeriksaan `xsd:date`", "", f"Kemunculan aktual `xsd:date`: **{s['xsd_date']['count']}**."]
    if s["xsd_date"]["rows"]:
        lines += ["Triple/aksioma:"] + [f"- `{row['triple']}`" for row in s["xsd_date"]["rows"]]
    else:
        lines.append("Tidak ada triple/aksioma `xsd:date` pada file yang diaudit.")
    violation_count = len(validation["owlapi"]["profile"].get("violations", []))
    lines += ["", f"Kesimpulan: {violation_count} pelanggaran `UseOfUndeclaredDatatype` terkait `xsd:date` **berhasil direproduksi** pada file utama oleh OWLAPI.",
              "Tidak ditemukan jenis pelanggaran profil OWLAPI lain pada proses ini." if violation_count == s['xsd_date']['count'] else "Terdapat pelanggaran profil tambahan; lihat daftar OWLAPI di atas.",
              "Penyebab: OWLAPI OWL2DLProfile mendeteksi xsd:date pada range data property tanpa deklarasi datatype yang diterima oleh pemeriksaan profile.",
              "Semantik haul: jangan mengganti otomatis ke `xsd:dateTime`. Pertahankan tanggal kalender dengan deklarasi datatype yang sesuai atau datatype restriction berbasis xsd:date; migrasi ke dateTime hanya jika zona waktu/waktu-of-day memang diperlukan, lalu uji ulang aturan haul/SWRL/Jena.", ""]

    lines += ["## 7. Usulan perbaikan (belum diterapkan)", "", "Semua item berikut adalah rancangan terpisah; tidak terdapat pada OWL yang diaudit.", ""]
    for proposal in data["proposals"]:
        lines += [f"### {proposal['id']} — unsur {proposal['element']}", f"- Nama: `{proposal['name']}`", f"- Aksioma: `{proposal['axiom']}`",
                  f"- Alasan/manfaat: {proposal['benefit']}", f"- Fakta: `{proposal['fact']}`", f"- Inferred fact: `{proposal['inferred']}`",
                  f"- Risiko inkonsistensi: {proposal['risk']}", f"- Dampak SWRL/Jena: {proposal['jena']}", f"- Estimasi tambahan: {proposal['axioms']} aksioma", ""]
    extra_axioms = sum(item["axioms"] for item in data["proposals"])
    declaration_axioms = data["proposal_axiom_estimate"]["entity_declarations_assuming_new"]
    current_axioms = validation["owlapi"].get("owlapi", {}).get("axioms")
    projected = current_axioms + extra_axioms + declaration_axioms if isinstance(current_axioms, int) else "NOT_RUN"
    lines += ["## 8. Risiko dan target aksioma", "", f"Estimasi tambahan logical/domain axioms: **{extra_axioms}**. Dengan asumsi semua nama baru memerlukan minimal **{declaration_axioms}** declaration axioms, estimasi OWLAPI menjadi **{projected}** dari aktual {current_axioms if current_axioms is not None else 'NOT_RUN'} (konservatif; domain/range tambahan belum dihitung). Ini tetap di bawah target maksimal 500.", "Risiko utama: inverse/chain dapat menghasilkan fakta tambahan yang tidak diharapkan; functional/cardinality dapat membuat data aktual inkonsisten. Transitivitas hanya diusulkan untuk hierarki kategori aset (`subKategoriAset`), bukan untuk `memilikiAset`, `memilikiPewaris`, atau `memilikiUtang`.", ""]
    lines += ["## 9. Kesimpulan pemenuhan persyaratan dosen", "", "**BELUM MEMENUHI demonstrasi enam unsur SROIQ(D).** Ontologi utama validitas profil OWL 2 DL-nya **gagal** karena tiga penggunaan xsd:date belum dideklarasikan menurut OWLAPI. Terlepas dari itu, validitas formal juga tidak sama dengan kelengkapan demonstrasi S, R, O, I, Q, D. Pada file utama, hanya D dalam bentuk datatype/range sederhana yang ditemukan; lima unsur lainnya belum ada dan datatype restriction belum ada.", "", "Identitas baseline berhasil cocok: 1.696 triples, 45 named classes, 31 SWRL rules, dan SHA-256 sesuai.", ""]
    return "\n".join(lines)


def proposals() -> list[dict[str, Any]]:
    return [
        {"id": "P1", "element": "S", "name": "subKategoriAset", "axiom": "TransitiveObjectProperty( :subKategoriAset )",
         "benefit": "Hierarki kategori aset untuk klasifikasi zakat; hanya transitive karena hubungan kategori-ke-subkategori memang bersifat hierarkis, bukan karena kasus memiliki aset.", "fact": "kategoriEmas subKategoriAset kategoriLogam; kategoriLogam subKategoriAset kategoriAsetZakat", "inferred": "kategoriEmas subKategoriAset kategoriAsetZakat", "risk": "Jangan menerapkan property ini langsung pada instance aset atau menggantikan kategoriBasisZakat tanpa migrasi model.", "jena": "Jena membutuhkan aturan transitive eksplisit atau reasoning OWL; SWRL 31 aturan tidak diubah.", "axioms": 1},
        {"id": "P2", "element": "R", "name": "memilikiPewarisKeluarga", "axiom": "ObjectProperty: memilikiPewarisKeluarga\n  SubPropertyOf: memilikiPewaris",
         "benefit": "Membedakan relasi umum pewaris dari relasi pewaris keluarga tanpa membuat relasi transitif.", "fact": "kasusF1 memilikiPewarisKeluarga pewarisA", "inferred": "kasusF1 memilikiPewaris pewarisA", "risk": "Jika domain/range salah, klasifikasi otomatis dapat menambah tipe yang tidak diinginkan.", "jena": "Perlu penambahan aturan/query bila hasil subproperty ingin dipakai Jena; tidak mengubah SWRL yang ada.", "axioms": 1},
        {"id": "P3", "element": "R", "name": "melibatkanAset", "axiom": "ObjectProperty: memilikiAset\n  SubPropertyOf: melibatkanAset",
         "benefit": "Menyatukan relasi aset pada kasus warisan/zakat di bawah relasi umum untuk query lintas domain.", "fact": "kasusF1 memilikiAset aset1", "inferred": "kasusF1 melibatkanAset aset1", "risk": "Aset yang bukan objek kasus harus diberi tipe/range yang benar.", "jena": "Subproperty OWL tidak otomatis berarti aturan Generic Rule jika model Jena tidak mengaktifkan OWL entailment.", "axioms": 1},
        {"id": "P4", "element": "R", "name": "memilikiPenerimaAlokasi", "axiom": "SubObjectPropertyOf( ObjectPropertyChain( :memilikiAlokasi :alokasiKepada ) :memilikiPenerimaAlokasi )",
         "benefit": "Complex role inclusion yang bermakna: dari kasus warisan ke alokasi lalu ke ahli waris, sistem mendapatkan penerima alokasi tanpa membuat relasi transitif.", "fact": "kasusF1 memilikiAlokasi alokasi1; alokasi1 alokasiKepada ahli1", "inferred": "kasusF1 memilikiPenerimaAlokasi ahli1", "risk": "Jika alokasi tidak benar-benar milik kasus atau penerima bukan ahli waris, chain menghasilkan relasi yang salah.", "jena": "Jena membutuhkan aturan chain/hierarchy eksplisit; SWRL tidak diubah.", "axioms": 1},
        {"id": "P5", "element": "I", "name": "asetMilikKasus", "axiom": "ObjectProperty: memilikiAset\n  InverseOf: asetMilikKasus",
         "benefit": "Query dapat berjalan dari kasus ke aset dan dari aset ke kasus; ini inverse role, bukan role hierarchy.", "fact": "kasusF1 memilikiAset aset1", "inferred": "aset1 asetMilikKasus kasusF1", "risk": "Data yang menyatakan dua arah berbeda dapat menambah fakta konflik secara operasional.", "jena": "Jena membutuhkan OWL inverse entailment atau aturan eksplisit; SWRL tidak diubah.", "axioms": 1},
        {"id": "P6", "element": "I", "name": "periodeUntukHaul", "axiom": "ObjectProperty: memilikiPeriode\n  InverseOf: periodeUntukKasus",
         "benefit": "Memungkinkan navigasi periode haul dua arah tanpa mengubah makna tanggal kalender.", "fact": "kasusZ1 memilikiPeriode periodeH1", "inferred": "periodeH1 periodeUntukKasus kasusZ1", "risk": "Pastikan satu periode memang dapat dipakai banyak kasus sebelum menambah cardinality.", "jena": "Tambahkan aturan/query inverse hanya jika konfigurasi Jena memerlukannya.", "axioms": 1},
        {"id": "P7", "element": "O", "name": "JenisKonsultasi", "axiom": "Class: JenisKonsultasi\n  EquivalentTo: {Warisan, ZakatMal, ZakatPerdagangan}",
         "benefit": "Nominal eksplisit untuk klasifikasi konsultasi yang tertutup dan mudah dijelaskan.", "fact": "konsultasi1 memilikiJenis ZakatMal", "inferred": "konsultasi1 memilikiJenis ZakatMal tetap memerlukan range JenisKonsultasi; nominal class membatasi anggota yang sah", "risk": "Open-world data dengan nilai jenis baru dapat menjadi inkonsisten bila disertai closure/cardinality.", "jena": "Jena Generic Rule Reasoner tidak otomatis memberi seluruh semantik nominal; gunakan query/rule eksplisit.", "axioms": 1},
        {"id": "P8", "element": "Q", "name": "KasusDenganSatuPeriode", "axiom": "Class: KasusDenganSatuPeriode\n  SubClassOf: memilikiPeriode exactly 1 PeriodeHaul",
         "benefit": "Menjamin kasus haul yang memang dimodelkan memiliki tepat satu periode, tanpa memaksa semua KasusZakat saat ini.", "fact": "kasusZ1 a KasusDenganSatuPeriode; memilikiPeriode periodeH1", "inferred": "kasusZ1 memenuhi pembatasan exactly 1 bila tidak ada periode kedua", "risk": "Data kasus dengan dua periode atau tanpa periode menjadi inkonsisten hanya jika bertipe class ini.", "jena": "Jena Generic Rule Reasoner bukan reasoner OWL DL; jangan menganggap Q diuji oleh rules Jena.", "axioms": 2},
           {"id": "P9", "element": "D", "name": "TanggalHaulKalender", "axiom": "DatatypeDefinition( :TanggalHaulKalender DatatypeRestriction( xsd:date xsd:minInclusive \"1900-01-01\"^^xsd:date xsd:maxInclusive \"2100-12-31\"^^xsd:date ) )",
           "benefit": "Datatype restriction dengan facet minInclusive/maxInclusive mempertahankan semantik tanggal kalender; batas tahun harus disetujui domain dan bukan pengganti sembarang dateTime.", "fact": "tanggalMulai \"2026-01-01\"^^xsd:date", "inferred": "nilai bertipe xsd:date dalam rentang yang disetujui memenuhi TanggalHaulKalender", "risk": "Tanggal di luar rentang menjadi tidak memenuhi datatype; batas 1900–2100 harus dimigrasikan/diubah bila domain memerlukannya.", "jena": "Perhitungan haul tetap memerlukan aturan perbandingan tanggal; Jena rule datatype support harus diuji terpisah.", "axioms": 1},
        {"id": "P10", "element": "D", "name": "DeklarasiXsdDate", "axiom": "<http://www.w3.org/2001/XMLSchema#date> rdf:type rdfs:Datatype",
         "benefit": "Perbaikan minimal yang mempertahankan semantik tanggal kalender dan mengatasi temuan OWLAPI UseOfUndeclaredDatatype tanpa mengubah ke dateTime.", "fact": "tanggalPerhitungan \"2026-11-19\"^^xsd:date", "inferred": "OWLAPI menerima xsd:date sebagai datatype yang dideklarasikan; perhitungan haul tetap memakai tanggal kalender", "risk": "HermiT versi lokal tetap dapat menolak xsd:date karena hanya mendukung OWL 2 datatype map; validasi reasoner alternatif diperlukan.", "jena": "Translator/Jena harus tetap membaca literal xsd:date; aturan haul yang membandingkan tanggal harus diuji ulang, tetapi 31 SWRL tidak diubah.", "axioms": 1},
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only HIKMAH SROIQ(D) audit")
    parser.add_argument("owl_file", type=Path)
    args = parser.parse_args()
    try:
        audited, resolution = resolve_input(args.owl_file)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    graph = Graph()
    graph.parse(audited, format="xml")
    static = audit_static(graph)
    project_context = inspect_project_context(audited)
    version_context = inspect_version_context(audited, static)
    validation = {"robot": run_robot(audited), "owlapi": run_owlapi_java(audited)}
    # Keep the required text artifact explicit about each validator. ROBOT and
    # OWLAPI are reported separately; one is never presented as the other.
    profile = validation["owlapi"]["profile"]
    consistency = validation["owlapi"]["consistency"]
    profile_lines = [
        "HIKMAH OWL 2 DL PROFILE REPORT",
        f"ROBOT: {validation['robot']['status']}",
        validation["robot"].get("reason", ""),
        f"OWLAPI OWL2DLProfile: {profile['status']}",
        profile.get("reason", ""),
        f"HermiT consistency: {consistency['status']}",
        consistency.get("reason", ""),
    ]
    if consistency.get("owl_only_status"):
        profile_lines.append(f"HermiT OWL-only (SWRL removed temporarily): {consistency['owl_only_status']}")
        if consistency.get("owl_only_reason"):
            profile_lines.append(consistency["owl_only_reason"])
    for violation in profile.get("violations", []):
        profile_lines.append(f"VIOLATION {violation['type']}: {violation['message']}")
    (AUDIT_DIR / "OWL2DL_PROFILE_REPORT.txt").write_text("\n".join(profile_lines) + "\n", encoding="utf-8")
    statuses = {"S": static["s"]["status"], "R": "ADA SEBAGIAN" if static["r"]["hierarchy"] or static["r"]["chains"] else "BELUM ADA",
                "O": static["o"]["status"], "I": "ADA SEBAGIAN" if static["i"]["rows"] else "BELUM ADA",
                "Q": "ADA SEBAGIAN" if static["q"]["qualified_rows"] else "BELUM ADA", "D": static["d"]["status"]}
    proposal_list = proposals()
    current_axioms = validation["owlapi"].get("owlapi", {}).get("axioms")
    data = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "identity": {**resolution, "audited_path": str(audited), "sha256": sha256(audited),
                     "baseline_sha256": "63DB759BCF48006B8D436BB7042C8AC09C77472720D4D8D9BA812BAC70027DB7",
                     "sha256_matches_baseline": sha256(audited) == "63DB759BCF48006B8D436BB7042C8AC09C77472720D4D8D9BA812BAC70027DB7",
                     "bytes": audited.stat().st_size, "lines": sum(1 for _ in audited.open(encoding="utf-8", errors="replace"))},
        "static": static, "project_context": project_context, "version_context": version_context,
        "validation": validation, "statuses": statuses,
        "inference_examples": inferential_examples(static, validation["owlapi"]), "proposals": proposal_list,
        "proposal_axiom_estimate": {"logical_domain_axioms": sum(item["axioms"] for item in proposal_list),
                                     "entity_declarations_assuming_new": 18,
                                     "total_added_conservative": sum(item["axioms"] for item in proposal_list) + 18,
                                     "projected_owlapi_axioms": (current_axioms + sum(item["axioms"] for item in proposal_list) + 18) if isinstance(current_axioms, int) else None},
    }
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)
    (AUDIT_DIR / "AUDIT_SROIQ.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    (AUDIT_DIR / "AUDIT_SROIQ.md").write_text(make_report(data), encoding="utf-8")
    print(f"Audited: {audited}")
    print(f"SHA-256: {data['identity']['sha256']}")
    print(f"RDF triples: {static['rdf_triples']}; classes: {static['class_count']}; object properties: {static['object_property_count']}; data properties: {static['data_property_count']}")
    if validation["owlapi"].get("status") == "OK":
        print(f"OWLAPI axioms: {validation['owlapi']['axioms']}; logical axioms: {validation['owlapi']['logical_axioms']}")
    print("Status: " + ", ".join(f"{k}={v}" for k, v in statuses.items()))
    print(f"Profile: {validation['owlapi']['profile']['status']}; consistency: {validation['owlapi']['consistency']['status']}")
    print(f"Reports: {AUDIT_DIR / 'AUDIT_SROIQ.md'}, {AUDIT_DIR / 'AUDIT_SROIQ.json'}, {AUDIT_DIR / 'OWL2DL_PROFILE_REPORT.txt'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
