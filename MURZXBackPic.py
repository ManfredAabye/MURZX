# MURZX BackPic-Modul.
# Dieses Widget zeigt ein Hintergrundbild rahmenlos über den gewählten Monitor an.
# Startbar über MURZX.py oder direkt als Einzelmodul.
# Copyright (c) 2026, Manfred Zainhofer
# All rights reserved

import tkinter as tk
import json
import ctypes
from pathlib import Path


class BackPicDesktopWidget:
	def __init__(self):
		self.root = tk.Tk()
		self.widget_key = 'MURZXBackPic'
		self.legacy_widget_key = 'BackPicDesktopWidget'
		self.photo_image = None

		self.root.overrideredirect(True)
		self.root.configure(bg='black')

		self.config_file = self.find_config_file()
		self.config = self.load_config()
		self.display = self.config.get('display', 1)
		self.image_path = self.config.get('image_path', '')
		self.click_through = bool(self.config.get('click_through', True))
		self.alpha = float(self.config.get('alpha', 1.0))
		self.window_size = self.config.get('size', {'width': 0, 'height': 0})
		self.window_width = 0
		self.window_height = 0

		if self.alpha < 0.0:
			self.alpha = 0.0
		if self.alpha > 1.0:
			self.alpha = 1.0

		self.monitor = self.get_target_monitor()
		self.set_window_geometry_to_monitor()
		self.root.attributes('-alpha', self.alpha)
		self.create_widgets()
		
		# Ensure window is fully initialized before loading image
		self.root.update()
		
		self.load_background_image()
		self.apply_background_window_mode()

		self.root.bind('<Escape>', self.quit_app)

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
						'monitor': {
							'left': monitor_info.rcMonitor.left,
							'top': monitor_info.rcMonitor.top,
							'right': monitor_info.rcMonitor.right,
							'bottom': monitor_info.rcMonitor.bottom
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
			monitors.append({
				'monitor': {
					'left': 0,
					'top': 0,
					'right': self.root.winfo_screenwidth(),
					'bottom': self.root.winfo_screenheight()
				},
				'is_primary': True
			})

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

	def get_target_monitor(self):
		monitors = self.get_monitors()
		target_monitor = self.select_monitor(monitors, self.display)
		if target_monitor:
			return target_monitor['monitor']
		return {
			'left': 0,
			'top': 0,
			'right': self.root.winfo_screenwidth(),
			'bottom': self.root.winfo_screenheight()
		}

	def set_window_geometry_to_monitor(self):
		left = self.monitor['left']
		top = self.monitor['top']
		monitor_width = self.monitor['right'] - self.monitor['left']
		monitor_height = self.monitor['bottom'] - self.monitor['top']

		configured_size = self.window_size if isinstance(self.window_size, dict) else {}
		try:
			configured_width = int(configured_size.get('width', 0))
		except Exception:
			configured_width = 0
		try:
			configured_height = int(configured_size.get('height', 0))
		except Exception:
			configured_height = 0

		width = configured_width if configured_width > 0 else monitor_width
		height = configured_height if configured_height > 0 else monitor_height
		width = max(1, min(width, monitor_width))
		height = max(1, min(height, monitor_height))

		x = left + ((monitor_width - width) // 2)
		y = top + ((monitor_height - height) // 2)

		self.window_width = width
		self.window_height = height
		self.root.geometry(f'{width}x{height}+{x}+{y}')

	def load_config(self):
		default_config = {
			'display': 1,
			'image_path': '',
			'click_through': True,
			'alpha': 1.0,
			'size': {
				'width': 0,
				'height': 0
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

						display = config.get('display', default_config['display'])
						image_path = config.get('image_path', default_config['image_path'])
						click_through = config.get('click_through', default_config['click_through'])
						alpha = config.get('alpha', default_config['alpha'])
						size = config.get('size', default_config['size'])

						try:
							display = int(display)
						except Exception:
							display = default_config['display']
						if display not in (1, 2, 3, 4):
							display = default_config['display']

						if not isinstance(image_path, str):
							image_path = default_config['image_path']

						try:
							alpha = float(alpha)
						except Exception:
							alpha = default_config['alpha']
						if alpha < 0.0:
							alpha = 0.0
						if alpha > 1.0:
							alpha = 1.0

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

						if width < 0:
							width = 0
						if height < 0:
							height = 0

						resolved_config = {
							'display': display,
							'image_path': image_path,
							'click_through': bool(click_through),
							'alpha': alpha,
							'size': {
								'width': width,
								'height': height
							}
						}
			except Exception:
				pass

		return resolved_config

	def create_widgets(self):
		self.canvas = tk.Canvas(self.root, highlightthickness=0, bd=0, bg='black')
		self.canvas.pack(fill='both', expand=True)

	def resolve_image_path(self):
		if not self.image_path:
			return None

		candidate = Path(self.image_path)
		if candidate.is_absolute() and candidate.exists():
			return candidate

		candidate_near_config = self.config_file.parent / self.image_path
		if candidate_near_config.exists():
			return candidate_near_config

		candidate_near_script = Path(__file__).parent / self.image_path
		if candidate_near_script.exists():
			return candidate_near_script

		return None

	def load_background_image(self):
		image_file = self.resolve_image_path()
		if not image_file:
			print(f'[BackPicDesktopWidget] Bildpfad nicht gefunden: {self.image_path}')
			print(f'[BackPicDesktopWidget] Config-Pfad: {self.config_file}')
			print(f'[BackPicDesktopWidget] Überprüfte Pfade: 1) {self.image_path} (absolut) 2) {self.config_file.parent / self.image_path} 3) {Path(__file__).parent / self.image_path}')
			self.canvas.create_text(
				20,
				20,
				anchor='nw',
				fill='white',
				text='Kein gueltiger image_path in MURZXconfig.json gesetzt.'
			)
			return

		try:
			from PIL import Image, ImageTk
			print('[BackPicDesktopWidget] Pillow wird verwendet')
		except Exception as e:
			print(f'[BackPicDesktopWidget] Pillow fehlt ({e}), versuche Tkinter-PhotoImage-Fallback')
			try:
				print(f'[BackPicDesktopWidget] Lade PNG direkt mit Tkinter: {image_file}')
				self.photo_image = tk.PhotoImage(file=str(image_file))
				print('[BackPicDesktopWidget] Tkinter-Fallback erfolgreich')
				self.canvas.create_image(0, 0, image=self.photo_image, anchor='nw')
				return
			except Exception as fallback_error:
				print(f'[BackPicDesktopWidget] Tkinter-Fallback fehlgeschlagen: {fallback_error}')
				self.canvas.create_text(
					20,
					20,
					anchor='nw',
					fill='white',
					text=f'Pillow fehlt und Tkinter-Fallback fehlgeschlagen: {fallback_error}'
				)
				return

		monitor_width = self.window_width if self.window_width > 0 else (self.monitor['right'] - self.monitor['left'])
		monitor_height = self.window_height if self.window_height > 0 else (self.monitor['bottom'] - self.monitor['top'])
		
		print(f'[BackPicDesktopWidget] Monitor-Größe: {monitor_width}x{monitor_height}')

		try:
			image = Image.open(image_file)
			print(f'[BackPicDesktopWidget] Bild geladen: {image.size}, Format: {image.format}')
			
			image_ratio = image.width / image.height
			monitor_ratio = monitor_width / monitor_height

			# Determine resampling filter based on Pillow version
			try:
				# Try newer Pillow API (10.0.0+)
				resample_filter = Image.Resampling.LANCZOS
			except AttributeError:
				# Fallback for older versions (use numeric constant for LANCZOS)
				resample_filter = 1  # LANCZOS filter ID

			if image_ratio > monitor_ratio:
				target_height = monitor_height
				target_width = int(target_height * image_ratio)
			else:
				target_width = monitor_width
				target_height = int(target_width / image_ratio)

			print(f'[BackPicDesktopWidget] Zielgröße: {target_width}x{target_height}')
			resized = image.resize((target_width, target_height), resample_filter)
			offset_x = (target_width - monitor_width) // 2
			offset_y = (target_height - monitor_height) // 2
			cropped = resized.crop((offset_x, offset_y, offset_x + monitor_width, offset_y + monitor_height))

			self.photo_image = ImageTk.PhotoImage(cropped)
			self.canvas.create_image(0, 0, image=self.photo_image, anchor='nw')
			print(f'[BackPicDesktopWidget] Hintergrund erfolgreich geladen: {image_file}')
		except Exception as e:
			print(f'[BackPicDesktopWidget] Bildladefehler: {e}')
			import traceback
			traceback.print_exc()
			self.canvas.create_text(
				20,
				20,
				anchor='nw',
				fill='white',
				text=f'Bild konnte nicht geladen werden: {e}'
			)

	def apply_background_window_mode(self):
		self.root.update_idletasks()
		hwnd = self.root.winfo_id()

		HWND_BOTTOM = 1
		SWP_NOSIZE = 0x0001
		SWP_NOMOVE = 0x0002
		SWP_NOACTIVATE = 0x0010

		try:
			ctypes.windll.user32.SetWindowPos(
				hwnd,
				HWND_BOTTOM,
				0,
				0,
				0,
				0,
				SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE
			)
		except Exception:
			pass

		if self.click_through:
			try:
				GWL_EXSTYLE = -20
				WS_EX_LAYERED = 0x00080000
				WS_EX_TRANSPARENT = 0x00000020
				WS_EX_TOOLWINDOW = 0x00000080

				ex_style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
				ex_style = ex_style | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW
				ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex_style)
			except Exception:
				pass

	def quit_app(self, event=None):
		self.root.quit()

	def run(self):
		self.root.mainloop()


if __name__ == '__main__':
	try:
		widget = BackPicDesktopWidget()
		widget.run()
	except Exception as e:
		print(f'Fehler: {e}')
		input('Drücke Enter zum Beenden...')
