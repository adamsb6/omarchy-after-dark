"""Probe relocations must preserve imported far-pointer member offsets."""
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from ne16 import relocated_bytes


class NERelocationTests(unittest.TestCase):
    def test_imported_far_pointer_selector_member_keeps_addend(self):
        # The original loads theirModule.offset at member0 and its selector at
        # member2. Dropping the second addend makes both reads use the offset.
        target=(0x20,0x7000)
        low=relocated_bytes(5,target,struct.pack('<H',0),True)
        high=relocated_bytes(5,target,struct.pack('<H',2),True)
        self.assertEqual(struct.unpack('<H',low)[0],0x20)
        self.assertEqual(struct.unpack('<H',high)[0],0x22)

    def test_chain_word_is_not_an_addend(self):
        self.assertEqual(relocated_bytes(5,(0x1234,0x5678),b'\x02\x00',False),b'\x34\x12')
        self.assertEqual(relocated_bytes(3,(0x1234,0x5678)),b'\x34\x12\x78\x56')

    def test_offset_addition_wraps_at_a_word(self):
        self.assertEqual(relocated_bytes(5,(65535,0),b'\x02\x00',True),b'\x01\x00')

    def test_unqualified_additive_forms_fail(self):
        self.assertEqual(relocated_bytes(2,(0,0x5678),b'\x00\x00',True),b'\x78\x56')
        with self.assertRaises(ValueError):relocated_bytes(2,(0,0x5678),b'\x02\x00',True)
        with self.assertRaises(ValueError):relocated_bytes(3,(0,0),b'\x00'*4,True)


if __name__=='__main__':unittest.main()
