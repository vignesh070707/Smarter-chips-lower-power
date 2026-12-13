"""
Safe Windows Power-Management Interface (powercfg).

Strictly adheres to hardware safety rules:
  - Uses supported OS power-scheme interfaces (`powercfg`) only.
  - Captures the user's original active power scheme GUID for restoration.
  - Provides a preview of changes before applying.
  - Requires explicit user confirmation (`confirmed=True`) to switch OS schemes.
  - Never modifies CPU/GPU voltage, BIOS settings, clocks/overclocking, or
    disables thermal protection.
  - If a requested control is unsupported on the host OS/hardware, returns
    actionable recommendations instead of claiming a change was applied.
"""

from __future__ import annotations

import platform
import re
import subprocess
from typing import Any, Dict, List, Optional

# Standard built-in Windows Power Plan GUIDs
WINDOWS_GUID_POWER_SAVER = "a1841308-3541-4fab-bc81-f71556f20b4a"
WINDOWS_GUID_BALANCED = "381b4222-f694-41f0-9685-ff5bb260df2e"
WINDOWS_GUID_HIGH_PERF = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"

MODE_TO_PROFILE_SPEC: Dict[str, Dict[str, Any]] = {
    "GAMING MODE": {
        "target_plan_name": "High performance",
        "preferred_guid": WINDOWS_GUID_HIGH_PERF,
        "fallback_guid": WINDOWS_GUID_BALANCED,
        "summary": "Performance-oriented Windows power plan for sustained frame pacing and compute throughput.",
        "actions": [
            "Switch active Windows Power Plan to High performance (if available on host)",
            "Recommend closing high-CPU background browsers/updaters during active gameplay",
            "Keep thermal monitoring active; never override fan curves or thermal throttling",
        ],
    },
    "CODING MODE": {
        "target_plan_name": "Balanced (Energy-Efficient Coding)",
        "preferred_guid": WINDOWS_GUID_BALANCED,
        "fallback_guid": WINDOWS_GUID_BALANCED,
        "summary": "Balanced Windows power plan preserving responsive IDE/compiler bursts while reducing idle GPU/CPU drain.",
        "actions": [
            "Switch active Windows Power Plan to Balanced to avoid continuous max-clock idle draw",
            "Recommend hardware-acceleration throttling for unused background tabs/apps",
            "Keep compilation headroom available when build tools run",
        ],
    },
    "BALANCED MODE": {
        "target_plan_name": "Balanced",
        "preferred_guid": WINDOWS_GUID_BALANCED,
        "fallback_guid": WINDOWS_GUID_BALANCED,
        "summary": "Standard OS Balanced plan adapting dynamically between idle savings and active tasks.",
        "actions": [
            "Switch active Windows Power Plan to Balanced",
            "Maintain standard OS thermal and frequency scaling policies",
        ],
    },
    "POWER SAVER MODE": {
        "target_plan_name": "Power saver",
        "preferred_guid": WINDOWS_GUID_POWER_SAVER,
        "fallback_guid": WINDOWS_GUID_BALANCED,
        "summary": "Energy-saving OS profile prioritizing battery endurance and minimal background power draw.",
        "actions": [
            "Switch active Windows Power Plan to Power saver (if available on host)",
            "Recommend lowering display brightness and deferring heavy background sync",
        ],
    },
}


class WindowsPowerController:
    """Safe wrapper around Windows `powercfg` with preview and restoration."""

    def __init__(self) -> None:
        self.is_windows = platform.system() == "Windows"

    def list_power_schemes(self) -> Dict[str, Any]:
        """Query `powercfg /list` without requiring elevation."""
        if not self.is_windows:
            return {
                "supported": False,
                "active_guid": None,
                "active_name": "Unsupported OS (Non-Windows)",
                "schemes": [],
            }

        try:
            proc = subprocess.run(
                ["powercfg", "/list"],
                capture_output=True,
                text=True,
                timeout=3,
            )
            if proc.returncode != 0:
                return {
                    "supported": False,
                    "active_guid": None,
                    "active_name": "Unavailable",
                    "schemes": [],
                    "error": proc.stderr.strip(),
                }

            schemes: List[Dict[str, Any]] = []
            active_guid: Optional[str] = None
            active_name: str = "Unknown"
            pattern = re.compile(
                r"Power Scheme GUID:\s*([0-9a-fA-F-]+)\s*\(([^)]+)\)\s*(\*)?"
            )
            for line in proc.stdout.splitlines():
                m = pattern.search(line)
                if m:
                    guid = m.group(1).lower()
                    name = m.group(2).strip()
                    is_active = bool(m.group(3))
                    schemes.append({"guid": guid, "name": name, "active": is_active})
                    if is_active:
                        active_guid = guid
                        active_name = name

            return {
                "supported": True,
                "active_guid": active_guid,
                "active_name": active_name,
                "schemes": schemes,
            }
        except Exception as exc:
            return {
                "supported": False,
                "active_guid": None,
                "active_name": "Unavailable",
                "schemes": [],
                "error": str(exc),
            }

    def preview_mode_change(self, mode: str) -> Dict[str, Any]:
        """Generate a safe preview before applying any OS power profile change."""
        norm_mode = mode.upper().strip()
        spec = MODE_TO_PROFILE_SPEC.get(norm_mode, MODE_TO_PROFILE_SPEC["BALANCED MODE"])
        current = self.list_power_schemes()
        available_guids = {s["guid"]: s["name"] for s in current.get("schemes", [])}

        target_guid = None
        target_name = spec["target_plan_name"]
        os_apply_supported = False

        if current["supported"]:
            if spec["preferred_guid"] in available_guids:
                target_guid = spec["preferred_guid"]
                target_name = available_guids[target_guid]
                os_apply_supported = True
            elif spec["fallback_guid"] in available_guids:
                target_guid = spec["fallback_guid"]
                target_name = available_guids[target_guid]
                os_apply_supported = True

        return {
            "requested_mode": norm_mode,
            "current_scheme_guid": current.get("active_guid"),
            "current_scheme_name": current.get("active_name"),
            "target_scheme_guid": target_guid,
            "target_scheme_name": target_name,
            "os_apply_supported": os_apply_supported,
            "requires_confirmation": True,
            "safety_guarantee": (
                "No CPU/GPU voltage, BIOS, or overclocking settings are touched; "
                "thermal protection remains active."
            ),
            "planned_actions": spec["actions"],
            "summary": spec["summary"],
        }

    def apply_mode_change(self, mode: str, confirmed: bool = False) -> Dict[str, Any]:
        """Apply Windows power scheme only when explicitly confirmed by the user."""
        preview = self.preview_mode_change(mode)
        if not confirmed:
            return {
                "applied": False,
                "requires_confirmation": True,
                "message": "Confirmation required before applying Windows power profile changes.",
                "preview": preview,
            }

        target_guid = preview.get("target_scheme_guid")
        if not preview["os_apply_supported"] or not target_guid:
            return {
                "applied": False,
                "supported": False,
                "message": (
                    "Target Windows power scheme is not present on this host. "
                    "Providing optimization recommendations without modifying OS settings."
                ),
                "preview": preview,
            }

        try:
            proc = subprocess.run(
                ["powercfg", "/setactive", target_guid],
                capture_output=True,
                text=True,
                timeout=3,
            )
            if proc.returncode == 0:
                updated = self.list_power_schemes()
                return {
                    "applied": True,
                    "supported": True,
                    "message": f"Windows power plan switched to '{updated['active_name']}'.",
                    "active_scheme_guid": updated["active_guid"],
                    "active_scheme_name": updated["active_name"],
                    "preview": preview,
                }
            return {
                "applied": False,
                "supported": False,
                "message": (
                    f"OS powercfg returned an error ({proc.stderr.strip() or 'permission denied'}). "
                    "Recommendations remain active without privileged modification."
                ),
                "preview": preview,
            }
        except Exception as exc:
            return {
                "applied": False,
                "supported": False,
                "message": f"Could not invoke powercfg ({exc}). Using recommendation-only mode.",
                "preview": preview,
            }

    def restore_scheme(self, original_guid: Optional[str], confirmed: bool = True) -> Dict[str, Any]:
        """Restore the original Windows power scheme GUID captured at startup."""
        if not confirmed:
            return {
                "restored": False,
                "requires_confirmation": True,
                "target_guid": original_guid,
                "message": "Confirm restoration of original Windows power scheme.",
            }
        if not self.is_windows or not original_guid:
            return {
                "restored": False,
                "message": "No original Windows power scheme GUID available to restore.",
            }
        try:
            proc = subprocess.run(
                ["powercfg", "/setactive", original_guid],
                capture_output=True,
                text=True,
                timeout=3,
            )
            if proc.returncode == 0:
                updated = self.list_power_schemes()
                return {
                    "restored": True,
                    "active_scheme_guid": updated["active_guid"],
                    "active_scheme_name": updated["active_name"],
                    "message": f"Restored original Windows power plan: '{updated['active_name']}'.",
                }
            return {
                "restored": False,
                "message": f"powercfg restore failed: {proc.stderr.strip()}",
            }
        except Exception as exc:
            return {"restored": False, "message": f"Restore failed: {exc}"}
