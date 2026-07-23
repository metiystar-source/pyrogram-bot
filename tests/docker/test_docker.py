"""
test_auto_restart.py

Tests for the auto-restart logic in main.py.

Tests the configuration parsing and restart behavior
without actually running the full bot.
"""

import asyncio
import os
import pytest

from bot.core.config import settings


class TestAutoRestartConfig:

    def test_auto_restart_default(self):
        assert settings.AUTO_RESTART is True

    def test_max_restart_attempts_default(self):
        assert settings.MAX_RESTART_ATTEMPTS == 5

    def test_restart_delay_default(self):
        assert settings.RESTART_DELAY_SECONDS == 10

    def test_health_check_port_default(self):
        assert settings.HEALTH_CHECK_PORT == 8080


class TestHealthCheckConfig:

    def test_health_check_port_in_settings(self):
        assert hasattr(settings, 'HEALTH_CHECK_PORT')

    def test_auto_restart_in_settings(self):
        assert hasattr(settings, 'AUTO_RESTART')

    def test_max_restart_attempts_in_settings(self):
        assert hasattr(settings, 'MAX_RESTART_ATTEMPTS')

    def test_restart_delay_in_settings(self):
        assert hasattr(settings, 'RESTART_DELAY_SECONDS')


class TestDockerFiles:

    def test_dockerfile_exists(self):
        assert os.path.exists('Dockerfile')

    def test_docker_compose_exists(self):
        assert os.path.exists('docker-compose.yml')

    def test_docker_compose_override_exists(self):
        assert os.path.exists('docker-compose.override.yml')

    def test_dockerignore_exists(self):
        assert os.path.exists('.dockerignore')

    def test_railway_json_exists(self):
        assert os.path.exists('railway.json')

    def test_railway_toml_exists(self):
        assert os.path.exists('railway.toml')

    def test_procfile_exists(self):
        assert os.path.exists('Procfile')

    def test_entrypoint_exists(self):
        assert os.path.exists('docker/entrypoint.sh')

    def test_healthcheck_script_exists(self):
        assert os.path.exists('docker/healthcheck.sh')

    def test_entrypoint_is_executable(self):
        assert os.access('docker/entrypoint.sh', os.X_OK)

    def test_healthcheck_is_executable(self):
        assert os.access('docker/healthcheck.sh', os.X_OK)


class TestDockerfileContent:

    def test_dockerfile_uses_multi_stage(self):
        with open('Dockerfile', 'r') as f:
            content = f.read()
        assert 'AS builder' in content
        assert 'FROM python:3.12-slim' in content

    def test_dockerfile_has_non_root_user(self):
        with open('Dockerfile', 'r') as f:
            content = f.read()
        assert 'botuser' in content
        assert 'USER botuser' in content

    def test_dockerfile_has_healthcheck(self):
        with open('Dockerfile', 'r') as f:
            content = f.read()
        assert 'HEALTHCHECK' in content
        assert 'healthcheck.sh' in content

    def test_dockerfile_uses_tini(self):
        with open('Dockerfile', 'r') as f:
            content = f.read()
        assert 'tini' in content

    def test_dockerfile_installs_ffmpeg(self):
        with open('Dockerfile', 'r') as f:
            content = f.read()
        assert 'ffmpeg' in content

    def test_dockerfile_exposes_health_port(self):
        with open('Dockerfile', 'r') as f:
            content = f.read()
        assert 'EXPOSE 8080' in content


class TestDockerComposeContent:

    def test_compose_has_postgres(self):
        with open('docker-compose.yml', 'r') as f:
            content = f.read()
        assert 'postgres' in content
        assert 'postgres:16-alpine' in content

    def test_compose_has_redis(self):
        with open('docker-compose.yml', 'r') as f:
            content = f.read()
        assert 'redis' in content
        assert 'redis:7-alpine' in content

    def test_compose_has_bot_service(self):
        with open('docker-compose.yml', 'r') as f:
            content = f.read()
        assert 'bot:' in content

    def test_compose_has_healthcheck(self):
        with open('docker-compose.yml', 'r') as f:
            content = f.read()
        assert 'healthcheck' in content

    def test_compose_has_restart_policy(self):
        with open('docker-compose.yml', 'r') as f:
            content = f.read()
        assert 'restart: unless-stopped' in content

    def test_compose_has_volumes(self):
        with open('docker-compose.yml', 'r') as f:
            content = f.read()
        assert 'postgres_data' in content
        assert 'redis_data' in content

    def test_compose_has_networks(self):
        with open('docker-compose.yml', 'r') as f:
            content = f.read()
        assert 'networks' in content
        assert 'bot-network' in content

    def test_compose_has_depends_on(self):
        with open('docker-compose.yml', 'r') as f:
            content = f.read()
        assert 'depends_on' in content
        assert 'service_healthy' in content


class TestRailwayConfig:

    def test_railway_json_valid(self):
        import json
        with open('railway.json', 'r') as f:
            config = json.load(f)
        assert 'build' in config
        assert 'deploy' in config
        assert config['deploy']['healthcheckPath'] == '/health/ready'

    def test_railway_toml_has_builder(self):
        with open('railway.toml', 'r') as f:
            content = f.read()
        assert 'builder = "DOCKERFILE"' in content

    def test_railway_toml_has_healthcheck(self):
        with open('railway.toml', 'r') as f:
            content = f.read()
        assert 'healthcheckPath = "/health/ready"' in content

    def test_railway_toml_has_restart_policy(self):
        with open('railway.toml', 'r') as f:
            content = f.read()
        assert 'restartPolicyType = "ON_FAILURE"' in content


class TestEntrypointScript:

    def test_entrypoint_waits_for_postgres(self):
        with open('docker/entrypoint.sh', 'r') as f:
            content = f.read()
        assert 'PostgreSQL' in content or 'pg_isready' in content

    def test_entrypoint_waits_for_redis(self):
        with open('docker/entrypoint.sh', 'r') as f:
            content = f.read()
        assert 'Redis' in content or 'redis-cli' in content

    def test_entrypoint_starts_bot(self):
        with open('docker/entrypoint.sh', 'r') as f:
            content = f.read()
        assert 'python -m bot.main' in content

    def test_entrypoint_has_set_e(self):
        with open('docker/entrypoint.sh', 'r') as f:
            content = f.read()
        assert 'set -e' in content


class TestHealthcheckScript:

    def test_healthcheck_uses_curl(self):
        with open('docker/healthcheck.sh', 'r') as f:
            content = f.read()
        assert 'curl' in content

    def test_healthcheck_checks_ready_endpoint(self):
        with open('docker/healthcheck.sh', 'r') as f:
            content = f.read()
        assert '/health/ready' in content

    def test_healthcheck_has_timeout(self):
        with open('docker/healthcheck.sh', 'r') as f:
            content = f.read()
        assert '--max-time' in content or 'TIMEOUT' in content
