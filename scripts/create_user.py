"""Create a specialist or admin account (public registration only creates patients).

Usage (from services/api):  python ../../scripts/create_user.py --email a@b.com --name "Dr A" --role specialist
The password is read from a prompt, never from the command line.
"""
import argparse
import getpass
import sys

sys.path.insert(0, ".")

from sqlalchemy.orm import Session  # noqa: E402

from app.core.security import hash_password  # noqa: E402
from app.db.session import get_engine  # noqa: E402
from app.models.enums import Role  # noqa: E402
from app.models.user import SpecialistProfile, User, UserRole  # noqa: E402
from app.services.audit import record_audit  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--email", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--role", choices=[Role.SPECIALIST, Role.ADMIN], required=True)
    a = ap.parse_args()
    pw = getpass.getpass("Password (min 10 chars): ")
    if len(pw) < 10 or pw != getpass.getpass("Repeat password: "):
        sys.exit("Passwords must match and be at least 10 characters.")
    with Session(get_engine()) as db:
        user = User(email=a.email.strip().lower(), password_hash=hash_password(pw), full_name=a.name)
        user.roles.append(UserRole(role=a.role))
        db.add(user)
        db.flush()
        if a.role == Role.SPECIALIST:
            db.add(SpecialistProfile(user_id=user.id))  # stays 'pending' until an admin verifies credentials
        record_audit(db, action="user.created_by_script", entity_type="user", entity_id=str(user.id), details={"role": a.role})
        db.commit()
        print(f"Created {a.role} {user.email} ({user.id})")


if __name__ == "__main__":
    main()
