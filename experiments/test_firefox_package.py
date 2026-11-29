import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from store.firefox import ADDON_ID, prepare


class FirefoxPackageTests(unittest.TestCase):
    def test_package(self):
        with TemporaryDirectory() as directory:
            with ZipFile(prepare(Path(directory))) as archive:
                self.assertIsNone(archive.testzip())
                manifest = json.loads(archive.read('manifest.json'))
                shared = json.loads((Path(__file__).resolve().parents[1] / 'extension/manifest.json').read_text())
                self.assertEqual(manifest['version'], shared['version'])
                self.assertNotIn('host_permissions', manifest)
                self.assertNotIn('permissions', manifest)
                self.assertEqual(manifest['optional_permissions'], ['geolocation'])
                gecko = manifest['browser_specific_settings']['gecko']
                self.assertEqual(gecko['id'], ADDON_ID)
                self.assertEqual(gecko['data_collection_permissions'], {
                    'required': ['none'], 'optional': ['locationInfo', 'searchTerms'],
                })
                self.assertIn(manifest['chrome_url_overrides']['newtab'], archive.namelist())
                self.assertIn('localization.js', archive.namelist())
                self.assertTrue(set(manifest['icons'].values()).issubset(archive.namelist()))
                dashboard = archive.read('dashboard.js').decode()
                self.assertNotIn('chrome.permissions', dashboard)
                self.assertIn('permissions.contains(devicePermission)', dashboard)
                self.assertIn('permissions.request(cityPermission)', dashboard)
