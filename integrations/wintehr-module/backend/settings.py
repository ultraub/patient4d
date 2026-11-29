"""Settings owned by the Patient4D module (WintEHR docs/MODULES.md, `settings`).

Discovered when the module's routers register; shown on the Command Center's
Settings tab. Keys must start with `module.patient4d.`.
"""

from api.command_center.settings_registry import SettingDefinition

SETTINGS = [
    SettingDefinition(
        key="module.patient4d.api_url",
        type="str",
        default="http://localhost:8010",
        tier="live",
        label="Patient4D API address",
        description=(
            "Base URL of the Patient4D API process that this module forwards to. "
            "From inside Docker the host machine is http://host.docker.internal:8010."
        ),
        used_by="api/patient4d/router.py (every /api/patient4d request)",
        env_var="PATIENT4D_API_URL",
    ),
]
