"""Own page in the sidebar: archive, stored messages and settings."""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import DOMAIN, PANEL_COMPONENT, PANEL_ICON, PANEL_STATIC_URL, PANEL_URL_PATH

_LOGGER = logging.getLogger(__name__)
_STATIC_DONE = f"{DOMAIN}_static_registered"
FRONTEND_DIR = Path(__file__).parent / "frontend"


async def async_register_panel(hass: HomeAssistant) -> None:
    """Serve the page's file and add it to the sidebar (for every user)."""
    if hass.http is None:  # no web server (e.g. tests without http)
        return
    if not hass.data.get(_STATIC_DONE):
        # a static path can only be added once per Home Assistant run
        await hass.http.async_register_static_paths(
            [StaticPathConfig(PANEL_STATIC_URL, str(FRONTEND_DIR), False)]
        )
        hass.data[_STATIC_DONE] = True
    version = (await async_get_integration(hass, DOMAIN)).version or "0"
    title = (
        "Nachrichtendienst"
        if (hass.config.language or "").startswith("de")
        else "Intelligence Service"
    )
    frontend.async_register_built_in_panel(
        hass,
        component_name="custom",
        sidebar_title=title,
        sidebar_icon=PANEL_ICON,
        frontend_url_path=PANEL_URL_PATH,
        config={
            "_panel_custom": {
                "name": PANEL_COMPONENT,
                # version in the URL so browsers load the new file after an update
                "module_url": f"{PANEL_STATIC_URL}/{PANEL_COMPONENT}.js?v={version}",
                "embed_iframe": False,
                "trust_external": False,
            }
        },
        require_admin=False,
        update=True,
    )


def async_remove_panel(hass: HomeAssistant) -> None:
    frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
