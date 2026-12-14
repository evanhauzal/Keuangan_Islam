import java.io.File;
import java.util.HashSet;
import java.util.Set;
import org.semanticweb.owlapi.apibinding.OWLManager;
import org.semanticweb.owlapi.model.*;
import org.semanticweb.owlapi.reasoner.OWLReasoner;
import org.semanticweb.HermiT.Reasoner;

/** Check OWL-only consistency and named unsatisfiable classes; SWRL is excluded explicitly. */
class Tahap3COwlOnlyCheck {
  public static void main(String[] args) throws Exception {
    OWLOntologyManager manager = OWLManager.createOWLOntologyManager();
    OWLOntology ontology = manager.loadOntologyFromOntologyDocument(new File(args[0]));
    Set<OWLAxiom> excluded = new HashSet<>();
    for (OWLAxiom axiom : ontology.getAxioms())
      if (axiom instanceof SWRLRule) excluded.add(axiom);
    manager.removeAxioms(ontology, excluded);
    OWLReasoner reasoner = new Reasoner.ReasonerFactory().createReasoner(ontology);
    try {
      boolean consistent = reasoner.isConsistent();
      Set<OWLClass> unsatisfiable = reasoner.getUnsatisfiableClasses().getEntitiesMinusBottom();
      System.out.println("EXCLUDED_SWRL=" + excluded.size());
      System.out.println("OWL_ONLY_CONSISTENT=" + consistent);
      System.out.println("UNSATISFIABLE_NAMED_CLASSES=" + unsatisfiable.size());
      for (OWLClass cls : unsatisfiable) System.out.println("UNSAT=" + cls.getIRI());
      if (!consistent || !unsatisfiable.isEmpty()) System.exit(1);
    } finally {
      reasoner.dispose();
    }
  }
}
