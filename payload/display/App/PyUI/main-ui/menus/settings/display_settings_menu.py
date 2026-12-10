
import json
import os
import time

from controller.controller_inputs import ControllerInput
from devices.device import Device
from menus.settings import settings_menu
from views.grid_or_list_entry import GridOrListEntry


from menus.language.language import Language

class DisplaySettingsMenu(settings_menu.SettingsMenu):
    # Kept in-process: spawning another Python from PyUI freezes the menu on Flip.
    NIGHT_CONFIG = "/mnt/SDCARD/Saves/spruce/night-light.json"
    NIGHT_DEFAULTS = {
        "mode": "auto",
        "start_hour": 19,
        "end_hour": 7,
        "day_hue": 10,
        "day_saturation": 14,
        "night_hue": 14,
        "night_saturation": 11,
        "active": False,
    }

    def __init__(self):
        super().__init__()

    def _clamp(self, value, lo, hi):
        return max(lo, min(hi, int(value)))

    def _load_night(self):
        data = dict(self.NIGHT_DEFAULTS)
        try:
            with open(self.NIGHT_CONFIG, "r", encoding="utf-8") as fh:
                loaded = json.load(fh)
            if isinstance(loaded, dict):
                data.update(loaded)
        except (OSError, ValueError, TypeError):
            pass
        data["mode"] = str(data.get("mode", "auto")).lower()
        if data["mode"] not in ("off", "on", "auto"):
            data["mode"] = "auto"
        data["start_hour"] = self._clamp(data.get("start_hour", 19), 0, 23)
        data["end_hour"] = self._clamp(data.get("end_hour", 7), 0, 23)
        data["day_hue"] = self._clamp(data.get("day_hue", 10), 0, 20)
        data["day_saturation"] = self._clamp(data.get("day_saturation", 14), 0, 20)
        data["night_hue"] = self._clamp(data.get("night_hue", 14), 0, 20)
        data["night_saturation"] = self._clamp(data.get("night_saturation", 11), 0, 20)
        data["active"] = bool(data.get("active", False))
        return data

    def _save_night(self, data):
        folder = os.path.dirname(self.NIGHT_CONFIG)
        try:
            os.makedirs(folder, exist_ok=True)
            with open(self.NIGHT_CONFIG, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2)
                fh.write("\n")
        except OSError:
            pass

    def _night_wanted(self, cfg):
        mode = cfg["mode"]
        if mode == "off":
            return False
        if mode == "on":
            return True
        hour = time.localtime().tm_hour
        start = cfg["start_hour"]
        end = cfg["end_hour"]
        if start == end:
            return True
        if start < end:
            return start <= hour < end
        return hour >= start or hour < end

    def _apply_hue_sat(self, hue, saturation):
        self._apply_display({
            "hue": self._clamp(hue, 0, 20),
            "saturation": self._clamp(saturation, 0, 20),
        })

    def _sync_night(self, cfg=None):
        cfg = self._load_night() if cfg is None else cfg
        want = self._night_wanted(cfg)
        device = Device.get_device()
        try:
            hue = int(device.hue())
            sat = int(device.saturation())
        except Exception:
            hue, sat = cfg["day_hue"], cfg["day_saturation"]
        if want and not cfg["active"]:
            cfg["day_hue"] = hue
            cfg["day_saturation"] = sat
            self._apply_hue_sat(cfg["night_hue"], cfg["night_saturation"])
            cfg["active"] = True
            self._save_night(cfg)
        elif (not want) and cfg["active"]:
            cfg["night_hue"] = hue
            cfg["night_saturation"] = sat
            self._apply_hue_sat(cfg["day_hue"], cfg["day_saturation"])
            cfg["active"] = False
            self._save_night(cfg)
        else:
            self._save_night(cfg)

    def night_light_adjust(self, input: ControllerInput):
        if input not in (
            ControllerInput.DPAD_LEFT,
            ControllerInput.DPAD_RIGHT,
            ControllerInput.L1,
            ControllerInput.R1,
            ControllerInput.A,
        ):
            return
        cfg = self._load_night()
        order = ["off", "on", "auto"]
        try:
            cfg["mode"] = order[(order.index(cfg["mode"]) + 1) % len(order)]
        except ValueError:
            cfg["mode"] = "auto"
        self._sync_night(cfg)

    def night_start_adjust(self, input: ControllerInput):
        cfg = self._load_night()
        if input in (ControllerInput.DPAD_LEFT, ControllerInput.L1):
            cfg["start_hour"] = (cfg["start_hour"] - 1) % 24
            self._sync_night(cfg)
        elif input in (ControllerInput.DPAD_RIGHT, ControllerInput.R1):
            cfg["start_hour"] = (cfg["start_hour"] + 1) % 24
            self._sync_night(cfg)

    def night_end_adjust(self, input: ControllerInput):
        cfg = self._load_night()
        if input in (ControllerInput.DPAD_LEFT, ControllerInput.L1):
            cfg["end_hour"] = (cfg["end_hour"] - 1) % 24
            self._sync_night(cfg)
        elif input in (ControllerInput.DPAD_RIGHT, ControllerInput.R1):
            cfg["end_hour"] = (cfg["end_hour"] + 1) % 24
            self._sync_night(cfg)

    def brightness_adjust(self, input: ControllerInput):
        if(ControllerInput.DPAD_LEFT == input or ControllerInput.L1 == input):
            Device.get_device().lower_brightness()
        elif(ControllerInput.DPAD_RIGHT == input or ControllerInput.R1 == input):
            Device.get_device().raise_brightness()

    def contrast_adjust(self, input: ControllerInput):
        if(ControllerInput.DPAD_LEFT == input or ControllerInput.L1 == input):
            Device.get_device().lower_contrast()
        elif(ControllerInput.DPAD_RIGHT == input or ControllerInput.R1 == input):
            Device.get_device().raise_contrast()

    def saturation_adjust(self, input: ControllerInput):
        if(ControllerInput.DPAD_LEFT == input or ControllerInput.L1 == input):
            Device.get_device().lower_saturation()
        elif(ControllerInput.DPAD_RIGHT == input or ControllerInput.R1 == input):
            Device.get_device().raise_saturation()
    
    def lumination_adjust(self, input: ControllerInput):
        if(ControllerInput.DPAD_LEFT == input or ControllerInput.L1 == input):
            Device.get_device().lower_lumination()
        elif(ControllerInput.DPAD_RIGHT == input or ControllerInput.R1 == input):
            Device.get_device().raise_lumination()
    
    def hue_adjust(self, input: ControllerInput):
        if(ControllerInput.DPAD_LEFT == input or ControllerInput.L1 == input):
            Device.get_device().lower_hue()
        elif(ControllerInput.DPAD_RIGHT == input or ControllerInput.R1 == input):
            Device.get_device().raise_hue()

    # Stock Flip values from devices/miyoo/flip/flip-system.json.
    DEFAULT_DISPLAY = {"backlight": 10, "brightness": 7, "contrast": 10, "saturation": 14, "hue": 10}
    # Middle ground between Default and Dimmest.
    DIM_DISPLAY = {"backlight": 4, "brightness": 7, "contrast": 6}
    # Lowest lamp step that stays lit, with brightness 8 and contrast 2.
    DIMMEST_DISPLAY = {"backlight": 0, "brightness": 8, "contrast": 2}

    def _apply_display(self, levels):
        device = Device.get_device()
        cfg = device.system_config
        cfg.reload_config()
        applied = []
        if "backlight" in levels and hasattr(device, "_set_lumination_to_config"):
            cfg.set_backlight(levels["backlight"])
            applied.append(device._set_lumination_to_config)
        if "brightness" in levels and device.supports_brightness_calibration() and hasattr(device, "_set_brightness_to_config"):
            cfg.set_brightness(levels["brightness"])
            applied.append(device._set_brightness_to_config)
        if "contrast" in levels and device.supports_contrast_calibration() and hasattr(device, "_set_contrast_to_config"):
            cfg.set_contrast(levels["contrast"])
            applied.append(device._set_contrast_to_config)
        if "saturation" in levels and device.supports_saturation_calibration() and hasattr(device, "_set_saturation_to_config"):
            cfg.set_saturation(levels["saturation"])
            applied.append(device._set_saturation_to_config)
        if "hue" in levels and device.supports_hue_calibration() and hasattr(device, "_set_hue_to_config"):
            cfg.set_hue(levels["hue"])
            applied.append(device._set_hue_to_config)
        cfg.save_config()
        for apply in applied:
            apply()

    def apply_default_display(self, input: ControllerInput):
        if ControllerInput.A == input:
            self._apply_display(self.DEFAULT_DISPLAY)

    def apply_dim_display(self, input: ControllerInput):
        if ControllerInput.A == input:
            self._apply_display(self.DIM_DISPLAY)

    def apply_dimmest_display(self, input: ControllerInput):
        if ControllerInput.A == input:
            self._apply_display(self.DIMMEST_DISPLAY)

    def adjust_rgb(self, input: ControllerInput, getter, setter):
        delta = 0
        if(ControllerInput.DPAD_LEFT == input):
            delta = -1
        elif(ControllerInput.L1== input):
            delta = -10
        elif(ControllerInput.DPAD_RIGHT == input):
            delta = +1
        elif(ControllerInput.R1 == input):
            delta = +10

        new_value = getter() + delta
        if(new_value < 0): 
            new_value = 255
        elif(new_value > 255): 
            new_value = 0
        
        setter(new_value)
            
    def build_options_list(self):
        option_list = []

        option_list.append(
                GridOrListEntry(
                        primary_text="Default",
                        value_text=None,
                        image_path=None,
                        image_path_selected=None,
                        description="Backlight 10, brightness 7, contrast 10, saturation 14, hue 10",
                        icon=None,
                        value=self.apply_default_display
                    )
            )
        option_list.append(
                GridOrListEntry(
                        primary_text="Dim",
                        value_text=None,
                        image_path=None,
                        image_path_selected=None,
                        description="Middle ground: backlight 4, brightness 7, contrast 6. Saturation and hue stay as they are.",
                        icon=None,
                        value=self.apply_dim_display
                    )
            )
        option_list.append(
                GridOrListEntry(
                        primary_text="Dimmest",
                        value_text=None,
                        image_path=None,
                        image_path_selected=None,
                        description="Lowest lit backlight, brightness 8, contrast 2. Saturation and hue stay as they are.",
                        icon=None,
                        value=self.apply_dimmest_display
                    )
            )

        night = self._load_night()
        night_label = {"off": "Off", "on": "On", "auto": "Auto"}.get(night["mode"], "Auto")
        option_list.append(
                GridOrListEntry(
                        primary_text="Night light",
                        value_text="<    " + night_label + "    >",
                        image_path=None,
                        image_path_selected=None,
                        description="Warmer hue after dark. Auto follows the clock (set the timezone in Settings).",
                        icon=None,
                        value=self.night_light_adjust
                    )
            )
        if night["mode"] == "auto":
            option_list.append(
                    GridOrListEntry(
                            primary_text="Night starts",
                            value_text="<    " + f"{night['start_hour']:02d}:00" + "    >",
                            image_path=None,
                            image_path_selected=None,
                            description="Hour when Auto turns night light on (device clock).",
                            icon=None,
                            value=self.night_start_adjust
                        )
                )
            option_list.append(
                    GridOrListEntry(
                            primary_text="Night ends",
                            value_text="<    " + f"{night['end_hour']:02d}:00" + "    >",
                            image_path=None,
                            image_path_selected=None,
                            description="Hour when Auto turns night light off (device clock).",
                            icon=None,
                            value=self.night_end_adjust
                        )
                )

        option_list.append(
                GridOrListEntry(
                        primary_text=Language.backlight(),
                        value_text="<    " + str(Device.get_device().lumination()) + "    >",
                        image_path=None,
                        image_path_selected=None,
                        description=None,
                        icon=None,
                        value=self.lumination_adjust
                    )
            )

        if(Device.get_device().supports_brightness_calibration()):
            option_list.append(
                    GridOrListEntry(
                            primary_text=Language.brightness(),
                            value_text="<    " + str(Device.get_device().brightness()) + "    >",
                            image_path=None,
                            image_path_selected=None,
                            description=None,
                            icon=None,
                            value=self.brightness_adjust
                        )
                )
        if(Device.get_device().supports_contrast_calibration()):
            option_list.append(
                    GridOrListEntry(
                            primary_text=Language.contrast(),
                            value_text="<    " + str(Device.get_device().contrast()) + "    >",
                            image_path=None,
                            image_path_selected=None,
                            description=None,
                            icon=None,
                            value=self.contrast_adjust
                        )
                )
        if(Device.get_device().supports_saturation_calibration()):
            option_list.append(
                    GridOrListEntry(
                            primary_text=Language.saturation(),
                            value_text="<    " + str(Device.get_device().saturation()) + "    >",
                            image_path=None,
                            image_path_selected=None,
                            description=None,
                            icon=None,
                            value=self.saturation_adjust
                        )
                )          
        
        if(Device.get_device().supports_hue_calibration()):
            option_list.append(
                    GridOrListEntry(
                            primary_text=Language.hue(),
                            value_text="<    " + str(Device.get_device().hue()) + "    >",
                            image_path=None,
                            image_path_selected=None,
                            description=None,
                            icon=None,
                            value=self.hue_adjust
                        )
                )          
        
        if(Device.get_device().supports_rgb_calibration()):
            option_list.append(
                    GridOrListEntry(
                            primary_text=Language.red(),
                            value_text="<    " + str(Device.get_device().get_disp_red()) + "    >",
                            image_path=None,
                            image_path_selected=None,
                            description=None,
                            icon=None,
                            value=lambda input_value, getter=Device.get_device().get_disp_red, setter=Device.get_device().set_disp_red: self.adjust_rgb(input_value,getter,setter)
                        )
                )          
            option_list.append(
                    GridOrListEntry(
                            primary_text=Language.blue(),
                            value_text="<    " + str(Device.get_device().get_disp_blue()) + "    >",
                            image_path=None,
                            image_path_selected=None,
                            description=None,
                            icon=None,
                            value=lambda input_value, getter=Device.get_device().get_disp_blue, setter=Device.get_device().set_disp_blue: self.adjust_rgb(input_value,getter,setter)
                        )
                )          
            option_list.append(
                    GridOrListEntry(
                            primary_text=Language.green(),
                            value_text="<    " + str(Device.get_device().get_disp_green()) + "    >",
                            image_path=None,
                            image_path_selected=None,
                            description=None,
                            icon=None,
                            value=lambda input_value, getter=Device.get_device().get_disp_green, setter=Device.get_device().set_disp_green: self.adjust_rgb(input_value,getter,setter)
                        )
                )          
        
        return option_list
