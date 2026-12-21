import unittest
from athmar import Book, INV, PAY
from finance_ai import match, samples


class Extraction(unittest.TestCase):
    def test_split(self):
        groups = {}
        for split,row in samples():
            identifier = row['target']['id'][1:]
            self.assertEqual(groups.setdefault(identifier,split),split)
        self.assertEqual(len(groups),200)

    def test_guard(self):
        book = Book(':memory:')
        self.addCleanup(book.db.close)
        inv = dict(kind='invoice',id='I1',ref=None,amount=115000)
        pay = dict(kind='payment',id='P1',ref='I1',amount=70000)
        for bad in [dict(inv,amount=1),dict(inv,approve=True),None]:
            self.assertEqual(match(book,bad,INV,'fixture'),'hold')
        self.assertFalse(book.entries())
        self.assertEqual(match(book,inv,INV,'fixture'),'accepted')
        self.assertEqual(match(book,pay,PAY,'fixture'),'accepted')
        self.assertEqual(book.entries()['payment:P1']['match'],'I1')
