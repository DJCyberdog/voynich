"""Deterministic controls for the experimental prepared classifier."""
import unittest
from unittest.mock import patch
from PIL import Image,ImageDraw
import vrs_rc2_compute_probe as probe


class PreparedClassifierTests(unittest.TestCase):
    def test_exact_multischeme_parity(self):
        im=Image.new('RGB',(96,40),'white');d=ImageDraw.Draw(im)
        d.line((2,2,29,35),fill='black',width=2);d.rectangle((36,5,59,30),fill='gray')
        inv={'a':(['x','y'],'0'*64),'b':(['u','v','w'],'1'*64)}
        models={'a':[[0.]*1024,[1.]*1024],'b':[[.1]*1024,[.1]*1024,[.4]*1024]}
        batches=[(im,[(0,0,32,40),(32,0,64,40)]),(im,[(64,0,96,40),(0,0,1,40)])]
        result=probe.compare(batches,inv,models,repeats=1)
        self.assertTrue(result['exact_output_parity']);self.assertEqual(result['candidates'],4)
        self.assertEqual(result['cpu_gpu_parity'],'NOT_RUN')
        self.assertEqual(len(result['measurements']),2)

    def test_invalid_bounds_and_no_cuda_fallback(self):
        with self.assertRaises(ValueError):probe.compare([],{}, {})
        with self.assertRaises(ValueError):probe.compare([],{}, {},device='auto')
        im=Image.new('RGB',(4,4))
        with patch('vrs_hardware.cuda_probe',return_value={'ok':False}):
            with self.assertRaises(probe.hw.ResourceBlocked):
                probe.compare([(im,[(0,0,4,4)])],{}, {},device='cuda')


if __name__=='__main__':unittest.main()
