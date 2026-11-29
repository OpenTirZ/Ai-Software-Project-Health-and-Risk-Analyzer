#!/usr/bin/env python3
"""
Export complete OpenAPI 3.1.0 specification and JSON schema from FastAPI app.
Part of IT314 Course Project System & API Documentation Deliverable.
"""
import os
import sys
import json
from unittest.mock import MagicMock
import pymongo

# Mock MongoDB ping before importing Backend modules
mock_client = MagicMock()
mock_client.admin.command.return_value = {"ok": 1}
pymongo.MongoClient = lambda *args, **kwargs: mock_client

# Mock xhtml2pdf if not installed
for mod in ["xhtml2pdf", "xhtml2pdf.pisa"]:
    if mod not in sys.modules:
        sys.modules[mod] = MagicMock()

os.environ.setdefault("JWT_SECRET_KEY", "doc-export-secret-key-32-chars-minimum")
os.environ.setdefault("MONGO_URI", "mongodb://localhost:27017/project_health")
os.environ.setdefault("MONGO_DATABASE", "project_health")

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from Backend.main import app

def export_openapi():
    output_dir = os.path.join(PROJECT_ROOT, "documents")
    os.makedirs(output_dir, exist_ok=True)
    json_path = os.path.join(output_dir, "openapi.json")

    schema = app.openapi()
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(schema, f, indent=2)

    total_paths = len(schema.get("paths", {}))
    total_endpoints = sum(len(methods) for methods in schema.get("paths", {}).values())
    print(f"Exported OpenAPI specification to {json_path}")
    print(f"Total Routes: {total_paths} paths, {total_endpoints} operations")
    return schema

if __name__ == "__main__":
    export_openapi()
