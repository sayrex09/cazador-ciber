import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class CLITests(unittest.TestCase):
    def test_help_lists_search_and_web(self):
        p = subprocess.run([sys.executable, '-m', 'cazador', '--help'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn('buscar', p.stdout)
        self.assertIn('web', p.stdout)

    def test_help_buscar_ofrece_la_fuente_bcp(self):
        p = subprocess.run([sys.executable, '-m', 'cazador', 'buscar', '--help'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn('practicas_bcp', p.stdout)
        self.assertIn('practicas_bbva', p.stdout)

    def test_help_lista_cv(self):
        p = subprocess.run([sys.executable, '-m', 'cazador', '--help'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        self.assertIn('cv', p.stdout)

    def test_unknown_command_fails(self):
        p = subprocess.run([sys.executable, '-m', 'cazador', 'desconocido'], cwd=ROOT, capture_output=True)
        self.assertEqual(p.returncode, 2)
