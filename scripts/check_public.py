"""Fail if tracked release files contain common private artifacts."""
import subprocess
from pathlib import Path


def violations(paths):
    """Devolver rutas privadas; permitir código Python en módulos de medios y respaldos."""
    bad = []
    for name in paths:
        p = Path(name)
        lower = name.lower()
        sprite_source = p.parts[:2] == ('app', 'sprites') and len(p.parts) == 3 and p.suffix == '.py'
        backup_source = p.parts[:2] == ('app', 'backups') and len(p.parts) == 3 and p.suffix == '.py'
        if (set(p.parts) & {'private_imports', '.optpoke', '.venv', 'node_modules'}
            or ('backups' in p.parts and not backup_source)
            or ('sprites' in p.parts and not sprite_source)
            or p.suffix.lower() in {'.db', '.sqlite', '.sqlite3', '.xlsx', '.xlsm', '.xls', '.zip', '.png', '.jpg'}
            or p.name.startswith('.env') or '.db-' in lower
            or (p.suffix == '.json' and any(x in lower for x in ('backup', 'respaldo')))):
            bad.append(name)
    return bad


if __name__ == '__main__':
    files = subprocess.check_output(['git', 'ls-files', '-z']).decode().split('\0')
    bad = violations(filter(None, files))
    if bad:
        raise SystemExit('Archivos no publicables: ' + ', '.join(bad))
    print('Revisión de archivos versionados: OK (no sustituye revisión manual de contenido).')
