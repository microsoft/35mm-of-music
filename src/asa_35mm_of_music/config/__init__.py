# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Typed configuration package for the ASA 35mm of Music project."""

from __future__ import annotations

from asa_35mm_of_music.config.audio import AudioSettings
from asa_35mm_of_music.config.credits import CreditsSettings
from asa_35mm_of_music.config.geometry import GeometrySettings
from asa_35mm_of_music.config.loader import (
    ApplicationSettings,
    ConfigurationError,
    SettingsLoader,
)
from asa_35mm_of_music.config.melody import MelodySettings
from asa_35mm_of_music.config.phases import PhaseSettings
from asa_35mm_of_music.config.rendering import RenderingSettings
from asa_35mm_of_music.config.visuals import VisualSettings

__all__ = [
    "ApplicationSettings",
    "AudioSettings",
    "ConfigurationError",
    "CreditsSettings",
    "GeometrySettings",
    "MelodySettings",
    "PhaseSettings",
    "RenderingSettings",
    "SettingsLoader",
    "VisualSettings",
]
