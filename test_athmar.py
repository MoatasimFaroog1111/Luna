import unittest
from tempfile import TemporaryDirectory
from athmar import Book, INV, PAY, demo, SCOPE


class Acceptance(unittest.TestCase):
    def setUp(self):
        self.b = Book(":memory:")
        self.addCleanup(self.b.db.close)

    def test_restart(self):
        with TemporaryDirectory() as folder:
            a = demo(folder)[0]
            b = demo(folder)[0]
            self.assertEqual(a["entries"],b["entries"])
            self.assertEqual(a["receipts"],dict(accepted=2,duplicate=2))
            for r in (a,b):
                self.assertFalse(r["provisional"])
                self.assertEqual(r["balances"],dict(expense=100000,input_vat=15000,
                                                    ap=-45000,bank=-70000))
                self.assertEqual((r["variance"],r["percent"],r["average"]),(10000,11.11,90000))

    def test_early_payment(self):
        self.b.receive(PAY,"bank")
        self.assertFalse(self.b.entries())
        self.b.receive(INV,"erp")
        self.assertEqual(len(self.b.entries()),2)

    def test_partial(self):
        for d in [dict(INV,total=1),dict(INV,company="other"),dict(INV,period="closed")]:
            self.b.receive(d,"batch")
        self.assertFalse(self.b.entries())
        self.b.receive(INV,"A")
        self.assertEqual(self.b.receive(INV,"B"),"duplicate")
        self.assertEqual(len(self.b.entries()),1)
        self.assertTrue(self.b.report({"2026-03":1},{"2026-01":1,"2026-02":1})["provisional"])

    def test_link(self):
        self.b.receive(INV,"A")
        self.b.receive(dict(INV,id="I2"),"A")
        self.b.receive(dict(PAY,ref=None),"bank")
        self.assertEqual(len(self.b.entries()),2)
        proof = dict(SCOPE,kind="link",id="P1",ref="I2")
        self.b.receive(proof,"proof")
        self.assertEqual(self.b.receive(proof,"retry"),"duplicate")
        self.assertEqual(self.b.entries()["payment:P1"]["match"],"I2")

    def test_readback(self):
        with self.assertRaises(ConnectionError):
            self.b.receive(INV,"A",True)
        self.b.db.execute("UPDATE remote SET entry='{}'")
        self.b.resume()
        self.assertEqual(self.b.row("SELECT state FROM events")[0],"disputed")

    def test_excess(self):
        self.b.receive(INV,"A")
        self.b.receive(PAY,"bank")
        self.b.receive(dict(PAY,id="P2"),"bank")
        self.assertEqual(len(self.b.entries()),2)
