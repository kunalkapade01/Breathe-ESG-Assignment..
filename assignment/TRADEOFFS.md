# Breathe ESG Compromises — TRADEOFFS.md

This document lists three core features deliberately excluded from the prototype codebase and justifies why they were deferred to production roadmap phases.

---

## 1. Unstructured PDF Invoice OCR Parsing
- **What was omitted**: We did not build a parser that directly ingests raw PDF utility utility bills and extracts text tables.
- **Why**: Utility companies do not have a unified document design; a PDF from Duke Energy looks entirely different from PG&E. Building regex or heuristic OCR models is incredibly fragile and introduces a high error rate.
- **Production Solution**: In a full production deployment, we would utilize deep learning document models like AWS Textract or custom layouts models trained on utility invoice boundaries, coupled with a manual verification step for raw parsing fallbacks. For a prototype, portal CSVs are cleaner.

---

## 2. Asynchronous Celery + Redis Task Queue
- **What was omitted**: We did not configure Redis and Celery background workers to parse uploaded files out-of-process.
- **Why**: Introducing Celery requires running a separate Redis server, setting up worker concurrency, managing message logs, and managing deployment syncs on Render (which would require upgrading to paid database plans). For sandbox files (<10,000 rows), Django parses in milliseconds inside the WSGI thread without degrading performance.
- **Production Solution**: When ingesting files exceeding 50,000 rows, synchronous request-reply models will timeout. We would delegate ingestion runs to a Celery worker pool and notify analysts via WebSockets upon completion.

---

## 3. Real-time SAP OData / BAPI Integration
- **What was omitted**: We did not implement direct REST connection interfaces to query BAPIs on active SAP instances.
- **Why**: In real-world corporate governance, establishing a connection to an internal SAP ECC or S/4HANA instance requires traversing firewalls, configuring OAuth2 clients, defining user authorization roles, and parsing complex EDMX schemas.
- **Production Solution**: We would deploy a lightweight integration agent within the client's secure network to pull data nightly from SAP OData endpoints and push it securely to our cloud APIs. In the sandbox phase, flat files simulate this perfectly.
