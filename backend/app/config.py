"""
backend/app/config.py
Pydantic-Settings configuration for AI-HMS backend.
Cross-platform, hardware-agnostic configuration with dynamic paths and LLM provider settings.
"""
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from pydantic import Field, PrivateAttr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Process-level immutable registry mapping instance IDs to sealed baseline environments.
# Cannot be mutated via object.__setattr__ or __dict__ access on Settings instances.
_SEALED_INSTANCE_ENVIRONMENTS: Dict[int, str] = {}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    APP_NAME: str = "AI-HMS Backend"
    APP_VERSION: str = "2.0.0"
    ENVIRONMENT: Literal["development", "test", "staging", "production"] = Field(
        default="production",
        description="Application runtime environment. Defaults to production (fail-closed)."
    )
    DEBUG: bool = False
    DEMO_MODE: bool = Field(
        default=False,
        description="Demo mode flag. Must be False by default and cannot be enabled in production."
    )
    ENABLE_DEMO_AUTH: bool = Field(
        default=False,
        description="Explicit toggle for development-only demo authentication. Strictly forbidden in production."
    )

    # Immutability tracking for security-critical attributes
    _initial_environment: str = PrivateAttr(default="")
    _locked: bool = PrivateAttr(default=False)

    # Database Settings
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://postgres:postgres@127.0.0.1:5432/ai_hms",
        description="AsyncPG database connection URL"
    )

    # Dynamic Cross-Platform Storage Paths
    DATA_MOUNT_DIR: Path = Path("./data")
    MODEL_ARTIFACTS_DIR: Path = Path("./data/artifacts")
    IMAGE_UPLOADS_DIR: Path = Path("./data/uploads")

    # LLM Provider Configuration (SEC-003: Local-first Ollama strict default + explicit cloud enablement)
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-2.5-flash"
    OLLAMA_BASE_URL: str = "http://127.0.0.1:11434"
    OLLAMA_MODEL: str = "qwen3:4b"
    OLLAMA_EMBEDDING_MODEL: str = "nomic-embed-text"
    OLLAMA_TIMEOUT_SECONDS: float = Field(
        default=120.0,
        description="Timeout in seconds for Ollama LLM inference"
    )
    EMBEDDING_DIM: int = 768
    LLM_PROVIDER: Literal["ollama", "gemini"] = "ollama"
    ENABLE_CLOUD_LLM: bool = False

    # JWT Authentication Secrets (SEC-002: Hardened, purpose-separated, cryptographically strong)
    JWT_SECRET_KEY: Optional[str] = Field(
        default=None,
        description="Explicit secret key for signing and verifying JWT access tokens (minimum 256 bits of entropy)."
    )
    JWT_REFRESH_SECRET_KEY: Optional[str] = Field(
        default=None,
        description="Explicit secret key for signing and verifying JWT refresh tokens (minimum 256 bits of entropy)."
    )
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    REFRESH_REUSE_GRACE_SECONDS: int = Field(
        default=10,
        description="Grace window in seconds where concurrent use of an already-rotated refresh token returns REFRESH_RACE instead of revoking the token family (0-30s)."
    )
    TRUSTED_PROXY_COUNT: int = Field(
        default=0,
        description="Number of trusted reverse proxies appending to X-Forwarded-For (0-5). When > 0, selects the Nth hop from the right."
    )
    TRUST_FORWARDED_FOR: bool = Field(
        default=False,
        description="Deprecated alias mapping True -> TRUSTED_PROXY_COUNT=1 when TRUSTED_PROXY_COUNT is 0."
    )

    # Hospital Operational Configuration (APPT-002)
    HOSPITAL_TIMEZONE: str = Field(
        default="Asia/Kolkata",
        description="Configured hospital timezone for clinical OPD scheduling and working hours (default: Asia/Kolkata)."
    )

    # CORS Configuration
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000"
    ]

    @model_validator(mode="after")
    def validate_security_and_storage(self) -> "Settings":
        """
        1. Fail-closed security validation:
           Strictly prevents production and staging startup if demo mode or demo auth is enabled.
        2. Dynamic directory derivation:
           If DATA_MOUNT_DIR is customized, update dependent relative paths.
        3. Lock security-critical initial configuration.
        """
        if self.ENVIRONMENT in ("production", "staging"):
            if self.DEMO_MODE or self.ENABLE_DEMO_AUTH:
                raise ValueError(
                    f"CRITICAL SECURITY CONFIGURATION ERROR: DEMO_MODE and ENABLE_DEMO_AUTH "
                    f"cannot be enabled when ENVIRONMENT is '{self.ENVIRONMENT}'. Startup aborted."
                )
            if self.DEBUG:
                raise ValueError(
                    f"CRITICAL SECURITY CONFIGURATION ERROR: DEBUG cannot be enabled "
                    f"when ENVIRONMENT is '{self.ENVIRONMENT}'. Startup aborted."
                )
            if not self.CORS_ORIGINS or not any(str(origin).strip() for origin in self.CORS_ORIGINS):
                raise ValueError(
                    f"CRITICAL SECURITY CONFIGURATION ERROR: CORS_ORIGINS cannot be empty "
                    f"when ENVIRONMENT is '{self.ENVIRONMENT}'. Startup aborted."
                )
            if any(str(origin).strip() == "*" for origin in self.CORS_ORIGINS):
                raise ValueError(
                    f"CRITICAL SECURITY CONFIGURATION ERROR: Wildcard CORS origin '*' is forbidden "
                    f"when ENVIRONMENT is '{self.ENVIRONMENT}'. Startup aborted."
                )

        if self.REFRESH_REUSE_GRACE_SECONDS < 0 or self.REFRESH_REUSE_GRACE_SECONDS > 30:
            raise ValueError(
                f"CRITICAL SECURITY CONFIGURATION ERROR: REFRESH_REUSE_GRACE_SECONDS must be between 0 and 30 "
                f"(got {self.REFRESH_REUSE_GRACE_SECONDS})."
            )

        if self.TRUSTED_PROXY_COUNT < 0 or self.TRUSTED_PROXY_COUNT > 5:
            raise ValueError(
                f"CRITICAL SECURITY CONFIGURATION ERROR: TRUSTED_PROXY_COUNT must be between 0 and 5 "
                f"(got {self.TRUSTED_PROXY_COUNT})."
            )

        default_base = Path("./data")
        if self.DATA_MOUNT_DIR != default_base:
            if self.MODEL_ARTIFACTS_DIR == Path("./data/artifacts"):
                self.MODEL_ARTIFACTS_DIR = self.DATA_MOUNT_DIR / "artifacts"
            if self.IMAGE_UPLOADS_DIR == Path("./data/uploads"):
                self.IMAGE_UPLOADS_DIR = self.DATA_MOUNT_DIR / "uploads"

        # SEC-002: Strict Cryptographic Key Hardening for JWT Signing
        prohibited_jwt_secrets = {
            "aihms-secret-key-production-hardened-2026-v2-secure",
            "secret",
            "secretkey",
            "jwt_secret",
            "jwt-secret",
            "jwt_secret_key",
            "password",
            "changeme",
            "12345678",
            "admin",
            "development",
            "production",
            "test",
        }

        # 1. Access Token Secret (JWT_SECRET_KEY) Validation
        if not self.JWT_SECRET_KEY or not self.JWT_SECRET_KEY.strip():
            raise ValueError(
                "CRITICAL SECURITY CONFIGURATION ERROR: JWT_SECRET_KEY must be explicitly configured. "
                "Hardcoded defaults, empty secrets, and silent fallbacks are strictly forbidden."
            )

        clean_access_key = self.JWT_SECRET_KEY.strip()
        if clean_access_key.lower() in prohibited_jwt_secrets or "aihms-secret-key" in clean_access_key.lower():
            raise ValueError(
                "CRITICAL SECURITY CONFIGURATION ERROR: JWT_SECRET_KEY matches a known compromised or insecure default value. "
                "A secure, cryptographically random key with at least 256 bits of entropy is required."
            )

        if len(clean_access_key) < 32:
            raise ValueError(
                f"CRITICAL SECURITY CONFIGURATION ERROR: JWT_SECRET_KEY must provide at least 256 bits of entropy "
                f"(minimum 32 characters, got {len(clean_access_key)})."
            )

        # 2. Refresh Token Secret (JWT_REFRESH_SECRET_KEY) Validation
        if self.ENVIRONMENT in ("production", "staging"):
            if not self.JWT_REFRESH_SECRET_KEY or not self.JWT_REFRESH_SECRET_KEY.strip():
                raise ValueError(
                    "CRITICAL SECURITY CONFIGURATION ERROR: JWT_REFRESH_SECRET_KEY is mandatory in production and staging environments."
                )

        if self.JWT_REFRESH_SECRET_KEY and self.JWT_REFRESH_SECRET_KEY.strip():
            clean_refresh_key = self.JWT_REFRESH_SECRET_KEY.strip()
            if clean_refresh_key.lower() in prohibited_jwt_secrets or "aihms-secret-key" in clean_refresh_key.lower():
                raise ValueError(
                    "CRITICAL SECURITY CONFIGURATION ERROR: JWT_REFRESH_SECRET_KEY matches a known compromised or insecure default value."
                )
            if len(clean_refresh_key) < 32:
                raise ValueError(
                    f"CRITICAL SECURITY CONFIGURATION ERROR: JWT_REFRESH_SECRET_KEY must provide at least 256 bits of entropy "
                    f"(minimum 32 characters, got {len(clean_refresh_key)})."
                )
            if self.ENVIRONMENT in ("production", "staging") and clean_access_key == clean_refresh_key:
                raise ValueError(
                    "CRITICAL SECURITY CONFIGURATION ERROR: JWT_SECRET_KEY and JWT_REFRESH_SECRET_KEY must be distinct, "
                    "purpose-separated keys in production and staging."
                )
        else:
            # In isolated development and test environments, if not separately configured,
            # derive an isolated test refresh key to maintain purpose separation without destabilizing test suites.
            self.JWT_REFRESH_SECRET_KEY = f"{clean_access_key}_isolated_test_refresh_key_entropy_256"

        # SEC-003: Strict Local-First LLM Provider Enforcement
        if self.LLM_PROVIDER not in ("ollama", "gemini"):
            raise ValueError(
                f"CRITICAL SECURITY CONFIGURATION ERROR: Invalid LLM_PROVIDER '{self.LLM_PROVIDER}'. "
                "Must be either 'ollama' (default local inference) or 'gemini' (explicit cloud provider)."
            )

        if self.LLM_PROVIDER == "gemini":
            if not self.ENABLE_CLOUD_LLM:
                raise ValueError(
                    "CRITICAL SECURITY CONFIGURATION ERROR: LLM_PROVIDER is configured as 'gemini' "
                    "but ENABLE_CLOUD_LLM is False. Cloud LLM access requires explicit ENABLE_CLOUD_LLM=True."
                )
            if not self.GEMINI_API_KEY or not str(self.GEMINI_API_KEY).strip():
                raise ValueError(
                    "CRITICAL SECURITY CONFIGURATION ERROR: GEMINI_API_KEY must be provided when "
                    "LLM_PROVIDER is configured as 'gemini'."
                )

        # Record immutable baseline environment in instance and sealed process registry
        self._initial_environment = self.ENVIRONMENT
        self._locked = True
        _SEALED_INSTANCE_ENVIRONMENTS[id(self)] = self.ENVIRONMENT
        return self

    def __setattr__(self, name: str, value: Any):
        # Strict immutability protection against runtime mutation attacks once locked
        if getattr(self, "_locked", False):
            sealed_env = _SEALED_INSTANCE_ENVIRONMENTS.get(id(self), getattr(self, "_initial_environment", ""))
            current_env = getattr(self, "ENVIRONMENT", "")
            effective_env = sealed_env or current_env

            # Prevent environment downgrade away from production/staging
            if name == "ENVIRONMENT":
                if effective_env in ("production", "staging") and value != effective_env:
                    raise ValueError(
                        f"CRITICAL SECURITY CONFIGURATION ERROR: ENVIRONMENT cannot be mutated away from "
                        f"'{effective_env}' to '{value}'. Security classification is immutable."
                    )

            # SEC-002: Guard JWT Secrets against runtime weakening/tampering once locked
            if name in ("JWT_SECRET_KEY", "JWT_REFRESH_SECRET_KEY"):
                if not value or not str(value).strip():
                    raise ValueError(
                        f"CRITICAL SECURITY CONFIGURATION ERROR: {name} cannot be mutated to empty or None."
                    )
                clean_val = str(value).strip()
                if len(clean_val) < 32:
                    raise ValueError(
                        f"CRITICAL SECURITY CONFIGURATION ERROR: {name} cannot be mutated to a key with less than 256 bits of entropy."
                    )
                if clean_val.lower() in ("secret", "jwt_secret", "jwt-secret", "password", "changeme", "aihms-secret-key-production-hardened-2026-v2-secure") or "aihms-secret-key" in clean_val.lower():
                    raise ValueError(
                        f"CRITICAL SECURITY CONFIGURATION ERROR: {name} cannot be mutated to a known insecure value."
                    )

            # SEC-003: Guard LLM provider and cloud enablement against unauthorized runtime tampering
            if name == "LLM_PROVIDER" and value not in ("ollama", "gemini"):
                raise ValueError(
                    f"CRITICAL SECURITY CONFIGURATION ERROR: LLM_PROVIDER cannot be mutated to unsupported '{value}'."
                )
            if name == "LLM_PROVIDER" and value == "gemini" and not getattr(self, "ENABLE_CLOUD_LLM", False):
                raise ValueError(
                    "CRITICAL SECURITY CONFIGURATION ERROR: Cannot mutate LLM_PROVIDER to 'gemini' without ENABLE_CLOUD_LLM=True."
                )
            if name == "ENABLE_CLOUD_LLM" and bool(value) and not getattr(self, "GEMINI_API_KEY", None):
                raise ValueError(
                    "CRITICAL SECURITY CONFIGURATION ERROR: Cannot enable ENABLE_CLOUD_LLM without GEMINI_API_KEY."
                )

            # Prevent activating demo authentication flags in production/staging
            if name in ("DEMO_MODE", "ENABLE_DEMO_AUTH") and bool(value):
                if effective_env in ("production", "staging") or current_env in ("production", "staging"):
                    raise ValueError(
                        f"CRITICAL SECURITY CONFIGURATION ERROR: {name} cannot be mutated to True "
                        f"when ENVIRONMENT is initialized as '{effective_env}'."
                    )

            # Protect internal security baseline attributes from modification
            if name == "_initial_environment" and value != effective_env:
                raise ValueError(
                    f"CRITICAL SECURITY CONFIGURATION ERROR: _initial_environment is immutable."
                )
            if name == "_locked" and not bool(value):
                raise ValueError(
                    f"CRITICAL SECURITY CONFIGURATION ERROR: _locked cannot be disabled."
                )

        super().__setattr__(name, value)

    def model_copy(self, *, update: Optional[Dict[str, Any]] = None, deep: bool = False) -> "Settings":
        """
        Hardened model_copy preventing security-critical configuration overrides
        on production and staging instances.
        """
        sealed_env = _SEALED_INSTANCE_ENVIRONMENTS.get(id(self), getattr(self, "_initial_environment", self.ENVIRONMENT))
        if sealed_env in ("production", "staging") and update:
            if "ENVIRONMENT" in update and update["ENVIRONMENT"] != sealed_env:
                raise ValueError(
                    f"CRITICAL SECURITY CONFIGURATION ERROR: Cannot copy/update ENVIRONMENT away from "
                    f"'{sealed_env}' to '{update['ENVIRONMENT']}'."
                )
            if update.get("DEMO_MODE") or update.get("ENABLE_DEMO_AUTH"):
                raise ValueError(
                    f"CRITICAL SECURITY CONFIGURATION ERROR: Cannot enable demo flags via model_copy "
                    f"when initialized as '{sealed_env}'."
                )

        copied = super().model_copy(update=update, deep=deep)
        if sealed_env in ("production", "staging"):
            _SEALED_INSTANCE_ENVIRONMENTS[id(copied)] = sealed_env
        return copied

    def is_demo_auth_allowed(self) -> bool:
        """
        Determines whether demo authentication bypass is permitted.
        Requires non-production, non-staging environment, DEMO_MODE=True, and ENABLE_DEMO_AUTH=True.
        Strictly returns False in production and staging under all conditions, even if mutated.
        """
        sealed_env = _SEALED_INSTANCE_ENVIRONMENTS.get(id(self), "production")
        initial_env = getattr(self, "_initial_environment", "production")
        current_env = getattr(self, "ENVIRONMENT", "production")

        if (
            sealed_env in ("production", "staging")
            or initial_env in ("production", "staging")
            or current_env in ("production", "staging")
        ):
            return False

        return bool(self.DEMO_MODE and self.ENABLE_DEMO_AUTH and current_env in ("development", "test"))

    def get_jwt_access_secret(self) -> str:
        """
        Returns the validated access token signing secret key.
        Fails closed if missing, empty, or unconfigured.
        """
        if not self.JWT_SECRET_KEY or not str(self.JWT_SECRET_KEY).strip():
            raise ValueError("CRITICAL SECURITY ERROR: JWT_SECRET_KEY is not configured or is empty.")
        return str(self.JWT_SECRET_KEY).strip()

    def get_jwt_refresh_secret(self) -> str:
        """
        Returns the validated refresh token signing secret key.
        Fails closed if missing, empty, or unconfigured.
        """
        if not self.JWT_REFRESH_SECRET_KEY or not str(self.JWT_REFRESH_SECRET_KEY).strip():
            raise ValueError("CRITICAL SECURITY ERROR: JWT_REFRESH_SECRET_KEY is not configured or is empty.")
        return str(self.JWT_REFRESH_SECRET_KEY).strip()



settings = Settings()
