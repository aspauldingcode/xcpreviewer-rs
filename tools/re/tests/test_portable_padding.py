import unittest
from reloop.primarysource import parse,validate,lower,expected,expression

class PaddingTests(unittest.TestCase):
    def test_outer_extent_and_identity(self):
        base=expression(4,width=17,height=9);plain=parse(base)
        self.assertEqual(parse(base+'.padding(0)'),plain)
        cfg=parse(base+'.padding(3)');self.assertEqual((cfg['width'],cfg['height'],cfg['padding']),(23,15,3))
    def test_complete_transparent_border_stride_padding_and_tail(self):
        cfg=parse(expression(4,width=2,height=1)+'.padding(1)');raw=expected(cfg,20)
        row0=bytes(16)+bytes([165])*4
        row1=bytes(4)+bytes([96,64,95,255])*2+bytes(4)+bytes([165])*4
        self.assertEqual(raw,row0+row1+row0+bytes([195])*(16384-60))
    def test_modifier_and_geometry_failure_controls(self):
        base=expression(4,width=17,height=9)
        for suffix in ['.padding()','.padding(-1)','.padding(1.5)','.padding(32)','.padding(.horizontal, 2)','.padding(1).padding(1)']:
            with self.subTest(suffix=suffix),self.assertRaises(ValueError):parse(base+suffix)
        with self.assertRaises(ValueError):parse(expression(4,width=64,height=1)+'.padding(1)')
        cfg=parse(base)
        for value in [True,-1,32]:
            with self.assertRaises(ValueError):validate(dict(cfg,padding=value))
    def test_invalid_stride_rejects_before_expected_allocation(self):
        cfg=parse(expression(4,width=2,height=2)+'.padding(31)')
        self.assertEqual(len(expected(cfg,256)),16384)
        for stride in [True,255,257]:
            with self.assertRaises(ValueError):expected(cfg,stride)

if __name__=='__main__':unittest.main()
