"""Build the Firefox Add-ons ZIP from the shared extension in this checkout."""
import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[2]
ADDON_ID = 'pale-blue-dot-tab@salsaparapizza.com'


def manifest_for_firefox(manifest):
    manifest = dict(manifest)
    manifest.pop('host_permissions')  # All three public APIs support CORS.
    manifest.pop('permissions')  # Chrome's required geolocation becomes optional.
    manifest['optional_permissions'] = ['geolocation']
    manifest['icons'] = {str(size): f'icon-{size}.png' for size in (48, 96, 128)}
    manifest['browser_specific_settings'] = {'gecko': {
        'id': ADDON_ID,
        'strict_min_version': '142.0',
        'data_collection_permissions': {'required': ['none'], 'optional': ['locationInfo', 'searchTerms']},
    }}
    return manifest


def dashboard_for_firefox(js):
    def change(old, new):
        nonlocal js
        if js.count(old) != 1:
            raise ValueError(f'Expected one Firefox dashboard anchor: {old}')
        js = js.replace(old, new)

    change('    let home = readDeviceHome() || readManualHome();', '''    const permissions = browser.permissions;
    const devicePermission = { permissions: ['geolocation'], data_collection: ['locationInfo'] };
    const cityPermission = { data_collection: ['searchTerms'] };
    let home = readManualHome();''')
    change("    const geolocationPermission = { permissions: ['geolocation'] };\n    const isExtension = Boolean(globalThis.chrome?.runtime?.id);\n\n", '')
    change("      // Chrome grants the required extension permission at install. Do not\n"
           "      // read the device location until the user enables it inside Home.\n"
           "      if (mode === 'manual' || (isExtension && mode !== 'device')) return;",
           "      if (mode !== 'device') return;")
    change("        granted = isExtension ? await globalThis.chrome.permissions?.contains(geolocationPermission) :\n"
           "          (await navigator.permissions?.query({ name: 'geolocation' }))?.state === 'granted';",
           '        granted = await permissions.contains(devicePermission);')
    change('      if (granted && current()) locateDevice(current, (next) => {', '''      if (!granted || !current()) return;
      const saved = readDeviceHome();
      if (saved) selectHome(saved);
      locateDevice(current, (next) => {''')
    change('      locateDevice(current, (next) => {\n        locationMode', '''      try {
        if (!await permissions.request(devicePermission)) { failure({ code: 1 }); return; }
        if (!current()) return;
      } catch { failure(); return; }
      locateDevice(current, (next) => {
        locationMode''')
    change("      write(status, t('Searching…'));", '''      // Request consent directly from the submit gesture. Never send a query on denial.
      try {
        if (!await permissions.request(cityPermission)) {
          if (version === locationVersion && dialog.open) write(status, t('City search permission denied.'));
          return;
        }
      } catch {
        if (version === locationVersion && dialog.open) write(status, t('City search unavailable. Try again.'));
        return;
      }
      if (version !== locationVersion || !dialog.open) return;
      write(status, t('Searching…'));''')
    change('    renderHome();\n    renderGlobe();\n    tick();', '''    permissions.onRemoved.addListener(({ permissions: removed = [], data_collection: data = [] }) => {
      if (!removed.includes('geolocation') && !data.includes('locationInfo')) return;
      locationVersion += 1;
      if (locationMode() !== 'device') return;
      try {
        localStorage.removeItem(deviceHomeKey);
        localStorage.removeItem(locationModeKey);
      } catch { /* Still clear the in-tab location. */ }
      selectHome(readManualHome());
    });
    renderHome();
    renderGlobe();
    tick();''')
    return js


def prepare(output):
    extension = ROOT / 'extension'
    manifest = manifest_for_firefox(json.loads((extension / 'manifest.json').read_text(encoding='utf-8')))
    target = output / f'pale-blue-dot-tab-firefox-{manifest["version"]}.zip'
    output.mkdir(parents=True, exist_ok=True)
    with ZipFile(target, 'w', ZIP_DEFLATED) as archive:
        for path in sorted(extension.iterdir()):
            if not path.is_file() or path.name.startswith('.'):
                continue
            if path.name == 'manifest.json':
                archive.writestr(path.name, json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
            elif path.name == 'dashboard.js':
                archive.writestr(path.name, dashboard_for_firefox(path.read_text(encoding='utf-8')))
            else:
                archive.write(path, path.name)
        for name in manifest['icons'].values():
            archive.write(ROOT / 'safari' / 'Icons' / name, name)
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    print(prepare(parser.parse_args().out))
