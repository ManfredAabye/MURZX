# MURZX Weather-Modul.
# Dieses Widget zeigt Uhrzeit und Wetterdaten transparent auf dem Desktop.
# Startbar über MURZX.py oder direkt als Einzelmodul.
# Copyright (c) 2026, Manfred Zainhofer
# All rights reserved

import tkinter as tk
from tkinter import font
import datetime
import requests
import json
import ctypes
from pathlib import Path

class WeatherDesktopWidget:
    def __init__(self):
        self.root = tk.Tk()
        self.widget_key = 'MURZXWeather'
        self.legacy_widget_key = 'WeatherDesktopWidget'
        
        # Fenster-Einstellungen für Transparenz und rahmenlos
        self.root.overrideredirect(True)  # Rahmenlos
        self.root.attributes('-topmost', True)  # Immer im Vordergrund
        self.root.attributes('-transparentcolor', 'black')  # Schwarz als transparent
        self.root.attributes('-alpha', 0.9)  # Leichte Transparenz
        
        # Hintergrundfarbe (schwarz = transparent)
        self.root.configure(bg='black')
        
        # Wetterdaten initialisieren
        self.weather_data = None
        self.weather_cache_time = 0
        self.weather_cache_duration = 1800  # 30 Minuten Cache
        
        # Konfigurationsdatei (mehrere Fallback-Pfade)
        self.config_file = self.find_config_file()
        self.config = self.load_config()
        self.location = self.config['location']
        self.display = self.config.get('display', 1)
        self.position = self.config.get('position', 'bottom_right')
        self.window_size = self.config.get('size', {'width': 350, 'height': 220})
        self.margin = self.config.get('margin', 20)
        self.query_interval_seconds = self.config.get('query_interval_seconds', 1800)
        self.weather_cache_duration = self.query_interval_seconds

        # Fenstergröße aus Konfiguration
        self.root.geometry(f"{self.window_size['width']}x{self.window_size['height']}+50+50")
        
        # UI-Elemente erstellen
        self.create_widgets()

        # Auf ausgewähltem Display gemäß Konfiguration positionieren
        self.position_on_selected_display(position=self.position, margin=self.margin)
        
        # Updates starten
        self.update_time()
        self.update_weather()

    def position_on_selected_display(self, position='bottom_right', margin=20):
        """Positioniert das Fenster auf dem konfigurierten Display an der gewünschten Position."""
        self.root.update_idletasks()

        window_width = self.root.winfo_width()
        window_height = self.root.winfo_height()

        monitor_left = 0
        monitor_top = 0
        monitor_right = self.root.winfo_screenwidth()
        monitor_bottom = self.root.winfo_screenheight()

        monitors = self.get_monitors()
        target_monitor = self.select_monitor(monitors, self.display)
        if target_monitor:
            work_area = target_monitor['work']
            monitor_left = work_area['left']
            monitor_top = work_area['top']
            monitor_right = work_area['right']
            monitor_bottom = work_area['bottom']

        position = self.normalize_position(position)
        if position == 'top_left':
            x = monitor_left + margin
            y = monitor_top + margin
        elif position == 'top_center':
            x = monitor_left + ((monitor_right - monitor_left - window_width) // 2)
            y = monitor_top + margin
        elif position == 'top_right':
            x = monitor_right - window_width - margin
            y = monitor_top + margin
        elif position == 'middle_left':
            x = monitor_left + margin
            y = monitor_top + ((monitor_bottom - monitor_top - window_height) // 2)
        elif position == 'middle_center':
            x = monitor_left + ((monitor_right - monitor_left - window_width) // 2)
            y = monitor_top + ((monitor_bottom - monitor_top - window_height) // 2)
        elif position == 'middle_right':
            x = monitor_right - window_width - margin
            y = monitor_top + ((monitor_bottom - monitor_top - window_height) // 2)
        elif position == 'bottom_left':
            x = monitor_left + margin
            y = monitor_bottom - window_height - margin
        elif position == 'bottom_center':
            x = monitor_left + ((monitor_right - monitor_left - window_width) // 2)
            y = monitor_bottom - window_height - margin
        else:
            x = monitor_right - window_width - margin
            y = monitor_bottom - window_height - margin

        self.root.geometry(f'{window_width}x{window_height}+{x}+{y}')

    def find_config_file(self):
        """Sucht die Konfigurationsdatei an mehreren Orten."""
        config_name = 'MURZXconfig.json'
        
        # 1. Neben der aktuellen Datei (Script oder EXE)
        try:
            config_path = Path(__file__).with_name(config_name)
            if config_path.exists():
                return config_path
        except Exception:
            pass
        
        # 2. Im Projektverzeichnis (für EXE im dist-Ordner)
        try:
            project_dir = Path(__file__).parent
            config_path = project_dir / config_name
            if config_path.exists():
                return config_path
        except Exception:
            pass
        
        # 3. Im Home-Verzeichnis (Fallback)
        try:
            config_path = Path.home() / config_name
            if config_path.exists():
                return config_path
        except Exception:
            pass
        
        # 4. Standard neben Skript (wird erzeugt, falls nicht vorhanden)
        try:
            return Path(__file__).with_name(config_name)
        except Exception:
            return Path(config_name)


    def normalize_position(self, position):
        """Normalisiert Positionswerte (de/en) auf interne Bezeichnungen."""
        if not isinstance(position, str):
            return 'bottom_right'

        normalized = position.strip().lower().replace('-', '_').replace(' ', '_')
        aliases = {
            'links_oben': 'top_left',
            'oben_links': 'top_left',
            'open_left': 'top_left',
            'top_left': 'top_left',
            'left_top': 'top_left',

            'links_mitte': 'middle_left',
            'mitte_links': 'middle_left',
            'middle_left': 'middle_left',
            'left_middle': 'middle_left',

            'links_unten': 'bottom_left',
            'unten_links': 'bottom_left',
            'bottom_left': 'bottom_left',
            'left_bottom': 'bottom_left',

            'oben_mitte': 'top_center',
            'mitte_oben': 'top_center',
            'top_center': 'top_center',
            'open_center': 'top_center',

            'mitte': 'middle_center',
            'zentrum': 'middle_center',
            'center': 'middle_center',
            'middle': 'middle_center',
            'middle_center': 'middle_center',

            'unten_mitte': 'bottom_center',
            'mitte_unten': 'bottom_center',
            'bottom_center': 'bottom_center',

            'rechts_oben': 'top_right',
            'oben_rechts': 'top_right',
            'open_right': 'top_right',
            'top_right': 'top_right',
            'right_top': 'top_right',

            'rechts_mitte': 'middle_right',
            'mitte_rechts': 'middle_right',
            'middle_right': 'middle_right',
            'right_middle': 'middle_right',

            'rechts_unten': 'bottom_right',
            'unten_rechts': 'bottom_right',
            'bottom_right': 'bottom_right',
            'right_bottom': 'bottom_right'
        }
        return aliases.get(normalized, 'bottom_right')

    def get_monitors(self):
        """Liest verfügbare Monitore samt Workarea aus."""
        monitors = []

        try:
            class RECT(ctypes.Structure):
                _fields_ = [
                    ('left', ctypes.c_long),
                    ('top', ctypes.c_long),
                    ('right', ctypes.c_long),
                    ('bottom', ctypes.c_long)
                ]

            class MONITORINFO(ctypes.Structure):
                _fields_ = [
                    ('cbSize', ctypes.c_ulong),
                    ('rcMonitor', RECT),
                    ('rcWork', RECT),
                    ('dwFlags', ctypes.c_ulong)
                ]

            MONITORINFOF_PRIMARY = 1

            def monitor_enum_proc(monitor_handle, hdc_monitor, lprc_monitor, lparam):
                monitor_info = MONITORINFO()
                monitor_info.cbSize = ctypes.sizeof(MONITORINFO)

                if ctypes.windll.user32.GetMonitorInfoW(monitor_handle, ctypes.byref(monitor_info)):
                    monitors.append({
                        'work': {
                            'left': monitor_info.rcWork.left,
                            'top': monitor_info.rcWork.top,
                            'right': monitor_info.rcWork.right,
                            'bottom': monitor_info.rcWork.bottom
                        },
                        'is_primary': bool(monitor_info.dwFlags & MONITORINFOF_PRIMARY)
                    })
                return 1

            MONITORENUMPROC = ctypes.WINFUNCTYPE(
                ctypes.c_int,
                ctypes.c_void_p,
                ctypes.c_void_p,
                ctypes.POINTER(RECT),
                ctypes.c_ssize_t
            )

            callback = MONITORENUMPROC(monitor_enum_proc)
            ctypes.windll.user32.EnumDisplayMonitors(0, 0, callback, 0)
        except Exception as e:
            pass

        # Fallback: wenn Monitor-Erkennung fehlschlägt, einfache Screen-Dimensionen verwenden
        if not monitors:
            try:
                monitors.append({
                    'work': {
                        'left': 0,
                        'top': 0,
                        'right': self.root.winfo_screenwidth(),
                        'bottom': self.root.winfo_screenheight()
                    },
                    'is_primary': True
                })
            except Exception:
                pass

        return monitors

    def select_monitor(self, monitors, display_number):
        """Wählt den Monitor anhand der Einstellung (1-4)."""
        if not monitors:
            return None

        try:
            display_number = int(display_number)
        except Exception:
            display_number = 1

        primary_monitor = next((m for m in monitors if m['is_primary']), monitors[0])
        ordered = [primary_monitor] + [m for m in monitors if m is not primary_monitor]
        if display_number < 1:
            display_number = 1
        index = display_number - 1
        if 0 <= index < len(ordered):
            return ordered[index]
        return primary_monitor
        
    def load_config(self):
        """Lädt Konfiguration (Standort + Display + Position + Größe)."""
        default_config = {
            'location': {
                'lat': 51.4275,
                'lon': 6.8826,
                'name': 'Bonn'
            },
            'display': 1,
            'position': 'bottom_right',
            'margin': 20,
            'query_interval_seconds': 1800,
            'size': {
                'width': 350,
                'height': 220
            }
        }

        resolved_config = {
            'location': default_config['location'].copy(),
            'display': default_config['display'],
            'position': default_config['position'],
            'margin': default_config['margin'],
            'query_interval_seconds': default_config['query_interval_seconds'],
            'size': default_config['size'].copy()
        }

        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    root_config = json.load(f)
                    if isinstance(root_config, dict):
                        config = root_config.get(
                            self.widget_key,
                            root_config.get(self.legacy_widget_key, root_config)
                        )
                        if not isinstance(config, dict):
                            config = {}

                        location = config.get('location', default_config['location'])
                        if not isinstance(location, dict):
                            location = default_config['location']

                        display = config.get('display', 1)
                        position = config.get('position', default_config['position'])
                        margin = config.get('margin', default_config['margin'])
                        query_interval_seconds = config.get('query_interval_seconds', default_config['query_interval_seconds'])
                        size = config.get('size', default_config['size'])

                        try:
                            display = int(display)
                        except Exception:
                            display = 1
                        if display not in (1, 2, 3, 4):
                            display = 1

                        try:
                            margin = int(margin)
                        except Exception:
                            margin = default_config['margin']
                        if margin < 0:
                            margin = 0

                        try:
                            query_interval_seconds = int(query_interval_seconds)
                        except Exception:
                            query_interval_seconds = default_config['query_interval_seconds']
                        if query_interval_seconds < 60:
                            query_interval_seconds = 60

                        if not isinstance(size, dict):
                            size = default_config['size']

                        width = size.get('width', default_config['size']['width'])
                        height = size.get('height', default_config['size']['height'])
                        try:
                            width = int(width)
                        except Exception:
                            width = default_config['size']['width']
                        try:
                            height = int(height)
                        except Exception:
                            height = default_config['size']['height']

                        if width < 200:
                            width = 200
                        if height < 120:
                            height = 120

                        resolved_config = {
                            'location': {
                                'lat': location.get('lat', default_config['location']['lat']),
                                'lon': location.get('lon', default_config['location']['lon']),
                                'name': location.get('name', default_config['location']['name'])
                            },
                            'display': display,
                            'position': self.normalize_position(position),
                            'margin': margin,
                            'query_interval_seconds': query_interval_seconds,
                            'size': {
                                'width': width,
                                'height': height
                            }
                        }
            except Exception:
                pass

        return resolved_config
    
    def create_widgets(self):
        """Erstellt die UI-Elemente"""
        width = self.window_size.get('width', 350)
        height = self.window_size.get('height', 220)
        scale = min(width / 350, height / 220)

        # Schriftarten
        time_font = font.Font(family='Helvetica', size=max(20, int(36 * scale)), weight='bold')
        weekday_font = font.Font(family='Helvetica', size=max(10, int(14 * scale)))
        date_font = font.Font(family='Helvetica', size=max(10, int(14 * scale)))
        weather_font = font.Font(family='Helvetica', size=max(9, int(12 * scale)))

        top_pad = max(6, int(15 * scale))
        weekday_pad = max(2, int(4 * scale))
        date_pad = max(0, int(1 * scale))
        weather_pad = max(4, int(8 * scale))
        wind_pad = max(1, int(2 * scale))
        weather_wrap = max(180, width - 30)

        # Farben
        time_color = '#00e5ff'
        weekday_color = '#ffffff'
        date_color = '#ffd166'
        weather_color = '#ffffff'
        wind_color = '#7bdff2'
        
        # Uhrzeit (groß)
        self.time_label = tk.Label(
            self.root,
            font=time_font,
            fg=time_color,
            bg='black',  # Schwarz = transparent
            text=''
        )
        self.time_label.pack(pady=(top_pad, 0))
        
        # Wochentag
        self.weekday_label = tk.Label(
            self.root,
            font=weekday_font,
            fg=weekday_color,
            bg='black',
            text=''
        )
        self.weekday_label.pack(pady=(weekday_pad, 0))

        # Datum
        self.date_label = tk.Label(
            self.root,
            font=date_font,
            fg=date_color,
            bg='black',
            text=''
        )
        self.date_label.pack(pady=(date_pad, 0))
        
        # Wetter-Info
        self.weather_label = tk.Label(
            self.root,
            font=weather_font,
            fg=weather_color,
            bg='black',
            text='Wetter wird geladen...',
            justify='center',
            wraplength=weather_wrap
        )
        self.weather_label.pack(pady=(weather_pad, 0))

        self.wind_label = tk.Label(
            self.root,
            font=weather_font,
            fg=wind_color,
            bg='black',
            text=''
        )
        self.wind_label.pack(pady=(wind_pad, 0))
        
        # Verschieben-Funktion
        self.time_label.bind('<Button-1>', self.start_move)
        self.time_label.bind('<B1-Motion>', self.on_move)
        self.weekday_label.bind('<Button-1>', self.start_move)
        self.weekday_label.bind('<B1-Motion>', self.on_move)
        self.date_label.bind('<Button-1>', self.start_move)
        self.date_label.bind('<B1-Motion>', self.on_move)
        self.weather_label.bind('<Button-1>', self.start_move)
        self.weather_label.bind('<B1-Motion>', self.on_move)
        self.wind_label.bind('<Button-1>', self.start_move)
        self.wind_label.bind('<B1-Motion>', self.on_move)
        
        # Beenden mit Rechtsklick
        self.root.bind('<Button-3>', self.quit_app)
        
    def start_move(self, event):
        self.x = event.x
        self.y = event.y
        
    def on_move(self, event):
        deltax = event.x - self.x
        deltay = event.y - self.y
        x = self.root.winfo_x() + deltax
        y = self.root.winfo_y() + deltay
        self.root.geometry(f'+{x}+{y}')
        
    def quit_app(self, event):
        self.root.quit()
        
    def update_time(self):
        """Aktualisiert Uhrzeit und Datum"""
        now = datetime.datetime.now()
        
        # Uhrzeit (24h-Format)
        time_str = now.strftime('%H:%M:%S')
        
        # Datum mit Wochentag (deutsch)
        weekdays = ['Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag', 'Samstag', 'Sonntag']
        weekday = weekdays[now.weekday()]
        date_str = now.strftime('%d.%m.%Y')
        
        self.time_label.config(text=time_str)
        self.weekday_label.config(text=weekday)
        self.date_label.config(text=date_str)
        
        # Nächstes Update in 1000ms (1 Sekunde)
        self.root.after(1000, self.update_time)
        
    def get_weather(self):
        """Holt Wetterdaten von Open-Meteo (kostenlos)"""
        try:
            lat = self.location['lat']
            lon = self.location['lon']
            
            # Open-Meteo API (kein API-Key nötig)
            url = f'https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true&timezone=auto&forecast_days=1'
            
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if 'current_weather' in data:
                    weather = data['current_weather']
                    
                    # Wettercode in Beschreibung umwandeln
                    weather_codes = {
                        0: '☀️ Sonnig',
                        1: '🌤️ Überwiegend sonnig',
                        2: '⛅ Teilweise bewölkt',
                        3: '☁️ Bewölkt',
                        45: '🌫️ Neblig',
                        48: '🌫️ Neblig',
                        51: '🌧️ Leichter Niesel',
                        53: '🌧️ Niesel',
                        55: '🌧️ Starker Niesel',
                        56: '🌧❄️ Leichter gefrierender Niesel',
                        57: '🌧❄️ Gefrierender Niesel',
                        61: '🌦️ Leichter Regen',
                        63: '🌦️ Regen',
                        65: '🌧️ Starker Regen',
                        66: '🌧❄️ Leichter gefrierender Regen',
                        67: '🌧❄️ Gefrierender Regen',
                        71: '🌨️ Leichter Schnee',
                        73: '🌨️ Schnee',
                        75: '❄️ Starker Schnee',
                        77: '🌨️ Schneekörner',
                        80: '🌧️ Regenschauer',
                        81: '🌧️ Starke Regenschauer',
                        82: '🌧️ Gewitterregen',
                        85: '🌨️ Schneeschauer',
                        86: '🌨️ Starke Schneeschauer',
                        95: '⛈️ Gewitter',
                        96: '⛈️ Gewitter mit Hagel',
                        99: '⛈️ Starkes Gewitter'
                    }
                    
                    weather_code = weather['weathercode']
                    description = weather_codes.get(weather_code, f'Unbekannt ({weather_code})')
                    
                    return {
                        'temp': round(weather['temperature']),
                        'description': description,
                        'windspeed': weather['windspeed']
                    }
        except Exception as e:
            print(f"Wetterfehler: {e}")
        
        return None
        
    def update_weather(self, force=False):
        """Aktualisiert die Wetteranzeige"""
        current_time = datetime.datetime.now().timestamp()
        
        # Cache prüfen
        if force or not self.weather_data or (current_time - self.weather_cache_time) > self.weather_cache_duration:
            self.weather_data = self.get_weather()
            if self.weather_data:
                self.weather_cache_time = current_time
        
        # Anzeige aktualisieren
        if self.weather_data:
            weather_str = f"{self.weather_data['temp']}°C  {self.weather_data['description']}"
            self.weather_label.config(text=weather_str)

            if 'windspeed' in self.weather_data:
                self.wind_label.config(text=f"🌬️ {self.weather_data['windspeed']} km/h")
            else:
                self.wind_label.config(text='')
        else:
            self.weather_label.config(text='Wetter nicht verfügbar')
            self.wind_label.config(text='')
        
        # Nächstes Update gemäß Konfiguration
        self.root.after(self.query_interval_seconds * 1000, self.update_weather)
        
    def run(self):
        """Startet die Hauptschleife"""
        self.root.mainloop()

if __name__ == "__main__":
    try:
        widget = WeatherDesktopWidget()
        widget.run()
    except Exception as e:
        print(f"Fehler: {e}")
        input("Drücke Enter zum Beenden...")