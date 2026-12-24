from pathlib import Path
from pydantic import BaseModel, model_validator
import yaml


class RolePolicy(BaseModel):
    description: str


class DemoUserPolicy(BaseModel):
    demo_id: str
    email: str
    first_name: str
    last_name: str
    job_title: str
    is_visitor: bool = False
    roles: list[str] = []


class PoliciesConfig(BaseModel):
    roles: dict[str, RolePolicy]
    demo_users: list[DemoUserPolicy] = []

    @model_validator(mode="after")
    def validate_user_roles_exist(self) -> "PoliciesConfig":
        valid_roles = set(self.roles.keys())
        for user in self.demo_users:
            unknown = set(user.roles) - valid_roles
            if unknown:
                raise ValueError(
                    f"User '{user.demo_id}' references unknown roles: {sorted(unknown)}"
                )
        return self


def load_policies(path: str | Path = "config/policies.yaml") -> PoliciesConfig:
    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError(f"Policies file not found: {config_path}")

    with config_path.open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    return PoliciesConfig.model_validate(raw)
