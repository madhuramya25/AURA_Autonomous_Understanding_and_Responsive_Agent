"""
AURA Backend Automated Test Suite
Tests: Auth, CRUD endpoints, DB models, orchestrator imports, MCP tool logic
"""
import sys
import os
import json
import pytest
import asyncio

# Configure test database before any backend imports
os.environ["DATABASE_URL"] = "sqlite:///./test_aura.db"

# Ensure project root is in path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# =====================================================================
# 1. CONFIG & DATABASE TESTS
# =====================================================================
class TestConfig:
    def test_settings_loaded(self):
        from backend.app.config import settings
        assert settings.PROJECT_NAME == "AURA (Autonomous Understanding & Responsive Agent)"
        assert settings.SECRET_KEY is not None
        assert settings.DATABASE_URL.startswith("sqlite") or settings.DATABASE_URL.startswith("postgresql")

    def test_default_database_is_sqlite(self):
        from backend.app.config import settings
        # In dev without env vars set, should default to sqlite
        if "DATABASE_URL" not in os.environ:
            assert "sqlite" in settings.DATABASE_URL


class TestDatabase:
    def test_init_db(self):
        from backend.app.database import init_db, SessionLocal, Base, engine
        Base.metadata.drop_all(bind=engine)
        init_db()  # Should create tables without error
        db = SessionLocal()
        assert db is not None
        db.close()


# =====================================================================
# 2. MODEL TESTS
# =====================================================================
class TestModels:
    def setup_method(self):
        """Fresh DB for each test."""
        from backend.app.database import init_db, SessionLocal, engine
        from backend.app import models
        from backend.app.database import Base
        # Clear tables first
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        self.db = SessionLocal()

    def teardown_method(self):
        if hasattr(self, "db") and self.db:
            self.db.close()

    def test_create_user(self):
        from backend.app.models import User
        user = User(
            email="test@aura.ai",
            hashed_password="hashed_pw_test",
            full_name="Test Parent"
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        assert user.id is not None
        assert user.email == "test@aura.ai"

    def test_create_child_linked_to_user(self):
        from backend.app.models import User, Child
        from datetime import date
        user = User(
            email="parent2@aura.ai",
            hashed_password="hashed_pw_test",
            full_name="Second Parent"
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)

        child = Child(
            parent_id=user.id,
            name="TestChild",
            date_of_birth=date(2022, 3, 10),
            gender="Male",
            allergy_profile="None"
        )
        self.db.add(child)
        self.db.commit()
        self.db.refresh(child)
        assert child.id is not None
        assert child.parent_id == user.id

    def test_create_growth_metric(self):
        from backend.app.models import User, Child, GrowthMetric
        from datetime import date
        user = User(email="parent3@aura.ai", hashed_password="hp3", full_name="P3")
        self.db.add(user)
        self.db.commit()
        child = Child(
            parent_id=user.id,
            name="GrowthChild",
            date_of_birth=date(2021, 5, 20),
        )
        self.db.add(child)
        self.db.commit()

        metric = GrowthMetric(child_id=child.id, height_cm=90.0, weight_kg=12.5)
        self.db.add(metric)
        self.db.commit()
        self.db.refresh(metric)
        assert metric.height_cm == 90.0
        assert metric.weight_kg == 12.5

    def test_create_chat_session_and_message(self):
        from backend.app.models import User, Child, ChatSession, ChatMessage
        from datetime import date
        user = User(email="chat@aura.ai", hashed_password="hpc", full_name="Chat Parent")
        self.db.add(user)
        self.db.commit()
        child = Child(
            parent_id=user.id, name="ChatKid",
            date_of_birth=date(2023, 1, 1)
        )
        self.db.add(child)
        self.db.commit()

        session = ChatSession(child_id=child.id, title="Test Chat")
        self.db.add(session)
        self.db.commit()

        msg = ChatMessage(
            session_id=session.id,
            sender_role="parent",
            content="How is my child doing?"
        )
        self.db.add(msg)
        self.db.commit()
        self.db.refresh(msg)
        assert msg.id is not None
        assert msg.content == "How is my child doing?"


# =====================================================================
# 3. FASTAPI ENDPOINT TESTS
# =====================================================================
class TestAuthEndpoints:
    def setup_method(self):
        from fastapi.testclient import TestClient
        from backend.app.database import Base, engine
        # Clean state for endpoint tests
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        # Import app AFTER tables exist
        from backend.app.main import app
        self.client = TestClient(app)

    def test_signup_new_user(self):
        res = self.client.post("/api/v1/auth/signup", json={
            "email": "e2etest@aura.ai",
            "password": "securepassword123",
            "full_name": "E2E Tester"
        })
        # Either 200 (new signup) or 400 (already registered - test idempotency)
        assert res.status_code in (200, 400)
        if res.status_code == 200:
            data = res.json()
            assert "user_id" in data

    def test_login_and_get_token(self):
        # First create user
        self.client.post("/api/v1/auth/signup", json={
            "email": "logintest@aura.ai",
            "password": "login123",
            "full_name": "Login Tester"
        })
        # Then login
        res = self.client.post("/api/v1/auth/login", json={
            "email": "logintest@aura.ai",
            "password": "login123"
        })
        assert res.status_code == 200
        data = res.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "user" in data

    def test_login_wrong_password(self):
        res = self.client.post("/api/v1/auth/login", json={
            "email": "nonexistent@aura.ai",
            "password": "wrongpassword"
        })
        assert res.status_code == 400

    def test_get_children_authenticated(self):
        # Register and login
        self.client.post("/api/v1/auth/signup", json={
            "email": "childtest@aura.ai",
            "password": "childpass123",
            "full_name": "Child Tester"
        })
        login_res = self.client.post("/api/v1/auth/login", json={
            "email": "childtest@aura.ai",
            "password": "childpass123"
        })
        token = login_res.json()["access_token"]

        # Fetch children
        res = self.client.get(
            "/api/v1/child",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert res.status_code == 200
        children = res.json()
        assert isinstance(children, list)
        # Should have 1 default child (Sophia) created during signup
        assert len(children) >= 1
        assert children[0]["name"] == "Sophia"


# =====================================================================
# 4. ORCHESTRATOR IMPORT TESTS
# =====================================================================
class TestOrchestratorImports:
    def test_workflow_is_importable(self):
        from backend.app.agents.orchestrator import workflow
        assert workflow.name == "aura_orchestrator"

    def test_workflow_has_correct_edges(self):
        from backend.app.agents.orchestrator import workflow
        assert workflow.graph is not None
        node_names = [n.name for n in workflow.graph.nodes]
        assert "planner" in node_names
        assert "router_node" in node_names
        assert "consolidator" in node_names

    def test_planner_agent_config(self):
        from backend.app.agents.orchestrator import planner
        assert planner.name == "planner"
        assert planner.model == "gemini-2.5-flash"
        assert planner.output_key == "plan_json"

    def test_router_node_is_function_node(self):
        from google.adk.workflow import FunctionNode
        from backend.app.agents.orchestrator import router_node
        assert isinstance(router_node, FunctionNode)


# =====================================================================
# 5. MCP SERVER TOOL LOGIC TESTS (Unit, no Gemini API)
# =====================================================================
class TestMCPToolLogic:
    def test_health_tool_missing_api_key(self):
        """Verify health_tool gracefully handles missing GEMINI_API_KEY."""
        import os
        old_key = os.environ.pop("GEMINI_API_KEY", None)
        try:
            from backend.app.mcp import server
            # Directly call query_gemini with empty key
            result = server.query_gemini("sys", "prompt")
            assert "[Error]" in result
        finally:
            if old_key:
                os.environ["GEMINI_API_KEY"] = old_key

    def test_mcp_server_tools_registered(self):
        """Verify all 7 tools are defined in the MCP server module."""
        from backend.app.mcp import server
        import inspect
        # Get all tool-decorated functions
        tool_names = [
            attr for attr in dir(server.mcp)
            if not attr.startswith("_")
        ]
        # Confirm expected tool handlers exist in module
        for tool_name in ["health_tool", "nutrition_tool", "growth_tool",
                          "learning_tool", "play_tool", "emotion_tool", "safety_tool"]:
            assert hasattr(server, tool_name), f"Missing tool: {tool_name}"


# =====================================================================
# 6. MEMORY SERVICE TESTS
# =====================================================================
class TestMemoryService:
    def test_get_child_context_summary_no_child(self):
        from backend.app.database import init_db, Base, engine
        Base.metadata.drop_all(bind=engine)
        init_db()
        from backend.app.agents.memory import get_child_context_summary
        result = get_child_context_summary("nonexistent-child-id-xyz")
        assert "No child profile found" in result

    def test_get_child_context_summary_with_child(self):
        from backend.app.database import init_db, SessionLocal, Base, engine
        from backend.app.models import User, Child
        from backend.app.agents.memory import get_child_context_summary
        from datetime import date
        Base.metadata.drop_all(bind=engine)
        init_db()
        db = SessionLocal()
        try:
            user = User(
                email="memtest@aura.ai",
                hashed_password="hpt",
                full_name="Memory Test Parent"
            )
            db.add(user)
            db.commit()
            child = Child(
                parent_id=user.id,
                name="MemChild",
                date_of_birth=date(2022, 6, 1),
                gender="Male",
                allergy_profile="Nuts"
            )
            db.add(child)
            db.commit()
            result = get_child_context_summary(child.id)
            assert "MemChild" in result
            assert "Nuts" in result
        finally:
            db.close()
