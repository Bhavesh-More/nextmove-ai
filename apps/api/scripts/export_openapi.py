"""Write the FastAPI OpenAPI schema (the shared contract for web and mobile) to a file."""

import json
import sys

from app.core.config import Settings
from app.main import create_app

app = create_app(Settings(database_url="postgresql+asyncpg://x:x@localhost/x", app_env="test"))
with open(sys.argv[1], "w") as f:
    json.dump(app.openapi(), f, indent=1)
    f.write("\n")
print("wrote", sys.argv[1])
