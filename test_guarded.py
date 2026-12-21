import unittest
from guarded import checked, parse_document


class GuardTests(unittest.TestCase):
    def test_missing_or_changed_reference(self):
        raw = '{"kind":"payment","id":"P1","amount":12.50,"ref":"I1"}'
        text = 'سداد P1 SAR 12.50'
        self.assertIsNone(checked(text,raw))
        self.assertIsNone(checked(text+' المرجع I2',raw))
        self.assertEqual(checked(text+' المرجع I1',raw)['amount'],1250)

    def test_amount_and_document(self):
        raw = '{"kind":"invoice","id":"I1","amount":1250}'
        text = 'Invoice I1 | 10.00 + 2.50 | Total SAR 12.50'
        self.assertEqual(checked(text,raw)['amount'],1250)
        self.assertIsNone(checked(text,raw.replace('1250','12')))
        self.assertIsNone(parse_document(text.replace('10.00','11.00')))
        self.assertIsNone(checked(text+' extra',raw))
