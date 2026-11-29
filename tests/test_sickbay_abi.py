"""Original Win16 Catch contracts must preserve constructor caller registers."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]


class SickbayCatchAbiTests(unittest.TestCase):
    @unittest.skipUnless(os.getenv('AD_STAR_TREK_SOURCE')and importlib.util.find_spec('unicorn'),
                         'Requires supplied originals and optional research Unicorn')
    def test_original_constructor_preserves_si_di_with_pascal_catch_cleanup(self):
        script='''import sys
sys.path.insert(0,sys.argv.pop(1))
import sickbay_layout_oracle as p
# The source hash is pinned by the loader. Actual AD_MOD45 PUSHFARCATCH
# ends in retf4; catchptr/POPFARCATCH are distinct zero-pop contracts.
assert p.a.segs[44]['data'][53:56]==bytes.fromhex('ca0400')
p.u.reg_write(p.UC_X86_REG_SI,0x1234)
p.u.reg_write(p.UC_X86_REG_DI,0x5678)
obj=p.call(3,0x6f,[0,0])
assert obj>0
assert p.u.reg_read(p.UC_X86_REG_SI)==0x1234
assert p.u.reg_read(p.UC_X86_REG_DI)==0x5678
print('original Sickbay constructor preserved SI/DI')
'''
        result=subprocess.run([sys.executable,'-c',script,str(ROOT/'tools'),os.environ['AD_STAR_TREK_SOURCE']],
                              cwd=ROOT,capture_output=True,text=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)


if __name__=='__main__':unittest.main()
