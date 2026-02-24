# MURZX Starter zum gemeinsamen Starten aller Desktop-Widgets.
# Dieses Modul startet alle MURZX-Teilmodule und überwacht deren Laufzeit.
# Copyright (c) 2026, Manfred Zainhofer
# All rights reserved

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path


WIDGET_SCRIPTS = [
	'MURZXBackPic.py',
	'MURZXSpeed.py',
	'MURZXHarddisk.py',
	'MURZXWeather.py',
]


def start_widgets(base_dir: Path) -> list[subprocess.Popen]:
	processes: list[subprocess.Popen] = []

	for script_name in WIDGET_SCRIPTS:
		script_path = base_dir / script_name
		if not script_path.exists():
			print(f'Übersprungen (nicht gefunden): {script_name}')
			continue

		try:
			process = subprocess.Popen([sys.executable, str(script_path)], cwd=str(base_dir))
			processes.append(process)
			print(f'Gestartet: {script_name} (PID {process.pid})')
		except Exception as error:
			print(f'Fehler beim Start von {script_name}: {error}')

	return processes


def stop_widgets(processes: list[subprocess.Popen]) -> None:
	for process in processes:
		if process.poll() is None:
			process.terminate()

	for process in processes:
		if process.poll() is not None:
			continue
		try:
			process.wait(timeout=5)
		except subprocess.TimeoutExpired:
			process.kill()


def main() -> None:
	base_dir = Path(__file__).resolve().parent
	processes = start_widgets(base_dir)

	if not processes:
		print('Keine Widgets gestartet.')
		return

	print('Alle verfügbaren Widgets gestartet. Mit Strg+C beenden.')

	try:
		while True:
			alive = [process for process in processes if process.poll() is None]
			if not alive:
				print('Alle Widgets wurden beendet.')
				return
			time.sleep(1)
	except KeyboardInterrupt:
		print('\nBeende Widgets...')
		stop_widgets(processes)
		print('Widgets beendet.')


if __name__ == '__main__':
	main()