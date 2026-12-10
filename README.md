# Cross-Asset Market Intelligence

A proposed daily financial news briefing designed to help traders and portfolio managers identify markets warranting further investigation.

**Status:** Planning and design. Implementation and deployment are not yet complete.

## 1. Planning and feasibility

Financial market participants face an overwhelming volume of information across publications. Individual articles often already contain headlines or summaries, but identifying the most relevant developments across multiple sources remains time-consuming.

The project aims to:

- Synthesise multiple articles into concise, asset-class-level briefings rather than summarise articles individually.
- Direct attention towards noteworthy markets without providing trading recommendations or attempting to forecast prices.
- Publish a daily briefing, initially covering rates and energy commodities, with scope to extend to other major asset classes.
- Keep development, infrastructure and model inference costs low.

## 2. Requirements

### Functional requirements

- Display a daily dashboard containing, for each covered asset class:
  - A concise summary of relevant developments.
  - A high or low attention priority, with a short justification.
  - Links to relevant source articles.
- Display a cross-asset summary highlighting markets warranting further investigation.
- Identify at least one relatively high-priority asset class when sufficient source material is available. A high priority indicates relative newsworthiness, not an investment opportunity.
- Publish the daily briefing by 06:00 Europe/London, covering a consistent preceding 24-hour reporting period. The precise cut-off is to be confirmed during prototyping.
- Allow users to retrieve information without modifying persistent data.

### Non-functional requirements

- **Security:** Use separate, least-privilege database credentials for the dashboard and processing pipeline. Restrict data acquisition to approved sources, including redirects. Store credentials outside source control. Treat retrieved text as untrusted input to the model.
- **Performance:** Prefer simple sequential processing initially. Introduce asynchronous I/O or parallel processing only if justified by measured performance.
- **Cost:** Bound the number of articles and model tokens processed per run. Use low-cost hosting and managed services.
- **Reliability:** Support manual reruns without duplicate records. Preserve the last successful briefing if a run fails and display its reporting date. Publication time is a target rather than a guaranteed service-level agreement.
- **Source usage:** Confirm that acquisition, storage and publication comply with each provider's access conditions and content rights.

## 3. System design

### Architecture

Three-tier client–server architecture with a decoupled scheduled batch-processing pipeline. The processing job runs on a GitHub Actions runner rather than on the dashboard server.

```mermaid
flowchart TD
    S[Approved news sources] --> J[Daily Python job - GitHub Actions]
    J -->|Article text| L[OpenAI API via PydanticAI]
    L -->|Structured summaries| J
    J -->|SQLAlchemy - read/write| D[(PostgreSQL - Neon)]
    U[User browser] <-->|HTTPS| W[Dash / Flask - Render]
    W <-->|SQLAlchemy - read-only| D
```

The daily pipeline retrieves and deduplicates articles, associates them with asset classes, generates individual briefings and synthesises the cross-asset briefing. Validated results are persisted before being served by the dashboard.

### Data acquisition

Prefer APIs or RSS feeds where suitable. Use web scraping only when necessary and as permitted. Source selection, text availability and the volume of relevant coverage remain to be validated in the proof of concept.

### Database design

PostgreSQL provides relational integrity and efficient storage for structured metadata and relatively small text summaries. SQLAlchemy ORM is suitable for the anticipated queries and reduces routine database-access code.

The provisional logical schema is:

| Entity | Main fields |
| --- | --- |
| Asset class | Identifier, name |
| Source article | Identifier, canonical URL, provider, title, publication timestamp, retrieval timestamp |
| Daily briefing | Identifier, reporting date, reporting window, generation timestamp, global summary |
| Asset-class summary | Briefing ID, asset class ID, summary, attention priority, justification |
| Summary source | Asset-class summary ID, article ID |

An article may support multiple asset-class summaries. Each reporting date should have one published briefing with at most one summary per asset class. Cross-asset summaries are derived from the high-priority asset-class summaries. The final schema and any need to retain article bodies will be determined during prototyping.

The dashboard and pipeline use SQLAlchemy directly. No separate REST API or public job-triggering endpoint is required.

### Technology choices

| Component | Technology | Rationale |
| --- | --- | --- |
| Language | Python | Rapid development, readable code and mature NLP, database and dashboard libraries. |
| Database | PostgreSQL | Relational data, constraints and role-based permissions. |
| Database access | SQLAlchemy ORM | Concise, maintainable access for straightforward relational queries. |
| Dashboard and backend | Plotly Dash / Flask | Python-based interactive UI with an integrated backend, reducing separate frontend and API code. |
| Production application server | Gunicorn | Serves the Flask application in production. |
| Scheduler | GitHub Actions | Scheduled and manual execution, logs and no dedicated scheduler server. |
| LLM integration | PydanticAI | Structured output validation and a provider abstraction that facilitates model substitution. |
| Hosting | Render and Neon | Straightforward application deployment and low-cost PostgreSQL hosting. |
| Testing | pytest | Automated unit and integration tests. |

### NLP model selection

Abstractive summarisation is preferred to extractive summarisation because it enables concise synthesis of overlapping information from multiple articles.

A general-purpose decoder-only LLM is preferred to a conventional task-specific encoder-decoder summariser because the pipeline also requires asset classification, attention prioritisation and structured outputs. This is a choice based on versatility rather than an inherent architectural advantage in summarisation.

Two inexpensive candidate models were considered:

| Benchmark | GPT-6 Luna | Claude Haiku 5.5 |
| --- | ---: | ---: |
| FACTS Benchmark Suite | 64.8% | 47.3% |
| Finance Agent v2 | 49.87% | 54.14% |

FACTS assesses factuality across multiple tasks, including grounding responses in supplied documents. Finance Agent v2 assesses financial research and analysis, which is less directly aligned with the project's summarisation objective. The FACTS figures are aggregate suite scores, not grounding-specific results, and neither benchmark directly measures this project's task.

**Initial choice:** GPT-6 Luna, given its stronger aggregate FACTS result and low inference cost. The choice remains provisional until representative financial articles have been used to assess faithfulness, relevance, concision and structured output reliability. PydanticAI will use the OpenAI Responses API, with a typed output schema and bounded token usage. Generated statements should be supported by supplied sources, with source identifiers validated before publication.

Benchmark source (accessed 10 December 2026): [LLMBenchmark.ai model comparison](https://llmbenchmark.ai/compare/claude-haiku-5-5-vs-gpt-6-luna)

### Scheduling and infrastructure

GitHub Actions is preferred to APScheduler or a managed cloud scheduler because it avoids a dedicated scheduling server, supports manual execution through `workflow_dispatch` and requires relatively little configuration. Scheduled workflows can be delayed, so the pipeline will be scheduled sufficiently early to target publication by 06:00 London time. The workflow must also account for daylight saving and GitHub's inactivity policy for public repositories.

Render will host the Dash/Flask application and Neon will host PostgreSQL. Both the dashboard and scheduled job connect to the same database with separate credentials and encrypted connections. The dashboard receives read-only privileges; the job receives only the write privileges it requires.

Railway was considered as a single-platform alternative. Render and Neon are preferred given the comparable indicative cost and Railway's [disclosed October 2026 security incident](https://blog.railway.com/p/incident-report-october-security-incident). This is a provider risk preference, not a claim that the selected providers are inherently more secure.

## 4. Implementation plan

1. Build a proof of concept to validate news acquisition, LLM output quality and the core data flow.
2. Refine the implementation and database schema for clarity and maintainability.
3. Add automated tests for deterministic behaviour, including article deduplication, reporting windows, output validation, database queries and rerun safety. Evaluate generated summaries separately using representative articles.
4. Deploy the dashboard and configure the scheduled workflow, credentials, logging and failure handling.
5. Extend coverage to additional asset classes and improve the application based on observed limitations.

## Limitations

The application is intended for information discovery, not financial advice or trading signals. AI-generated briefings may omit or misrepresent developments; users should consult the linked source material. Source access, model quality, operating costs and deployment behaviour remain to be validated.
