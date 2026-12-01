# ZiboEnhanceTools for X-Plane 12

![ZiboEnhanceTools settings](docs/images/widget.jpg)

A small suite of XPPython3 scripts that add some realism to **Zibo B737-800 modified** and **LevelUp B737NG Series**.
Every feature can be switched on or off on its own from the plugin settings window, and each one keeps working if the others are disabled.

## Features
- **Cabin Temp**: as soon as boarding starts, the flight attendant reports passengers' complaints about cabin temperature, if it is far from the comfort temperature selected in settings (default 22°C)
- **Crosswind Call**: Pilot Not Flying calls the crosswind component during approach
- **Frozen Windshield**: when started in cold and dark conditions, if the weather is prone to ice formation, the windshield is fully covered with ice at startup, without any need to wait for ice to build up
- all features can be monitored in the widget
- the window can also be toggled with the _ziboenhancetools/settings_window_toggle_ command, assignable to a key or a button.

### Cabin Temp
Once passengers are on board, the cabin temperature is compared with the comfort temperature:
- the flight attendant calls if the difference is **4°C or more**, with a stronger message beyond **8°C**
- the first call is made when boarding starts, but only if the cabin is not already comfortable
- while the temperature stays out of range, the call is repeated **every 5 minutes**
- the settings window shows the current cabin temperature, the difference from comfort and the latest message. When the temperature is back in range, the message goes back to _Boarding started ..._ (no voice call for that)
- the _FA calls_ checkbox turns the voice calls off, the window keeps working

### Crosswind Call
The Pilot Not Flying calls the crosswind component as soon as the aircraft is configured for landing (**gears down, flaps 15 or more, in air**), if it is **6 knots or more**, like _"we have 12 knots from the right"_.
The call is repeated once the autopilot is disconnected, only if the component has changed more than 3 knots since the previous call.

### Frozen Windshield
When the plugin finds the aircraft **on the ground with batteries off** (cold and dark) and conditions prone to ice formation, it sets the windshield fully iced right away.
Once the aircraft has been powered up, it does not interfere anymore for the rest of the session.

> [!NOTE]
> The rain drops adjustment of the old ZiboWindshield script is not needed in current XP12 versions and it is no longer part of the plugin.

## How to use
It works only with **Zibo B737-800 modified** and **LevelUp B737NG series**.\
The plugin uses the aircraft path to recognize the aircraft, so _B737-800X_ or _LevelUp_ need to be present in the path. For example:
```
- x-plane 12
    - Aircraft
        - Zibo
            - B737-800X
        - LevelUp
            - 737NG Series V2
```
Open the settings window from the X-Plane menu **Plugins > ZiboEnhanceTools > Settings**:
- one checkbox for each feature, to enable or disable it at any time, even during the flight
- Cabin Temp status, _FA calls_ checkbox and comfort temperature (type the value in °C and press **set**)

Settings are saved automatically in the X-Plane preferences folder, and every feature is started or stopped as soon as you click its checkbox.

> [!NOTE]
> If you were using the stand-alone **ZiboCabinTemp**, its comfort temperature and _FA calls_ setting are imported the first time the suite runs.

## Requirements
- MacOS 10.14, Windows 7 and Linux kernel 4.0 and above
- X-Plane **12.4 and above** (not tested with previous versions, may work)
- pbuckner's [XPPython3 plugin **4.8.0 or above**](https://xppython3.readthedocs.io/en/latest/index.html)
- [Zibo B737-800 Modified](https://forums.x-plane.org/index.php?/forums/forum/384-zibo-b738-800-modified/) for X-Plane 12 **ver. 4.05** and above (**may be compatible with some previous versions**) or [LevelUp B737NG Series](https://forum.thresholdx.net/files/file/3865-levelup-737ng-series/) for X-Plane 12 **ver. U1 and U2**

> [!NOTE]
> **[XPPython3](https://xppython3.readthedocs.io/en/latest/index.html) contains all python needed libraries, so it won't be necessary to install Python on the machine. Read carefully XPPython3 plugin documentation**

> [!IMPORTANT]
> **ZiboEnhanceTools requires XPPython3 version 4.8.0 or above**, the first one that supports plugins in subfolders of _PythonPlugins_.

## Installation
Copy or move the whole folder _PI_ZiboEnhanceTools_ to:

    X-Plane/Resources/plugins/PythonPlugins/

> [!IMPORTANT]
> ZiboEnhanceTools replaces three stand-alone scripts.
> **Delete _PI_ZiboCabinTemp.py_, _PI_ZiboCrossWindCall.py_ and _PI_ZiboWindshield.py_ from _PythonPlugins_** before installing it, or the same features will run twice.

### Automatic updates with the SkunkCrafts Updater

ZiboEnhanceTools can be kept up to date with the free [SkunkCrafts Updater](https://updater.skunkcrafts.com) instead of copying the folder by hand.

**What you need**

- **The updater**, in one of its two forms. Use one, not both:
  - the **standalone client ver. 4.2+**  (recommended): it runs outside X-Plane;
  - the **in-game plugin**: version 2.5 or newer, installed in `X-Plane/Resources/plugins/SkunkCraftsUpdater` (not tested, should work);
- **ZiboEnhanceTools installed once, by hand**, as described above. The updater recognises it through the `skunkcrafts_updater.cfg` file in the `PI_ZiboEnhanceTools` folder, so do not rename, move or delete it.

**Updating**

1. Close X-Plane.
2. Open the SkunkCrafts Updater and select your X-Plane folder (standalone client).
3. Update ZiboEnhanceTools when it is offered. Both Release and Beta channels are selectable in the updater interface.
4. Start X-Plane.

If something looks wrong after an update, delete the `PI_ZiboEnhanceTools` folder, install the latest release again by hand, and let the updater take over from there.

> [!NOTE]
> XPPython3 will create the _PythonPlugins_ folder the first time XP12 runs with the plugin installed.