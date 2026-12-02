import os
import logging
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError, ConfigurationError
import certifi
from dotenv import load_dotenv

# Load environment variables from .env file (project root, one level above Backend/)
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", ".env"))

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Connection configuration — driven by environment variables
# ---------------------------------------------------------------------------

MONGO_URI = os.environ.get("MONGO_URI")
if not MONGO_URI:
    raise EnvironmentError(
        "MONGO_URI environment variable is required. "
        "Set it in your .env file: MONGO_URI=mongodb+srv://..."
    )

MONGO_DATABASE = os.environ.get("MONGO_DATABASE", "project_health")

# Only enable TLS when using a MongoDB Atlas SRV URI (mongodb+srv://).
# Plain mongodb:// URIs (local instances) don't support TLS by default and
# will fail with an SSL handshake error if tls=True is forced.
_use_tls = MONGO_URI.startswith("mongodb+srv://")

try:
    client = MongoClient(
        MONGO_URI,
        tls=_use_tls,
        tlsCAFile=certifi.where() if _use_tls else None,
        serverSelectionTimeoutMS=10000,
    )
    # Trigger a lightweight command to validate connectivity at startup.
    client.admin.command("ping")
    logger.info("MongoDB connection established successfully.")
except (ConnectionFailure, ServerSelectionTimeoutError) as exc:
    raise EnvironmentError(
        "Cannot reach MongoDB. Check that MONGO_URI is correct and the "
        "database server is reachable."
    ) from exc
except ConfigurationError as exc:
    raise EnvironmentError(
        f"MongoDB configuration error: {exc}"
    ) from exc

db = client[MONGO_DATABASE]

# ---------------------------------------------------------------------------
# Collections
# ---------------------------------------------------------------------------

users_collection = db["users"]
projects_collection = db["projects"]
commits_collection = db["commits"]
pull_requests_collection = db["pull_requests"]
issues_collection = db["issues"]
sprints_collection = db["sprints"]
flags_collection = db["flags"]
reports_collection = db["reports"]
integration_credentials_collection = db["integration_credentials"]
org_settings_collection = db["org_settings"]
audit_logs_collection = db["audit_logs"]
contributors_collection = db["contributors"]
milestones_collection = db["milestones"]
ci_runs_collection = db["ci_runs"]
metric_snapshots_collection = db["metric_snapshots"]
report_schedules_collection = db["report_schedules"]
appeals_collection = db["appeals"]


# ---------------------------------------------------------------------------
# Index management
# ---------------------------------------------------------------------------

def verify_user_unique_index():
    """
    Verify that the required unique index on users.email_normalized is active.
    This check runs outside the broad exception handler of ensure_indexes().
    Application startup is aborted if the index is missing or misconfigured.
    """
    try:
        indexes = list(users_collection.list_indexes())
    except Exception as exc:
        raise RuntimeError(f"Failed to inspect indexes on users collection: {exc}") from exc

    for idx in indexes:
        idx_name = idx.get("name")
        key_dict = dict(idx.get("key", {}))

        # Check for our exact expected index
        if idx_name == "uniq_users_email_normalized":
            if key_dict != {"email_normalized": 1}:
                raise RuntimeError(
                    f"Index 'uniq_users_email_normalized' has invalid key pattern: {key_dict}. "
                    "Expected {'email_normalized': 1}. Refusing application startup."
                )
            if not idx.get("unique", False):
                raise RuntimeError(
                    "Index 'uniq_users_email_normalized' exists but is NOT unique! "
                    "Data uniqueness cannot be guaranteed. Refusing application startup."
                )
            if idx.get("sparse", False):
                raise RuntimeError(
                    "Index 'uniq_users_email_normalized' has sparse=True. "
                    "A sparse unique index does not enforce uniqueness on documents where the "
                    "field is absent, which violates the B2 uniqueness guarantee. "
                    "Manual operator intervention required. Refusing application startup."
                )
            if "partialFilterExpression" in idx:
                raise RuntimeError(
                    "Index 'uniq_users_email_normalized' has a partialFilterExpression. "
                    "A partial unique index does not enforce uniqueness across all documents, "
                    "which violates the B2 uniqueness guarantee. "
                    "Manual operator intervention required. Refusing application startup."
                )
            logger.info("Verified active unique index 'uniq_users_email_normalized' on users collection.")
            return

        # Check if an index exists with the same key but different name
        if key_dict == {"email_normalized": 1}:
            raise RuntimeError(
                f"Conflicting index '{idx_name}' found on users.email_normalized. "
                "Expected exact index name 'uniq_users_email_normalized'. "
                "Manual operator intervention required. Refusing application startup."
            )

    raise RuntimeError(
        "FATAL: Required unique index 'uniq_users_email_normalized' on users.email_normalized is missing! "
        "Application cannot start without database uniqueness enforcement. "
        "Run 'python -m Backend.scripts.migrate_b2_email_uniqueness --apply' to create and backfill."
    )


def ensure_indexes():
    """
    Create required database indexes and verify user unique constraint.
    Call once at application startup (e.g. in FastAPI lifespan).
    """
    try:
        contributors_collection.create_index(
            [("projectId", 1), ("github_username", 1)],
            unique=True,
            background=True,
        )
        pull_requests_collection.create_index(
            [("projectId", 1), ("number", 1)],
            unique=True,
            background=True,
        )
        issues_collection.create_index(
            [("projectId", 1), ("number", 1)],
            unique=True,
            background=True,
        )
        milestones_collection.create_index(
            [("projectId", 1), ("milestone_id", 1)],
            unique=True,
            background=True,
        )
        ci_runs_collection.create_index(
            [("projectId", 1), ("run_id", 1)],
            unique=True,
            background=True,
        )
        metric_snapshots_collection.create_index(
            [("projectId", 1), ("calculatedAt", 1)],
            background=True,
        )
        commits_collection.create_index(
            [("projectId", 1), ("sha", 1)],
            unique=True,
            background=True,
        )
        projects_collection.create_index(
            [("ownerId", 1)],
            background=True,
        )
        projects_collection.create_index(
            [("members.userId", 1)],
            background=True,
        )
        # Issues: one document per (projectId, github_id). The partial filter
        # ignores legacy issue documents that have no github_id, so creating
        # this index can never fail because of older manually-created data.
        issues_collection.create_index(
            [("projectId", 1), ("github_id", 1)],
            unique=True,
            background=True,
            partialFilterExpression={"github_id": {"$exists": True}},
        )
        # Reports: newest-first history per project (projectId, generatedAt DESC).
        reports_collection.create_index(
            [("projectId", 1), ("generatedAt", -1)],
            background=True,
        )
        # Report schedules: per-project status lookups for the scheduler.
        report_schedules_collection.create_index(
            [("projectId", 1), ("status", 1)],
            background=True,
        )
        # Appeals: project listing and approved-flag lookups.
        appeals_collection.create_index(
            [("projectId", 1), ("submittedAt", -1)],
            background=True,
        )
        appeals_collection.create_index(
            [("projectId", 1), ("status", 1), ("flagId", 1)],
            background=True,
        )
        # Audit logs: compound index (timestamp: -1, resourceType: 1) for fast chronological/resource filtering.
        audit_logs_collection.create_index(
            [("timestamp", -1), ("resourceType", 1)],
            background=True,
        )
        # Audit logs: TTL index for 90-day retention policy compliance (90 days = 7,776,000 seconds).
        audit_logs_collection.create_index(
            [("timestamp", 1)],
            expireAfterSeconds=90 * 24 * 60 * 60,
            background=True,
        )
        logger.info("General database indexes ensured.")
    except Exception as exc:  # pragma: no cover
        # Non-fatal: general indexes may already exist or be created on the next startup.
        logger.warning("Could not ensure general database indexes: %s", exc)

    # Critical uniqueness verification: strictly outside the non-fatal handler
    verify_user_unique_index()
