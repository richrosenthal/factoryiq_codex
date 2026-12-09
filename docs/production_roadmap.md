# Production roadmap and responsible AI

This is a synthetic local demonstration. None of the controls below is claimed to be fully implemented here. Actual deployment requires appropriate **security, IT, legal, export-control and operational approvals**. This roadmap is an engineering planning aid, not a compliance determination.

## 1. Establish ownership and permitted data

Agree on the manufacturing decision, process owner, quality owner, data steward and acceptance criteria. Inventory inspection images, recipes, product identifiers, drawings, process settings, equipment logs and personnel information. Classify sensitivity and intellectual-property value before copying or connecting data. Determine permitted use, retention, access, geography, vendor arrangements and deletion through the responsible reviewers.

For potentially ITAR/export-controlled information, route classification, access and technology-use questions to qualified export-control/legal owners. Do not infer that a local app, an API flag or an “enterprise” product alone resolves those obligations. Do not put controlled technical information into an unapproved AI service. Use only approved enterprise AI tools and approved configurations for the classified use case. The prototype makes no ITAR-compliance claim.

## 2. Build governed read-only ingestion

- MES: production counts, orders, time intervals, process state and downtime reason codes.
- Inspection/Keyence systems: permitted result exports, stable system IDs, recipe versions and image references where approved. Discover actual interfaces with system owners; do not assume a connector exists.
- ERP: product master and finance-approved standard/actual costs with effective dates.
- PLM: revision and specification context with entitlement-aware access.
- QMS/CAPA: approved defect taxonomy, containment and investigation links.

Land source data in a controlled staging area. Validate schema, timestamps, units, unique identifiers and disposition lifecycles. Use source-system event IDs for idempotency, handle late arrivals and corrections, and reconcile totals to authoritative reports. Separate defect observations, reinspection events, rework attempts and final unit disposition to avoid double counting. Record lineage, versions and data-quality exceptions. Keep analytical credentials read-only.

## 3. Harden access and operations

Use SSO and role-based access scoped by site, program and classification. Enforce authorization at the data layer, including retrieved documents and exports. Protect secrets with an approved manager, minimize network egress, encrypt approved data stores and transit, isolate environments and manage dependencies. Define backup/restore and incident-response procedures.

Audit access, query scope, dataset/version, calculation or model version, recommendation, reviewer and disposition without logging secrets or unnecessary sensitive content. Audit records need controlled access and retention; stdout alone is insufficient. Gate changes through review and deployment controls.

## 4. Validate and pilot with human review

Agree on baseline and comparator with manufacturing and finance. Reconcile KPI definitions and known samples. Validate measurement systems and defect labels before evaluating models. Start in shadow mode, compare with engineer assessments, measure false alerts and missed issues, and examine differences across products, shifts, lines and time.

For a vision model, split by time/lot or production group to prevent near-duplicate leakage, hold out representative operating conditions, inspect precision/recall and false-accept risk by defect, and test throughput and failure cases. Use documented thresholds, confidence/abstention handling and manual review. A trained model is not included in this MVP.

For language features, use a representative question set, verify numeric fidelity and scope, test ambiguous and adversarial inputs, evaluate refusals and intent accuracy, and enforce authorization outside the model. RAG would require governed sources, retrieval permissions, citations and retrieval-quality evaluation; it is not implemented here.

Process changes require named engineering/quality approval. Recommendations do not autonomously change PLCs, recipes, inspection thresholds, work instructions or product disposition. Define rollback and fail-safe behavior before a pilot.

## 5. Prove value, monitor and scale

Track FPY, scrap/rework cost per comparable unit, analysis time, adoption and investigation burden against a credible baseline. Separate capacity released from cash avoided. Include deployment, integration, labeling, maintenance, hosting, licensing, retraining and reviewer costs. Adjust for product mix, demand and concurrent interventions; do not claim every improvement is caused by the system.

Monitor input freshness, missingness, schema drift and taxonomy changes. For future models, monitor drift, per-class performance, calibration, false accepts/rejects, latency, availability and cost against labeled samples. Assign an owner and response thresholds, version deployments and keep rollback possible. Review performance and approvals after material process, product or model changes.

Scale only after documented acceptance, operational ownership and sustained benefit. Keep a simple statistical/rule baseline to establish whether additional model complexity is warranted.
