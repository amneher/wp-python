"""Settings endpoint."""

from __future__ import annotations

from typing import Any

from ..models.settings import Settings, SettingsUpdate
from .base import BaseEndpoint


class SettingsEndpoint(BaseEndpoint):
    """Endpoint for managing WordPress site settings."""

    _path = "/wp/v2/settings"

    def get(self) -> Settings:
        """Get all site settings."""
        response = self._get(self._path)
        return Settings.model_validate(response)

    def update(self, data: SettingsUpdate | dict[str, Any]) -> Settings:
        """Update site settings.

        Args:
            data: A SettingsUpdate model or dict of settings to update.
        """
        if isinstance(data, SettingsUpdate):
            payload = data.model_dump(exclude_none=True)
        else:
            payload = data
        response = self._post(self._path, data=payload)
        return Settings.model_validate(response)

    def get_title(self) -> str:
        """Get the site title."""
        return self.get().title

    def set_title(self, title: str) -> Settings:
        """Set the site title."""
        return self.update(SettingsUpdate(title=title))

    def get_description(self) -> str:
        """Get the site description (tagline)."""
        return self.get().description

    def set_description(self, description: str) -> Settings:
        """Set the site description (tagline)."""
        return self.update(SettingsUpdate(description=description))

    def get_timezone(self) -> str:
        """Get the site timezone."""
        return self.get().timezone

    def set_timezone(self, timezone: str) -> Settings:
        """Set the site timezone."""
        return self.update(SettingsUpdate(timezone=timezone))
