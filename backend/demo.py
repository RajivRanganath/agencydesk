"""Accounts offered as one-click sign-in on the live demo. They are created by seed.py."""

DEMO_PASSWORD = "password"

DEMO_ACCOUNTS = [
    {"label": "Agency admin", "email": "admin@agencyone.com",
     "description": "Northlight Studio, sees everything"},
    {"label": "Team member", "email": "member@agencyone.com",
     "description": "Northlight Studio, assigned projects only"},
    {"label": "Client", "email": "contact@sharedclient.com",
     "description": "Works with both agencies, no internal tasks"},
    {"label": "Admin of another agency", "email": "admin@agencytwo.com",
     "description": "Harbour Digital, separate data"},
]
