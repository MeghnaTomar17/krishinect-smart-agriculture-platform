"""
KrishiNect - schemas/user.py

Purpose:
    User DTOs for profile and admin views.

Future Dependencies:
    - users router, UserContext on frontend

TODOs:
    - UserRead, UserUpdate with role constraints
"""

class UserReadPlaceholder:
    id: str = ""
    email: str = ""
    role: str = ""
