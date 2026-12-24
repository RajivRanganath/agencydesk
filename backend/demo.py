"""Accounts offered as one-click sign-in on the live demo. They are created by seed.py."""

DEMO_PASSWORD = "password"

DEMO_ACCOUNTS = [
    {"label": "Agency admin", "email": "admin@agencyone.com",
     "description": "Maya at Northlight Studio. Every project and task, internal ones included."},
    {"label": "Team member", "email": "member@agencyone.com",
     "description": "Arjun at Northlight Studio. Only the projects he is assigned to."},
    {"label": "Client", "email": "contact@sharedclient.com",
     "description": "Elena at Fernhill Coffee, a client of both agencies. No internal tasks or logged time."},
    {"label": "Other agency admin", "email": "admin@agencytwo.com",
     "description": "Tomas at Harbour Digital. None of Northlight Studio's data."},
]
