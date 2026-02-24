# MURZX Configurator-Modul.
# Dieses Modul erstellt und bearbeitet die zentrale MURZX-Konfiguration.
# Die Oberfläche nutzt tkinter und unterstützt ttkbootstrap.
# Copyright (c) 2026, Manfred Zainhofer
# All rights reserved

from __future__ import annotations

import json
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter import ttk

try:
	import ttkbootstrap as tb

except Exception:
	tb = None


CONFIG_FILE_NAME = 'MURZXconfig.json'

DEFAULT_CONFIG = {
	'MURZXBackPic': {
		'display': 1,
		'image_path': '',
		'click_through': True,
		'alpha': 1.0,
		'size': {'width': 0, 'height': 0},
	},
	'MURZXSpeed': {
		'display': 1,
		'position': 'top_left',
		'margin': 20,
		'query_interval_seconds': 5,
		'size': {'width': 350, 'height': 220},
	},
	'MURZXHarddisk': {
		'display': 1,
		'position': 'bottom_left',
		'margin': 20,
		'query_interval_seconds': 60,
		'size': {'width': 420, 'height': 260},
	},
	'MURZXWeather': {
		'location': {'lat': 50.7374, 'lon': 7.0982, 'name': 'Bonn'},
		'display': 1,
		'position': 'bottom_right',
		'margin': 20,
		'query_interval_seconds': 1800,
		'size': {'width': 350, 'height': 220},
	},
	'MURZXConfigurator': {},
}


class MURZXConfiguratorApp:
	def __init__(self):
		if tb is not None:
			self.root = tb.Window(themename='darkly')
		else:
			self.root = tk.Tk()

		self.root.title('MURZX Configurator')
		self.config_path = Path(__file__).with_name(CONFIG_FILE_NAME)

		self.display_values = ['1', '2', '3', '4']
		self.position_values = [
			'top_left',
			'top_center',
			'top_right',
			'middle_left',
			'middle_center',
			'middle_right',
			'bottom_left',
			'bottom_center',
			'bottom_right',
		]

		self.vars: dict[str, tk.Variable] = {}
		self._build_ui()
		self._fit_to_content()
		self.load_config()
		self._fit_to_content()

	def _fit_to_content(self):
		self.root.update_idletasks()
		width = self.root.winfo_reqwidth()
		height = self.root.winfo_reqheight()
		self.root.geometry(f'{width}x{height}')
		self.root.minsize(width, height)

	def _build_ui(self):
		container = ttk.Frame(self.root, padding=14)
		container.pack(fill=tk.BOTH, expand=True)

		title = ttk.Label(container, text='MURZX Konfiguration', font=('Segoe UI', 14, 'bold'))
		title.pack(anchor=tk.W)

		subtitle = ttk.Label(container, text=f'Datei: {self.config_path.name}')
		subtitle.pack(anchor=tk.W, pady=(2, 10))

		self._create_backpic_section(container)
		self._create_speed_section(container)
		self._create_harddisk_section(container)
		self._create_weather_section(container)

		button_row = ttk.Frame(container)
		button_row.pack(fill=tk.X, pady=(12, 0))

		ttk.Button(button_row, text='Neu laden', command=self.load_config).pack(side=tk.LEFT)
		ttk.Button(button_row, text='Standardwerte', command=self.apply_defaults).pack(side=tk.LEFT, padx=(8, 0))
		ttk.Button(button_row, text='Speichern', command=self.save_config).pack(side=tk.RIGHT)

	def _section(self, parent, title: str):
		frame = ttk.LabelFrame(parent, text=title, padding=10)
		frame.pack(fill=tk.X, pady=6)
		return frame

	def _add_labeled_entry(self, parent, label: str, key: str, width: int = 18):
		row = ttk.Frame(parent)
		row.pack(fill=tk.X, pady=2)
		ttk.Label(row, text=label, width=20).pack(side=tk.LEFT)
		var = tk.StringVar()
		self.vars[key] = var
		ttk.Entry(row, textvariable=var, width=width).pack(side=tk.LEFT)

	def _add_labeled_combo(self, parent, label: str, key: str, values: list[str], width: int = 16):
		row = ttk.Frame(parent)
		row.pack(fill=tk.X, pady=2)
		ttk.Label(row, text=label, width=20).pack(side=tk.LEFT)
		var = tk.StringVar()
		self.vars[key] = var
		ttk.Combobox(row, textvariable=var, values=values, width=width, state='readonly').pack(side=tk.LEFT)

	def _create_backpic_section(self, parent):
		frame = self._section(parent, 'MURZXBackPic')
		self._add_labeled_combo(frame, 'Display', 'backpic.display', self.display_values)

		row = ttk.Frame(frame)
		row.pack(fill=tk.X, pady=2)
		ttk.Label(row, text='Bildpfad', width=20).pack(side=tk.LEFT)
		path_var = tk.StringVar()
		self.vars['backpic.image_path'] = path_var
		ttk.Entry(row, textvariable=path_var, width=46).pack(side=tk.LEFT, fill=tk.X, expand=True)
		ttk.Button(row, text='...', width=3, command=self.choose_image).pack(side=tk.LEFT, padx=(6, 0))

		click_var = tk.BooleanVar(value=True)
		self.vars['backpic.click_through'] = click_var
		ttk.Checkbutton(frame, text='Click-through aktiv', variable=click_var).pack(anchor=tk.W, pady=(4, 0))

		self._add_labeled_entry(frame, 'Transparenz (0-1)', 'backpic.alpha')

		self._add_labeled_entry(frame, 'Breite (0=Monitor)', 'backpic.width')
		self._add_labeled_entry(frame, 'Höhe (0=Monitor)', 'backpic.height')

	def _create_speed_section(self, parent):
		frame = self._section(parent, 'MURZXSpeed')
		self._create_common_widget_settings(frame, 'speed', include_position=True)

	def _create_harddisk_section(self, parent):
		frame = self._section(parent, 'MURZXHarddisk')
		self._create_common_widget_settings(frame, 'harddisk', include_position=True)

	def _create_common_widget_settings(self, frame, prefix: str, include_position: bool):
		self._add_labeled_combo(frame, 'Display', f'{prefix}.display', self.display_values)
		if include_position:
			self._add_labeled_combo(frame, 'Position', f'{prefix}.position', self.position_values)
		self._add_labeled_entry(frame, 'Rand (margin)', f'{prefix}.margin')
		self._add_labeled_entry(frame, 'Intervall (Sek.)', f'{prefix}.interval')
		self._add_labeled_entry(frame, 'Breite', f'{prefix}.width')
		self._add_labeled_entry(frame, 'Höhe', f'{prefix}.height')

	def _create_weather_section(self, parent):
		frame = self._section(parent, 'MURZXWeather')
		self._create_common_widget_settings(frame, 'weather', include_position=True)
		self._add_labeled_entry(frame, 'Ort Name', 'weather.location_name', width=38)
		self._add_labeled_entry(frame, 'Latitude', 'weather.lat')
		self._add_labeled_entry(frame, 'Longitude', 'weather.lon')

	def choose_image(self):
		path = filedialog.askopenfilename(
			title='Bild auswählen',
			filetypes=[('Bilder', '*.png;*.jpg;*.jpeg;*.bmp;*.gif'), ('Alle Dateien', '*.*')],
		)
		if path:
			self.vars['backpic.image_path'].set(path)

	def apply_defaults(self):
		self._apply_to_vars(DEFAULT_CONFIG)

	def _apply_to_vars(self, config: dict):
		self.vars['backpic.display'].set(str(config['MURZXBackPic'].get('display', 1)))
		self.vars['backpic.image_path'].set(config['MURZXBackPic'].get('image_path', ''))
		self.vars['backpic.click_through'].set(bool(config['MURZXBackPic'].get('click_through', True)))
		self.vars['backpic.alpha'].set(str(config['MURZXBackPic'].get('alpha', 1.0)))
		backpic_size = config['MURZXBackPic'].get('size', {})
		self.vars['backpic.width'].set(str(backpic_size.get('width', 0)))
		self.vars['backpic.height'].set(str(backpic_size.get('height', 0)))

		self._set_common_vars('speed', config['MURZXSpeed'])
		self._set_common_vars('harddisk', config['MURZXHarddisk'])
		self._set_common_vars('weather', config['MURZXWeather'])

		location = config['MURZXWeather'].get('location', {})
		self.vars['weather.location_name'].set(str(location.get('name', '')))
		self.vars['weather.lat'].set(str(location.get('lat', '')))
		self.vars['weather.lon'].set(str(location.get('lon', '')))

	def _set_common_vars(self, prefix: str, data: dict):
		size = data.get('size', {})
		self.vars[f'{prefix}.display'].set(str(data.get('display', 1)))
		self.vars[f'{prefix}.position'].set(str(data.get('position', 'bottom_right')))
		self.vars[f'{prefix}.margin'].set(str(data.get('margin', 20)))
		self.vars[f'{prefix}.interval'].set(str(data.get('query_interval_seconds', 1)))
		self.vars[f'{prefix}.width'].set(str(size.get('width', 350)))
		self.vars[f'{prefix}.height'].set(str(size.get('height', 220)))

	def _to_int(self, key: str, minimum: int, label: str) -> int:
		value = self.vars[key].get().strip()
		parsed = int(value)
		if parsed < minimum:
			raise ValueError(f'{label} muss mindestens {minimum} sein.')
		return parsed

	def _to_float(self, key: str, minimum: float, maximum: float, label: str) -> float:
		value = self.vars[key].get().strip()
		parsed = float(value)
		if parsed < minimum or parsed > maximum:
			raise ValueError(f'{label} muss zwischen {minimum} und {maximum} liegen.')
		return parsed

	def _build_common_config(self, prefix: str, min_interval: int, min_width: int, min_height: int) -> dict:
		return {
			'display': self._to_int(f'{prefix}.display', 1, 'Display'),
			'position': self.vars[f'{prefix}.position'].get().strip() or 'bottom_right',
			'margin': self._to_int(f'{prefix}.margin', 0, 'Margin'),
			'query_interval_seconds': self._to_int(f'{prefix}.interval', min_interval, 'Intervall'),
			'size': {
				'width': self._to_int(f'{prefix}.width', min_width, 'Breite'),
				'height': self._to_int(f'{prefix}.height', min_height, 'Höhe'),
			},
		}

	def build_config_from_vars(self) -> dict:
		weather = self._build_common_config('weather', 60, 200, 120)
		weather['location'] = {
			'name': self.vars['weather.location_name'].get().strip() or 'Unbekannt',
			'lat': float(self.vars['weather.lat'].get().strip()),
			'lon': float(self.vars['weather.lon'].get().strip()),
		}

		return {
			'MURZXBackPic': {
				'display': self._to_int('backpic.display', 1, 'Display'),
				'image_path': self.vars['backpic.image_path'].get().strip(),
				'click_through': bool(self.vars['backpic.click_through'].get()),
				'alpha': self._to_float('backpic.alpha', 0.0, 1.0, 'Transparenz'),
				'size': {
					'width': self._to_int('backpic.width', 0, 'BackPic Breite'),
					'height': self._to_int('backpic.height', 0, 'BackPic Höhe'),
				},
			},
			'MURZXSpeed': self._build_common_config('speed', 1, 200, 120),
			'MURZXHarddisk': self._build_common_config('harddisk', 1, 260, 180),
			'MURZXWeather': weather,
			'MURZXConfigurator': {},
		}

	def load_config(self):
		if not self.config_path.exists():
			self.apply_defaults()
			try:
				with open(self.config_path, 'w', encoding='utf-8') as config_file:
					json.dump(DEFAULT_CONFIG, config_file, ensure_ascii=False, indent=2)
			except Exception as error:
				messagebox.showwarning('Konfiguration', f'Standarddatei konnte nicht angelegt werden:\n{error}')
			return

		try:
			with open(self.config_path, 'r', encoding='utf-8') as config_file:
				loaded = json.load(config_file)
			if not isinstance(loaded, dict):
				raise ValueError('Konfiguration ist kein JSON-Objekt.')
			merged = json.loads(json.dumps(DEFAULT_CONFIG))
			for key, value in loaded.items():
				if isinstance(value, dict):
					merged[key] = value
			self._apply_to_vars(merged)
		except Exception as error:
			messagebox.showwarning('Konfiguration', f'Konfiguration konnte nicht geladen werden:\n{error}')
			self.apply_defaults()

	def save_config(self):
		try:
			config = self.build_config_from_vars()
			with open(self.config_path, 'w', encoding='utf-8') as config_file:
				json.dump(config, config_file, ensure_ascii=False, indent=2)
			messagebox.showinfo('Konfiguration', f'Gespeichert: {self.config_path}')
		except ValueError as error:
			messagebox.showerror('Ungültige Eingabe', str(error))
		except Exception as error:
			messagebox.showerror('Speicherfehler', str(error))

	def run(self):
		self.root.mainloop()


def main():
	app = MURZXConfiguratorApp()
	app.run()


if __name__ == '__main__':
	main()
