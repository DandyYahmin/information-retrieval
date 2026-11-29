# Maintenance utilities

Run these tools from the project root. They prepare or visualize the pinned ontology outside the flowchart pipeline.

- `python -m tools.fetch_cso` downloads and verifies the CSO RDF snapshot.
- `python -m tools.view_ontology` uses RDFLib to generate the standalone ontology map from that snapshot.
- `python -m tools.audit_experiment` prints diagnostics for the saved local validation and evaluation runs. It reads the existing inputs and does not fit or change the experiment.

Keep experiment processing in the seven modules listed in [src/AGENTS.md](../src/AGENTS.md).
