import os

# Turns on the demo sign-in buttons, turns uploads off and lowers the request size limit.
# WARNING: it also empties the database at startup.
DEMO_MODE = os.getenv("DEMO_MODE") == "1"
# How long a visitor's copy of the sample data is kept, and how many copies are kept at most
DEMO_RESET_SECONDS = int(os.getenv("DEMO_RESET_SECONDS", 6 * 60 * 60))
DEMO_MAX_SANDBOXES = int(os.getenv("DEMO_MAX_SANDBOXES", 200))

# Largest request body accepted, uploads included.
MAX_BODY_BYTES = 64 * 1024 if DEMO_MODE else 10 * 1024 * 1024

# Browser origins allowed to call the API from another address. The demo serves the
# frontend and the API from the same address, so it does not need any.
CORS_ORIGINS = [o.strip() for o in os.getenv(
    "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]

# The built frontend. When this folder is missing (local development) only the API is served.
FRONTEND_DIST = os.getenv("FRONTEND_DIST", os.path.join(os.path.dirname(__file__), "static"))
