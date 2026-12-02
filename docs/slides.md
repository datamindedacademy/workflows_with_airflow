---
theme: dataminded
title: Getting Things Done with Airflow
info: Orchestrating work with Apache Airflow. Data Minded Academy.
fonts:
  serif: El Messiri
  sans: DM Sans
transition: slide-left
layout: cover
subtitle: Orchestrating work with Apache Airflow · Data Minded Academy
---

# Getting things done with <span class="dm-accent">Airflow</span>

<p class="mt-6 text-lg opacity-80"><code>github.com/datamindedacademy/workflows_with_airflow</code></p>

<!-- ---
layout: default
label: Intro
--- -->

<!-- # Who am <span class="dm-accent">I?</span> -->

<!--
<DmColumns class="mt-6">
<DmColumn header="Cedric Mingneau" tone="navy">

- Data Engineer, Data Minded (since 2022)
- Providing services for Luminus
- Previously: Data Engineer at Selligent Marketing Cloud (2021 – 2022)

</DmColumn>
</DmColumns>
-->

<!-- <DmColumns class="mt-6">
<DmColumn header="Jos Teunissen" tone="violet">

- Data Engineer, Data Minded (since 2023)
- Providing services for Luminus
- Before that: UGent (Centre for Molecular Modelling), Royal Belgian Institute for Space Aeronomy, VUB, Rijksuniversiteit Groningen

</DmColumn>
</DmColumns> -->

---
layout: agenda
label: Contents
---

# Contents

1. Orchestration
2. Architecture
3. The web UI
4. Building a DAG
5. Scheduling
6. DAG design patterns
7. Operators & trigger rules
8. Templating
9. Cross-DAG dependencies
10. Sharing data & configuration
11. Best practices
12. Wrap-up

---
layout: section
---

# <span class="dm-accent">Orchestration</span>

---
layout: default
label: 1 · Orchestration
---

# Why a scheduler? A workflow triggered at a <span class="dm-accent">definite time</span>

```mermaid {scale: 0.85}
flowchart LR
    A[Scrape stock<br/>Net Asset Values] --> B[Run technical<br/>analyses]
    A --> C[Scrape related<br/>news]
    C --> D[Run sentiment<br/>analysis]
    B --> E[Create<br/>report]
    D --> E
    E --> F[GO / NOGO<br/>decision to buy]
```

<DmBanner tone="violet" icon="i-mdi-calendar-clock" class="mt-6">
Run daily, at 08h, but not in the weekends.
</DmBanner>

---
layout: default
background: stream-violet
label: 1 · Orchestration
---

# What is Airflow, and <span class="dm-accent">why?</span>

<p class="dm-lead mt-3">A workflow scheduler for batch jobs, originally built at Airbnb. Today it is a community-governed Apache Software Foundation project; Astronomer is its largest corporate contributor. <b>Airflow 3</b> is the current major version, and this course runs 3.4.</p>

<!--
Who maintains Airflow (measured December 2026 on apache/airflow, 8,970 commits in the last year):
ASF governance means the PMC (~44 people) and committers act as individuals, never as companies.
Astronomer employs many core committers, about a quarter of the PMC and the release manager of
3.2-3.4, and authored at least ~21% of commits (~27% of core). The most active committer is
independent; AWS ~4%; roughly a thousand other contributors make up the rest.
-->

<div class="dm-cards dm-cards--tight">
<DmInfoCard icon="i-mdi-open-source-initiative" title="Open source">
Automation of batch workflows.
</DmInfoCard>
<DmInfoCard icon="i-mdi-language-python" title="Workflows are Python code">
The whole Python ecosystem is available. Kept in version control, deployed through CI/CD.
</DmInfoCard>
<DmInfoCard icon="i-mdi-puzzle-outline" title="Extensible" iconTone="navy">
Add your own operators, hooks and plugins.
</DmInfoCard>
<DmInfoCard icon="i-mdi-package-variant-closed" title="Ready-made operators" iconTone="navy">
For Spark, SQL, Kubernetes, the big clouds, and more.
</DmInfoCard>
<DmInfoCard icon="i-mdi-account-group-outline" title="Large community">
Most problems are already answered somewhere.
</DmInfoCard>
<DmInfoCard icon="i-mdi-monitor-dashboard" title="A UI that tells you">
What ran, what failed, and how long it took.
</DmInfoCard>
</div>

---
layout: cards
---

# The Airflow landscape: modern <span class="dm-accent">competitors</span>

<template #cards>
<DmCard header="Prefect" tone="violet">

**Developer-centric**

Dynamic, modern data stacks with native Python integration and less boilerplate.

- "Code as workflows"
- Dynamic task mapping
- Scalable hybrid-cloud agent model

</DmCard>
<DmCard header="Dagster" tone="navy">

**Data-asset centric**

Focuses on data assets rather than just tasks; strong local dev & testing.

- Built-in data lineage
- Rich UI for asset monitoring
- Software-defined assets

</DmCard>
<DmCard header="Argo Workflows" tone="violet" class="card-argo">

**Cloud-native (K8s)**

Open-source, container-native workflow engine as a Kubernetes CRD.

- Native Kubernetes execution
- YAML configuration
- Great for heavy ML/container jobs

</DmCard>
</template>

<p class="mt-6 text-center">Airflow 3 closed much of this gap: <b>Assets</b> answer software-defined assets, and the <b>Task SDK</b> answers the developer-experience critique. Also worth knowing: Kestra, Temporal, Flyte.</p>

---
layout: statement
---

# How would you automate a sequence of <span class="dm-accent">tasks?</span>

---
layout: default
label: 1 · Orchestration
---

# Directed Acyclic Graphs allow <span class="dm-accent">ordering</span>

<div class="flex justify-center mt-2 dag-cycle-demo">

```mermaid {scale: 1}
flowchart LR
    1 --> 3
    1 --> 2
    3 --> 2
    3 --> 4
    4 -.->|"x"| 3
    linkStyle 4 stroke:#fc6b51,color:#fc6b51,stroke-width:2px
```

</div>

<style>
:global(.dag-cycle-demo .edgeLabel),
:global(.dag-cycle-demo .edgeLabel rect),
:global(.dag-cycle-demo .labelBkg) {
  background-color: transparent !important;
  fill: transparent !important;
  opacity: 1 !important;
}
</style>

<p class="mt-4 text-lg">Valid execution orders for this DAG, with edges meaning "before":</p>

<DmColumns class="mt-4">
<DmColumn tone="plain">

**1 → 3 → 2 → 4**

</DmColumn>
<DmColumn tone="plain" divider>

**1 → 3 → 4 → 2**

</DmColumn>
</DmColumns>

<div class="flex justify-center mt-6">
<DmBanner tone="authentic" icon="i-mdi-close-circle-outline" title="Not acyclic? Not allowed.">
Cycles have no valid execution order.
</DmBanner>
</div>

---
layout: default
label: 1 · Orchestration
---

# A workflow describes the <span class="dm-accent">what</span>, not the how

<DmProcess class="mt-6">
<DmPhase label="Uploaded file to FTP" />
<DmPhase label="Retrieve file from server" />
<DmPhase label="Process the data" />
<DmPhase label="Store in internal storage" />
<DmPhase label="Send report" />
</DmProcess>

<div class="dm-cards dm-cards--4 mt-8">
<DmInfoCard icon="i-mdi-format-list-numbered" title="Steps">
In a defined <b>order</b>.
</DmInfoCard>
<DmInfoCard icon="i-mdi-graph-outline" title="A graph">
Entities with relationships: nodes and edges.
</DmInfoCard>
<DmInfoCard icon="i-mdi-arrow-right-bold-outline" title="Direction" iconTone="navy">
Between the nodes.
</DmInfoCard>
<DmInfoCard icon="i-mdi-sync-off" title="Acyclic" iconTone="navy">
No revisiting nodes.
</DmInfoCard>
</div>

<DmBanner tone="violet" icon="i-mdi-eye-outline" class="mt-6">
It stays <b>high-level</b>: it describes the <i>what</i>, not the <i>how</i>.
</DmBanner>

---
layout: default
label: 1 · Orchestration
---

# Example DAG in Airflow with 5 <span class="dm-accent">tasks</span>

<div class="flex justify-center mt-10">
<img src="/img/example-dag-5-tasks-3.4.png" alt="Airflow 3.4 graph view of a five-task DAG, all tasks successful: make_choice fans out to create_report and send_most_recent_report, create_report fans out to foo and send_most_recent_report, and send_most_recent_report leads to signal_done" style="width: 100%; max-height: 300px; object-fit: contain; border-radius: 10px; box-shadow: 0 6px 24px rgba(8, 6, 53, 0.18)" />
</div>

---
layout: default
label: 1 · Orchestration
---

# Tasks come in all shapes and <span class="dm-accent">sizes</span>

<div class="dm-chips">
<div class="dm-chip"><div class="dm-chip-icon"><div class="i-mdi-chip dm-chip-glyph"></div></div>Train a model on a GPU</div>
<div class="dm-chip"><div class="dm-chip-icon"><div class="i-mdi-api dm-chip-glyph"></div></div>Query an API</div>
<div class="dm-chip"><div class="dm-chip-icon"><div class="i-mdi-lightning-bolt dm-chip-glyph"></div></div>Execute a Spark job</div>
<div class="dm-chip"><div class="dm-chip-icon"><div class="i-mdi-brain dm-chip-glyph"></div></div>Execute ML inference</div>
<div class="dm-chip"><div class="dm-chip-icon"><div class="i-mdi-table-edit dm-chip-glyph"></div></div>Load, clean and store a dataframe</div>
<div class="dm-chip"><div class="dm-chip-icon"><div class="i-mdi-cloud-upload-outline dm-chip-glyph"></div></div>Read from an API and store in a bucket</div>
<div class="dm-chip"><div class="dm-chip-icon"><div class="i-mdi-snowflake dm-chip-glyph"></div></div>Read from a bucket and store in Snowflake</div>
<div class="dm-chip"><div class="dm-chip-icon"><div class="i-mdi-file-pdf-box dm-chip-glyph"></div></div>Create a PDF</div>
<div class="dm-chip"><div class="dm-chip-icon"><div class="i-mdi-database-search-outline dm-chip-glyph"></div></div>Execute SQL on Snowflake</div>
<div class="dm-chip"><div class="dm-chip-icon"><div class="i-mdi-email-outline dm-chip-glyph"></div></div>Send an email</div>
<div class="dm-chip"><div class="dm-chip-icon"><div class="i-mdi-robot-outline dm-chip-glyph"></div></div>Call an LLM</div>
<div class="dm-chip"><div class="dm-chip-icon"><div class="i-mdi-docker dm-chip-glyph"></div></div>Run a Docker container</div>
<div class="dm-chip"><div class="dm-chip-icon"><div class="i-mdi-table-merge-cells dm-chip-glyph"></div></div>Join 2 parquet tables and aggregate</div>
</div>

---
layout: section
---

# <span class="dm-accent">Architecture</span>

---
layout: default
label: 2 · Architecture
---

# Why Airflow <span class="dm-accent">3?</span>

<div class="dm-cards dm-cards--lg mt-6">
<DmInfoCard icon="i-mdi-lan-disconnect" title="Decoupled architecture">
The Task SDK means workers no longer need full DAG file access.
</DmInfoCard>
<DmInfoCard icon="i-mdi-rocket-launch-outline" title="Performance boost">
Removes "parsing loop" bottlenecks for near-instant task startup.
</DmInfoCard>
<DmInfoCard icon="i-mdi-arrow-expand-all" title="Massive scalability">
Designed for millions of daily tasks with a lighter footprint.
</DmInfoCard>
<DmInfoCard icon="i-mdi-database-outline" title="Data-first design" iconTone="navy">
First-class support for Data Assets and event-driven scheduling.
</DmInfoCard>
<DmInfoCard icon="i-mdi-monitor-dashboard" title="Enhanced DevEx" iconTone="navy">
A modernized UI and improved local development experience.
</DmInfoCard>
</div>

---
layout: default
label: 2 · Architecture
---

# Airflow 2 vs. Airflow <span class="dm-accent">3</span>

<DmColumns class="mt-4" :gap="16">
<DmColumn header="Airflow 2" tone="navy">

<svg class="dm-arch" viewBox="0 0 460 280" width="400" height="244" style="font-family: inherit" role="img" aria-label="Airflow 2 architecture: the scheduler with its executor, the web server, the DAG processor, the triggerer and the workers all have direct access to the metadata database">
  <defs><marker id="a2c" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="#fc6b51"/></marker><marker id="a2v" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="#543edc"/></marker></defs>
  <rect x="8" y="22" width="128" height="48" rx="9" fill="#e9edff" stroke="#cacdf9" stroke-width="1.5"/>
  <text x="72.0" y="44.0" text-anchor="middle" fill="#080635" style="font-size: 14px; font-weight: 700">Scheduler</text><text x="72.0" y="60.0" text-anchor="middle" fill="#080635" style="font-size: 11.5px; opacity: .85">with executor</text>
  <rect x="8" y="92" width="128" height="44" rx="9" fill="#e9edff" stroke="#cacdf9" stroke-width="1.5"/>
  <text x="72.0" y="119.0" text-anchor="middle" fill="#080635" style="font-size: 14px; font-weight: 700">Web server</text>
  <rect x="8" y="160" width="128" height="44" rx="9" fill="#e9edff" stroke="#cacdf9" stroke-width="1.5"/>
  <text x="72.0" y="187.0" text-anchor="middle" fill="#080635" style="font-size: 14px; font-weight: 700">DAG processor</text>
  <rect x="324" y="22" width="128" height="44" rx="9" fill="#e9edff" stroke="#cacdf9" stroke-width="1.5"/>
  <text x="388.0" y="49.0" text-anchor="middle" fill="#080635" style="font-size: 14px; font-weight: 700">Triggerer</text>
  <rect x="324" y="92" width="128" height="44" rx="9" fill="#e9edff" stroke="#cacdf9" stroke-width="1.5"/>
  <text x="388.0" y="119.0" text-anchor="middle" fill="#080635" style="font-size: 14px; font-weight: 700">Workers</text>
  <path d="M196 102 v44 a34 12 0 0 0 68 0 v-44" fill="#080635"/>
  <ellipse cx="230" cy="102" rx="34" ry="12" fill="#36288f" stroke="#fff" stroke-width="1.5"/>
  <text x="230" y="130" text-anchor="middle" fill="#fff" style="font-size: 12px; font-weight: 700">Metadata</text>
  <text x="230" y="144" text-anchor="middle" fill="#fff" style="font-size: 12px; font-weight: 700">database</text>
  <line x1="136" y1="52" x2="190" y2="100" style="stroke-width: 2.5px" stroke="#fc6b51" marker-end="url(#a2c)"/>
  <line x1="136" y1="114" x2="190" y2="128" style="stroke-width: 2.5px" stroke="#fc6b51" marker-end="url(#a2c)"/>
  <line x1="136" y1="182" x2="192" y2="150" style="stroke-width: 2.5px" stroke="#fc6b51" marker-end="url(#a2c)"/>
  <line x1="324" y1="44" x2="270" y2="100" style="stroke-width: 2.5px" stroke="#fc6b51" marker-end="url(#a2c)"/>
  <line x1="324" y1="114" x2="270" y2="128" style="stroke-width: 2.5px" stroke="#fc6b51" marker-end="url(#a2c)"/>
  <text x="230" y="254" text-anchor="middle" fill="#080635" style="font-size: 14px; font-weight: 700">Every component talks to the database directly</text>
</svg>

</DmColumn>
<DmColumn header="Airflow 3" tone="violet" divider>

<svg class="dm-arch" viewBox="0 0 460 280" width="400" height="244" style="font-family: inherit" role="img" aria-label="Airflow 3 architecture: the scheduler talks to the metadata database directly. The DAG processor and the triggerer reach it through their own in-process API server. Workers reach it only through the API server, using the Task SDK. User code never touches the database directly.">
  <defs><marker id="a3c" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="#fc6b51"/></marker><marker id="a3v" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="#543edc"/></marker></defs>
  <rect x="8" y="22" width="128" height="48" rx="9" fill="#e9edff" stroke="#cacdf9" stroke-width="1.5"/>
  <text x="72.0" y="44.0" text-anchor="middle" fill="#080635" style="font-size: 14px; font-weight: 700">Scheduler</text><text x="72.0" y="60.0" text-anchor="middle" fill="#080635" style="font-size: 11.5px; opacity: .85">with executor</text>
  <rect x="8" y="92" width="128" height="44" rx="9" fill="#e9edff" stroke="#cacdf9" stroke-width="1.5"/>
  <text x="72.0" y="110.0" text-anchor="middle" fill="#080635" style="font-size: 14px; font-weight: 700">DAG processor</text><text x="72.0" y="126.0" text-anchor="middle" fill="#543edc" style="font-size: 10.5px; font-weight: 700">+ in-process API server</text>
  <path d="M196 32 v44 a34 12 0 0 0 68 0 v-44" fill="#080635"/>
  <ellipse cx="230" cy="32" rx="34" ry="12" fill="#36288f" stroke="#fff" stroke-width="1.5"/>
  <text x="230" y="60" text-anchor="middle" fill="#fff" style="font-size: 12px; font-weight: 700">Metadata</text>
  <text x="230" y="74" text-anchor="middle" fill="#fff" style="font-size: 12px; font-weight: 700">database</text>
  <rect x="170" y="166" width="120" height="44" rx="9" fill="#543edc" stroke="#543edc" stroke-width="1.5"/>
  <text x="230.0" y="186.0" text-anchor="middle" fill="#fff" style="font-size: 14px; font-weight: 700">API server</text><text x="230.0" y="202.0" text-anchor="middle" fill="#fff" style="font-size: 11.5px; opacity: .85">also serves the UI</text>
  <rect x="324" y="100" width="128" height="44" rx="9" fill="#e9edff" stroke="#cacdf9" stroke-width="1.5"/>
  <text x="388.0" y="118.0" text-anchor="middle" fill="#080635" style="font-size: 14px; font-weight: 700">Triggerer</text><text x="388.0" y="134.0" text-anchor="middle" fill="#543edc" style="font-size: 10.5px; font-weight: 700">+ in-process API server</text>
  <rect x="324" y="166" width="128" height="44" rx="9" fill="#e9edff" stroke="#cacdf9" stroke-width="1.5"/>
  <text x="388.0" y="193.0" text-anchor="middle" fill="#080635" style="font-size: 14px; font-weight: 700">Workers</text>
  <line x1="136" y1="48" x2="190" y2="52" style="stroke-width: 2.5px" stroke="#fc6b51" marker-end="url(#a3c)"/>
  <line x1="136" y1="114" x2="192" y2="84" style="stroke-width: 2.5px" stroke="#fc6b51" marker-end="url(#a3c)"/>
  <line x1="230" y1="166" x2="230" y2="102" style="stroke-width: 2.5px" stroke="#fc6b51" marker-end="url(#a3c)"/>
  <line x1="324" y1="188" x2="292" y2="188" style="stroke-width: 2.5px" stroke="#543edc" marker-end="url(#a3v)"/>
  <line x1="330" y1="100" x2="270" y2="68" style="stroke-width: 2.5px" stroke="#fc6b51" marker-end="url(#a3c)"/>
  <text x="230" y="254" text-anchor="middle" fill="#080635" style="font-size: 14px; font-weight: 700">User code reaches the database</text>
  <text x="230" y="272" text-anchor="middle" fill="#080635" style="font-size: 14px; font-weight: 700">only through an API server</text>
  <text x="392" y="226" text-anchor="middle" fill="#543edc" style="font-size: 11.5px; font-weight: 700">via the Task SDK</text>
</svg>

</DmColumn>
</DmColumns>

<DmBanner tone="violet" icon="i-mdi-shield-lock-outline" class="mt-3">
In Airflow 3, user-defined code no longer has direct access to the metadata database: everything goes through the API server / Task SDK.
</DmBanner>

---
layout: default
label: 2 · Architecture
---

# The components you actually <span class="dm-accent">deploy</span>

<div class="dm-grid-4 mt-4">
<DmInfoCard icon="i-mdi-monitor-dashboard" title="API server">
Serves the UI and the REST API. The <i>webserver</i> in Airflow 2.
</DmInfoCard>
<DmInfoCard icon="i-mdi-file-code-outline" title="DAG processor">
Parses your DAG files. Required and standalone in Airflow 3.
</DmInfoCard>
<DmInfoCard icon="i-mdi-calendar-clock" title="Scheduler">
Decides which tasks may run and hands them to the executor.
</DmInfoCard>
<DmInfoCard icon="i-mdi-database-outline" title="Metadata DB" iconTone="navy">
Task states, runs, connections, configuration.
</DmInfoCard>
<DmInfoCard icon="i-mdi-sitemap-outline" title="Executor">
Starts the work: Local, Celery, Kubernetes, Edge.
</DmInfoCard>
<DmInfoCard icon="i-mdi-cogs" title="Workers">
Run the tasks, possibly on other machines.
</DmInfoCard>
<DmInfoCard icon="i-mdi-timer-sand" title="Triggerer">
Optional. Waits for deferred tasks in one async loop (section 9).
</DmInfoCard>
<DmInfoCard icon="i-mdi-source-branch" title="DAG bundle" iconTone="navy">
Where your DAG files live: a folder here, often a git repo.
</DmInfoCard>
</div>

<DmBanner tone="authentic" icon="i-mdi-alert-outline" class="mt-5">
Keep the DAG processor cheap. It re-parses every DAG file on a loop, so anything expensive at the top level of your file is paid over and over (see exercise 1).
</DmBanner>

<!--
Scheduler: process running on a server, delegates tasks to workers, shouldn't do any processing
work (though it technically can), needs to cycle through DAGs so shouldn't be "distracted".
Executor: defines the system that starts workers (celery, kubernetes, local). Local runs
sequentially, best for testing. Communication between scheduler and worker happens through a
messaging queue (e.g. Redis).
Worker: also a process, can run on different machines (like EC2 instances).
Metadata: used by the scheduler. Were tasks successful, how long did they run, should other
tasks run given this info, etc.
-->

---
layout: default
label: 2 · Architecture
---

# Which of those you actually <span class="dm-accent">touch</span>

<div class="dm-cards dm-cards--lg mt-6">
<DmInfoCard icon="i-mdi-file-edit-outline" title="Authoring">
Write Python files into the <b>DAG bundle</b>: for us, a folder; in production usually a git repository the DAG processor syncs.
</DmInfoCard>
<DmInfoCard icon="i-mdi-monitor-dashboard" title="Operating">
The <b>UI</b>, served by the API server and backed by the metadata database. Trigger, inspect, clear, backfill.
</DmInfoCard>
<DmInfoCard icon="i-mdi-server-outline" title="Rarely" iconTone="navy">
Scheduler, executor and workers are infrastructure. The CLI and scheduler logs are for when something is genuinely wrong.
</DmInfoCard>
</div>

<DmBanner tone="violet" icon="i-mdi-source-branch" class="mt-6">
Airflow 3 tracks the <b>version</b> of the DAG each run used. A run finishes against the code it started with, even if you deploy mid-run, and the UI shows you which version that was.
</DmBanner>

---
layout: section
---

# The web <span class="dm-accent">UI</span>

---
layout: default
label: 3 · The web UI
---

# Web UI: DAGs <span class="dm-accent">view</span>

<div class="flex justify-center mt-4">
<img src="/img/webui-dags-3.4.png" alt="Airflow 3.4 DAGs list view: one card per DAG with its tags, schedule, latest and next run, run and task state counts and a bar chart of recent run durations" style="width: auto; height: auto; max-width: 100%; max-height: 340px; border-radius: 10px; box-shadow: 0 6px 24px rgba(8, 6, 53, 0.18)" />
</div>

<!--
Important columns:
Owner: assigns owners to DAGs so only they can see and control them; "airflow" as owner
preserves a "see-all" view.
Runs (in order): how many successful DAG runs, how many running right now, how many failures?
Recent Tasks: specific to task runs, also shows different states (skipped, retries, queued,
failed, etc.).
-->

---
layout: default
label: 3 · The web UI
---

# Web UI: grid <span class="dm-accent">view</span>

<div class="flex justify-center mt-4">
<img src="/img/webui-grid-3.4.png" alt="Airflow 3.4 DAG page for exercise 7: the grid on the left shows each task's state per run, with skipped tasks in pink and the retried runs as taller bars" style="height: 370px; object-fit: contain; border-radius: 10px; box-shadow: 0 6px 24px rgba(8, 6, 53, 0.18)" />
</div>

---
layout: default
label: 3 · The web UI
---

# Web UI: graph <span class="dm-accent">view</span>

<div class="flex justify-center mt-4">
<img src="/img/webui-graph-3.4.png" alt="Airflow 3.4 graph view of a finished run: each task is a node coloured by its state, with arrows for the dependencies" style="width: auto; height: auto; max-width: 100%; max-height: 320px; border-radius: 10px; box-shadow: 0 6px 24px rgba(8, 6, 53, 0.18)" />
</div>

<p class="mt-4 text-center text-lg">Great in development, because a picture says more than a thousand words (of Python 🐍).</p>

---
layout: default
label: 3 · The web UI
---

# Web UI: Gantt <span class="dm-accent">chart</span>

<div class="flex justify-center mt-4">
<img src="/img/webui-gantt-3.4.png" alt="Airflow 3.4 Gantt chart of one run: a bar per task showing when it was queued and when it ran, with the two parallel tasks overlapping" style="width: auto; height: auto; max-width: 100%; max-height: 320px; border-radius: 10px; box-shadow: 0 6px 24px rgba(8, 6, 53, 0.18)" />
</div>

<div class="mt-4">

Good for observing the duration of a specific task run, and parallelism within a DAG (the amount of parallelism is configurable). Less ideal for task dependencies: use the Graph tab for that.

</div>

---
layout: default
label: 3 · The web UI
---

# Web UI: calendar <span class="dm-accent">view</span>

<div class="flex justify-center mt-4">
<img src="/img/webui-calendar-3.4.png" alt="Airflow 3.4 calendar view for November 2026: one green square per successful daily run" style="width: auto; height: auto; max-width: 100%; max-height: 300px; border-radius: 10px; box-shadow: 0 6px 24px rgba(8, 6, 53, 0.18)" />
</div>

---
layout: default
label: 3 · The web UI
---

# Web UI: code <span class="dm-accent">view</span>

<div class="mt-4">

A read-only view on the code behind the workflow. In Airflow 3 it also shows the **exact version each run used**, since a run completes against the code it started with.

</div>

<div class="flex justify-center mt-4">
<img src="/img/webui-code-3.4.png" alt="Airflow 3.4 code view: the Python source of the DAG with a selector for the DAG version" style="width: auto; height: auto; max-width: 100%; max-height: 300px; border-radius: 10px; box-shadow: 0 6px 24px rgba(8, 6, 53, 0.18)" />
</div>

<!--
Read-only view. "Has Airflow picked up my new changes?" It can take a few seconds (in this
course's setup ~10s, refresh_interval) before the DAG processor has re-parsed the file. If a
change doesn't show up, check `docker compose logs -f airflow-dag-processor` for import errors.
-->

---
layout: statement
---

# Exercise 0

<div class="ex-grid ex-grid--single">
<div class="ex-item">
<p class="ex-name">0 · hello airflow</p>
<p class="ex-desc">Intro to the Airflow UI and running your first DAG</p>
<p class="exercise-path"><code>0_hello_airflow</code></p>
</div>
</div>

<!--
DEBUG ISSUES: you might have to strip the `next` parameter from your forwarder URL, e.g.
https://.../api/v2/auth/login?next=https%3A%2F%2F...
-->

---
layout: section
---

# Building a <span class="dm-accent">DAG</span>

---
layout: default
label: 4 · Building a DAG
---

# The anatomy of a DAG: schedule, tasks, <span class="dm-accent">operators</span>

<DmColumns class="mt-4" :gap="20">
<DmColumn tone="plain" class="col-w2">

<div class="dm-cards dm-cards--2">
<DmInfoCard icon="i-mdi-calendar-clock" title="Schedule and id">
Each DAG has a schedule and a unique <code>dag_id</code>.
</DmInfoCard>
<DmInfoCard icon="i-mdi-checkbox-marked-outline" title="At least one task">
Each DAG has at least one task.
</DmInfoCard>
<DmInfoCard icon="i-mdi-identifier" title="Unique task_id" iconTone="navy">
Each task belongs to a DAG and has a unique <code>task_id</code>.
</DmInfoCard>
<DmInfoCard icon="i-mdi-cog-outline" title="Task = operator" iconTone="navy">
Each task is an instance of an operator.
</DmInfoCard>
<DmInfoCard icon="i-mdi-source-merge" title="Trigger rule">
Tasks run only when all upstream tasks succeeded by default, but this is configurable via <code>trigger_rule</code> (e.g. <code>trigger_rule="one_failed"</code>).
</DmInfoCard>
<DmInfoCard icon="i-mdi-toolbox-outline" title="Many operators">
<code>BashOperator</code>, <code>PythonOperator</code>, <code>KubernetesPodOperator</code>, <code>SSHOperator</code>, … and you can make your own.
</DmInfoCard>
</div>

</DmColumn>
<DmColumn tone="plain" divider class="col-w1">

```python
with DAG(dag_id="example", ...):
    BashOperator(
        task_id="example",
        bash_command="date",
        trigger_rule="all_success",
    )
```

</DmColumn>
</DmColumns>

---
layout: default
label: 4 · Building a DAG
---

# A workflow is defined by the DAG class and its <span class="dm-accent">operators</span>

```python
with DAG(
    dag_id="reporting",
    schedule="@daily",
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
    default_args={"retries": 1},  # passed to every operator, overridable per task
) as dag:
    retrieve = PythonOperator(task_id="retrieve", python_callable=retrieve_file)
    process = PythonOperator(task_id="process", python_callable=process_data)
    store = PythonOperator(task_id="store", python_callable=store_data)

    retrieve >> process >> store
```

<DmBanner tone="authentic" icon="i-mdi-lightbulb-on-outline" class="mt-5">
Each <code>dag_id</code> and <code>task_id</code> must be unique so you can reference them (e.g. from an <code>ExternalTaskSensor</code>). Don't repeat strings all over the place: imagine fixing a typo. IDEs can autorename objects, but not standalone strings.
</DmBanner>

---
layout: default
label: 4 · Building a DAG
---

# The Python Operator executes a Python callable on a <span class="dm-accent">worker</span>

<DmColumns class="mt-3" :gap="20">
<DmColumn tone="plain" class="col-w2">

```python
import pendulum
from airflow.sdk import DAG
from airflow.providers.standard.operators.python import PythonOperator

def say_hello():
    print("Hello Airflow")
    return "this goes to xcom"

with DAG(
    dag_id="hello_airflow",
    schedule="@daily",
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
) as dag:
    task = PythonOperator(
        task_id="hello_world",
        python_callable=say_hello,
    )
```

</DmColumn>
<DmColumn tone="plain" divider class="col-w1">

<DmInfoCard icon="i-mdi-package-variant-closed" title="airflow.sdk">
The Airflow 3 public interface, the Task SDK. It is what workers get, and it is where <code>DAG</code>, <code>task</code>, <code>chain</code>, <code>Asset</code> and friends now live.
</DmInfoCard>

</DmColumn>
</DmColumns>
---
layout: default
label: 4 · Building a DAG
---

<h1 class="tf-title">Two ways to write the same task: pick one, stay <span class="dm-accent">consistent</span></h1>

<DmColumns class="mt-1 code-compare" :gap="16">
<DmColumn header="Classic: PythonOperator" tone="navy">

```python
def extract():
    return {"value": 42}

with DAG(dag_id="example") as dag:
    task = PythonOperator(
        task_id="extract",
        python_callable=extract,
    )
```

</DmColumn>
<DmColumn header="TaskFlow API" tone="violet" divider>

```python
from airflow.sdk import dag, task

@dag(dag_id="example")
def example():
    @task
    def extract():
        return {"value": 42}

    extract()

example()
```

</DmColumn>
</DmColumns>

<DmBanner tone="authentic" icon="i-mdi-scale-balance" title="It is a trade-off, not a right answer" class="mt-1 tf-banner">
Mixing both in one repository is the only choice that is clearly wrong.
</DmBanner>

<div class="mt-1 tf-bullets">

- **For TaskFlow:** far less boilerplate; XComs are just return values and arguments; `.expand()` for dynamic mapping reads naturally; it is where Airflow 3's Task SDK is heading, and what the docs recommend
- **Against:** decorators are not beginner friendly; it looks unlike your other operators, so a mixed DAG reads inconsistently; the bare `extract()` on the last line suggests the scheduler runs your function, which is not what happens
- **Either way:** non-trivial Python belongs in a package you import, not in the DAG file

</div>

---
layout: default
label: 4 · Building a DAG
---

# For the record, the docs have a <span class="dm-accent">favourite</span>

<div class="flex justify-center mt-4">
<img src="/img/docs-taskflow-warning.png" alt="Screenshot of the Airflow documentation warning that the @task decorator is recommended over the classic PythonOperator" style="height: 300px; object-fit: contain" />
</div>

<p class="mt-4 text-lg">This course uses the classic operator in most exercises because it makes the machinery visible. Exercise 10 gives you both. Once you know what a decorator hides, choose deliberately for your own team.</p>

---
layout: statement
---

# Exercise 1

<div class="ex-grid ex-grid--single">
<div class="ex-item">
<p class="ex-name">1 · investing</p>
<p class="ex-desc">Top-level code cost: why heavy work at import time slows the DAG processor</p>
<p class="exercise-path"><code>1_investing</code></p>
</div>
</div>

---
layout: section
---

# <span class="dm-accent">Scheduling</span>

---
layout: default
label: 5 · Scheduling
---

# Five ways to tell Airflow <span class="dm-accent">when to run</span>

<div class="gb-grid-5 mt-4">
<DmInfoCard icon="i-mdi-tag-outline" title="Preset">
<code>None</code>, <code>@once</code>, <code>@hourly</code>, <code>@daily</code>, <code>@weekly</code>, <code>@monthly</code>, <code>@yearly</code>
</DmInfoCard>
<DmInfoCard icon="i-mdi-clock-outline" title="Cron syntax">
<code>*/5 1,2 * * *</code>
</DmInfoCard>
<DmInfoCard icon="i-mdi-timer-outline" title="Timedelta" iconTone="navy">
<code>datetime.timedelta(days=4)</code>
</DmInfoCard>
<DmInfoCard icon="i-mdi-calendar-range" title="Timetable" iconTone="navy">
A schedule object: the only way to get a <b>data interval</b>, or a fully custom calendar.
</DmInfoCard>
<DmInfoCard icon="i-mdi-database-outline" title="Asset">
Each time another process updates an Asset.
</DmInfoCard>
</div>

<p class="mt-5 mb-3"><b>Every preset is just cron in disguise</b>, which is why they align to the start of a calendar unit:</p>

<div class="gb-chips">
<div class="gb-chip"><span>@hourly</span><code>0 * * * *</code></div>
<div class="gb-chip"><span>@daily</span><code>0 0 * * *</code></div>
<div class="gb-chip"><span>@weekly</span><code>0 0 * * 0</code><i>Sunday 00:00</i></div>
<div class="gb-chip"><span>@monthly</span><code>0 0 1 * *</code></div>
<div class="gb-chip"><span>@yearly</span><code>0 0 1 1 *</code></div>
<div class="gb-chip gb-chip--none"><span>None / @once</span><i>no cron equivalent</i></div>
</div>

---
layout: default
label: 5 · Scheduling
---

# Airflow scheduling: <span class="dm-accent">cron</span> syntax

<div class="gb-cron mt-8">
<div class="gb-cron-field"><div class="gb-cron-star">*</div><div class="gb-cron-name">minute</div><div class="gb-cron-range">0 - 59</div><div class="gb-cron-mn">Mi</div></div>
<div class="gb-cron-field"><div class="gb-cron-star">*</div><div class="gb-cron-name">hour</div><div class="gb-cron-range">0 - 23</div><div class="gb-cron-mn">Ho</div></div>
<div class="gb-cron-field"><div class="gb-cron-star">*</div><div class="gb-cron-name">day of the month</div><div class="gb-cron-range">1 - 31</div><div class="gb-cron-mn">Da</div></div>
<div class="gb-cron-field"><div class="gb-cron-star">*</div><div class="gb-cron-name">month</div><div class="gb-cron-range">1 - 12</div><div class="gb-cron-mn">Mo</div></div>
<div class="gb-cron-field"><div class="gb-cron-star">*</div><div class="gb-cron-name">day of the week</div><div class="gb-cron-range">0 - 6 (0: Su, 6: Sa)</div><div class="gb-cron-mn">We</div></div>
</div>

<p class="mt-3 text-center">Mnemonic: <b>Mi Ho Da Mo We</b>.</p>

<div class="gb-grid-2 mt-6">
<div class="gb-ex"><code>*/5 1,2,3 * * *</code><span>every 5th minute of the 1st, 2nd and 3rd hour</span></div>
<div class="gb-ex"><code>*/5 1-3 * * *</code><span>same as above</span></div>
<div class="gb-ex"><code>*/30 * * * 0</code><span>every half hour on Sunday</span></div>
<div class="gb-ex"><code>0 8 * * 1-5</code><span>08h00, Monday through Friday</span></div>
</div>

<p class="text-lg" style="margin-top: 24px">Use tools like <a href="https://crontab.guru">crontab.guru</a> to verify the expression matches your intent.</p>

<!--
The 6th field (if present) refers to seconds. If you need second-level triggers you probably want
a different tool/framework: that's near-real-time event processing (Kafka/Flink/Spark Streaming).
A cron job can't run "every 5 days" → use datetime.timedelta. Time has to be divisible by 5.
Timetables: complex, usually not needed. Used when you can't regularly run your DAG (e.g. at
sunrise, which changes every day); refer to docs, defined in Python code.
Assets: whenever an asset is updated by a producing task.
-->

---
layout: default
label: 5 · Scheduling
---

# In Airflow 3, a cron schedule fires <span class="dm-accent">at</span> the cron time

<div class="mt-3">

Give `schedule` a cron string or a preset and you get a **`CronTriggerTimetable`**: the run fires the moment the cron expression matches. There is no window: `data_interval_start`, `data_interval_end` and `logical_date` are all the same instant.

</div>

```python
with DAG(dag_id="birthday", schedule="0 0 3 8 *",     # Mi Ho Da Mo We → 00:00 on 3 August
         start_date=pendulum.datetime(1987, 8, 3, tz="Europe/Brussels")):
    ...
```

<div class="flex justify-center mt-3">
<svg viewBox="0 0 800 130" width="760" height="124" style="font-family: inherit" role="img" aria-label="Timeline with two runs. The run at 1987-08-03 00:00 has logical_date 1987-08-03 00:00 and ds 1987-08-03. The run at 1988-08-03 00:00 has logical_date 1988-08-03 00:00 and ds 1988-08-03. Each run is a single point in time, not a window.">
  <line x1="40" y1="46" x2="760" y2="46" stroke="#cacdf9" stroke-width="3"/>
  <circle cx="200" cy="50" r="11" fill="#543edc"/>
  <circle cx="600" cy="50" r="11" fill="#543edc"/>
  <text x="200" y="18" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 700">run fires at 1987-08-03 00:00</text>
  <text x="600" y="18" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 700">run fires at 1988-08-03 00:00</text>
  <text x="200" y="82" text-anchor="middle" fill="#36288f" style="font-size: 14px">logical_date = 1987-08-03 00:00</text>
  <text x="200" y="104" text-anchor="middle" fill="#36288f" style="font-size: 14px">&#123;&#123; ds &#125;&#125; = 1987-08-03</text>
  <text x="600" y="82" text-anchor="middle" fill="#36288f" style="font-size: 14px">logical_date = 1988-08-03 00:00</text>
  <text x="600" y="104" text-anchor="middle" fill="#36288f" style="font-size: 14px">&#123;&#123; ds &#125;&#125; = 1988-08-03</text>
  <text x="400" y="38" text-anchor="middle" fill="#543edc" style="font-size: 13px; font-style: italic">a year later, still only a point in time</text>
</svg>
</div>

<DmBanner tone="violet" icon="i-mdi-alert-decagram-outline" class="mt-3 gb-clear">
This changed in Airflow 3: <code>create_cron_data_intervals</code> now defaults to <code>False</code>. In Airflow 2 the same DAG fired a year <b>later</b>, at the end of an interval.
</DmBanner>

---
layout: default
label: 5 · Scheduling
---

# Presets align to the calendar unit, not to your <span class="dm-accent">start_date</span>

<div class="mt-3">

Say you want a birthday DAG for someone born on **1987-08-03**, and you reach for `@yearly`:

</div>

```python
with DAG(dag_id="birthday", schedule="@yearly",
         start_date=pendulum.datetime(1987, 8, 3, tz="Europe/Brussels")):
    ...
```

<div class="gb-vs mt-5">
<div class="gb-vs-card gb-vs-card--bad">
<div class="gb-vs-icon"><div class="i-mdi-close-circle" /></div>
<div class="gb-vs-main"><code class="gb-vs-sched">@yearly</code><div class="gb-vs-line">resolves to the cron <code>0 0 1 1 *</code></div></div>
<div class="gb-vs-fires">Fires on<br><b>1 January</b></div>
</div>
<div class="gb-vs-card gb-vs-card--good">
<div class="gb-vs-icon"><div class="i-mdi-check-circle" /></div>
<div class="gb-vs-main"><code class="gb-vs-sched">0 0 3 8 *</code><div class="gb-vs-line">resolves to the cron <code>0 0 3 8 *</code></div></div>
<div class="gb-vs-fires">Fires on<br><b>3 August</b></div>
</div>
</div>

<DmBanner tone="authentic" icon="i-mdi-alert-outline" class="mt-6 gb-clear">
A preset never looks at your <code>start_date</code>. It only decides when the DAG may <b>start</b> firing. Write the cron out when you need a specific day.
</DmBanner>

---
layout: default
label: 5 · Scheduling
---

# Summarising a period? Opt in to a data <span class="dm-accent">interval</span>

<div class="mt-4">

Fine for "send the birthday mail". Not enough for "sum yesterday's revenue": that needs a **window**. Pass a timetable explicitly: the run then fires at the **end** of its interval, with both edges templated.

</div>

```python
from airflow.sdk import CronDataIntervalTimetable

with DAG(dag_id="daily_revenue",
         schedule=CronDataIntervalTimetable("0 0 * * *", "Europe/Brussels"),
         start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels")):
    ...
```

<div class="flex justify-center mt-4">
<svg viewBox="0 0 760 140" width="720" height="133" style="font-family: inherit" role="img" aria-label="Timeline: the run for January 1 covers the interval from January 1 00:00 to January 2 00:00. Its logical_date and data_interval_start are January 1; it fires at January 2 00:00, which is its data_interval_end and run_after.">
  <text x="60" y="18" text-anchor="middle" fill="#080635" style="font-size: 13px">Jan 1, 00:00</text>
  <text x="380" y="18" text-anchor="middle" fill="#080635" style="font-size: 13px">Jan 2, 00:00</text>
  <text x="700" y="18" text-anchor="middle" fill="#080635" style="font-size: 13px">Jan 3, 00:00</text>
  <rect x="60" y="28" width="320" height="40" rx="8" fill="#543edc"/>
  <text x="220" y="53" text-anchor="middle" fill="#ffffff" style="font-size: 14px; font-weight: 700">data interval of the Jan 1 run</text>
  <rect x="380" y="28" width="320" height="40" rx="8" fill="#e9edff" stroke="#cacdf9"/>
  <text x="540" y="53" text-anchor="middle" fill="#36288f" style="font-size: 14px">data interval of the Jan 2 run</text>
  <line x1="60" y1="28" x2="60" y2="84" stroke="#080635" stroke-width="2"/>
  <line x1="380" y1="28" x2="380" y2="84" stroke="#fc6b51" stroke-width="3"/>
  <circle cx="380" cy="84" r="6" fill="#fc6b51"/>
  <text x="60" y="104" fill="#080635" style="font-size: 13px; font-weight: 700">logical_date = data_interval_start</text>
  <text x="60" y="122" fill="#080635" style="font-size: 13px">&#123;&#123; ds &#125;&#125; = 2026-01-01, the day summarised</text>
  <text x="396" y="104" fill="#fc6b51" style="font-size: 13px; font-weight: 700">the Jan 1 run fires here</text>
  <text x="396" y="122" fill="#080635" style="font-size: 13px">data_interval_end = run_after</text>
</svg>
</div>

---
layout: default
label: 5 · Scheduling
---

# Careful: intervals are not always the same <span class="dm-accent">length</span>

<DmColumns class="mt-4" :gap="24">
<DmColumn tone="plain">

<div class="gb-cal-title">January 2020</div>
<svg viewBox="0 0 408 230" width="408" height="230" style="font-family: inherit; display: block; margin: 0 auto" role="img" aria-label="January 2020 calendar, Monday to Sunday. Friday 2020-01-03 is followed by Monday 2020-01-06: with a business-day cron the weekend has no runs, so that interval is three days long.">
  <text x="36.0" y="22" text-anchor="middle" fill="#080635" style="font-size: 13px; font-weight: 700">Mon</text>
  <text x="92.0" y="22" text-anchor="middle" fill="#080635" style="font-size: 13px; font-weight: 700">Tue</text>
  <text x="148.0" y="22" text-anchor="middle" fill="#080635" style="font-size: 13px; font-weight: 700">Wed</text>
  <text x="204.0" y="22" text-anchor="middle" fill="#080635" style="font-size: 13px; font-weight: 700">Thu</text>
  <text x="260.0" y="22" text-anchor="middle" fill="#080635" style="font-size: 13px; font-weight: 700">Fri</text>
  <text x="316.0" y="22" text-anchor="middle" fill="#d9503a" style="font-size: 13px; font-weight: 700">Sat</text>
  <text x="372.0" y="22" text-anchor="middle" fill="#d9503a" style="font-size: 13px; font-weight: 700">Sun</text>
  <rect x="122" y="36" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="148.0" y="58.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">1</text>
  <rect x="178" y="36" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="204.0" y="58.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">2</text>
  <rect x="234" y="36" width="52" height="34" rx="6" fill="#543edc"/>
  <text x="260.0" y="58.0" text-anchor="middle" fill="#ffffff" style="font-size: 15px; font-weight: 700">3</text>
  <rect x="290" y="36" width="52" height="34" rx="6" fill="#ffe6e0"/>
  <text x="316.0" y="58.0" text-anchor="middle" fill="#d9503a" style="font-size: 15px; font-weight: 400">4</text>
  <rect x="346" y="36" width="52" height="34" rx="6" fill="#ffe6e0"/>
  <text x="372.0" y="58.0" text-anchor="middle" fill="#d9503a" style="font-size: 15px; font-weight: 400">5</text>
  <rect x="10" y="74" width="52" height="34" rx="6" fill="#fc6b51"/>
  <text x="36.0" y="96.0" text-anchor="middle" fill="#ffffff" style="font-size: 15px; font-weight: 700">6</text>
  <rect x="66" y="74" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="92.0" y="96.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">7</text>
  <rect x="122" y="74" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="148.0" y="96.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">8</text>
  <rect x="178" y="74" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="204.0" y="96.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">9</text>
  <rect x="234" y="74" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="260.0" y="96.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">10</text>
  <rect x="290" y="74" width="52" height="34" rx="6" fill="#ffe6e0"/>
  <text x="316.0" y="96.0" text-anchor="middle" fill="#d9503a" style="font-size: 15px; font-weight: 400">11</text>
  <rect x="346" y="74" width="52" height="34" rx="6" fill="#ffe6e0"/>
  <text x="372.0" y="96.0" text-anchor="middle" fill="#d9503a" style="font-size: 15px; font-weight: 400">12</text>
  <rect x="10" y="112" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="36.0" y="134.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">13</text>
  <rect x="66" y="112" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="92.0" y="134.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">14</text>
  <rect x="122" y="112" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="148.0" y="134.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">15</text>
  <rect x="178" y="112" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="204.0" y="134.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">16</text>
  <rect x="234" y="112" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="260.0" y="134.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">17</text>
  <rect x="290" y="112" width="52" height="34" rx="6" fill="#ffe6e0"/>
  <text x="316.0" y="134.0" text-anchor="middle" fill="#d9503a" style="font-size: 15px; font-weight: 400">18</text>
  <rect x="346" y="112" width="52" height="34" rx="6" fill="#ffe6e0"/>
  <text x="372.0" y="134.0" text-anchor="middle" fill="#d9503a" style="font-size: 15px; font-weight: 400">19</text>
  <rect x="10" y="150" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="36.0" y="172.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">20</text>
  <rect x="66" y="150" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="92.0" y="172.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">21</text>
  <rect x="122" y="150" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="148.0" y="172.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">22</text>
  <rect x="178" y="150" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="204.0" y="172.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">23</text>
  <rect x="234" y="150" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="260.0" y="172.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">24</text>
  <rect x="290" y="150" width="52" height="34" rx="6" fill="#ffe6e0"/>
  <text x="316.0" y="172.0" text-anchor="middle" fill="#d9503a" style="font-size: 15px; font-weight: 400">25</text>
  <rect x="346" y="150" width="52" height="34" rx="6" fill="#ffe6e0"/>
  <text x="372.0" y="172.0" text-anchor="middle" fill="#d9503a" style="font-size: 15px; font-weight: 400">26</text>
  <rect x="10" y="188" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="36.0" y="210.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">27</text>
  <rect x="66" y="188" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="92.0" y="210.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">28</text>
  <rect x="122" y="188" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="148.0" y="210.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">29</text>
  <rect x="178" y="188" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="204.0" y="210.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">30</text>
  <rect x="234" y="188" width="52" height="34" rx="6" fill="#e9edff"/>
  <text x="260.0" y="210.0" text-anchor="middle" fill="#080635" style="font-size: 15px; font-weight: 400">31</text>
</svg>
<div class="gb-cal-legend"><span class="gb-dot gb-dot--v"></span>Fri 3 <span class="gb-dot gb-dot--c"></span>Mon 6 <span class="gb-dot gb-dot--g"></span>weekend: no runs</div>

</DmColumn>
<DmColumn tone="plain" divider>

Give that timetable a business-day cron (`0 0 * * 1-5`) and the weekend disappears, so Friday's interval is **three days long**:

<table class="dm-table gb-table-nowrap" style="margin-top:10px">
<thead><tr><th><code>data_interval_start</code></th><th><code>data_interval_end</code></th><th>Span</th></tr></thead>
<tbody>
<tr><td>2020-01-02</td><td>2020-01-03</td><td>1 day</td></tr>
<tr><td>2020-01-03</td><td>2020-01-06</td><td><b>3 days</b></td></tr>
</tbody>
</table>

</DmColumn>
</DmColumns>

<DmBanner tone="authentic" icon="i-mdi-alert-outline" class="mt-5 gb-clear">
A query that assumes "one interval = one day" quietly triple-counts every Friday. Always bracket on <code>data_interval_start</code> / <code>data_interval_end</code> rather than on <code v-pre>{{ ds }}</code> plus one day.
</DmBanner>

<!--
Want to skip Saturday and Sunday entirely? Use BranchDayOfWeekOperator and check the day of week.
-->

---
layout: default
label: 5 · Scheduling
---

# Reading Airflow 2 DAGs: what <span class="dm-accent">changed</span>

<table class="dm-table dm-table--dense mt-4">
<thead><tr><th>Airflow 2</th><th>Airflow 3</th><th></th></tr></thead>
<tbody>
<tr><td><code>schedule_interval=</code></td><td><code>schedule=</code></td><td>renamed</td></tr>
<tr><td><code>execution_date</code></td><td><code>logical_date</code></td><td>removed from the context</td></tr>
<tr><td><code v-pre>{{ next_ds }}</code>, <code v-pre>{{ prev_ds }}</code>, <code v-pre>{{ tomorrow_ds }}</code>, …</td><td><code v-pre>{{ data_interval_end | ds }}</code></td><td>removed</td></tr>
<tr><td><code>logical_date</code> ≡ <code>data_interval_start</code></td><td><code>logical_date</code> ≡ <code>run_after</code></td><td><b>same name, new meaning</b></td></tr>
<tr><td>cron ⇒ data interval</td><td>cron ⇒ single point in time</td><td><code>create_cron_data_intervals=False</code></td></tr>
<tr><td><code>catchup=True</code> by default</td><td><code>catchup=False</code> by default</td><td>see the next slide</td></tr>
</tbody>
</table>

<DmBanner tone="authentic" icon="i-mdi-alert-outline" class="mt-6">
The fourth row is the dangerous one: old DAGs still import and run, but <code>logical_date</code> now means something else. Re-read every date-sensitive task when you migrate.
</DmBanner>

---
layout: default
label: 5 · Scheduling
---

# Catchup and <span class="dm-accent">backfills</span>

<DmColumns class="mt-4" :gap="16">
<DmColumn header="catchup=False: the Airflow 3 default" tone="violet">

Nothing older than now is scheduled. Deploy a DAG with a `start_date` two years back and you get **one** run, not seven hundred.

<svg viewBox="0 0 360 56" width="400" height="62" class="gb-svg-gap" style="font-family: inherit; display: block" role="img" aria-label="Timeline from start_date to now: all past periods are skipped, only the latest run is scheduled.">
  <line x1="10" y1="22" x2="350" y2="22" stroke="#cacdf9" stroke-width="2"/>
  <circle cx="20" cy="22" r="7" fill="#cacdf9"/><circle cx="48" cy="22" r="7" fill="#cacdf9"/><circle cx="76" cy="22" r="7" fill="#cacdf9"/><circle cx="104" cy="22" r="7" fill="#cacdf9"/><circle cx="132" cy="22" r="7" fill="#cacdf9"/><circle cx="160" cy="22" r="7" fill="#cacdf9"/><circle cx="188" cy="22" r="7" fill="#cacdf9"/><circle cx="216" cy="22" r="7" fill="#cacdf9"/><circle cx="244" cy="22" r="7" fill="#cacdf9"/><circle cx="272" cy="22" r="7" fill="#cacdf9"/><circle cx="300" cy="22" r="7" fill="#cacdf9"/><circle cx="328" cy="22" r="7" fill="#cacdf9"/>
  <circle cx="328" cy="22" r="9" fill="#543edc"/>
  <text x="2" y="50" fill="#080635" style="font-size: 12.5px">start_date</text>
  <text x="358" y="50" text-anchor="end" fill="#543edc" style="font-size: 12.5px; font-weight: 700">now: 1 run</text>
</svg>

- What you want while developing
- Backfill deliberately, when you mean to

</DmColumn>
<DmColumn header="catchup=True: opt in" tone="navy" divider>

On deploy, Airflow schedules **every** missed period between `start_date` and now.

<svg viewBox="0 0 360 56" width="400" height="62" class="gb-svg-gap" style="font-family: inherit; display: block" role="img" aria-label="Timeline from start_date to now: every period gets a run.">
  <line x1="10" y1="22" x2="350" y2="22" stroke="#cacdf9" stroke-width="2"/>
  <circle cx="20" cy="22" r="7" fill="#080635"/><circle cx="48" cy="22" r="7" fill="#080635"/><circle cx="76" cy="22" r="7" fill="#080635"/><circle cx="104" cy="22" r="7" fill="#080635"/><circle cx="132" cy="22" r="7" fill="#080635"/><circle cx="160" cy="22" r="7" fill="#080635"/><circle cx="188" cy="22" r="7" fill="#080635"/><circle cx="216" cy="22" r="7" fill="#080635"/><circle cx="244" cy="22" r="7" fill="#080635"/><circle cx="272" cy="22" r="7" fill="#080635"/><circle cx="300" cy="22" r="7" fill="#080635"/><circle cx="328" cy="22" r="7" fill="#080635"/>
  <text x="2" y="50" fill="#080635" style="font-size: 12.5px">start_date</text>
  <text x="358" y="50" text-anchor="end" fill="#080635" style="font-size: 12.5px; font-weight: 700">now: a run per period</text>
</svg>

- Only safe if your DAG is genuinely idempotent
- Watch `max_active_runs`, or you flood your warehouse

</DmColumn>
</DmColumns>

<DmBanner tone="violet" icon="i-mdi-alert-decagram-outline" class="mt-3">
Reversed in Airflow 3: <code>catchup_by_default</code> is now <code>False</code>. Airflow 2 caught up unless you told it not to: a classic first-deploy surprise.
</DmBanner>

<DmBanner tone="authentic" icon="i-mdi-clock-alert-outline" class="mt-2 gb-clear">
A backfilled run carries the <b>logical date of the period it stands for</b>, not today. Code that calls <code>datetime.now()</code> quietly produces today's answer for last year's data.
</DmBanner>

<!--
The exercises use catchup=True on a short window with a fixed start_date AND end_date in the past
(e.g. 2026-01-01 to 2026-01-07). That is not a "dynamic start date" (start_date=now() - 7 days, which
moves on every parse and is advised against): a fixed window never moves, so it always backfills
the same handful of runs, whenever the course is given.
-->

---
layout: default
label: 5 · Scheduling
---

# Idempotent: run it twice, get the same <span class="dm-accent">result</span>

<DmColumns class="mt-4" :gap="16">
<DmColumn header="Not idempotent" tone="navy">

```python
def load_sales():
    day = date.today()
    rows = fetch_sales(day)
    db.insert("sales", rows)
```

A rerun **duplicates** rows. A backfill of last month loads **today's** sales, labelled as last month.

</DmColumn>
<DmColumn header="Idempotent" tone="violet" divider>

```python
def load_sales(data_interval_start):
    day = data_interval_start.date()
    rows = fetch_sales(day)
    db.delete("sales", day=day)
    db.insert("sales", rows)
```

The **run** decides which day it is about, and it **replaces** that day instead of appending.

</DmColumn>
</DmColumns>

<DmBanner tone="violet" icon="i-mdi-refresh" class="mt-4">
Catchup, backfills, retries and clearing a task all rerun work. They are only safe when every run is idempotent.
</DmBanner>

<!--
Two ingredients: (1) derive "which data" from the run (logical date / data interval), never from
the wall clock; (2) write so that a second run overwrites instead of adding: delete-then-insert,
MERGE/upsert, or overwrite a partition/file per day. data_interval_start here assumes the
CronDataIntervalTimetable from the "opt in to a data interval" slide. Exercise 5 (saturday) is
exactly bug (1); exercise 11 appends on every run, a nice discussion point for (2).
-->

---
layout: default
label: 5 · Scheduling
---

# Assets: let the <span class="dm-accent">data</span> trigger the next DAG

<DmColumns class="mt-4" :gap="16">
<DmColumn header="Producer: declares an outlet" tone="navy">

```python
from airflow.sdk import Asset

sales = Asset("s3://warehouse/sales")

with DAG(dag_id="ingest", schedule="@daily"):
    PythonOperator(
        task_id="load_sales",
        python_callable=load,
        outlets=[sales],
    )
```

</DmColumn>
<DmColumn header="Consumer: schedules on it" tone="violet" divider>

```python
with DAG(dag_id="reporting", schedule=[sales]):
    PythonOperator(
        task_id="report",
        python_callable=build_report,
    )
```

Runs when `load_sales` **succeeds**, once per update. No cron, no aligned start dates, no sensor holding a slot.

</DmColumn>
</DmColumns>

<DmBanner tone="violet" icon="i-mdi-graph-outline" class="mt-4">
Airflow 3 renamed Datasets to <b>Assets</b> and added an <code>@asset</code> decorator plus an Assets view in the UI. An <code>AssetWatcher</code> can trigger on an external message queue: event-driven, with no sensor at all.
</DmBanner>

<!--
Changed in Airflow 3.4: a DAG scheduled on a single asset (or on assets combined with OR) now gets
one run per asset event. Before 3.4, events that arrived while the consumer was waiting were folded
into a single run. So if the producer backfills ten days, the consumer now runs ten times too.
schedule=[a, b] and AND-expressions still wait for all assets and batch their events. Want the old
behaviour? Set batch_asset_events=True on the timetable, or [scheduler] batch_asset_events.
Exercise 3 shows this: trigger the processing DAG a few times and count the reporting runs.
-->

---
layout: statement
---

# Exercises 2 & 3

<div class="ex-grid">
<div class="ex-item">
<p class="ex-name">2 · birthday</p>
<p class="ex-desc">Scheduling basics: presets vs. cron, aligning <code>start_date</code>, <code>catchup=False</code></p>
<p class="exercise-path"><code>2_birthday</code></p>
</div>
<div class="ex-item">
<p class="ex-name">3 · reporting_asset_dependence</p>
<p class="ex-desc">Event-driven scheduling: a DAG that runs whenever an Asset is updated</p>
<p class="exercise-path"><code>3_reporting_asset_dependence</code></p>
</div>
</div>

<!--
Stretch for fast finishers: 3b_reporting_asset_decorator rebuilds exercise 3 with the @asset
decorator (one function per asset, no DAG or outlets written by hand).
-->

---
layout: section
---

# DAG design <span class="dm-accent">patterns</span>

---
layout: default
label: 6 · DAG design patterns
---

# Task chaining <span class="dm-accent">shorthands</span>

<div class="dm-pattern-grid mt-3">
<div class="dm-pattern">
<div class="dm-pattern-title">Simple chain</div>

```python
a >> b >> c
```

```mermaid {scale: 0.6}
flowchart LR
  a --> b --> c
```

</div>
<div class="dm-pattern">
<div class="dm-pattern-title">Fan-out / fan-in</div>

```python
a >> [b, c] >> d
```

```mermaid {scale: 0.6}
flowchart LR
  a --> b --> d
  a --> c --> d
```

</div>
<div class="dm-pattern">
<div class="dm-pattern-title">cross_downstream: every task feeds every task</div>

```python
cross_downstream([a, b], [c, d, e])
```

```mermaid {scale: 0.6}
flowchart TB
  a --> c
  a --> d
  a --> e
  b --> c
  b --> d
  b --> e
```

</div>
<div class="dm-pattern">
<div class="dm-pattern-title">chain: lists joined pairwise, the one thing >> cannot do</div>

```python
chain(a, [b, c], [d, e], f)
```

```mermaid {scale: 0.6}
flowchart LR
  a --> b --> d --> f
  a --> c --> e --> f
```

</div>
</div>

<p class="mt-2 text-sm opacity-80"><code>chain</code> and <code>cross_downstream</code> come from <code>airflow.sdk</code>.</p>

<!--
Note: it's not possible to chain two or more lists of tasks directly; use the chain() function.
Cross-downstream is useful when ingesting tables and waiting for them to be available before
processing further; also possible to replicate using an EmptyOperator in the middle.
-->

---
layout: default
label: 6 · DAG design patterns
---

# Task groups hide <span class="dm-accent">complexity</span>

<DmColumns class="mt-4" :gap="16">
<DmColumn tone="plain" class="col-w1">

```python
from airflow.sdk import TaskGroup

indices = range(1, 6)
with dag:
    start, middle, end = (
        EmptyOperator(task_id=s)
        for s in ("start", "middle", "end")
    )
    with TaskGroup(group_id="group1") as group1:
        [EmptyOperator(task_id=f"section-1-task-{n}")
         for n in indices]
    with TaskGroup(group_id="group2") as group2:
        [EmptyOperator(task_id=f"section-2-task-{n}")
         for n in indices]

    start >> group1 >> middle >> group2 >> end
```

</DmColumn>
<DmColumn tone="plain" divider class="col-w1">

<img src="/img/taskgroups-expanded-3.4.png" alt="Graph view of the same DAG with both task groups expanded into five parallel tasks each" style="width: auto; height: auto; max-width: 100%; max-height: 235px; display: block; border-radius: 10px; box-shadow: 0 6px 24px rgba(8, 6, 53, 0.18)" />

<img src="/img/taskgroups-collapsed-3.4.png" alt="The same graph with the task groups collapsed into single nodes" style="width: auto; height: auto; max-width: 100%; max-height: 62px; display: block; margin-top: 10px; border-radius: 10px; box-shadow: 0 6px 24px rgba(8, 6, 53, 0.18)" />

<p class="mt-1 text-sm opacity-80">Collapsed in the graph view, expandable on click. The DAG behaves identically.</p>

</DmColumn>
</DmColumns>

<!--
Many similar tasks happening in parallel (e.g. scraping several websites) creates a lot of
repetition: abstract it into TaskGroups. Appears as a single task in Graph View, expandable by
clicking. Doesn't change functionality. E.g. first group is "ingress tables", second could be
"egress tables".
-->

---
layout: default
label: 6 · DAG design patterns
---

# When the list is only known at <span class="dm-accent">run time</span>

<DmColumns class="mt-4" :gap="16">
<DmColumn header="A for-loop is resolved at parse time" tone="navy">

```python
for table in ["sales", "users"]:
    PythonOperator(
        task_id=f"ingest_{table}",
        python_callable=ingest,
        op_args=[table],
    )
```

The DAG processor must know the list. It cannot depend on anything a task produces.

</DmColumn>
<DmColumn header="Dynamic task mapping is resolved at run time" tone="violet" divider>

```python
@task
def list_tables() -> list[str]: ...

@task
def ingest(table: str): ...

ingest.expand(table=list_tables())
```

Airflow creates one mapped task instance per element **after** `list_tables` runs.

</DmColumn>
</DmColumns>

<DmBanner tone="violet" icon="i-mdi-call-split" class="mt-6">
Rule of thumb: the list comes from config or code → for-loop. The list comes from a database, an API or a bucket listing → <code>.expand()</code>. Exercise 4 practises the first, exercise 10 the second.
</DmBanner>

---
layout: section
---

# Operators & trigger <span class="dm-accent">rules</span>

---
layout: default
label: 7 · Operators & trigger rules
---

# Some operators come with Airflow. Others are optional, or <span class="dm-accent">custom</span>

<div class="gc-label">Standard provider: always there <code>airflow.providers.standard.operators</code></div>

<div class="gc-grid" style="--cols: 5">
<DmInfoCard icon="i-mdi-console" title="BashOperator" icon-tone="navy">
Executes a bash command
</DmInfoCard>
<DmInfoCard icon="i-mdi-language-python" title="PythonOperator" icon-tone="navy">
Calls a Python function
</DmInfoCard>
<DmInfoCard icon="i-mdi-source-branch" title="BranchPythonOperator" icon-tone="navy">
Picks the next <code>task_id</code>
</DmInfoCard>
<DmInfoCard icon="i-mdi-skip-next-outline" title="ShortCircuitOperator" icon-tone="navy">
Stops a branch on a condition
</DmInfoCard>
<DmInfoCard icon="i-mdi-circle-outline" title="EmptyOperator" icon-tone="navy">
A no-op join / marker
</DmInfoCard>
</div>

<div class="gc-label">Other provider packages</div>

<div class="gc-grid" style="--cols: 5">
<DmInfoCard icon="i-mdi-database-outline" title="SQLExecuteQueryOperator" icon-tone="violet">
One operator for every SQL backend
</DmInfoCard>
<DmInfoCard icon="i-mdi-web" title="HttpOperator" icon-tone="violet">
Calls an HTTP endpoint
</DmInfoCard>
<DmInfoCard icon="i-mdi-server-network-outline" title="SSHOperator" icon-tone="violet">
Run commands on another server
</DmInfoCard>
<DmInfoCard icon="i-mdi-docker" title="DockerOperator" icon-tone="violet">
Also <code>KubernetesPodOperator</code>
</DmInfoCard>
<DmInfoCard icon="i-mdi-dots-horizontal-circle-outline" title="Many more" icon-tone="violet">
See the <a href="https://airflow.apache.org/docs/apache-airflow-providers/">providers packages listing</a>
</DmInfoCard>
</div>

<DmBanner tone="authentic" icon="i-mdi-history" class="mt-2 gc-tight">
Airflow 3 moved the built-ins into the <b>standard provider</b> and retired the per-database operators (<code>PostgresOperator</code> → <code>SQLExecuteQueryOperator</code>). Old imports simply fail.
</DmBanner>

<!--
BranchOperator: possible to run a task in a DAG once every x runs. PythonBranchOperator: the
python function returns the task_id of the downstream task.
Provider packages: Airflow operators, managed by external parties, to communicate with external
services (like cloud services e.g. BigQuery).
-->

---
layout: default
label: 7 · Operators & trigger rules
---

# An operator is a class, and you can read the <span class="dm-accent">source</span>

<DmColumns class="mt-3 code-compare" :gap="16">
<DmColumn header="In the source" tone="navy" class="col-w1">

```python
class BaseOperator(Operator, LoggingMixin, ...):
    """Abstract base class for all operators."""
    # has an execute() method

class BashOperator(BaseOperator): ...
# a plain leaf operator

class BaseBranchOperator(BaseOperator, SkipMixin): ...
class BranchDayOfWeekOperator(BaseBranchOperator): ...
# picks a downstream task_id
```

</DmColumn>
<DmColumn header="As a hierarchy" tone="violet" divider class="col-w1">

<svg class="gc-svg" width="330" height="206" viewBox="0 0 400 250"><g stroke="#543edc" stroke-width="2" fill="none"><path d="M200 50 L200 70 L100 70 L100 90"/><path d="M200 50 L200 70 L300 70 L300 90"/><path d="M300 140 L300 170"/></g><g fill="#543edc"><path d="M94 88 L106 88 L100 98 Z"/><path d="M294 88 L306 88 L300 98 Z"/><path d="M294 168 L306 168 L300 178 Z"/></g><rect x="105.0" y="10" width="190" height="40" rx="9" fill="#080635"/><text x="200" y="28" text-anchor="middle" style="font-size: 13px; font-weight: 700; fill: #fff; font-family: inherit">BaseOperator</text><text x="200" y="43" text-anchor="middle" style="font-size: 10.5px; fill: #fff; opacity: 0.85; font-family: inherit">abstract base: has execute()</text><rect x="15.0" y="100" width="170" height="40" rx="9" fill="#543edc"/><text x="100" y="118" text-anchor="middle" style="font-size: 13px; font-weight: 700; fill: #fff; font-family: inherit">BashOperator</text><text x="100" y="133" text-anchor="middle" style="font-size: 10.5px; fill: #fff; opacity: 0.85; font-family: inherit">a plain leaf operator</text><rect x="210.0" y="100" width="180" height="40" rx="9" fill="#36288f"/><text x="300" y="118" text-anchor="middle" style="font-size: 13px; font-weight: 700; fill: #fff; font-family: inherit">BaseBranchOperator</text><text x="300" y="133" text-anchor="middle" style="font-size: 10.5px; fill: #fff; opacity: 0.85; font-family: inherit">adds SkipMixin</text><rect x="205.0" y="180" width="190" height="40" rx="9" fill="#543edc"/><text x="300" y="198" text-anchor="middle" style="font-size: 13px; font-weight: 700; fill: #fff; font-family: inherit">BranchDayOfWeekOperator</text><text x="300" y="213" text-anchor="middle" style="font-size: 10.5px; fill: #fff; opacity: 0.85; font-family: inherit">picks a downstream task_id</text></svg>

</DmColumn>
</DmColumns>

<p class="mt-4">A task is an <b>instance</b> of an operator; the operator is a template: missing details, but fit for a purpose. Everything inherits from <code>BaseOperator</code> and implements <code>execute()</code>.</p>

<DmBanner tone="violet" icon="i-mdi-book-open-page-variant-outline" class="mt-3 gc-tight" style="width: calc(100% - 56px)">
Deferred execution ➡ distributed computing. When an operator surprises you, open its class: it is ordinary Python.
</DmBanner>

---
layout: default
label: 7 · Operators & trigger rules
---

# Should you use the most specific operator? Provider <span class="dm-accent">packages?</span>

<p class="mt-4 text-lg">Depending on externally defined operators to execute logic creates <b>tight coupling</b> between your orchestration tool and the tasks you want to run. An operator inherently:</p>

<div class="gc-grid gc-grid--lg mt-4" style="--cols: 3">
<DmInfoCard icon="i-mdi-bug-outline" title="Combines two kinds of bugs" icon-tone="violet">
Orchestration bugs and execution bugs end up in the same place.
</DmInfoCard>
<DmInfoCard icon="i-mdi-puzzle-outline" title="Requires compatibility" icon-tone="navy">
All used components have to be compatible with each other.
</DmInfoCard>
<DmInfoCard icon="i-mdi-lock-outline" title="Promotes lock-in" icon-tone="violet">
Your tasks become tied to one system.
</DmInfoCard>
</div>

<DmBanner tone="authentic" icon="i-mdi-lightbulb-outline" class="mt-6 gc-tight">
Airflow environments should be lean. Standardize on a limited set of operators suited to generic tasks. Containers are a good fit. A task created with <code>HttpOperator</code> could equally run via <code>BashOperator</code> or <code>PythonOperator</code>. Trade-off: atomicity vs. level of abstraction.
</DmBanner>

<!--
E.g. what if curl isn't on the worker? What if the requests lib isn't installed, or the wrong
version? Task-specific operators come "with the batteries included". Remark on PythonOperator:
packages need to be installed on the workers! Why not plain http? How do you store the result?
-->

---
layout: default
label: 7 · Operators & trigger rules
---

# Task states: read the colours in the <span class="dm-accent">grid</span>

<DmColumns class="mt-2" :gap="16">
<DmColumn header="Finished" tone="navy">

<div class="gc-states">
<div class="gc-state"><span class="gc-state-pills"><span class="gc-state-pill" style="--c: #16a34a; --fg: #fff">success</span></span><span>it ran and finished without error</span></div>
<div class="gc-state"><span class="gc-state-pills"><span class="gc-state-pill" style="--c: #dc2626; --fg: #fff">failed</span></span><span>it raised an error, and no retries are left</span></div>
<div class="gc-state"><span class="gc-state-pills"><span class="gc-state-pill" style="--c: #d97706; --fg: #080635">upstream_failed</span></span><span>never ran: a parent failed</span></div>
<div class="gc-state"><span class="gc-state-pills"><span class="gc-state-pill" style="--c: #db2777; --fg: #fff">skipped</span></span><span>never ran, on purpose: a branch took the other arm</span></div>
<div class="gc-state"><span class="gc-state-pills"><span class="gc-state-pill" style="--c: #475569; --fg: #fff">removed</span></span><span>the task vanished from the DAG code</span></div>
</div>

</DmColumn>
<DmColumn header="Not finished yet" tone="violet" divider>

<div class="gc-states">
<div class="gc-state"><span class="gc-state-pills"><span class="gc-state-pill" style="--c: #52525b; --fg: #fff">scheduled</span><span class="gc-state-pill" style="--c: #57534e; --fg: #fff">queued</span></span><span>waiting for a free slot, then a worker</span></div>
<div class="gc-state"><span class="gc-state-pills"><span class="gc-state-pill" style="--c: #0891b2; --fg: #fff">running</span></span><span>executing on a worker</span></div>
<div class="gc-state"><span class="gc-state-pills"><span class="gc-state-pill" style="--c: #ca8a04; --fg: #080635">up_for_retry</span></span><span>failed, waiting <code>retry_delay</code> for the next try</span></div>
<div class="gc-state"><span class="gc-state-pills"><span class="gc-state-pill" style="--c: #9333ea; --fg: #fff">deferred</span></span><span>handed to the triggerer, holds no worker slot</span></div>
<div class="gc-state"><span class="gc-state-pills"><span class="gc-state-pill" style="--c: #0284c7; --fg: #fff">up_for_reschedule</span></span><span>a sensor in reschedule mode, between pokes</span></div>
<div class="gc-state"><span class="gc-state-pills"><span class="gc-state-pill" style="--c: #ea580c; --fg: #fff">awaiting_input</span></span><span>waiting for a human (3.3+)</span></div>
</div>

</DmColumn>
</DmColumns>

<DmBanner tone="authentic" icon="i-mdi-alert-outline" class="mt-3 gc-tight">
<b>Skipped is not failed.</b> A run whose last tasks are all <code>success</code> or <code>skipped</code> succeeds. But under the default rule a skipped parent skips its children too, so a join after a branch needs a different trigger rule.
</DmBanner>

<!--
Exercise 5 depends on this slide: half its bugs show up as pink (skipped) instead of red (failed).
skipped propagates: under all_success, a task whose parent was skipped is skipped as well. A failed
parent makes its children upstream_failed instead. restarting (a cleared task that was running) is
rare and left out of the table.
The chip colours are the Airflow 3.4 UI's own state colours (semantic tokens in the UI bundle:
success green, failed red, upstream_failed amber, skipped pink, removed slate, scheduled zinc,
queued stone, running cyan, up_for_retry yellow, deferred purple, up_for_reschedule sky,
awaiting_input orange). They changed from Airflow 2; recheck after a UI upgrade.
-->

---
layout: default
label: 7 · Operators & trigger rules
---

# Trigger rules: customize when to trigger a <span class="dm-accent">task</span>

<p class="mt-2">Optional argument on every operator. By default a task starts once all of its upstream tasks completed successfully, but some scenarios need a different rule.</p>

<div class="gc-grid gc-tight-grid mt-3" style="--cols: 3">
<DmInfoCard icon="i-mdi-check-circle-outline" title="all_success (default)" icon-tone="navy">
All parents have succeeded
</DmInfoCard>
<DmInfoCard icon="i-mdi-close-circle-outline" title="all_failed" icon-tone="violet">
All parents are in a <code>failed</code> or <code>upstream_failed</code> state
</DmInfoCard>
<DmInfoCard icon="i-mdi-flag-checkered" title="all_done" icon-tone="navy">
All parents are done with their execution, whatever the outcome
</DmInfoCard>
<DmInfoCard icon="i-mdi-alert-circle-outline" title="one_failed" icon-tone="violet">
Fires as soon as at least one parent has failed; does not wait for the rest
</DmInfoCard>
<DmInfoCard icon="i-mdi-check-decagram-outline" title="one_success" icon-tone="navy">
Fires as soon as at least one parent succeeds; does not wait for the rest
</DmInfoCard>
<DmInfoCard icon="i-mdi-shield-check-outline" title="none_failed" icon-tone="violet">
No parent failed, i.e. all parents succeeded or were skipped
</DmInfoCard>
<DmInfoCard icon="i-mdi-source-merge" title="none_failed_min_one_success" icon-tone="navy">
No parent failed and at least one succeeded: the rule for joining a branch
</DmInfoCard>
<DmInfoCard icon="i-mdi-skip-forward-outline" title="none_skipped" icon-tone="violet">
No parent is in a <code>skipped</code> state
</DmInfoCard>
<DmInfoCard icon="i-mdi-infinity" title="always" icon-tone="navy">
Dependencies are just for show: trigger at will
</DmInfoCard>
</div>

<DmBanner tone="violet" icon="i-mdi-shield-check-outline" class="mt-3 gc-tight">
Want type safety? Use <code>from airflow.sdk import TriggerRule</code>, then <code>TriggerRule.ALL_DONE</code>.
</DmBanner>

<!--
If you like type safety, replace the strings with class attributes from
airflow.sdk.TriggerRule. Remark on one_failed/all_failed: you can also add a
callback via on_failure_callback, triggered when a task in the DAG fails. all_done means all
parent tasks are SUCCESS, FAILED, UPSTREAM_FAILED or SKIPPED.
-->

---
layout: default
label: 7 · Operators & trigger rules
---

# Retries, timeouts and telling someone it <span class="dm-accent">broke</span>

<DmColumns class="mt-3 code-compare" :gap="16">
<DmColumn tone="plain" class="col-w1">

```python
from datetime import timedelta
from airflow.providers.smtp.notifications.smtp \
    import SmtpNotifier

with DAG(
    dag_id="reporting",
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=5),
        "retry_exponential_backoff": 2.0,
        "execution_timeout": timedelta(hours=1),
    },
    on_failure_callback=SmtpNotifier(
        to="data-team@example.com",
        subject="[Airflow] {{ dag.dag_id }} failed",
    ),
):
    ...
```

</DmColumn>
<DmColumn tone="plain" class="col-w1">

<div class="gc-grid" style="--cols: 2">
<DmInfoCard icon="i-mdi-restart" title="retries" icon-tone="navy">
Safe precisely because the task is idempotent. Transient network blips are the common case.
</DmInfoCard>
<DmInfoCard icon="i-mdi-trending-up" title="retry_exponential_backoff" icon-tone="violet">
<code>2.0</code> doubles the wait each try. Stop hammering a struggling service.
</DmInfoCard>
<DmInfoCard icon="i-mdi-timer-sand" title="execution_timeout" icon-tone="violet">
Without it, a hung task waits forever and holds its slot.
</DmInfoCard>
<DmInfoCard icon="i-mdi-bell-ring-outline" title="Notifiers" icon-tone="navy">
<code>on_failure_callback</code> takes a notifier object: SMTP, Slack, PagerDuty, ... They replace <code>email_on_failure</code>.
</DmInfoCard>
</div>

</DmColumn>
</DmColumns>

<DmBanner tone="authentic" icon="i-mdi-bell-alert-outline" class="mt-3 gc-tight">
A DAG nobody is alerted about is a DAG nobody notices has been failing for three weeks.
</DmBanner>

---
layout: statement
---

# Exercises 4 to 7

<div class="ex-grid ex-grid--quad">
<div class="ex-item">
<p class="ex-name">4 · repetition</p>
<p class="ex-desc">DRY DAGs: generating tasks and dependencies instead of copy-pasting</p>
<p class="exercise-path"><code>4_repetition</code></p>
</div>
<div class="ex-item">
<p class="ex-name">5 · saturday</p>
<p class="ex-desc">Catchup with a branch: logical date vs. <code>datetime.now()</code>, skipped vs. failed</p>
<p class="exercise-path"><code>5_saturday</code></p>
</div>
<div class="ex-item">
<p class="ex-name">6 · failing_tasks</p>
<p class="ex-desc">Trigger rules: letting downstream work survive an upstream failure</p>
<p class="exercise-path"><code>6_failing_tasks</code></p>
</div>
<div class="ex-item">
<p class="ex-name">7 · ignoring_failure</p>
<p class="ex-desc">Trigger rules combined with retries &amp; branching</p>
<p class="exercise-path"><code>7_ignoring_failure</code></p>
</div>
</div>

<!--
Why do we use a programming language to define what is essentially config?
See: https://www.astronomer.io/docs/learn/managing-dependencies

Exercise 7 and retries in the UI (changed in Airflow 3.4): as soon as a try fails, that try is
marked FAILED and the task instance moves to up_for_retry with try_number already pointing at the
NEXT try. So while task2 waits out its one-minute retry_delay, the grid shows "try 2" and the
failed attempt's log lives under try 1. Inside the task nothing changed: ti.try_number is 1 on the
first attempt and 2 on the second, so fail_on_odd_try still fails once and then succeeds.
-->

---
layout: section
---

# <span class="dm-accent">Templating</span>

---
layout: default
label: 8 · Templating
---

# Python interpolates at <span class="dm-accent">import</span> time: that's the problem

<DmColumns class="mt-4" :gap="16">
<DmColumn header="Plain Python f-strings" tone="navy">

```python
weight = 7000
print(f"Today's weight is {weight} g")

output = f"Today's weight is {weight / 1000} kg"
print(output)
```

The value is baked in the moment the line is evaluated.

</DmColumn>
<DmColumn header="A DAG file is evaluated constantly" tone="violet" divider>

```python
sql = f"""
SELECT SUM(amount) FROM {table}
WHERE dt BETWEEN
  '{dt.date.today() - dt.timedelta(days=1)}'
  AND '{dt.date.today()}'
"""
```

`dt.date.today()` is the **parse** date, not the run date. Reruns silently query the wrong days.

</DmColumn>
</DmColumns>

<p class="mt-5 mb-3 font-bold" style="color: var(--dm-premium)">Mixing languages in one file also costs you:</p>

<div class="gc-pills">
<div class="gc-pill"><span class="gc-pill-icon"><div class="i-mdi-format-color-highlight" /></span>Syntax highlighting</div>
<div class="gc-pill"><span class="gc-pill-icon"><div class="i-mdi-form-textbox" /></span>Autocompletion</div>
<div class="gc-pill"><span class="gc-pill-icon"><div class="i-mdi-cpu-64-bit" /></span>Scheduler CPU <small>on meaningless compute</small></div>
</div>

---
layout: default
label: 8 · Templating
---

# Jinja templates defer the value until <span class="dm-accent">execution</span> time

<DmColumns class="mt-2 code-compare" :gap="16">
<DmColumn header="dags/sql/daily_revenue.sql" tone="navy">

```sql
SELECT SUM(amount)
FROM {{ params.table }}
WHERE transaction_timestamp
  BETWEEN '{{ data_interval_start | ds }}'
  AND '{{ data_interval_end | ds }}'
```

</DmColumn>
<DmColumn header="dags/daily_revenue.py" tone="violet" divider>

```python
from airflow.providers.common.sql.operators.sql \
    import SQLExecuteQueryOperator

with DAG(
    dag_id="daily-revenue",
    schedule=CronDataIntervalTimetable(
        "0 0 * * *", "Europe/Brussels"),
    start_date=pendulum.datetime(2026, 1, 1,
                  tz="Europe/Brussels"),
) as dag:
    revenue = SQLExecuteQueryOperator(
        task_id="query_revenue",
        conn_id="postgres_default",
        sql="sql/daily_revenue.sql",
        params={"table": "SALES"},
    )
```

</DmColumn>
</DmColumns>

<DmBanner tone="violet" icon="i-mdi-replay" class="mt-3 gc-tight" style="width: calc(100% - 56px)">
This is what makes a DAG <b>idempotent</b>: rerun Saturday's run on Monday and it still reports on Saturday.
</DmBanner>

<!--
Jinja templates delay reading a value until task execution: {{ var.value.<variable_name> }}.
Some templates return Pendulum.datetime objects: convert them to strings with the ds filter, e.g.
{{ data_interval_start | ds }}. Note: {{ params.table }} is not an Airflow date template, it's the
operator's own params dict. This DAG needs an explicit CronDataIntervalTimetable: on the Airflow 3
default a cron schedule has no interval, so start and end would be the same instant.
-->

---
layout: default
label: 8 · Templating
---

# Macros let you call Python functions inside a <span class="dm-accent">template</span>

<DmColumns class="mt-4" :gap="16">
<DmColumn tone="plain" class="col-w1">

```python
PythonOperator(
    task_id="example_python",
    python_callable=myprint,
    op_args=[
      "Day of week: "
      "{{ logical_date.format('dddd') }}",
      "Task id: {{ task_instance.task_id }}",
      "Days since start: {{ macros.dateutil"
      ".relativedelta.relativedelta("
      "data_interval_start, dag.start_date).days }}",
      "Environment: "
      "{{ var.value.get('environment', 'test') }}",
    ],
)
```

<p class="mt-3 text-sm"><code>macros.</code> exposes Python inside Jinja; <code>var.value.</code> reads the Variables you defined in the UI. You can register your own macros on the DAG.</p>

</DmColumn>
<DmColumn tone="plain" divider class="col-w1">

<img src="/img/webui-rendered-template-3.4.png" alt="The Rendered Templates tab of a task instance, showing the op_args after the Jinja templates have been resolved: Day of week Monday, Task id print_context, Days since start 2, Environment test" style="width: 100%; object-fit: contain; border-radius: 10px; box-shadow: 0 6px 24px rgba(8, 6, 53, 0.18)" />

<p class="mt-2 text-sm opacity-80">The <b>Rendered Templates</b> tab on a task instance shows exactly what the worker received.</p>

</DmColumn>
</DmColumns>

<!--
Whenever you want pure-Python functionality inside a template, access it via a macro. It's
possible to define your own. var.value → variables you define in the Airflow interface.
-->

---
layout: section
---

# Cross-DAG <span class="dm-accent">dependencies</span>

---
layout: default
label: 9 · Cross-DAG dependencies
---

# Cross-DAG dependencies: use Trigger/Sensor

<p class="mt-2">You cannot create a direct dependency between tasks in two different DAGs. Mimic the dependency, in either direction:</p>

<DmColumns class="mt-2 code-compare" :gap="16">
<DmColumn header="Pull: ExternalTaskSensor" tone="navy">

<svg class="gc-svg" width="320" height="50" viewBox="0 0 400 62"><rect x="0" y="8" width="150" height="46" rx="10" fill="#543edc"/><text x="75.0" y="28" text-anchor="middle" style="font-size: 12.5px; font-weight: 700; fill: #fff; font-family: inherit">ExternalTaskSensor</text><text x="75.0" y="43" text-anchor="middle" style="font-size: 10.5px; fill: #fff; opacity: 0.85; font-family: inherit">DAG: reporting</text><rect x="250" y="8" width="150" height="46" rx="10" fill="#080635"/><text x="325.0" y="28" text-anchor="middle" style="font-size: 12.5px; font-weight: 700; fill: #fff; font-family: inherit">store</text><text x="325.0" y="43" text-anchor="middle" style="font-size: 10.5px; fill: #fff; opacity: 0.85; font-family: inherit">DAG: ingest</text><path d="M152 31 L240 31" stroke="#fc6b51" stroke-width="2.5" fill="none"/><path d="M242 31 L230 25 L230 37 Z" fill="#fc6b51"/><text x="200" y="22" text-anchor="middle" style="font-size: 11px; font-weight: 700; fill: #080635; font-family: inherit">waits for</text></svg>

```python
from airflow.providers.standard.sensors \
    .external_task import ExternalTaskSensor

ExternalTaskSensor(
    task_id="wait_for_ingest",
    external_dag_id="ingest",
    external_task_id="store",
)
```

Waits for the run with the **same logical date**; shift it with `execution_delta`.

</DmColumn>
<DmColumn header="Push: TriggerDagRunOperator" tone="violet" divider>

<svg class="gc-svg" width="320" height="50" viewBox="0 0 400 62"><rect x="0" y="8" width="150" height="46" rx="10" fill="#543edc"/><text x="75.0" y="28" text-anchor="middle" style="font-size: 12.5px; font-weight: 700; fill: #fff; font-family: inherit">TriggerDagRunOperator</text><text x="75.0" y="43" text-anchor="middle" style="font-size: 10.5px; fill: #fff; opacity: 0.85; font-family: inherit">DAG: parent</text><rect x="250" y="8" width="150" height="46" rx="10" fill="#080635"/><text x="325.0" y="28" text-anchor="middle" style="font-size: 12.5px; font-weight: 700; fill: #fff; font-family: inherit">child</text><text x="325.0" y="43" text-anchor="middle" style="font-size: 10.5px; fill: #fff; opacity: 0.85; font-family: inherit">DAG: child</text><path d="M152 31 L240 31" stroke="#fc6b51" stroke-width="2.5" fill="none"/><path d="M242 31 L230 25 L230 37 Z" fill="#fc6b51"/><text x="200" y="22" text-anchor="middle" style="font-size: 11px; font-weight: 700; fill: #080635; font-family: inherit">starts</text></svg>

```python
from airflow.providers.standard.operators \
    .trigger_dagrun import TriggerDagRunOperator

TriggerDagRunOperator(
    task_id="start_child",
    trigger_dag_id="child",
    logical_date="{{ ds }}",
    wait_for_completion=True,
)
```

With `wait_for_completion`, this task ends when the child does.

</DmColumn>
</DmColumns>

<DmBanner tone="authentic" icon="i-mdi-graph-outline" class="mt-3 gc-tight" style="width: calc(100% - 56px)">
Both couple two DAGs by <b>schedule</b>. Assets (section 5) couple them by <b>data</b> instead, and are usually the better answer.
</DmBanner>

<!--
TaskSensor is a pull system (you're waiting for something to finish); it needs the external dag_id
and task_id. TriggerDagRunOperator is a push system, and has a sensor so the task itself finishes
when the external DAG is finished (wait_for_completion); it needs the name of the external task.
Possible to pass the logical_date used for the triggered DAG.
-->

---
layout: default
label: 9 · Cross-DAG dependencies
---

# A waiting task should not hold a worker <span class="dm-accent">slot</span>

<DmColumns class="mt-4" :gap="16">
<DmColumn header="Default: poke in a loop" tone="navy">

```python
ExternalTaskSensor(
    task_id="wait",
    external_dag_id="ingest",
)
```

<div class="dm-slots"><div class="dm-slot dm-slot--busy"/><div class="dm-slot dm-slot--busy"/><div class="dm-slot dm-slot--busy"/><div class="dm-slot dm-slot--busy"/><div class="dm-slot dm-slot--busy"/><div class="dm-slot dm-slot--busy"/><div class="dm-slot"/><div class="dm-slot"/><span class="dm-slots-label">6 waiting sensors, 6 slots taken</span></div>

Each sensor holds a **worker slot** for the whole wait. Enough of them deadlock a small cluster.

</DmColumn>
<DmColumn header="Deferrable" tone="violet" divider>

```python
ExternalTaskSensor(
    task_id="wait",
    external_dag_id="ingest",
    deferrable=True,
)
```

<div class="dm-slots"><div class="dm-slot"/><div class="dm-slot"/><div class="dm-slot"/><div class="dm-slot"/><div class="dm-slot"/><div class="dm-slot"/><div class="dm-slot"/><div class="dm-slot"/><span class="dm-slots-label">6 waiting sensors, 0 slots</span></div>

The wait moves to the **triggerer**, which watches thousands of them in one asyncio loop.

</DmColumn>
</DmColumns>

<DmBanner tone="violet" icon="i-mdi-sleep" class="mt-5">
<code>mode="reschedule"</code> is the older middle ground: the task exits and is re-queued every poke interval. <code>deferrable=True</code> is better where supported, but needs a <b>triggerer</b> running.
</DmBanner>

<!--
Plenty of non-sensor operators take deferrable=True too: anything that mostly sits waiting on a
remote system (e.g. waiting for a Databricks or EMR job to finish).
-->

---
layout: section
---

# Sharing data & <span class="dm-accent">configuration</span>

---
layout: default
label: 10 · Sharing data & configuration
---

# Sharing <span class="dm-accent">data</span> between tasks

<div class="gc-quote mt-4">From the Airflow docs on operators: "in general, if two operators need to share information, like a filename or small amount of data, you should consider combining them into a single operator."</div>

<div class="gc-grid gc-grid--lg mt-6" style="--cols: 3; grid-auto-rows: 250px">
<DmInfoCard icon="i-mdi-merge" title="Combine the operators" icon-tone="navy">
The first option from the docs: one operator, no data to hand over.
</DmInfoCard>
<DmInfoCard icon="i-mdi-swap-horizontal" title="XCom, if there is no other way" icon-tone="violet">
Stored in the metadata database and serialized as JSON. Keep it small, and stick to values that serialize cleanly (strings, numbers, lists, dicts, dates).
</DmInfoCard>
<DmInfoCard icon="i-mdi-cloud-upload-outline" title="External storage" icon-tone="navy">
Most of the time, pass data between tasks via an external storage mechanism, like cloud blob storage.
</DmInfoCard>
</div>

<!--
Lots of examples: https://big-data-demystified.ninja/2020/04/15/airflow-xcoms-example-airflow-demystified/
Don't abuse XCom: only send small data (strings, a datetime). It needs to be serialized, sent
over the wire, and stored in the metadatabase. Better to combine the work into a single operator,
or store on an external service (like S3).
-->

---
layout: default
label: 10 · Sharing data & configuration
---

# Variables and connections: runtime-dependent, <span class="dm-accent">global</span> configuration

<DmBanner tone="authentic" icon="i-mdi-alert-outline" class="gc-tight">
Do not use them to pass data from one task to another. Use XComs instead, or better, store data externally.
</DmBanner>

<div class="gc-grid gc-grid--lg mt-4" style="--cols: 3">
<DmInfoCard icon="i-mdi-shield-key-outline" title="Secrets backend" icon-tone="navy">
<span class="gc-chip">Priority 1</span><br/>
Create / read / update / delete: depends on backend.<br/>
Won't show in the UI; also works for config settings via the <code>_secret</code> suffix.
</DmInfoCard>
<DmInfoCard icon="i-mdi-variable" title="Environment variables">
<span class="gc-chip">Priority 2</span><br/>
Create / read / update / delete: <code>export AIRFLOW_VAR_FOO=BAR</code><br/>
Won't show in the UI.
</DmInfoCard>
<DmInfoCard icon="i-mdi-database-outline" title="Metastore DB" icon-tone="navy">
<span class="gc-chip">Priority 3</span><br/>
Create / read / update / delete: Web UI, CLI, programmatically.
</DmInfoCard>
</div>

<!--
Web UI: Admin -> Variables (user-defined, e.g. {env: pro}, available to all DAG files; keywords
like "secret"/"password" get obfuscated). Admin -> Connections (host, login, pwd, etc.; the
Connection Id is used in operators to refer to the settings). Everything configured in the web UI
is stored in the metastore DB.
CLI: airflow variables set <key> <value>, airflow variables import <file> (also stored in the
metastore DB).
Programmatically: from airflow.sdk import Variable; Variable.set() / Variable.get().
Environment variables: prefix with AIRFLOW_VAR_, accessible via Variable.get() or
os.environ['<name>'].
Secrets backend: previous approaches don't scale to reuse across systems: a password change means
updating Airflow AND every other script. AWS Secrets Manager, GCP Secret Manager, Azure Key Vault;
Airflow admins configure access to these backends.
-->

---
layout: default
label: 10 · Sharing data & configuration
---

# Hooks: the Python client behind a <span class="dm-accent">connection</span>

<DmColumns class="mt-3 code-compare" :gap="16">
<DmColumn tone="plain" class="col-w1">

```python
from airflow.providers.postgres.hooks.postgres \
    import PostgresHook

def record_sales(params):
    hook = PostgresHook(postgres_conn_id="warehouse")
    hook.run(
        "INSERT INTO sales VALUES (CURRENT_DATE, %s)",
        parameters=(params["amount"],),
    )
    total = hook.get_first(
        "SELECT SUM(amount) FROM sales")[0]
    df = hook.get_df("SELECT * FROM sales")
```

</DmColumn>
<DmColumn tone="plain" class="col-w1">

<div class="gc-grid gc-tight-grid gc-hooks" style="--cols: 1">
<DmInfoCard icon="i-mdi-key-outline" title="Connection" icon-tone="navy">
Stores where and how to log in, under a <code>conn_id</code>: UI, CLI, an <code>AIRFLOW_CONN_&lt;ID&gt;</code> variable or a secrets backend.
</DmInfoCard>
<DmInfoCard icon="i-mdi-power-plug-outline" title="Hook" icon-tone="violet">
Looks the connection up at run time and hands you a ready client: <code>run</code>, <code>get_records</code>, <code>get_first</code>, <code>get_df</code>, or <code>get_conn()</code> for the raw driver.
</DmInfoCard>
<DmInfoCard icon="i-mdi-cog-outline" title="Operators" icon-tone="navy">
Use hooks inside: <code>SQLExecuteQueryOperator</code> is a hook plus a SQL string. No operator fits? Call a hook from your own Python task.
</DmInfoCard>
</div>

</DmColumn>
</DmColumns>

<DmBanner tone="violet" icon="i-mdi-shield-key-outline" class="mt-3 gc-tight">
The password never appears in the DAG file, in git, or in the UI's Code tab. Rotate it in one place and every DAG picks it up.
</DmBanner>

<!--
Exercise 11 also uses a DAG Param: params={"amount": Param(4200, type="integer")} gives the trigger
form in the UI a validated field, and the callable receives it via the `params` context key. Hooks
for other systems follow the same pattern: S3Hook(aws_conn_id=...), HttpHook(http_conn_id=...).
-->

---
layout: statement
---

# Exercises 8 to 11

<div class="ex-grid ex-grid--quad">
<div class="ex-item">
<p class="ex-name">8 · birthday_full</p>
<p class="ex-desc">Templating with Jinja: the run's date (<code>data_interval_end</code>) vs. wall-clock time</p>
<p class="exercise-path"><code>8_birthday_full</code></p>
</div>
<div class="ex-item">
<p class="ex-name">9 · reporting_sensor</p>
<p class="ex-desc"><code>ExternalTaskSensor</code>: schedules must line up, or shift with <code>execution_delta</code></p>
<p class="exercise-path"><code>9_reporting_sensor</code></p>
</div>
<div class="ex-item">
<p class="ex-name">10 · xcoms</p>
<p class="ex-desc">XCom and dynamic task mapping (<code>.expand()</code>): classic API vs. TaskFlow</p>
<p class="exercise-path"><code>10_xcoms_classicapi / ..._taskflowapi</code></p>
</div>
<div class="ex-item">
<p class="ex-name">11 · connections_and_hooks</p>
<p class="ex-desc">Connections &amp; <code>PostgresHook</code>: no credentials in DAG files</p>
<p class="exercise-path"><code>11_connections_and_hooks</code></p>
</div>
</div>

<!--
Exercise 8 (Jinja): template reference at
https://airflow.apache.org/docs/apache-airflow/stable/templates-ref.html
Options for "years since": (data_interval_end - dag.start_date).in_years(),
data_interval_end.diff(dag.start_date).in_years(), airflow.macros.datetime_diff_for_humans (ugly
strings), or a Python callable: def years_today(name, dag, data_interval_end); see the PythonOperator
docs.

Extra for fast finishers, not covered in the slides: 12_remembering (XCom vs. task and asset state
stores).
-->

---
layout: section
---

# Best <span class="dm-accent">practices</span>

---
layout: default
label: 11 · Best practices
---

# Airflow best <span class="dm-accent">practices</span>

<div class="gd-grid-3 mt-4">
<DmInfoCard icon="i-mdi-timer-sand" title="Keep the top level cheap">
Don't perform time-consuming operations at the top level. The DAG processor shouldn't make database connections, run simulations, or transform tables. Put that work in operators.
</DmInfoCard>
<DmInfoCard icon="i-mdi-history" title="Create idempotent workflows">
You should be able to "time travel" and rerun jobs weeks after their intended trigger moment, as if they ran on the day they had to. Use upserts instead of inserts, and template on the logical date rather than <code>datetime.now()</code>.
</DmInfoCard>
<DmInfoCard icon="i-mdi-refresh" title="Retries need idempotency" iconTone="navy">
Idempotency is what makes <b>retries</b> safe. A task that is <i>not</i> idempotent is the one that needs <code>retries=0</code>.
</DmInfoCard>
<DmInfoCard icon="i-mdi-account-outline" title="Give every DAG an owner" iconTone="navy">
Each DAG has an owner / responsible.
</DmInfoCard>
<DmInfoCard icon="i-mdi-earth" title="Specify the timezone">
Specify timezone to prevent time-zone issues: <code>pendulum.datetime(2026, 7, 1, tz="Europe/Paris")</code>
</DmInfoCard>
<DmInfoCard icon="i-mdi-swap-horizontal" title="Keep XComs small" iconTone="navy">
Only a very limited amount of data can be shared between operators via XComs. If two operators need to share information, consider combining them into one operator, or communicating via shared files.
</DmInfoCard>
</div>

---
layout: default
label: 11 · Best practices
---

# Late is a failure too: deadline <span class="dm-accent">alerts</span>

<DmColumns class="mt-4" :gap="16">
<DmColumn tone="plain" class="col-w1">

```python
from airflow.sdk import (DAG, AsyncCallback,
    DeadlineAlert, DeadlineReference)

with DAG(
    dag_id="daily_report",
    schedule="0 6 * * *",
    deadline=DeadlineAlert(
        reference=DeadlineReference.DAGRUN_QUEUED_AT,
        interval=timedelta(hours=1),
        callback=AsyncCallback(
            SmtpNotifier,
            kwargs={"to": "data-team@example.com",
                    "subject": "daily_report is late"},
        ),
    ),
):
    ...
```

</DmColumn>
<DmColumn tone="plain" divider class="col-w1">

- `on_failure_callback` only fires when something **breaks**. A run stuck in the queue, or a sensor that politely waits all day, never fails
- A **`DeadlineAlert`** fires when a run has not **finished** in time, measured from when it was queued, its logical date, a fixed time, or its average runtime
- The callback runs on the **triggerer**, so it fires even when no worker is free
- Since 3.3 the UI has a **Deadlines** page listing every missed deadline

</DmColumn>
</DmColumns>

<!--
DeadlineAlert arrived in 3.1 (experimental) and matured in 3.2 (SyncCallback, multiple alerts
per DAG) and 3.3 (Deadlines page). References: DAGRUN_QUEUED_AT, DAGRUN_LOGICAL_DATE,
FIXED_DATETIME, AVERAGE_RUNTIME. Pass a list to deadline= for several alerts. AsyncCallback runs in
the triggerer, SyncCallback on an executor. Notifiers with async support (SMTP, Slack, ...) can be
passed directly as the callable.
-->

---
layout: default
label: 11 · Best practices
---

# Documentation: add <span class="dm-accent">tags</span>

<DmColumns class="mt-4" :gap="16">
<DmColumn tone="plain" class="col-w1">

```python
dag = DAG(
    dag_id="example_bash_operator",
    schedule="0 0 * * *",
    tags=["example", "example2"],
)
```

</DmColumn>
<DmColumn tone="plain" divider class="col-w1">

<DmInfoCard icon="i-mdi-lightbulb-on-outline" title="Good tags">
Use a department, team name, distribution group, or project/product name.
</DmInfoCard>

</DmColumn>
</DmColumns>

<img src="/img/webui-tag-filter-3.4.png" alt="The Airflow 3.4 DAGs list filtered on the example2 tag, showing the two matching DAGs with their schedule, latest run and tags" class="mt-4" style="width: auto; height: auto; max-width: 100%; max-height: 175px; display: block; margin: 0 auto; border-radius: 10px; box-shadow: 0 6px 24px rgba(8, 6, 53, 0.18)" />

<DmBanner tone="violet" icon="i-mdi-filter-outline" class="mt-4">
Filter the DAGs list by tag, then share the URL: the Airflow 3 UI keeps the filter in the query string.
</DmBanner>

<!--
Possible to filter on tags. Attach department name, team name. Can also be used to assign owners
(when the owner column isn't used). Good for notifying teams of failing DAGs. Good for deprecating
potentially unused DAGs.

In the Airflow 3 UI the tag filter is the third dropdown above the DAG list and is multi-select: pick
`example2` and only the two DAGs carrying it remain. Tags are also a column in the list view, so you
can see at a glance which team owns what.
-->

---
layout: default
label: 11 · Best practices
---

# Always specify your DAG's timezone for peace of mind around <span class="dm-accent">DST</span>

```python
dag = DAG("timezone_aware_dag", description="This DAG observes daylight saving time.",
          start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"))
```

<DmColumns class="mt-4" :gap="16">
<DmColumn header="UI set to UTC" tone="navy">

<img src="/img/webui-tz-utc-3.4.png" alt="The DAG card with the UI in UTC: the next run is 2026-12-02 11:00:00" style="width: 100%; height: auto; border-radius: 10px; box-shadow: 0 6px 24px rgba(8, 6, 53, 0.18)" />

</DmColumn>
<DmColumn header="UI set to CET (+01:00)" tone="violet" divider>

<img src="/img/webui-tz-cet-3.4.png" alt="The same DAG card with the UI in Europe/Brussels: the next run is 2026-12-02 12:00:00" style="width: 100%; height: auto; border-radius: 10px; box-shadow: 0 6px 24px rgba(8, 6, 53, 0.18)" />

</DmColumn>
</DmColumns>

<DmBanner tone="authentic" icon="i-mdi-alert-outline" class="mt-4">
Same run, two display timezones. Use a <code>pendulum</code> datetime instance, not one from the builtin <code>datetime</code> module.
</DmBanner>

<!--
Specify timezones when setting datetimes, using the pendulum library. Scheduled dates will be
relative to the timezone you specify in the web UI.
-->

---
layout: default
label: 11 · Best practices
---

# Managed <span class="dm-accent">Airflow</span>

<div class="gd-logos">
<div class="gd-logo"><img src="/img/logo-mwaa.png" alt="AWS MWAA logo" /><span>MWAA</span></div>
<div class="gd-logo"><img src="/img/logo-astronomer.png" alt="Astronomer logo" /><span>Astronomer</span></div>
<div class="gd-logo"><img src="/img/logo-composer.png" alt="Google Cloud Composer logo" /><span>Composer</span></div>
<div class="gd-logo gd-logo--wordmark"><img src="/img/logo-conveyor.png" alt="Conveyor logo" /></div>
</div>

<p class="gd-lead">Managed means someone else runs the scheduler, the database and the upgrades. You still write the DAGs.</p>

<DmBanner tone="authentic" icon="i-mdi-tag-check-outline" class="mt-5">
The question to ask any of them in 2026: <b>which Airflow version do you actually offer, and how long after an upstream release?</b> Airflow 3 was a major migration, and the managed offerings did not all arrive at once.
</DmBanner>

---
layout: section
---

# <span class="dm-accent">Wrap-up</span>

---
layout: default
label: 12 · Wrap-up
---

# Three things to <span class="dm-accent">remember</span>

<DmSteps class="mt-6">
<DmStep n="1" label="Keep the top level cheap">

The DAG processor reparses your DAG file constantly. No database connections, no simulations, no table transformations at import time. Put that work in operators.

</DmStep>
<DmStep n="2" label="Airflow is config as code">

Use the constructs Python and Airflow give you (for-loops, imports, `TaskGroup`, `BranchOperator`) to keep workflows modular and DRY.

</DmStep>
<DmStep n="3" label="Make every run idempotent">

You should be able to time-travel and rerun a job weeks after its intended trigger moment and get the same result. Template on the logical date, never on `datetime.now()`.

</DmStep>
</DmSteps>

---
layout: default
label: 12 · Wrap-up
---

# Airflow: what's <span class="dm-accent">next?</span>

<div class="gd-next">
<div class="gd-next-col gd-next-col--navy">
<div class="gd-next-head">Go deeper on what we covered</div>
<div class="gd-next-row"><div class="gd-ico"><div class="i-mdi-bug-outline"></div></div><div><code>dag.test()</code>: run a whole DAG in one Python process, no scheduler, straight in your debugger</div></div>
<div class="gd-next-row"><div class="gd-ico"><div class="i-mdi-puzzle-outline"></div></div><div>Custom operators and hooks</div></div>
<div class="gd-next-row"><div class="gd-ico"><div class="i-mdi-check-decagram-outline"></div></div><div>Testing and DAG validation in CI</div></div>
<div class="gd-next-row"><div class="gd-ico"><div class="i-mdi-file-cog-outline"></div></div><div>Dynamic DAG creation, e.g. from YAML</div></div>
</div>
<div class="gd-next-col gd-next-col--violet">
<div class="gd-next-head">Newer Airflow 3 ground</div>
<div class="gd-next-row"><div class="gd-ico"><div class="i-mdi-account-check-outline"></div></div><div><b>Human-in-the-loop</b> (3.1): approve, reject or pick a branch mid-run</div></div>
<div class="gd-next-row"><div class="gd-ico"><div class="i-mdi-database-eye-outline"></div></div><div><b><code>@asset</code></b> and asset watchers for event-driven pipelines</div></div>
<div class="gd-next-row"><div class="gd-ico"><div class="i-mdi-source-branch"></div></div><div><b>DAG versioning</b> and DAG bundles</div></div>
<div class="gd-next-row"><div class="gd-ico"><div class="i-mdi-server-network-outline"></div></div><div>Edge executor, and multi-team deployments</div></div>
<div class="gd-next-row"><div class="gd-ico"><div class="i-mdi-new-box"></div></div><div>&hellip;and everything 3.2&ndash;3.4 added, on the next slide</div></div>
</div>
</div>

<DmBanner tone="authentic" icon="i-mdi-cloud-cog-outline" class="mt-4">
Plus the operational half: hosting and executors, CI/CD, secrets, monitoring, lineage.
</DmBanner>

---
layout: default
label: 12 · Wrap-up
---

# New since Airflow <span class="dm-accent">3.1</span>

<table class="dm-table dm-table--dense mt-2">
<thead><tr><th>Feature</th><th>Since</th><th>What it gives you</th></tr></thead>
<tbody>
<tr><td><b>Task loops</b></td><td>3.4</td><td>Repeat a task group until a condition holds: <code>group.loop(until=...)</code></td></tr>
<tr><td><b>Retry policies</b></td><td>3.3</td><td>Retry, fail fast or reschedule depending on <i>which</i> exception was raised</td></tr>
<tr><td><b>Deadline alerts</b></td><td>3.1–3.3</td><td>Alert when a run is late, not only when it fails; a Deadlines page in the UI</td></tr>
<tr><td><b>Asset partitions</b></td><td>3.2–3.3</td><td>Schedule on slices of an asset (an hour, a day) and backfill by partition</td></tr>
<tr><td><b><code>AssetAndTimeSchedule</code></b></td><td>3.4</td><td>"When the data has arrived <i>and</i> it is past 06:00"</td></tr>
<tr><td><b>DAG result</b></td><td>3.3</td><td>Mark which task's output is the result of the whole run: <code>@result</code></td></tr>
<tr><td><b>Task state store</b></td><td>3.3</td><td>Keep a checkpoint that survives retries of the same task within a run</td></tr>
<tr><td><b>Human-in-the-loop</b></td><td>3.3</td><td>A task awaiting input now holds no worker, triggerer or pool slot</td></tr>
<tr><td><b>Drain</b></td><td>3.4</td><td>Like pause, but running runs finish first; handy before a deploy</td></tr>
<tr><td><b>Rerun on latest version</b></td><td>3.3</td><td>Choose whether a cleared run uses the code it started with, or today's</td></tr>
</tbody>
</table>

<!--
Version notes for the instructor. Task loops: AIP-111, `from airflow.sdk import LoopDecision`, body
tasks get a keyword-only `loop` argument (loop.index, loop.previous, loop.result). Retry policies:
AIP-105, ExceptionRetryPolicy / RetryRule / RetryAction; RESCHEDULE action and ChainRetryPolicy in
3.4. Partitions: CronPartitionTimetable + PartitionedAssetTimetable, `partition_key` in the context.
DAG result: stack @result on @task, or return a task from a @dag function. State store: AIP-103,
context["task_state_store"].get/set. Rerun: [core] rerun_with_latest_version, default False for
clears and True for backfills. All verified against the 3.4.0 release notes and airflow.sdk.
-->

---
layout: default
label: 12 · Wrap-up
---

# Two of them in <span class="dm-accent">code</span>

<DmColumns class="mt-2 code-compare" :gap="16">
<DmColumn header="Retry policy (3.3)" tone="navy">

```python
from airflow.sdk import (ExceptionRetryPolicy,
    RetryAction, RetryRule, task)

@task(
    retries=5,
    retry_policy=ExceptionRetryPolicy(rules=[
        RetryRule(
            exception="requests.exceptions.HTTPError",
            retry_delay=timedelta(minutes=5)),
        RetryRule(exception=ValueError,
                  action=RetryAction.FAIL),
    ]),
)
def call_api(): ...
```

A flaky API is worth retrying. Bad data is not: fail it at once.

</DmColumn>
<DmColumn header="Task loop (3.4)" tone="violet" divider>

```python
from airflow.sdk import LoopDecision, task, task_group

@task_group
def refine():
    @task
    def improve(*, loop):
        prev = 1.0 if loop.index == 1 else loop.previous
        return (prev + 2 / prev) / 2
    improve()

def good_enough(*, loop):
    error = abs(loop.result ** 2 - 2)
    return LoopDecision(stop=error < 1e-6,
                        reason=f"error {error:.1g}")

refine.loop(max_iterations=10, until=good_enough)
```

Each iteration is visible in the grid; still a DAG, no cycles.

</DmColumn>
</DmColumns>

---
layout: thanks
---

# Thank you!

<p class="mt-4 text-xl">Questions?</p>
