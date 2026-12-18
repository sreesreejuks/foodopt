import unittest
import offline as f
import settings

RULES = settings.read_json(f.EXAMPLE)
PROFILE = settings.load(path=settings.EXAMPLE)

class TestFood(unittest.TestCase):
    def test_counts(self):
        items=RULES['demo_items']
        self.assertEqual([len(f.splits(items,n)) for n in (3,6)],[122,203])
        self.assertEqual(len(f.splits(['ghee']*3,3)),3)

    def test_quotes(self):
        q=f.json.loads(f.Path('demo.json').read_text())
        best=f.compare(f.splits(RULES['demo_items'],6),q)
        self.assertEqual([best[i][0] for i in (1,2,3)],[56000,47000,46000])
        self.assertEqual((f.pick(best,1500),f.pick(best,0)),(2,3))

    def test_reuse(self):
        plans=f.splits(['masala']*2,2)
        q={'masala':[80,'X']}
        self.assertFalse(f.compare(plans,q))
        self.assertEqual(f.compare(plans,q,True)[2][0],16000)

    def test_aliases(self):
        self.assertEqual(f.normalize_quotes({'shake+single':[100,None]}, PROFILE),
                         {'poori1+vshake':[100,None]})

    def test_shakes(self):
        import subprocess, sys
        import tempfile
        from pathlib import Path
        from shutil import copyfile
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        for name in ('settings.py','profile-renames.json','baskets.py','offline.py','config.example.json','offline.example.json'):
            copyfile(settings.ROOT / name, root / name)

        def run(*args):
            return subprocess.run([sys.executable, 'offline.py', *args], cwd=root,
                                  capture_output=True, text=True)
        self.assertEqual(RULES['prices']['kshake'], 150)
        default = run('kshake')
        self.assertEqual(default.returncode, 0)
        self.assertEqual(default.stdout, run('kshake','--price','kshake=150').stdout)
        self.assertNotEqual(default.stdout, run('kshake','--price','kshake=160').stdout)
        self.assertEqual(run('kshake','--price','kshake=0').returncode, 2)
        result = run('kshake','vshake','--price','kshake=150')
        self.assertEqual(result.returncode, 0)
        self.assertIn('kshake+vshake', result.stdout)
        self.assertEqual(run('single','shake','--price','shake=140').stdout,
                         run('poori1','vshake','--price','vshake=140').stdout)
