from __future__ import annotations

from enum import StrEnum

from app.models.user import UserRole


class Permission(StrEnum):
    FULL_WORKSPACE_ACCESS = "full_workspace_access"
    MANAGE_USERS = "manage_users"
    MANAGE_DATA_SOURCES = "manage_data_sources"
    RUN_SIMULATIONS = "run_simulations"
    GENERATE_REPORTS = "generate_reports"
    MANAGE_SETTINGS = "manage_settings"
    VIEW_BUSINESS_DATA = "view_business_data"
    GENERATE_GENOME = "generate_genome"
    USE_AI_DOCTOR = "use_ai_doctor"
    VIEW_GENOME = "view_genome"
    VIEW_REPORTS = "view_reports"


ROLE_PERMISSIONS: dict[UserRole, frozenset[Permission]] = {
    UserRole.OWNER: frozenset(Permission),
    UserRole.ADMIN: frozenset(
        {
            Permission.MANAGE_USERS,
            Permission.MANAGE_DATA_SOURCES,
            Permission.RUN_SIMULATIONS,
            Permission.GENERATE_REPORTS,
            Permission.VIEW_BUSINESS_DATA,
            Permission.VIEW_GENOME,
            Permission.VIEW_REPORTS,
        }
    ),
    UserRole.ANALYST: frozenset(
        {
            Permission.VIEW_BUSINESS_DATA,
            Permission.GENERATE_GENOME,
            Permission.USE_AI_DOCTOR,
            Permission.RUN_SIMULATIONS,
            Permission.GENERATE_REPORTS,
            Permission.VIEW_GENOME,
            Permission.VIEW_REPORTS,
        }
    ),
    UserRole.VIEWER: frozenset({Permission.VIEW_BUSINESS_DATA, Permission.VIEW_GENOME, Permission.VIEW_REPORTS}),
}


def role_has_permission(role: UserRole, permission: Permission) -> bool:
    return permission in ROLE_PERMISSIONS[role]
