# Computer Science Ontology

This directory holds CSO v3.5 as `CSO.3.5.nt`, the official RDF N-Triples release dated July 29, 2025. Run `python -m tools.fetch_cso` on the host from the project root. The downloader verifies the pinned archive and extracted graph with SHA-256. Docker mounts this resource at `/app/data/ontology` read-only.

Source and attribution are available from the [CSO downloads portal](https://cso.kmi.open.ac.uk/downloads), the [CSO data model](https://cso.kmi.open.ac.uk/about), and [Salatino et al. (2018)](https://oro.open.ac.uk/55484/). The release is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Open the generated `CSO.3.5.html` in a browser for the full-screen topic map. Regenerate it on the host with `python -m tools.view_ontology` using RDFLib. Drag the map with a mouse or touch, or use the arrow keys. Press Home to recenter the focused topic.

The map starts at `computer science` with a selection of its direct branches expanded. Solid lines represent asserted `superTopicOf` links. Dashed lines represent equivalent topics of the focused topic, with equivalent relationships grouped in both directions. Click a node label to focus it or expand its branch to explore additional subtopics.

## Query expansion

Initial retrieval uses `rdfs:label` to link terms to topics. The v3.5 release labels are tagged `en`. [`aliases-id.tsv`](aliases-id.tsv) is the starter Indonesian-to-CSO mapping, kept independent of the released graph. Each row maps an alias to a full CSO topic URI. Pass `--aliases` to the index command to use an experiment-specific mapping.

[`aliases-id-local.tsv`](aliases-id-local.tsv) extends the default list with Indonesian terms and technical variants found in the local corpus. The target URIs come from the pinned release. Use `python -m src.retrieve index --aliases data/ontology/aliases-id-local.tsv` to adopt this vocabulary, then recalibrate the retrieval scores. For a separate comparison, provide distinct `--index` and `--keyword-index` paths and write calibration to a distinct `--calibration` path. Hold the queries, relevance judgments, and cutoff fixed when measuring the impact of the vocabulary.

The CSO reader loads English and untagged RDF labels. Import Indonesian labels from a translated graph as `alias` and `topic` rows, with the original CSO URI in the `topic` column. Use an exact concept for each alias. The local mapping covers translations and terminology variants. It does not provide a full Indonesian translation of CSO.

- `cso:relatedEquivalent` supplies alternative topic candidates. The relation expresses equivalence for research discovery and can include variants with a broader or narrower meaning.
- Outgoing `cso:superTopicOf` links point to narrower research topics. Incoming links identify broader topics.
- `cso:preferentialEquivalent` identifies the preferred topic for an equivalence group.

The `cso:` namespace is `http://cso.kmi.open.ac.uk/schema/cso#`. Expansion uses direct neighbors and applies the documented similarity filter. Record CSO v3.5 as a departure from the paper's ontology.

## Flowchart use

The pinned CSO graph is the input to semantic indexing and expansion of `q_AR`. The semantic retrieval branch uses the built index to look up documents by topic URI. Expansion looks up direct equivalent, broader, and narrower candidates with SPARQL. Branch Similarity uses all reachable super-topics and the same score calculation for every relation. Keep the calibrated threshold with the experiment record. See the [paper-based method choices](../../docs/AGENTS.md#paper-based-method-choices).
