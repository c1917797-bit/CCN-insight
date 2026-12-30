"""Offline end-to-end OCR check. Run with python3 -B scripts/ccn_ocr_smoke.py."""
import hashlib
import os
import re
import shutil
import unittest
from unittest.mock import patch
import zlib

import ccn_fulltext_sources as fs


def _stream(data, attributes=b''):
    return (b'<< ' + attributes + b' /Length %d >>\nstream\n' % len(data)
            + data + b'\nendstream')


def _text(lines):
    body = b'BT /F1 14 Tf 50 735 Td 24 TL\n'
    return _stream(body + b''.join(b'(' + line + b') Tj T*\n' for line in lines) + b'ET')


def _document(raster=None):
    """Minimal two-page PDF. Only the fixture generator uses standard PDF Helvetica."""
    cover = [b'arXiv:2612.11111v2 [cs.CL] 15 Dec 2026']
    cover += [b'This is a synthetic document for checking the native text reader.'] * 12
    page = (b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] '
            b'/Resources << %s >> /Contents %d 0 R >>')
    font = b'/Font << /F1 5 0 R >>'
    objects = [
        b'<< /Type /Catalog /Pages 2 0 R >>',
        b'<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>',
        page % (font, 6),
        page % (font if raster is None else b'/XObject << /Scan 8 0 R >>', 7),
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
        _text(cover),
    ]
    if raster is None:
        objects.append(_text([
            b'This page contains a short sample of printed English words.',
            b'The experiment compares several methods for reading documents.',
            b'Each method uses the same pages and the same original version.',
            b'The reader checks every paragraph before reporting the results.',
            b'The results include the number of images and the time required.',
            b'A reviewer can verify the evidence by checking the original paper.',
        ]))
    else:
        objects.append(_stream(b'q 612 0 0 792 0 0 cm /Scan Do Q'))
        objects.append(_stream(zlib.compress(raster), b'/Type /XObject /Subtype /Image '
                               b'/Width 1700 /Height 2200 /ColorSpace /DeviceGray '
                               b'/BitsPerComponent 8 /Filter /FlateDecode'))
    pdf = bytearray(b'%PDF-1.4\n')
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += b'%d 0 obj\n' % i + obj + b'\nendobj\n'
    start = len(pdf)
    size = len(objects) + 1
    pdf += b'xref\n0 %d\n0000000000 65535 f \n' % size
    for offset in offsets:
        pdf += b'%010d 00000 n \n' % offset
    pdf += b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (size, start)
    return bytes(pdf)


def _fixture():
    pgm = fs._tool(['pdftoppm', '-f', '2', '-l', '2', '-singlefile', '-gray',
                    '-scale-to', '2200', '-'], _document(), binary=True, timeout=8)
    header = re.match(rb'P5\s+1700\s+2200\s+255\r?\n', pgm)
    if not header or len(pgm) - header.end() != 1700 * 2200:
        raise RuntimeError('Unexpected PGM fixture dimensions')
    return _document(pgm[header.end():])


class OCRSmoke(unittest.TestCase):
    def test_scanned_page_and_confidence_gate(self):
        for name in ('pdfinfo', 'pdftotext', 'pdftoppm', 'tesseract'):
            self.assertIsNotNone(shutil.which(name), 'Required OCR tool missing: ' + name)
        data = _fixture()
        # The second page has no hidden text. A text-only pass must reject it.
        with patch.dict(os.environ, {'CCN_OCR': '0'}):
            with self.assertRaisesRegex(fs.SourceError, 'missing_pages|needs_ocr'):
                fs._parse(data, '2612.11111', 'v2')
        with patch.dict(os.environ, {'CCN_OCR': '1'}):
            result = fs._parse(data, '2612.11111', 'v2')
            self.assertEqual(result['version'], 'v2')
            self.assertEqual(result['sha256'], hashlib.sha256(data).hexdigest())
            self.assertEqual(result['ocr_pages'], [2])
            self.assertEqual(len(result['pages']), 2)
            self.assertIn('synthetic document', result['pages'][0])
            self.assertIn('experiment', result['pages'][1].lower())
            # Alter confidence only, leaving the actual recognized words intact.
            # This tests the rejection path without relying on stochastic image noise.
            original = fs._ocr_text
            def reject_low_confidence(tsv):
                rows = []
                for row in tsv.splitlines():
                    fields = row.split('\t', 11)
                    if fields[0] == '5':
                        fields[10] = '10'
                    rows.append('\t'.join(fields))
                return original('\n'.join(rows))
            with patch.object(fs, '_ocr_text', side_effect=reject_low_confidence) as gate:
                with self.assertRaisesRegex(fs.SourceError, 'needs_ocr'):
                    fs._parse(data, '2612.11111', 'v2')
                gate.assert_called_once()


if __name__ == '__main__':
    unittest.main()
