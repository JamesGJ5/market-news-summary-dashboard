# Cross-Asset Market Intelligence

A daily financial news briefing to help traders and portfolio managers identify markets warranting further investigation.

**Status:** Planning and design.

**AI-assisted development:** I make the technical decisions, using AI to accelerate development while critically reviewing, refining and testing its output.

## 1. Planning and feasibility

Financial news is fragmented across publications. The project aims to:

- Synthesise multiple articles into concise asset-class briefings.
- Highlight noteworthy developments rather than recommend trades or forecast prices.
- Initially cover rates and energy commodities, with scope to extend to other asset classes.
- Minimise development and operating costs.

## 2. Requirements

### Functional requirements

- Display a daily summary, high/low attention priority with justification and source links for each asset class.
- Provide a cross-asset summary of any high-priority developments. If none are identified, explicitly state this.
- Target publication by 06:00 Europe/London, covering a consistent preceding 24-hour window (cut-off TBD).
- Provide read-only public access.

### Non-functional requirements

- **Security:** Separate least-privilege database credentials, approved sources and redirects, secrets outside source control and untrusted article text treated as data rather than instructions.
- **Performance:** Sequential processing unless measurements justify concurrency.
- **Cost:** Bound article counts and token usage; use low-cost hosting.
- **Reliability:** Support idempotent reruns and retain the last successful briefing with its reporting date.
- **Source usage:** Comply with providers' access conditions and content rights.

## 3. System design

### Architecture

Three-tier architecture with a separate scheduled batch-processing pipeline.

```mermaid
flowchart TD
    S[Approved news sources] --> J[Daily Python job - GitHub Actions]
    J -->|Article text| L[OpenAI API via PydanticAI]
    L -->|Structured summaries| J
    J -->|SQLAlchemy - read/write| D[(PostgreSQL - Neon)]
    U[User browser] <-->|HTTPS| W[Dash / Flask - Render]
    W <-->|SQLAlchemy - read-only| D
```

The pipeline retrieves, deduplicates and classifies articles, generates summaries and validates results before persistence.

### Data acquisition

Prefer APIs or RSS; scrape only when necessary and permitted. Validate source coverage and text availability during prototyping.

### Database design

PostgreSQL provides relational integrity; SQLAlchemy ORM simplifies database access.

| Entity | Main fields |
| --- | --- |
| Asset class | ID, name |
| Source article | ID, canonical URL, provider, title, publication and retrieval timestamps |
| Daily briefing | ID, reporting date/window, generation timestamp, global summary |
| Asset-class summary | Briefing ID, asset class ID, summary, priority, justification |
| Summary source | Asset-class summary ID, article ID |

One published briefing per reporting date and at most one summary per asset class per briefing. Articles may support multiple summaries. Cross-asset summaries derive from high-priority asset-class summaries.

Both applications access PostgreSQL directly through SQLAlchemy; no separate REST API is required. Article-body retention remains TBD.

### Technology choices

| Component | Technology | Rationale |
| --- | --- | --- |
| Language | Python | Rapid development and mature libraries |
| Database | PostgreSQL | Relational integrity and permissions |
| Database access | SQLAlchemy ORM | Simplified relational queries |
| Dashboard/backend | Plotly Dash / Flask | Minimal frontend and backend code |
| Application server | Gunicorn | Production WSGI serving |
| Scheduler | GitHub Actions | Scheduled/manual execution and logs |
| LLM integration | PydanticAI | Validated outputs and provider abstraction |
| Hosting | Render and Neon | Simple, low-cost deployment |
| Testing | pytest | Unit and integration testing |

### NLP model selection

Abstractive summarisation enables synthesis across articles. A general-purpose decoder-only LLM also supports classification, prioritisation and structured outputs.

| Benchmark | GPT-6 Luna | Claude Haiku 5.5 |
| --- | ---: | ---: |
| FACTS Benchmark Suite | 64.8% | 47.3% |
| Finance Agent v2 | 49.87% | 54.14% |

**Initial choice:** GPT-6 Luna for its stronger FACTS score and low cost. Factuality, including document grounding, is more relevant here than financial research. FACTS scores are aggregate; neither benchmark directly evaluates this use case.

Validate faithfulness, relevance, concision and output reliability on representative articles. Use the OpenAI Responses API through PydanticAI, typed outputs, bounded token usage and validated source identifiers. Generated claims must be supported by supplied sources.

[Benchmark comparison](https://llmbenchmark.ai/compare/claude-haiku-5-5-vs-gpt-6-luna) (accessed 10 December 2026).

### Scheduling and infrastructure

GitHub Actions avoids a dedicated scheduler server and simplifies manual reruns compared with APScheduler or a managed cloud scheduler. Allow for scheduling delays, daylight saving and public repository inactivity policies.

Render hosts Dash/Flask; Neon hosts PostgreSQL. Both the dashboard and pipeline use encrypted database connections and separate least-privilege credentials. Dashboard access is read-only.

Railway offers single-platform hosting at a comparable cost, but its [October 2026 security incident](https://blog.railway.com/p/incident-report-october-security-incident) favours Render and Neon as a provider risk preference, not a guarantee of greater security.

## 4. Implementation plan

1. Build and deploy an MVP encompassing news acquisition, summarisation, data persistence, dashboard presentation, scheduling and credential management.
2. Test the end-to-end workflow and evaluate summary quality.
3. Refine the implementation, database schema, logging and failure handling.
4. Extend automated test coverage, including deduplication, reporting windows, validation, database queries and idempotency.
5. Expand asset-class coverage and address observed limitations.

## Limitations

For information discovery, not financial advice or trading signals. AI-generated summaries may be inaccurate or incomplete; consult original sources. Source access, model quality, costs and deployment behaviour remain unvalidated.
