import copy
import tempfile
import unittest
from pathlib import Path
from app.services.config_service import ConfigService,DEFAULTS,validate
class ConfigTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as directory:
            service=ConfigService(directory); config=service.load(); config['opacity']=71; config['mouse']['distance']=200
            service.save(config); self.assertEqual(ConfigService(directory).load(),config)
            self.assertEqual(list(Path(directory).glob('*.tmp')),[])
    def test_corrupt_backup(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'config.json'; path.write_text('{oops')
            service=ConfigService(directory); self.assertEqual(service.load(),DEFAULTS)
            self.assertTrue(service.warning); self.assertEqual(len(list(Path(directory).glob('config.invalid-*.json'))),1)
    def test_missing_fields_migrate(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory)/'config.json').write_text('{"opacity":80,"mouse":{"distance":150},"unknown":1}')
            config=ConfigService(directory).load(); self.assertEqual(config['opacity'],80); self.assertEqual(config['mouse']['speed'],800)
    def test_schema_future_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory)/'config.json').write_text('{"schema_version":2}')
            service=ConfigService(directory); self.assertEqual(service.load(),DEFAULTS); self.assertTrue(service.warning)
    def test_invalid_values(self):
        for key,value in [('opacity',0),('paused','yes'),('panel_position',[1,'x'])]:
            config=copy.deepcopy(DEFAULTS); config[key]=value
            with self.assertRaises(ValueError): validate(config)
    def test_modifiers(self):
        config=copy.deepcopy(DEFAULTS); config['mouse']['modifiers']='alt+banana'
        with self.assertRaises(ValueError): validate(config)
