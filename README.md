# Filing Intelligence Engine

**Solo system design and implementation · SEC filing research**

I built a GraphRAG engine that turns SEC 10-K and 10-Q disclosures into a record of what companies said, which entities they named, and where their language changed between reporting periods. I created the FinDash Research GitHub organization and developed the engine there. After the early FinDash prototype returned inconsistent answers, I rebuilt the path as a standalone service and ported it into Django. It powered the filing-backed chatbot in [FinDash](https://github.com/adamwwardak/FinDash-web).

![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white) ![Cypher](https://img.shields.io/badge/Cypher-008CC1?style=flat&logo=neo4j&logoColor=white) ![Neo4j](https://img.shields.io/badge/Neo4j-008CC1?style=flat&logo=neo4j&logoColor=white) ![MongoDB](https://img.shields.io/badge/MongoDB-47A248?style=flat&logo=mongodb&logoColor=white) ![Qdrant](https://img.shields.io/badge/Qdrant-DC244C?style=flat&logo=qdrant&logoColor=white) ![DeepSeek](https://img.shields.io/badge/DeepSeek-4D6BFE?style=flat&logo=deepseek&logoColor=white) ![Ollama](https://img.shields.io/badge/Ollama-000000?style=flat&logo=ollama&logoColor=white) ![Docker Compose](https://img.shields.io/badge/Docker%20Compose-2496ED?style=flat&logo=docker&logoColor=white)

[System architecture](#system-architecture) · [Tech stack](#tech-stack)

| Project corpus | Count |
| --- | ---: |
| Companies | 50 |
| Filings | 268 |
| Processed chunks | 7,069 |
| Risk mentions and corresponding embeddings | 33,155 |
| Canonical entities | 3,131 |
| Calculated drift alerts | 2,102 |

## Research workflow

An investor can start with a company and a question such as **“What did NVIDIA disclose about H20 export restrictions?”** The company-risk query resolves NVIDIA to NVDA and retrieves risk mentions with their supporting passages. The numbered references provided to the synthesizer map to the citation records returned to the reader.

In this walkthrough, NVIDIA reported a $4.5 billion charge for excess H20 inventory and purchase obligations after the U.S. imposed an export licensing requirement. The citation connects that answer to Item 1A of the fiscal 2026 Form 10-K, where the passage “we incurred a $4.5 billion charge in the first quarter of fiscal year 2026” appears verbatim. A separate recorded live run on NVIDIA’s broader filing risks used the graph and returned 10 citations. [NVIDIA Form 10-K](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000021/nvda-20260125.htm)

A second recorded question asked which companies were exposed to rare-earth export restrictions. The system resolved China as a jurisdiction, returned 10 citations, and identified the narrower phrase as unresolved. That distinction mattered because a filing about broader trade exposure could support a candidate for review while leaving the narrower claim unconfirmed.

## System architecture

```mermaid
flowchart LR
    SEC["SEC EDGAR filings"] --> Ingest["Python ingestion and extraction"]
    Ingest --> State["MongoDB checkpoints and ontology versions"]
    Ingest --> Graph["Neo4j company, filing, risk and entity graph"]
    Ingest --> Vectors["Ollama embeddings in Qdrant"]
    Vectors --> Drift["Period drift comparison"]
    Drift --> Graph
    Question["Investor question"] --> Retrieve["Intent routing and Cypher retrieval"]
    Graph --> Retrieve
    Retrieve --> Answer["Cited synthesis"]
    Answer --> Client["CLI and FinDash"]
```

### Ingestion and graph construction

![Ingestion diagram from the SEC filing and section-aware chunks to risk extraction, open entities, and drift comparisons](public/assets/ingestion.webp)

I designed the pipeline to preserve provenance through three jobs with different outputs. EDGAR filing identity and section offsets carry through to risk mentions in Neo4j. MongoDB checkpoints the extraction work. Qdrant stores the evidence and framing vectors used for period comparisons.

#### Controlled risks and open entities

A 53-concept risk vocabulary makes it possible to compare the same risk across companies and periods. Each risk mention retains direction, magnitude, phrasing, and a passage from the filing. A separate extraction pass captures named entities that the vocabulary cannot anticipate. Neo4j connects both outputs to their filings and supports queries that combine ticker, reporting period, risk category, and entity. The corpus contained 20,434 entity mentions and 15,948 links between risk mentions and grounded entities.

#### Resumable processing

MongoDB records completion by chunk and extraction layer. Stable identifiers support repeated writes, and the chunk text hash and ontology version let the engine recognize stale results. A rerun can resume incomplete work and refresh affected chunks without reprocessing the entire corpus.

### Neo4j filing graph

The finished graph holds 57,104 nodes and 125,764 relationships for 268 filings from 50 companies. In the rendering below, filings sit on the middle ring grouped by company and sector, the 53 risk concepts sit on the inner ring, and the 3,131 named entities sit on the outer ring near the filings that mention them. Each of the 33,155 risk mentions draws a line inward to its concept, and each of the 20,434 entity mentions draws a line outward to its entity. Entities shared across sectors, such as the United States, China, and the European Union, pull lines from every part of the ring.

![Radial rendering of the complete filing graph with filings grouped by sector, risk concepts in the center, and named entities around the edge](public/assets/filing-graph-full.webp)

*All 57,104 nodes and 125,764 relationships, drawn from the project’s Neo4j database.*

One company is small enough to open in Neo4j Browser. NVIDIA’s six filings produce 894 risk mentions across 45 concepts, and those mentions involve 162 named entities.

![Neo4j Browser showing NVIDIA's six filings with 894 risk mentions, 45 risk concepts and 162 named entities](public/assets/neo4j-nvda-company.webp)

*NVIDIA’s risk mentions in Neo4j Browser, with 1,108 nodes and 2,657 relationships.*

Narrowing to a single filing shows the evidence behind those counts.

![Neo4j Browser showing NVIDIA's fiscal 2026 10-K connected to three risk mentions, three risk concepts, five named entities, and two drift edges](public/assets/neo4j-h20-graph.webp)

*Neo4j Browser query result from the project graph, with 14 nodes and 15 relationships.*

This query starts from NVIDIA’s fiscal 2026 10-K and follows three risk mentions tied to the H20 export licensing requirement: “Export controls and tariffs on China sales,” “Diminished demand due to export restrictions,” and “Charge for excess inventory and purchase obligations.” Each mention points to the risk concept it instantiates, so the same filing contributes to trade-restriction, demand, and liquidity risk. The trade-restriction mention also links to five named entities, among them H20, H200, China, and the AI Diffusion Interim Final Rule, which the controlled vocabulary has no slot for. The two DRIFTED_ON edges come from the drift detector and mark the demand and liquidity concepts, whose disclosure language moved past the cutoff since NVIDIA’s previous filing. The COVERS edge ties the filing to its calendar period.

![Diagram laid out from NVIDIA to its 10-K, three trade-restriction mentions, the trade restrictions concept, and two named entities](public/assets/nvidia-subgraph.webp)

A narrower query on the same filing shows how mentions accumulate on one concept. Three separate trade-restriction mentions point to the same concept, and two of them link to China and GPU. Because the evidence stays attached to each mention, a reader can start from a concept or an entity and still reach the specific passage behind it.

![Neo4j Browser displaying eight nodes and nine relationships for the narrower NVIDIA query](public/assets/neo4j-browser.webp)

*The narrower query in Neo4j Browser, with 8 nodes and 9 relationships.*

## Retrieval and evidence boundaries

![Retrieval diagram showing how company-risk and headline-exposure queries lead to a bounded evidence set or a labeled fallback](public/assets/retrieval.webp)

Query routing distinguishes company risk profiles, entity exposure, and other supported questions. Retrieval is bounded to relevant graph records before the model sees the evidence. The service can use a general model with a visible fallback when the graph has insufficient evidence. For a company profile I query the latest 10-K, rank the risk concepts by mention counts with high-magnitude mentions as a tiebreaker, and pull a representative passage for each top concept. That aligns the citations with the risk summary the synthesis model sees. A headline query resolves entity names against Neo4j and uses filing themes to broaden the search. I refined that path so the synthesis can present documented exposure without turning an adjacent match into a forecast.

## Citation anatomy

![Citation diagram connecting an answer marker to the ticker, period, section, SEC accession and source link](public/assets/citation.webp)

The service numbers the retrieved passages before invoking the model. Each citation record carries the actual evidence and the filing identifiers, so the web client can open the source card directly from its marker. The NVIDIA example links to a public SEC filing and illustrates the response format.

## Drift calibration

Drift detection embeds each risk mention and compares reporting periods, so the embedded text decides which changes stand out. I tested three inputs on company-risk pairs with known disclosure changes: the short framing alone, the source passage alone, and the two together. Framing alone separated the periods less than the combined input in every one of those transitions, because a short label drops the regulatory, actor, and event language that distinguishes one disclosure from the next. The two evidence-bearing inputs split the remaining cases. Evidence alone separated NVIDIA’s export-control transitions best, the combined input led on Microsoft’s cybersecurity transitions, and the two were nearly tied on Pfizer’s regulatory risk. I chose the combined input for production because it keeps the normalized concept phrase in the embedded text while adding the filing’s own language, which makes it less sensitive to how an evidence snippet happens to be quoted. A Walmart competition-risk control also moved under the evidence-bearing inputs, so the coverage-based cutoffs below still matter.

![Three grouped bar charts comparing embedding inputs for NVIDIA, Microsoft and Pfizer](public/assets/calibration.webp)

*One transition from each case with a known disclosure change. Higher centroid distance means the input separated the two periods more.*

The detector groups mentions by company, risk concept, and reporting period, then compares adjacent period centroids. Thin coverage calls for a larger shift. The alert retains the compared periods and sample language for review. A distance measures a change in disclosure language. Assessing the underlying business impact requires reading the filings.

## Validation and code sample

The pipeline suite passed 41 tests across intent classification, entity resolution, retrieval, and synthesis. The live NVIDIA risk-profile and headline-exposure queries each returned 10 citations. Those same reference questions were used to check parity between the standalone CLI and the Django port. The [standalone Python sample](examples/drift.py) reproduces the detector’s coverage rule, where the smaller of the two periods’ mention counts sets the centroid cutoff. The [three tests](examples/test_drift.py) cover insufficient coverage, a higher cutoff for thin coverage, and equality at the cutoff. Its cutoffs match the production detector.

```sh
python -m unittest discover -s examples
```

## Tech stack

| Area | Tools | Role |
| --- | --- | --- |
| Ingestion and orchestration | Python, EDGAR, Docker Compose | Filing downloads, section-aware chunking, repeatable local runs |
| Extraction | DeepSeek, controlled risk ontology, open entity extraction | Structured risk mentions, named entities, and filing provenance |
| Graph and retrieval | Neo4j, Cypher | Relationships between companies, filings, risk concepts, mentions, and entities |
| Pipeline state | MongoDB | Chunk checkpoints, ontology versions, and drift alert records |
| Semantic comparison | Ollama embeddings, Qdrant | Framing and evidence vectors, centroid comparisons by fiscal period |
| Answer synthesis | Ollama for local smoke runs, Azure OpenAI in FinDash | Intent classification and cited answers |
| Verification | pytest, Cypher validation, CLI smoke queries | Extraction and retrieval checks, source URL handling, and fallback behavior |
