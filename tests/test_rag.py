import unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from rag import Chunk, Index, chunk_pages, validate_answer, ABSTAIN

class RetrievalTests(unittest.TestCase):
    def setUp(self):
        # Synthetic fixtures only; deliberately unrelated to candidate benchmark.
        self.index=Index([Chunk("P001C1",1,"The fictional Orchard Club meets on Tuesdays."),
                          Chunk("P002C1",2,"The fictional Astronomy Club meets on Wednesdays."),
                          Chunk("P003C1",3,"Fictional club membership details.")],3)
    def test_page_id_maps(self):
        c=chunk_pages(["alpha beta gamma","delta epsilon zeta"],2,1)
        self.assertEqual([x.page for x in c],[1,1,2,2])
    def test_both_retrieve(self):
        for variant in ("baseline","bm25"):
            self.assertEqual(self.index.retrieve("When does the Orchard Club meet?",variant)[0][1].page,1)
    def test_unknown_query(self):
        self.assertEqual(self.index.retrieve("quantum teleportation"),[])
    def test_invalid_citation(self):
        result=validate_answer({"supported":True,"answer":"incorrect","evidence":[{"id":"P999C4","quote":"fake"}]},self.index.chunks)
        self.assertEqual(result,(ABSTAIN,[],"invalid_citation"))
    def test_model_abstention(self):
        self.assertEqual(validate_answer({"supported":False},self.index.chunks)[0],ABSTAIN)
    def test_exact_citation(self):
        answer,src,reason=validate_answer({"supported":True,"answer":"Tuesday","evidence":[{"id":"P001C1","quote":"meets on Tuesdays"}]}, self.index.chunks)
        self.assertEqual((answer,src[0]["page"],reason),("Tuesday",1,"answered"))
    def test_invented_quote(self):
        self.assertEqual(validate_answer({"supported":True,"answer":"Tuesday","evidence":[{"id":"P001C1","quote":"wrong quote"}]},self.index.chunks)[2],"invalid_quote")
    def test_no_citation(self):
        self.assertEqual(validate_answer({"supported":True,"answer":"Tuesday","evidence":[]},self.index.chunks)[2],"malformed_answer")

if __name__=="__main__": unittest.main()
