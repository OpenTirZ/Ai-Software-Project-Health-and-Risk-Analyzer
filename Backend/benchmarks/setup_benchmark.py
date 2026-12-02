
import os
from datetime import datetime, timedelta, timezone
from bson import ObjectId

from Backend import database, persistence
from Backend.auth.security import create_access_token

EXPECTED_DB = "issue185_benchmark_test"
if database.db.name != EXPECTED_DB:
    raise RuntimeError(
        f"Unsafe database: {database.db.name}. Expected {EXPECTED_DB}."
    )

if not os.environ.get("JWT_SECRET_KEY"):
    raise RuntimeError("JWT_SECRET_KEY is not configured.")

now = datetime.now(timezone.utc)

# 1. Create or reuse the benchmark user.
email = "benchmark-185@gmail.com"
user = persistence.get_user_by_email(email)

if user:
    user_id = str(user["_id"])
else:
    user_id = persistence.create_user({
        "name": "Issue 185 Benchmark User",
        "email": email,
        "password_hash": "not-used-for-benchmark",
        "role": "developer",
        "is_active": True,
        "createdAt": now.isoformat(),
    })

user_oid = ObjectId(user_id)

# 2. Create or reuse the benchmark project.
project_name = "Issue 185 API Benchmark Project"
project = database.projects_collection.find_one({"name": project_name})

if project:
    project_oid = project["_id"]
    database.projects_collection.update_one(
        {"_id": project_oid},
        {"$set": {
            "ownerId": user_oid,
            "members": [{"userId": user_oid, "role": "owner"}],
            "status": "active",
            "is_active": True,
        }},
    )
else:
    project_oid = ObjectId()
    database.projects_collection.insert_one({
        "_id": project_oid,
        "name": project_name,
        "description": "Synthetic data for GitHub issue 185 API benchmarks.",
        "ownerId": user_oid,
        "repo_url": "https://github.com/example/issue185-benchmark",
        "default_branch": "main",
        "members": [{"userId": user_oid, "role": "owner"}],
        "status": "active",
        "is_active": True,
        "createdAt": now,
        "updatedAt": now,
    })

# 3. Clear only this benchmark project's previous telemetry.
for collection_name in (
    "commits", "pull_requests", "issues",
    "contributors", "sprints", "flags", "appeals",
):
    database.db[collection_name].delete_many({"projectId": project_oid})

# 4. Generate 1,000 commits across 10 contributors.
authors = [f"benchmark-dev-{i}" for i in range(10)]
commits = []

for i in range(1000):
    author = authors[i % len(authors)]
    commits.append({
        "projectId": project_oid,
        "sha": f"issue185-benchmark-{i:040x}",
        "short_sha": f"bench{i:04d}",
        "author": author,
        "github_username": author,
        "timestamp": now - timedelta(hours=i),
        "message": f"Synthetic benchmark commit {i}",
        "additions": 10 + (i % 50),
        "deletions": 2 + (i % 20),
        "total_changes": 12 + (i % 70),
        "repository": "issue185-benchmark",
        "repository_url": "https://github.com/example/issue185-benchmark",
        "branch": "main",
        "default_branch": "main",
        "updated_at": now,
    })

database.commits_collection.insert_many(commits)

# 5. Generate 150 pull requests.
pull_requests = []
for i in range(150):
    pull_requests.append({
        "projectId": project_oid,
        "number": i + 1,
        "title": f"Benchmark pull request {i + 1}",
        "state": "open" if i % 3 else "closed",
        "created_at": now - timedelta(days=(i % 60)),
        "updated_at": now - timedelta(hours=(i % 48)),
        "author": authors[i % len(authors)],
        "additions": 20 + i,
        "deletions": 5 + i,
    })

database.pull_requests_collection.insert_many(pull_requests)

# 6. Generate 200 issues.
issues = []
for i in range(200):
    issues.append({
        "projectId": project_oid,
        "github_id": 185000 + i,
        "number": i + 1,
        "title": f"Benchmark issue {i + 1}",
        "state": "open" if i % 4 else "closed",
        "created_at": now - timedelta(days=(i % 45)),
        "updated_at": now - timedelta(days=(i % 30)),
        "comments_count": i % 8,
        "labels": ["benchmark"],
    })

database.issues_collection.insert_many(issues)

# 7. Generate 10 contributors.
contributors = []
for i, author in enumerate(authors):
    contributors.append({
        "projectId": project_oid,
        "github_username": author,
        "github_id": 185000 + i,
        "avatar_url": "",
        "profile_url": f"https://github.com/{author}",
        "type": "User",
        "contributions": 100 - (i * 5),
        "updated_at": now,
    })

database.contributors_collection.insert_many(contributors)

# 8. Generate sprint records.
sprints = [
    {
        "projectId": project_oid,
        "name": f"Benchmark Sprint {i + 1}",
        "status": "completed" if i < 2 else "active",
        "total_points": 100,
        "completed_points": 75 if i < 2 else 40,
        "start_date": now - timedelta(days=30 - i * 7),
        "end_date": now + timedelta(days=14 + i * 7),
    }
    for i in range(3)
]

database.sprints_collection.insert_many(sprints)

# 9. Create an authentication token.
token = create_access_token({
    "sub": user_id,
    "role": "developer",
})

# 10. Verify the inserted records.
counts = {
    "commits": database.commits_collection.count_documents(
        {"projectId": project_oid}
    ),
    "pull_requests": database.pull_requests_collection.count_documents(
        {"projectId": project_oid}
    ),
    "issues": database.issues_collection.count_documents(
        {"projectId": project_oid}
    ),
    "contributors": database.contributors_collection.count_documents(
        {"projectId": project_oid}
    ),
    "sprints": database.sprints_collection.count_documents(
        {"projectId": project_oid}
    ),
}

print("\nBenchmark setup completed.")
print("Database:", database.db.name)
print("User ID:", user_id)
print("Project ID:", str(project_oid))
print("Records:", counts)
print("\nSave these locally for the benchmark:")
token_path = "/tmp/issue185_benchmark_token"
with open(token_path, "w") as token_file:
    token_file.write(token)

os.chmod(token_path, 0o600)

print("BENCHMARK_PROJECT_ID=" + str(project_oid))
print("Token saved securely to:", token_path)
