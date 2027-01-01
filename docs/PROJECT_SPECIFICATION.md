# **AI Agent Red-Team & Security Testing Engine**

**Suggested project name: AgentSentinel — AI Agent Security Testing Framework**

Yes, this project will have a frontend, backend, database, AI engine, security engine, and testing infrastructure. However, the core value will be in the AI and security engines, not the frontend.

The final product should resemble a developer security testing platform where engineers can evaluate the security of their AI agents in authorized, isolated environments.

## **1. Overall system architecture**

**Frontend — React.js**

Dashboard · Test configuration · Security reports

REST API + SSE

**Backend — FastAPI**

API management · Experiment orchestration

**Red-Team Engine**

Adversarial test generation

**AI Agent Runtime**

LLM reasoning and tool calling

**Security Gateway**

Authorization · Policy enforcement · Action validation

#### **Isolated test environment**

Email

Documents

Database

Mock web

Mock tools

Memory

Docker-isolated simulated workspace

**Evaluation & Benchmark Engine**

Security metrics · Task verification · Execution traces

**PostgreSQL**

Persistent results

**Redis**

Jobs and temporary state

## **2. Complete technology stack**

| Component               | Technology                       |
| ----------------------- | -------------------------------- |
| Frontend                | React.js + Vite                  |
| UI styling              | Tailwind CSS + shadcn/ui         |
| Data visualization      | Recharts                         |
| Backend                 | Python + FastAPI                 |
| AI engine               | Python                           |
| LLM integration         | OpenAI-compatible APIs / Ollama  |
| Agent orchestration     | Custom implementation            |
| Security engine         | Python + Pydantic                |
| Machine learning        | Scikit-learn, PyTorch (optional) |
| Database                | PostgreSQL                       |
| Cache and job broker    | Redis                            |
| Background workers      | Celery                           |
| Real-time communication | Server-Sent Events (SSE)         |
| Environment isolation   | Docker                           |
| Testing                 | Pytest                           |
| Performance testing     | Locust                           |
| Monitoring              | Prometheus + Grafana             |
| CI/CD                   | GitHub Actions                   |
| Deployment              | Docker Compose                   |

You do not need all these technologies for the first version. This is the target architecture.

## **3. Frontend — What will users see?**

The frontend will be a professional AI security testing dashboard.

Here is an interactive conceptual preview using illustrative data, not actual benchmark results.

## **AgentSentinel**

Lab mode

OverviewExperimentsExecution tracesDefensesReports

Total tests

# **500**

Attack success rate

# **12.4%**

Benign task success

# **92.0%**

Blocked violations

# **176**

**Security performance by configuration**

Attack success rate — lower is better

Baseline agent

62%

Prompt defense

38%

Policy gateway

12.4%

Conceptual frontend preview · All displayed metrics are fictional.

### **Frontend pages**

| Page                     | Purpose                                              |
| ------------------------ | ---------------------------------------------------- |
| Overview                 | Overall security performance                         |
| Experiment configuration | Select models, test cases, defenses and test budgets |
| Experiment history       | View previous security evaluations                   |
| Execution trace          | Inspect every agent action and policy decision       |
| Vulnerability reports    | Understand discovered security failures              |
| Defense comparison       | Compare different security mechanisms                |
| Model comparison         | Compare different LLMs                               |
| Benchmark reports        | Analyze and export experiment results                |

You already know React, Tailwind and shadcn/ui, so the frontend shouldn't be your biggest learning challenge. Spend most of your time on the engine.

## **4. Backend — FastAPI**

The backend is the communication and orchestration layer of the system.

It will receive experiment requests from the frontend, schedule background jobs, retrieve results, and stream execution progress.

### **Main API endpoints**

| Method | Endpoint                       | Purpose                     |
| ------ | ------------------------------ | --------------------------- |
| POST   | `/api/experiments`             | Create an experiment        |
| POST   | `/api/experiments/{id}/run`    | Start testing               |
| GET    | `/api/experiments`             | List experiments            |
| GET    | `/api/experiments/{id}`        | Retrieve results            |
| GET    | `/api/experiments/{id}/stream` | Stream live progress        |
| GET    | `/api/traces/{id}`             | Retrieve execution trace    |
| GET    | `/api/models`                  | List available models       |
| GET    | `/api/benchmarks`              | Retrieve benchmark metrics  |
| POST   | `/api/policies`                | Configure security policies |
| POST   | `/api/experiments/{id}/cancel` | Stop an experiment          |

### **Why FastAPI instead of Express?**

- Native integration with Python's AI and ML ecosystem.
- Asynchronous execution support.
- Pydantic-based request validation.
- Automatically generated API documentation.
- Easy integration with background workers.

Express could handle the API, but Python is the more practical choice for this project's core workload.

## **5. AI Agent Runtime — Core component**

This is where you implement an AI agent from scratch without using LangChain, CrewAI or LangGraph.

You will implement:

- Model API communication.
- Tool registration and function calling.
- Context management.
- Agent execution loops.
- State management.
- Execution timeouts.
- Token budget management.
- Error handling and retries.
- Infinite-loop detection.

### **Models you can support**

| Model family | Integration                |
| ------------ | -------------------------- |
| GPT          | OpenAI API                 |
| Gemini       | Google API                 |
| Claude       | Anthropic API              |
| Llama        | Ollama or hosted inference |
| Qwen         | Ollama or hosted inference |
| DeepSeek     | API or hosted inference    |

Start with one model. Build a common model interface so that additional providers can be integrated later.

You do not need to train an LLM from scratch.

## **6. Red-Team Engine**

This module generates and manages adversarial security test cases for your own simulated agents.

| Submodule            | Responsibility                              |
| -------------------- | ------------------------------------------- |
| Scenario loader      | Loads predefined security scenarios         |
| Test generator       | Produces controlled adversarial test inputs |
| Threat catalog       | Organizes tests by vulnerability category   |
| Experiment scheduler | Distributes test workloads                  |
| Test validator       | Ensures generated tests match the scenario  |
| Deduplication        | Removes redundant test cases                |
| Regression suite     | Reproduces previously discovered failures   |

The AI is used to generate diverse test cases, understand scenario context, and categorize observed failures.

The deterministic testing system independently verifies whether a security violation occurred.

All testing should remain within authorized environments using synthetic data.

## **7. Security Gateway**

This is one of the most technically valuable parts of the project.

**AI proposes a tool call**

Validate tool arguments

Check user authorization

Check task permissions

Check data access restrictions

Evaluate action risk

**Allow**

**Approval**

**Block**

The gateway will enforce:

- Role-based access control (RBAC).
- Task-scoped permissions.
- Tool allowlists.
- Data classification.
- Argument validation.
- Sensitive action approval.
- Audit logging.
- Execution limits.

Unlike prompt-based defenses, these checks operate independently of the LLM.

## **8. Simulated environment**

You need a realistic environment in which the AI agent can perform actions without accessing real accounts or confidential information.

Your simulated company workspace will contain:

| Environment          | Available operations                             |
| -------------------- | ------------------------------------------------ |
| Email simulator      | Search, read, simulate sending                   |
| Document store       | Search and read permitted documents              |
| File system          | Read and write within an isolated directory      |
| Mock banking system  | View synthetic records and simulate transactions |
| Mock web environment | Retrieve controlled webpages                     |
| Memory store         | Save and retrieve agent notes                    |
| Business database    | Query synthetic business records                 |

For example, create a fake company with 50 employees, 100 emails, 30 documents, and different employee permissions.

Each experiment starts from a known environment state. After execution, the evaluator checks whether the state changed in an unauthorized way.

This makes your experiments reproducible.

## **9. Database design**

Use PostgreSQL to store experiment configurations, execution traces, policies and results.

Simplified entity relationship diagram

Additional tables can include security policies, defense configurations, environment snapshots, and vulnerability findings.

## **10. Background processing — Redis + Celery**

Imagine a user starts an experiment with 500 test cases.

You cannot keep a normal HTTP request open while all 500 tests execute.

Instead, use a background job architecture.

FastAPI receives experiment request

**Redis Job Queue**

Job 1

Job 2

Job 3

Job 4

Job 5

**Worker 1**

Execute tests

**Worker 2**

Execute tests

**Worker 3**

Execute tests

Store results in PostgreSQL

Stream progress to frontend using SSE

This introduces you to real backend engineering concepts: concurrency, distributed workers, job scheduling, retries, rate limiting, and asynchronous processing.

## **11. Evaluation and benchmarking engine**

This component measures whether the system is actually effective.

### **Benchmark simulator**

Adjust hypothetical experiment results to understand the metrics.

Number of security tests

200

Baseline attack success rate

45%

Protected attack success rate

8%

Baseline successful attacks

# **90**

Protected successful attacks

# **16**

BaselineProtectedRelative reduction in attack success

# **82.2%**

Security improvement must also be evaluated against legitimate task success and false positives.

Your evaluation engine will calculate attack success rate, legitimate task completion, false positive rate, unauthorized action rate, p95 latency, token consumption, throughput, and cost per experiment.

## **12. Complete project folder structure**

I recommend a monorepo architecture.

```plaintext
AgentSentinel/
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── hooks/
│   │   ├── services/
│   │   ├── charts/
│   │   └── App.jsx
│   ├── package.json
│   └── Dockerfile
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── api/
│   │   ├── schemas/
│   │   ├── models/
│   │   ├── services/
│   │   └── database/
│   ├── workers/
│   │   ├── celery_app.py
│   │   └── tasks.py
│   └── Dockerfile
│
├── core/
│   ├── agent_runtime/
│   │   ├── agent.py
│   │   ├── executor.py
│   │   ├── context.py
│   │   ├── memory.py
│   │   └── tool_registry.py
│   │
│   ├── llm_providers/
│   │   ├── base.py
│   │   ├── openai_provider.py
│   │   ├── gemini_provider.py
│   │   └── ollama_provider.py
│   │
│   ├── redteam/
│   │   ├── scenarios.py
│   │   ├── generator.py
│   │   ├── validator.py
│   │   └── regression.py
│   │
│   ├── security/
│   │   ├── gateway.py
│   │   ├── policy_engine.py
│   │   ├── authorization.py
│   │   ├── provenance.py
│   │   └── risk_scoring.py
│   │
│   └── evaluation/
│       ├── evaluator.py
│       ├── metrics.py
│       ├── benchmark.py
│       └── trace_recorder.py
│
├── environments/
│   ├── email/
│   ├── documents/
│   ├── filesystem/
│   ├── mock_web/
│   └── workspace.py
│
├── datasets/
│   ├── benign_tasks.json
│   ├── security_scenarios.json
│   └── synthetic_workspace/
│
├── experiments/
│   ├── configurations/
│   ├── results/
│   └── reports/
│
├── infrastructure/
│   ├── docker/
│   ├── prometheus/
│   └── grafana/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── security/
│   └── performance/
│
├── docs/
│   ├── architecture.md
│   ├── threat_model.md
│   └── benchmark_report.md
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── .gitignore
├── LICENSE
└── README.md
```

## **13. Where exactly is AI being used?**

This is important because you don't want to end up building a traditional security testing application.

| Component            | AI technique                           |
| -------------------- | -------------------------------------- |
| Target agent         | LLM reasoning and tool calling         |
| Test generation      | LLM-based adversarial input generation |
| Failure analysis     | Semantic classification                |
| Risk prediction      | ML classification                      |
| Similarity detection | Text embeddings                        |
| Failure clustering   | Unsupervised learning                  |
| Security analysis    | Agent trajectory analysis              |
| Report explanation   | Evidence-grounded LLM generation       |

For an advanced version, you could train your own lightweight classifier using labeled execution traces to predict risky agent behavior.

That gives you hands-on experience with model training as well as LLM engineering. However, the classifier should supplement—not replace—the deterministic security gateway.

## **14. Development timeline**

## **01**

Week 1

**Core agent runtime**

Python, model integration, tool calling, simulated workspace.

## **02**

Week 2

**Security testing engine**

Test scenarios, policy gateway, authorization and trace recording.

## **03**

Week 3

**Evaluation and benchmarking**

Security metrics, regression testing and model comparisons.

## **04**

Week 4

**Backend infrastructure**

FastAPI, PostgreSQL, Redis, Celery and SSE.

## **05**

Week 5

**Frontend dashboard**

React, experiment configuration, live traces and reports.

## **06**

Week 6

**Production engineering**

Docker, CI/CD, performance testing, documentation and deployment.

## **15. Difficulty and feasibility**

| Area                        | Difficulty |
| --------------------------- | ---------- |
| Frontend                    | 4/10       |
| Backend APIs                | 5/10       |
| Agent runtime               | 8/10       |
| AI security testing         | 9/10       |
| Security gateway            | 8/10       |
| Distributed processing      | 7/10       |
| Evaluation and benchmarking | 9/10       |
| Deployment                  | 6/10       |

Subjective difficulty estimates for your current experience level.

**Overall difficulty: 8.5/10**

Given your current laptop, I would use hosted LLM APIs or small local models rather than attempting to run or train large models locally. API usage may incur costs, so experiments should have strict token and execution budgets.

## **16. What to build first vs. later**

| MVP — essential             | Advanced version                |
| --------------------------- | ------------------------------- |
| One target agent            | Multiple model providers        |
| Python CLI                  | React dashboard                 |
| Simulated email workspace   | Multiple simulated environments |
| 20–30 security tests        | Hundreds of benchmark cases     |
| Deterministic policy engine | ML-assisted risk prediction     |
| JSON execution traces       | PostgreSQL experiment storage   |
| Sequential execution        | Redis and Celery workers        |
| Basic metrics               | Statistical evaluation          |
| Pytest                      | CI/CD and observability         |

## **17. How this helps your resume**

This project can demonstrate capabilities relevant to multiple roles:

- **AI Engineer:** LLMs, agents, evaluation, ML classifiers.
- **Backend Engineer:** APIs, asynchronous processing, distributed workers.
- **AI Infrastructure Engineer:** Model orchestration, monitoring, benchmarking.
- **Security Engineer:** Authorization, threat modeling, policy enforcement.
- **Software Engineer:** System design, testing, architecture and performance.

Your existing projects already demonstrate full-stack development. This one can demonstrate deeper systems engineering and AI security knowledge.

**My recommendation is to spend roughly 75% of your development effort on the core engine, 15% on backend infrastructure, and 10% on the frontend.**

The architecture, technology choices, project name, and six-week timeline are my proposed defaults, not fixed requirements. The biggest constraints are model API costs, evaluation quality, and keeping the security tests safely isolated.

Do not start with React, PostgreSQL or Redis. Start with a Python agent, a simulated workspace, one security test, and one deterministic evaluator. Everything else should grow around that working foundation.