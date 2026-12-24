from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.passwords import hash_password
from app.db import SessionLocal
from app.models.role import Role
from app.models.user import User
from app.models.user_role import UserRole
from app.policies import load_policies

DEFAULT_DEMO_PASSWORD = "demo-password"

_policies = load_policies()

DEMO_USERS = [
    {
        **user.model_dump(),
        "password": DEFAULT_DEMO_PASSWORD,
    }
    for user in _policies.demo_users
]



def seed_roles(db: Session) -> None:
    policies = load_policies()

    for role_name, role_policy in policies.roles.items():
        existing_role = db.scalar(
            select(Role).where(Role.name == role_name)
        )

        if existing_role is None:
            db.add(
                Role(
                    name=role_name,
                    description=role_policy.description,
                )
            )

    db.commit()


def seed_demo_users(db: Session) -> None:
    policies = load_policies()

    for user_data in policies.demo_users:
        existing_user = db.scalar(
            select(User).where(User.email == user_data.email)
        )

        if existing_user is not None:
            continue

        roles = db.scalars(
            select(Role).where(Role.name.in_(user_data.roles))
        ).all()

        user = User(
            email=user_data.email,
            hashed_password=hash_password(DEFAULT_DEMO_PASSWORD),
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            job_title=user_data.job_title,
            is_visitor=user_data.is_visitor,
            roles=[UserRole(role=role) for role in roles],
        )

        db.add(user)

    db.commit()


def main() -> None:
    with SessionLocal() as db:
        seed_roles(db)
        seed_demo_users(db)

    print("Andino demo data seeded successfully.")


if __name__ == "__main__":
    main()
