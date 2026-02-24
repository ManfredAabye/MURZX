# MURZX Speed-Modul.
# Dieses Widget zeigt Systemlastwerte wie CPU/GPU transparent auf dem Desktop.
# Startbar über MURZX.py oder direkt als Einzelmodul.
# Copyright (c) 2026, Manfred Zainhofer
# All rights reserved

import tkinter as tk
from tkinter import font
import datetime
import json
import ctypes
from pathlib import Path
import subprocess

import psutil


class SpeedDesktopWidget:
	def __init__(self):
		self.root = tk.Tk()
		self.widget_key = 'MURZXSpeed'
		self.legacy_widget_key = 'SpeedDesktopWidget'

		self.root.overrideredirect(True)
		self.root.attributes('-topmost', True)
		self.root.attributes('-transparentcolor', 'black')
		self.root.attributes('-alpha', 0.9)
		self.root.configure(bg='black')

		self.metrics_cache = None
		self.metrics_cache_time = 0
		self.metrics_cache_duration = 1

		self.config_file = self.find_config_file()
		self.config = self.load_config()
		self.display = self.config.get('display', 1)
		self.position = self.config.get('position', 'top_left')
		self.window_size = self.config.get('size', {'width': 350, 'height': 220})
		self.margin = self.config.get('margin', 20)
		self.query_interval_seconds = self.config.get('query_interval_seconds', 1)
		self.metrics_cache_duration = self.query_interval_seconds

		self.root.geometry(f"{self.window_size['width']}x{self.window_size['height']}+50+50")

		self.create_widgets()
		self.position_on_selected_display(position=self.position, margin=self.margin)

		self.update_metrics()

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
			'rechts_oben': 'top_right',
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

	def load_config(self):
		default_config = {
			'display': 1,
			'position': 'top_left',
			'margin': 20,
			'query_interval_seconds': 1,
			'size': {
				'width': 350,
				'height': 220
			}
		}

		resolved_config = default_config.copy()
		resolved_config['size'] = default_config['size'].copy()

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

						if width < 200:
							width = 200
						if height < 120:
							height = 120

						resolved_config = {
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
		width = self.window_size.get('width', 350)
		height = self.window_size.get('height', 220)
		scale = min(width / 350, height / 220)

		stats_font = font.Font(family='Helvetica', size=max(9, int(12 * scale)))

		top_pad = max(6, int(12 * scale))
		stats_pad = max(3, int(6 * scale))

		cpu_color = '#ffffff'
		gpu_color = '#7bdff2'

		self.cpu_label = tk.Label(
			self.root,
			font=stats_font,
			fg=cpu_color,
			bg='black',
			justify='left',
			anchor='w',
			text='CPU: wird geladen...'
		)
		self.cpu_label.pack(pady=(top_pad, 0), padx=10, fill='x', anchor='w')

		self.gpu_label = tk.Label(
			self.root,
			font=stats_font,
			fg=gpu_color,
			bg='black',
			justify='left',
			anchor='w',
			text='GPU: wird geladen...'
		)
		self.gpu_label.pack(pady=(stats_pad, 0), padx=10, fill='x', anchor='w')

		self.ram_label = tk.Label(
			self.root,
			font=stats_font,
			fg='#c3f584',
			bg='black',
			justify='left',
			anchor='w',
			text='RAM: wird geladen...'
		)
		self.ram_label.pack(pady=(stats_pad, 0), padx=10, fill='x', anchor='w')

		self.vram_label = tk.Label(
			self.root,
			font=stats_font,
			fg='#f7d794',
			bg='black',
			justify='left',
			anchor='w',
			text='VRAM: wird geladen...'
		)
		self.vram_label.pack(pady=(stats_pad, 0), padx=10, fill='x', anchor='w')

		labels = [
			self.cpu_label,
			self.gpu_label,
			self.ram_label,
			self.vram_label,
		]

		for label in labels:
			label.bind('<Button-1>', self.start_move)
			label.bind('<B1-Motion>', self.on_move)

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

	def format_bytes_gb(self, value_bytes):
		try:
			gb_value = float(value_bytes) / (1024 ** 3)
			return f'{gb_value:.1f} GB'
		except Exception:
			return 'N/A'

	def get_gpu_usage(self):
		try:
			import GPUtil

			gpus = GPUtil.getGPUs()
			if gpus:
				usage = round(gpus[0].load * 100)
				return f'{usage}%'
		except Exception:
			pass

		try:
			result = subprocess.run(
				[
					'nvidia-smi',
					'--query-gpu=utilization.gpu',
					'--format=csv,noheader,nounits'
				],
				capture_output=True,
				text=True,
				timeout=2,
				creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)
			)
			if result.returncode == 0:
				first_line = result.stdout.splitlines()[0].strip()
				if first_line:
					return f'{first_line}%'
		except Exception:
			pass

		return 'N/A'

	def get_gpu_memory(self):
		try:
			import GPUtil

			gpus = GPUtil.getGPUs()
			if gpus:
				total_mb = gpus[0].memoryTotal
				free_mb = gpus[0].memoryFree
				return {
					'total_gb': total_mb / 1024,
					'free_gb': free_mb / 1024
				}
		except Exception:
			pass

		try:
			result = subprocess.run(
				[
					'nvidia-smi',
					'--query-gpu=memory.total,memory.free',
					'--format=csv,noheader,nounits'
				],
				capture_output=True,
				text=True,
				timeout=2,
				creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)
			)
			if result.returncode == 0:
				first_line = result.stdout.splitlines()[0].strip()
				if first_line:
					parts = [p.strip() for p in first_line.split(',')]
					if len(parts) >= 2:
						try:
							total_mb = float(parts[0])
							free_mb = float(parts[1])
							return {
								'total_gb': total_mb / 1024,
								'free_gb': free_mb / 1024
							}
						except Exception:
							pass
		except Exception:
			pass

		return None

	def get_metrics(self):
		try:
			cpu_percent = round(psutil.cpu_percent(interval=None))
			gpu_percent = self.get_gpu_usage()
			memory = psutil.virtual_memory()
			ram_total = self.format_bytes_gb(memory.total)
			ram_free = self.format_bytes_gb(memory.available)
			vram = self.get_gpu_memory()
			return {
				'cpu': cpu_percent,
				'gpu': gpu_percent,
				'ram_total': ram_total,
				'ram_free': ram_free,
				'vram': vram,
			}
		except Exception:
			return None

	def update_metrics(self):
		current_time = datetime.datetime.now().timestamp()

		if (
			not self.metrics_cache
			or (current_time - self.metrics_cache_time) > self.metrics_cache_duration
		):
			self.metrics_cache = self.get_metrics()
			if self.metrics_cache:
				self.metrics_cache_time = current_time

		if self.metrics_cache:
			self.cpu_label.config(text=f"CPU: {self.metrics_cache['cpu']}%")
			self.gpu_label.config(text=f"GPU: {self.metrics_cache['gpu']}")
			self.ram_label.config(
				text=f"RAM: {self.metrics_cache['ram_free']} frei / {self.metrics_cache['ram_total']}"
			)
			vram = self.metrics_cache.get('vram')
			if vram:
				self.vram_label.config(
					text=f"VRAM: {vram['free_gb']:.1f} GB frei / {vram['total_gb']:.1f} GB"
				)
			else:
				self.vram_label.config(text='VRAM: N/A')
		else:
			self.cpu_label.config(text='CPU: nicht verfügbar')
			self.gpu_label.config(text='GPU: nicht verfügbar')
			self.ram_label.config(text='RAM: nicht verfügbar')
			self.vram_label.config(text='VRAM: nicht verfügbar')

		self.root.after(self.query_interval_seconds * 1000, self.update_metrics)

	def run(self):
		self.root.mainloop()


if __name__ == '__main__':
	try:
		widget = SpeedDesktopWidget()
		widget.run()
	except Exception as e:
		print(f'Fehler: {e}')
		input('Drücke Enter zum Beenden...')
