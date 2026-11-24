# TOGAF Framework Summary & Architecture Development Method (ADM)

A structured summary of the core TOGAF concepts, lifecycle phases, metamodel hierarchy, and strategic approaches based on the transcript from `17-togaf-explanation.md`.

---

## 1. The Core TOGAF Metaphor

* **TOGAF**: The **Kitchen** — the overall operating environment, tools, and structures.
* **Architecture Development Method (ADM)**: The **Recipe** — the repeatable, step-by-step method to develop enterprise architecture.
* **Enterprise Continuum**: The **Pantry** — the repository of reusable architectural components, patterns, and reference models.

```mermaid
flowchart LR
    A[TOGAF<br/><b>The Kitchen</b>] --> B[ADM<br/><b>The Recipe</b><br/>Step-by-step process]
    A --> C[Enterprise Continuum<br/><b>The Pantry</b><br/>Reusable components & assets]
```

---

## 2. Architecture Development Method (ADM) Lifecycle

```mermaid
flowchart TD
    subgraph Pre["Foundation"]
        P[Preliminary Phase<br/><i>Tools, Board, Principles, Sponsorship</i>]
    end

    subgraph Vision["Vision & Strategy"]
        A[Phase A: Architecture Vision<br/><i>Baseline-First vs. Target-First</i>]
    end

    subgraph CoreDev["Core Architecture Development"]
        B[Phase B: Business Architecture<br/><i>Functions, Processes, Stakeholders</i>]
        C[Phase C: Information Systems<br/><i>Data & Application Architectures</i>]
        D[Phase D: Technology Architecture<br/><i>Cloud, Datacenters, Infrastructure</i>]
    end

    subgraph Planning["Planning & Transition"]
        E[Phase E: Opportunities & Solutions<br/><i>Work packages, Solutions</i>]
        F[Phase F: Migration Planning<br/><i>Roadmaps, Dependencies</i>]
    end

    subgraph Governance["Delivery & Evolution"]
        G[Phase G: Implementation Governance<br/><i>Architectural oversight & compliance</i>]
        H[Phase H: Architecture Change Management<br/><i>Continuous evolution & maintenance</i>]
    end

    P --> A
    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
    H -.->|Cycle / Trigger| A
```

### Detailed Phase Breakdown

* **Preliminary Phase (Getting Started / Foundation)**:
  * Technically pre-architecture; establishes the rules of engagement before architectural work begins.
  * Form the **Architecture Board**.
  * Choose and tailor the EA framework / content metamodel to the organization.
  * Define organizational core principles, guidelines, and values.
  * Identify stakeholders and secure executive leadership sponsorship and budget commitments.

* **Phase A: Architecture Vision**:
  * First formal development phase; sets high-level scope, goals, and business justification.
  * Determines the approach: **Baseline-First** or **Target-First**.
  * Produces the initial scope and approved Statement of Architecture Work.

* **Phase B: Business Architecture**:
  * Analyzes core business functions, business processes, organization units, drivers, and goals.
  * Identifies stakeholders and aligns product lines with business outcomes.
  * In broad scopes, business domains can be partitioned to manage discovery.

* **Phase C: Information Systems Architectures**:
  * **Data Architecture**: Maps data entities, data transformations, data flow pipelines, and ownership.
  * **Application Architecture**: Maps applications supporting data movement/transformation and enabling business functions.

* **Phase D: Technology Architecture**:
  * Covers the physical/logical infrastructure supporting applications and data (cloud providers, data centers, hardware, networks, platforms).

* **Phases E & F: Opportunities & Solutions & Migration Planning**:
  * Identifies transition states, solution options, work packages, and implementation roadmaps.
  * Performs gap analysis, dependencies mapping, and cost/benefit evaluation.

* **Phase G: Implementation Governance**:
  * Architecture teams typically do **not** build the code or deploy systems directly.
  * Focuses on governance, compliance reviews, and conformance monitoring during implementation.

* **Phase H: Architecture Change Management**:
  * Manages continuous change post-deployment, monitors architecture baseline, and triggers new ADM cycles when significant business changes occur.

---

## 3. Strategy: Baseline-First vs. Target-First

```mermaid
flowchart TD
    subgraph BaselineFirst["Baseline-First Approach (Discovery Driven)"]
        BF1[Unclear/Chaotic State] --> BF2[Investigate Current Baseline:<br/>Business → Data → App → Tech]
        BF2 --> BF3[Identify Gaps, Holes & Bottlenecks]
        BF3 --> BF4[Define Target Architecture]
    end

    subgraph TargetFirst["Target-First Approach (Initiative Driven)"]
        TF1[Known Strategic Driver:<br/>M&A, Divestiture, New Market/Product] --> TF2[Define Target Architecture:<br/>Business → Data → App → Tech]
        TF2 --> TF3[Analyze Current Baseline]
        TF3 --> TF4[Map Transition & Gap Roadmaps]
    end
```

* **Baseline-First**:
  * **When to use**: Unknown or chaotic current state; lack of baseline documentation.
  * **Process**: Map current baseline across Business, Data, Application, and Technology $\rightarrow$ Identify gaps and pain points $\rightarrow$ Define target state.
* **Target-First**:
  * **When to use**: Clear corporate mandate or strategic program (Mergers & Acquisitions, Divestitures, entering new geographical markets, major product launches).
  * **Process**: Formulate target state required to deliver the program $\rightarrow$ Map only the relevant baseline $\rightarrow$ Bridge the difference.

---

## 4. Content Framework & Work Product Hierarchy

```mermaid
flowchart TD
    D[Deliverables<br/><i>Formally signed-off, contractual documents<br/>e.g., Statement of Architecture Work, Architecture Contract</i>]
    
    D --> A[Artifacts<br/><i>Architectural views representing specific aspects</i>]
    
    A --> C[Catalogs<br/><i>Lists of things<br/>e.g., Stakeholder List, App Inventory</i>]
    A --> M[Matrices<br/><i>Tables of relationships<br/>e.g., Stakeholder Matrix, CRUD Matrix</i>]
    A --> DG[Diagrams<br/><i>Visual models & pictures<br/>e.g., Process Flows, Component Diagrams</i>]
    
    C --> ABB[Building Blocks / Metamodel<br/><i>Underlying component types: Actor, Logical/Physical Application, Data Entity</i>]
    M --> ABB
    DG --> ABB
```

* **1. Deliverables**: Formal, contractually binding documents reviewed and signed off by stakeholders (e.g., *Statement of Architecture Work*, *Architecture Contract*).
* **2. Artifacts**: The building elements of a deliverable, divided into three types:
  * **Catalogs**: Lists of entities (e.g., actor lists, application inventories).
  * **Matrices**: Tables showing relationships across domains (e.g., Stakeholder Matrix, role-to-process matrix).
  * **Diagrams**: Graphical representations (e.g., system interaction diagrams, process workflows).
* **3. Architecture Building Blocks (ABBs) / Metamodel**:
  * The fundamental data types defined in TOGAF's content metamodel that populate artifacts.
  * *Example*: An `Actor` is a building block type, which can be instantiated as a *Stakeholder*, *End User*, or *Business Partner*. Other types include *Data Entity*, *Logical Application Component*, etc.

---

## 5. Capability Framework & Series Guides

```mermaid
flowchart LR
    A[Architecture Capability Framework] --> B[People & Skills<br/><i>Hiring, roles, competencies, training</i>]
    A --> C[Governance Structures<br/><i>Architecture Board setup, meeting cadence</i>]
    A --> D[Processes & Practices<br/><i>Review procedures, compliance best practices</i>]

    E[TOGAF Series Guides] --> F[Modular practical guidance outside core standard<br/><i>Team setup, domain patterns, industry use cases</i>]
```

* **Architecture Capability Framework**:
  * Defines the organizational operating model to practice EA successfully.
  * Details how to recruit, structure roles, train architects, establish the Architecture Board, run governance reviews, and enforce standards.
* **TOGAF Series Guides**:
  * Companion guidance outside the core specification offering domain-specific patterns, agile EA integration, and pragmatic organizational setup instructions.
