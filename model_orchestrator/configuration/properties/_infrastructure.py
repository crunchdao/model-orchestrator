import os
from typing import Annotated, Literal, Union

from pydantic import Field, field_validator

from ._base import BaseConfig as _BaseConfig

RebuildModeStringType = Literal["disabled", "from-scratch", "from-checkpoint", "if-code-modified"]


class SqliteDatabaseInfrastructureConfig(_BaseConfig):
    type: Literal["sqlite"] = "sqlite"
    path: str = Field(..., description="Path to the SQLite database.db file")


DatabaseInfrastructureConfig = Union[SqliteDatabaseInfrastructureConfig]


# ── Builder configs ──

class AwsBuilderInfrastructureConfig(_BaseConfig):
    type: Literal["aws"] = "aws"
    s3_bucket_name: str = Field("crunchdao--competition--staging", description="S3 bucket name for model submissions and resources")
    s3_endpoint_url: str = Field("", description="Endpoint of an S3-compatible storage such as Cloudflare R2 (defaults to AWS, with the role of the build)")
    s3_access_key_id: str = Field(
        default_factory=lambda: os.environ.get("S3_ACCESS_KEY_ID", ""),
        description="Read-only access key for the S3-compatible storage (defaults to S3_ACCESS_KEY_ID env var)",
    )
    s3_secret_access_key: str = Field(
        default_factory=lambda: os.environ.get("S3_SECRET_ACCESS_KEY", ""),
        description="Read-only secret key for the S3-compatible storage (defaults to S3_SECRET_ACCESS_KEY env var)",
    )
    codebuild_project_name: str = Field("model-builder", description="AWS CodeBuild project name for building models")
    ecr_repository_name: str = Field("crunchers-models-staging", description="AWS ECR name for saving models")
    docker_username: str = Field(
        default_factory=lambda: os.environ.get("DOCKER_USERNAME", ""),
        description="Docker Hub username for authenticated base image pulls (defaults to DOCKER_USERNAME env var)",
    )
    docker_token: str = Field(
        default_factory=lambda: os.environ.get("DOCKER_TOKEN", ""),
        description="Docker Hub token for authenticated base image pulls (defaults to DOCKER_TOKEN env var)",
    )


class LocalBuilderInfrastructureConfig(_BaseConfig):
    type: Literal["local"] = "local"
    submission_storage_path_format: str = Field(..., description="Submission storage path, use {id} for submission ID")
    resource_storage_path_format: str = Field(..., description="Resource storage path, use {id} for resource ID")
    rebuild_mode: RebuildModeStringType = Field("disabled", description="Force rebuild of Docker images, useful for development")

    def format_submission_storage_path(self, submission_id: int | str) -> str:
        return self.submission_storage_path_format.format(id=submission_id)

    def format_resource_storage_path(self, resource_id: int | str) -> str:
        return self.resource_storage_path_format.format(id=resource_id)


class PhalaBuilderInfrastructureConfig(_BaseConfig):
    type: Literal["phala"] = "phala"


BuilderInfrastructureConfig = Union[AwsBuilderInfrastructureConfig, LocalBuilderInfrastructureConfig, PhalaBuilderInfrastructureConfig]


# ── Runner configs ──

class AwsRunnerInfrastructureConfig(_BaseConfig):
    type: Literal["aws"] = "aws"
    max_task_restarts: int = Field(4, description="Maximum number of task restarts within the restart window before marking as FAILED")
    restart_window_hours: int = Field(24, description="Time window in hours for counting task restarts")


class LocalRunnerInfrastructureConfig(_BaseConfig):
    type: Literal["local"] = "local"
    docker_network_name: str | None = Field(
        default=None,
        description="Docker network name used by docker-compose, by default this is " +
        "the name of the directory where docker-compose.yml is located with " +
        "_default postfix, if set it is assumed the orchestrator is running in " +
        "a Docker container together with all other components, the models, and" +
        "the coordinator",
    )

    @field_validator("docker_network_name", mode="before")
    def empty_str_is_none(cls, v):
        if v in ("", "null", "None"):
            return None
        return v


class NomadRunnerInfrastructureConfig(_BaseConfig):
    type: Literal["nomad"] = "nomad"
    nomad_addr: str = Field("http://127.0.0.1:4646", description="Nomad HTTP API address")
    nomad_token: str | None = Field(None, description="Nomad ACL token for API authentication")
    datacenter: str = Field("hetzner", description="Nomad datacenter name")
    runtime: str = Field("kata", description="Docker runtime for containers (kata or runc)")
    restart_attempts: int = Field(2, description="Max restarts per allocation within restart_interval")
    restart_interval_s: int = Field(3600, description="Restart policy interval in seconds")
    restart_delay_s: int = Field(30, description="Delay between restarts in seconds")
    reschedule_attempts: int = Field(1, description="Max reschedules (new allocations) after restart policy exhausted")
    reschedule_delay_s: int = Field(60, description="Delay before rescheduling in seconds")


class PhalaRunnerInfrastructureConfig(_BaseConfig):
    type: Literal["phala"] = "phala"
    spawntee_port: int = Field(9010, description="Port where the spawntee API is exposed on the CVM")
    request_timeout: int = Field(30, description="HTTP request timeout in seconds for spawntee API calls")
    cluster_name: str = Field("", description="Name prefix for CVM discovery via Phala Cloud API (e.g. 'bird-tracker')")
    phala_api_url: str = Field("https://cloud-api.phala.network", description="Phala Cloud API base URL")
    runner_compose_path: str = Field("", description="Path to docker-compose.phala.runner.yml for auto-provisioning new runner CVMs")
    instance_type: str = Field("tdx.medium", description="Phala CVM instance type for auto-provisioned runners (e.g. tdx.small, tdx.medium, tdx.large)")
    memory_per_model_mb: int = Field(1024, description="Estimated memory per model container in MB. Used to calculate max models per CVM.")
    capacity_threshold: float = Field(0.8, description="Fraction of CVM capacity at which it reports full (0.0-1.0). Passed as CAPACITY_THRESHOLD to provisioned runner CVMs.")
    max_models: int = Field(0, description="Global maximum number of models across the entire cluster. 0 = unlimited.")
    gateway_key_path: str = Field(..., description="Path to the coordinator RSA private key file (PEM) for gateway auth signing.")


RunnerInfrastructureConfig = Union[AwsRunnerInfrastructureConfig, LocalRunnerInfrastructureConfig, PhalaRunnerInfrastructureConfig, NomadRunnerInfrastructureConfig]


class RabbitMQPublisherInfrastructureConfig(_BaseConfig):
    type: Literal["rabbitmq"] = "rabbitmq"
    url: str = Field(..., description="RabbitMQ server URL")


class WebSocketPublisherInfrastructureConfig(_BaseConfig):
    type: Literal["websocket"] = "websocket"
    address: str = Field(..., description="WebSocket bind address")
    port: int = Field(..., description="WebSocket bind port")
    ping_interval: int | None = Field(
        default=None,
        description="Interval in seconds between WebSocket keep-alive pings. If not set, pings are disabled."
    )
    ping_timeout: int | None = Field(
        default=None,
        description="Maximum time, in seconds, to wait for a pong response to a WebSocket ping before closing the connection. If not set, defaults to the WebSocket library's default."
    )


PublisherInfrastructureConfig = Union[RabbitMQPublisherInfrastructureConfig | WebSocketPublisherInfrastructureConfig]


class InfrastructureConfig(_BaseConfig):
    database: DatabaseInfrastructureConfig = Field(..., discriminator='type')
    builder: BuilderInfrastructureConfig = Field(..., discriminator='type')
    runner: RunnerInfrastructureConfig = Field(..., discriminator='type')
    publishers: list[Annotated[PublisherInfrastructureConfig, Field(..., discriminator='type')]]
