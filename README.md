# AURA: Autonomous Understanding & Responsive Agent

AURA is an enterprise-grade, Multi-Agent AI Platform for Child Care. It uses Google's **Agent Development Kit (ADK 2.0)** for graph-based workflow orchestration and the **Model Context Protocol (MCP)** for specialized sub-agent tools. 

With AURA, parents can monitor and manage their child's health, nutrition, milestone tracking, learning progress, active play schedules, emotional wellbeing, and safety risk checklists through an impressive, glassmorphic conversational dashboard.

---

## Technical Architecture

```mermaid
graph TD
    User([Parent]) -->|Parent Queries| Frontend[Next.js Client]
    Frontend -->|Server-Sent Events| Backend[FastAPI Server]
    
    subgraph Multi-Agent Orchestrator (ADK 2.0)
        Backend -->|Workflow Run| MotherAgent[Mother Agent]
        MotherAgent -->|1. Decompose Query| Planner[Planner Node]
        Planner -->|2. Run Sub-agents| Router[Router Node]
        Router -->|Concurrently Call| ChildAgents[Health / Nutrition / Growth / Play / etc.]
        ChildAgents -->|3. Synthesize Output| Consolidator[Consolidator Node]
    end

    subgraph MCP Tooling Engine
        ChildAgents ===|mcp_client| MCPServer[MCP Server]
        MCPServer --- health_tool([health_tool])
        MCPServer --- nutrition_tool([nutrition_tool])
        MCPServer --- growth_tool([growth_tool])
        MCPServer --- learning_tool([learning_tool])
        MCPServer --- play_tool([play_tool])
        MCPServer --- emotion_tool([emotion_tool])
        MCPServer --- safety_tool([safety_tool])
    end

    subgraph Memory & Context Storage
        MotherAgent -->|Fetch Context| MemoryService[Memory Layer]
        MemoryService -->|SQL Data| DB[(PostgreSQL / SQLite)]
        MotherAgent -->|Guideline Retrieval| RAGService[RAG Engine]
        RAGService -->|Vector Embeddings| VectorDB[(ChromaDB)]
    end
```

---

## Technology Stack

- **Frontend:** Next.js (App Router), React, TypeScript, Tailwind CSS, Lucide Icons, Framer Motion.
- **Backend:** Python 3.13, FastAPI, SQLAlchemy.
- **Agent Orchestrator:** Google Agent Development Kit (ADK 2.0).
- **Tool Protocol:** Model Context Protocol (MCP SDK).
- **Data Stores:** PostgreSQL, ChromaDB, Redis.

---

## Relational Database Schema

```mermaid
erDiagram
    USERS {
        uuid id PK
        string email UNIQUE
        string hashed_password
        string full_name
    }
    CHILDREN {
        uuid id PK
        uuid parent_id FK
        string name
        date date_of_birth
        string gender
        string allergy_profile
    }
    CHAT_SESSIONS {
        uuid id PK
        uuid child_id FK
        string title
    }
    CHAT_MESSAGES {
        uuid id PK
        uuid session_id FK
        string sender_role
        string content
        json agent_metadata
    }
    GROWTH_METRICS {
        uuid id PK
        uuid child_id FK
        float height_cm
        float weight_kg
        date recorded_date
    }
    HEALTH_RECORDS {
        uuid id PK
        uuid child_id FK
        string record_type
        json data
    }
    DAILY_PLANNERS {
        uuid id PK
        uuid child_id FK
        string activity_name
        string time_slot
        boolean completed
    }

    USERS ||--o{ CHILDREN : "has"
    CHILDREN ||--o{ CHAT_SESSIONS : "owns"
    CHAT_SESSIONS ||--o{ CHAT_MESSAGES : "contains"
    CHILDREN ||--o{ GROWTH_METRICS : "tracks"
    CHILDREN ||--o{ HEALTH_RECORDS : "logs"
    CHILDREN ||--o{ DAILY_PLANNERS : "schedules"
```

---

## Local Setup & Quick Start

AURA supports a **zero-configuration local start** that runs using SQLite, an ephemeral in-memory ChromaDB, and in-memory caching. You only need your `GEMINI_API_KEY` set.

### 1. Backend Setup
1. Open a terminal and navigate to the backend folder:
   ```bash
   cd backend
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Set your environment variables in `.env` inside the workspace:
   ```env
   GEMINI_API_KEY="YOUR-API-KEY-HERE"
   GOOGLE_GENAI_USE_ENTERPRISE=FALSE
   ```
4. Run the FastAPI backend:
   ```bash
   python -m uvicorn backend.app.main:app --reload --port 8000
   ```

### 2. Frontend Setup
1. Open a new terminal and navigate to the frontend folder:
   ```bash
   cd frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Run the Next.js development server:
   ```bash
   npm run dev
   ```
4. Access the platform at [http://localhost:3000](http://localhost:3000).

---

## Containerized Production Deployment

To run AURA in a full production-ready stack with PostgreSQL, Redis, and persistent ChromaDB vector storage:

1. Ensure Docker and Docker Compose are installed.
2. Run the services from the root directory:
   ```bash
   docker-compose up --build
   ```
3. Access the Next.js production frontend at [http://localhost:3000](http://localhost:3000).
4. The backend FastAPI service is available at [http://localhost:8000](http://localhost:8000).
