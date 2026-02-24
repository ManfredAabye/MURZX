# MURZX Harddisk-Modul.
# Dieses Widget zeigt Laufwerksstatus und Speicherbelegung transparent auf dem Desktop.
# Startbar über MURZX.py oder direkt als Einzelmodul.
# Copyright (c) 2026, Manfred Zainhofer
# All rights reserved

import tkinter as tk
from tkinter import font
import json
import ctypes
from pathlib import Path

import psutil


class HarddiskDesktopWidget:
	def __init__(self):
		self.root = tk.Tk()
		self.widget_key = 'MURZXHarddisk'
		self.legacy_widget_key = 'HarddiskDesktopWidget'

		self.root.overrideredirect(True)
		self.root.attributes('-topmost', True)
		self.root.attributes('-transparentcolor', 'black')
		self.root.attributes('-alpha', 0.9)
		self.root.configure(bg='black')

		self.config_file = self.find_config_file()
		self.config = self.load_config()
		self.display = self.config.get('display', 1)
		self.position = self.config.get('position', 'bottom_left')
		self.window_size = self.config.get('size', {'width': 420, 'height': 260})
		self.margin = self.config.get('margin', 20)
		self.query_interval_seconds = self.config.get('query_interval_seconds', 3)

		self.root.geometry(f"{self.window_size['width']}x{self.window_size['height']}+50+50")

		self.create_widgets()
		self.position_on_selected_display(position=self.position, margin=self.margin)

		self.update_disks()

	def find_config_file(self):
		config_name = 'MURZXconfig.json'

		try:
			config_path = Path(__file__).with_name(config_name)
			if config_path.exists():
				return config_path
		except Exception:
			pass

		try:
			project_dir = Path(__file__).parent
			config_path = project_dir / config_name
			if config_path.exists():
				return config_path
		except Exception:
			pass

		try:
			config_path = Path.home() / config_name
			if config_path.exists():
				return config_path
		except Exception:
			pass

		try:
			return Path(__file__).with_name(config_name)
		except Exception:
			return Path(config_name)

	def normalize_position(self, position):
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
		except Exception:
			pass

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

	def position_on_selected_display(self, position='bottom_right', margin=20):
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

	def load_config(self):
		default_config = {
			'display': 1,
			'position': 'bottom_left',
			'margin': 20,
			'query_interval_seconds': 3,
			'size': {
				'width': 420,
				'height': 260
			}
		}

		resolved = {
			'display': default_config['display'],
			'position': default_config['position'],
			'margin': default_config['margin'],
			'query_interval_seconds': default_config['query_interval_seconds'],
			'size': {
				'width': default_config['size']['width'],
				'height': default_config['size']['height']
			}
		}

		if self.config_file.exists():
			try:
				with open(self.config_file, 'r') as f:
					root_config = json.load(f)
					if isinstance(root_config, dict):
						loaded = root_config.get(
							self.widget_key,
							root_config.get(self.legacy_widget_key, root_config)
						)
						if not isinstance(loaded, dict):
							loaded = {}

						display = loaded.get('display', default_config['display'])
						position = loaded.get('position', default_config['position'])
						margin = loaded.get('margin', default_config['margin'])
						query_interval_seconds = loaded.get('query_interval_seconds', default_config['query_interval_seconds'])
						size = loaded.get('size', default_config['size'])

						try:
							display = int(display)
						except Exception:
							display = default_config['display']
						if display not in (1, 2, 3, 4):
							display = default_config['display']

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
						if query_interval_seconds < 1:
							query_interval_seconds = 1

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

						if width < 260:
							width = 260
						if height < 180:
							height = 180

						resolved = {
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

		return resolved

	def create_widgets(self):
		width = self.window_size.get('width', 420)
		height = self.window_size.get('height', 260)
		scale = min(width / 420, height / 260)

		disk_font = font.Font(family='Helvetica', size=max(9, int(12 * scale)))

		disk_pad = max(4, int(8 * scale))

		self.disk_text = tk.Text(
			self.root,
			font=disk_font,
			bg='black',
			fg='#b2f7ef',
			bd=0,
			relief='flat',
			highlightthickness=0,
			wrap='none',
			height=6
		)
		self.disk_text.pack(side='bottom', pady=(0, disk_pad), padx=10, fill='x', anchor='w')
		self.disk_text.tag_configure('usage_green', foreground='#88e19b')
		self.disk_text.tag_configure('usage_yellow', foreground='#f7d794')
		self.disk_text.tag_configure('usage_red', foreground='#ff6b6b')
		self.disk_text.insert('1.0', 'Laufwerke werden geladen...')
		self.disk_text.config(state='disabled')

		self.disk_text.bind('<Button-1>', self.start_move)
		self.disk_text.bind('<B1-Motion>', self.on_move)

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

	def format_size_gb(self, bytes_value):
		return f"{bytes_value / (1024 ** 3):.0f} GB"

	def get_disks_lines(self):
		lines = []
		partitions = psutil.disk_partitions(all=False)

		for part in partitions:
			if 'cdrom' in part.opts.lower() or part.fstype == '':
				continue
			try:
				usage = psutil.disk_usage(part.mountpoint)
				lines.append(
					(
						(
							f"{part.device}  Belegt: {self.format_size_gb(usage.used)} von "
							f"{self.format_size_gb(usage.total)} ({usage.percent:.0f}%), "
							f"Frei: {self.format_size_gb(usage.free)}"
						),
						usage.percent
					)
				)
			except Exception:
				continue

		if not lines:
			return [('Keine Laufwerksdaten verfügbar', None)]

		return lines[:6]

	def update_disks(self):
		try:
			lines = self.get_disks_lines()
			self.disk_text.config(state='normal')
			self.disk_text.delete('1.0', tk.END)
			for line, percent in lines:
				if percent is None:
					tag = 'usage_yellow'
				elif percent >= 85:
					tag = 'usage_red'
				elif percent >= 70:
					tag = 'usage_yellow'
				else:
					tag = 'usage_green'
				self.disk_text.insert(tk.END, line + '\n', tag)
			self.disk_text.config(state='disabled')
		except Exception:
			self.disk_text.config(state='normal')
			self.disk_text.delete('1.0', tk.END)
			self.disk_text.insert('1.0', 'Laufwerksdaten nicht verfügbar')
			self.disk_text.config(state='disabled')

		self.root.after(self.query_interval_seconds * 1000, self.update_disks)

	def run(self):
		self.root.mainloop()


if __name__ == '__main__':
	try:
		widget = HarddiskDesktopWidget()
		widget.run()
	except Exception as e:
		print(f'Fehler: {e}')
		input('Drücke Enter zum Beenden...')
