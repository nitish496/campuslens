"""Synthetic generalized curriculum fixture; no candidate benchmark questions used."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
from structured import Curriculum,detect_header,verified_sources,Evidence
page1="""Fictional College
First Semester (1st year of UG)
1    Botany Research    ZZ101    2-1-0    3    40
2    Field Placement    ZZV01 /    0-0-8    4    160
Second Semester (1st year of UG)
1    Soil Analysis    ZZ102    1-0-2    2    35
2    Field Placement    ZZV02 /    0-0-8    4    160
3    Seminar*    1-0-0    1
*Applicable only to students who are not enrolled in the first semester.
Sr.   Elective    Code    Scheme
1.   Soil Analysis    ZZXXX    1-0-0
"""
page2="""Fictional College
B. Tech. I Semester – I   Scheme   L   T   P   Credit
BOTANY RESEARCH
ZZ101   2   1   0   03
2. Syllabus
Plant Anatomy    (06 Hours)
Microscopic Methods    (04 Hours)
Tutorials will be based on coverage of these topics.    (05 Hours)
(Total Contact Time: 10 Hours + 05 Hours = 15 Hours)
3. Tutorials:
1. Fictional practice
4. Books Recommended
"""
page3="""Fictional College
B. Tech. I Semester – II   Scheme   L   T   P   Credit
SOIL ANALYSIS   1   0   2   02
ZZ102
2. Syllabus
Soil Composition   (03 Hours)
Sample Preparation   (04 Hours)
Practicalswill be based on the above topics separately.    (08 Hours)
(Total Contact Time: 07 Hours + 08 Hours = 15 Hours)
3. Practicals:
1. Collect soil
2. Label sample
3. Measure moisture
4. Books Recommended
"""
class TestStructured(unittest.TestCase):
    def setUp(self):self.doc=Curriculum([page1,page2,page3])
    def test_course_parsing(self):
        self.assertEqual(self.doc.courses["ZZ101"].scheme,(2,1,0))
        self.assertEqual(self.doc.courses["ZZ102"].credits,2)
        self.assertEqual(self.doc.courses["ZZ102"].header.page,3)
    def test_units(self):
        c=self.doc.courses["ZZ101"];self.assertEqual([x.hours for x in c.units],[6,4]);self.assertEqual(c.contact_total,15)
    def test_numbered_practicals(self):
        c=self.doc.courses["ZZ102"];self.assertEqual(c.practical_numbers,{1,2,3});self.assertEqual(c.practical_hours,8)
    def test_scheme_route(self):
        a,e,r=self.doc.resolve("State the scheme and credits of ZZ101");self.assertIn("2-1-0",a);self.assertIn("3 credits",a);self.assertEqual(e[0].page,2)
    def test_unit_arithmetic(self):
        a,e,r=self.doc.resolve("Do the units of ZZ101 sum to the stated lecture hours?");self.assertIn("6 + 4 = 10",a);self.assertTrue(a.startswith("Yes"))
    def test_single_unit(self):
        a,e,r=self.doc.resolve("How many hours are assigned to Plant Anatomy in ZZ101?");self.assertIn("6 hours",a)
    def test_compare(self):
        a,e,r=self.doc.resolve("Compare ZZ101 and ZZ102 contact hours.");self.assertIn("same total",a)
    def test_missing_admin(self):
        a,e,r=self.doc.resolve("What is the tuition fee per year?");self.assertEqual(r,"scope_abstained");self.assertEqual(e,[])
    def test_admin_presence_not_blanket_reject(self):
        d=Curriculum([page1+"\nTuition fee: Fictional units 100",page2,page3])
        self.assertFalse(d.scope_absent("What is the tuition fee?"))
    def test_optional_two_digit_codes_and_footnote(self):
        a,e,r=self.doc.resolve("In which semesters is Field Placement offered as an option?");self.assertEqual(a,"Semesters I and II")
        a,e,r=self.doc.resolve("A student is enrolled in Semester I. Is the Semester II Seminar footnote relevant?");self.assertTrue(a.startswith("No."))
    def test_randomized_fictional_schema_values(self):
        import random
        rng=random.Random(732)
        for k in range(12):
            code="ZX"+str(701+k)
            credits=rng.randint(1,9); lecture=rng.randint(1,4); tutorial=rng.randint(0,2); practical=rng.randint(0,3)
            h1,h2=rng.randint(2,10),rng.randint(2,10)
            page=f"""Fictional technical college
B. Tech. I Semester – I   Scheme   L   T   P   Credit
OCEAN FIELD METHODS
{code}   {lecture}   {tutorial}   {practical}   {credits:02d}
2. Syllabus
Sample analysis   ({h1} Hours)
Field technique   ({h2} Hours)
(Total Contact Time: {h1+h2} Hours)
"""
            doc=Curriculum([page]);a,e,r=doc.resolve(f"Please give the credit count and L-T-P scheme for {code}.")
            self.assertIn(f"{credits} credits",a);self.assertIn(f"{lecture}-{tutorial}-{practical}",a);self.assertEqual(e[0].page,1)
            a,e,r=doc.resolve(f"Do the units for {code} sum to the stated lecture hours?")
            self.assertTrue(a.startswith("Yes"));self.assertIn(f"{h1} + {h2} = {h1+h2}",a)
    def test_wrapped_unit_heading(self):
        d=Curriculum([page1,page2.replace("Plant Anatomy    (06 Hours)","PLANT ANATOMY AND\n   TISSUE MICROSCOPY    (06 Hours)"),page3])
        self.assertEqual(d.courses["ZZ101"].units[0].title,"PLANT ANATOMY AND TISSUE MICROSCOPY")
        a,e,r=d.resolve("How many hours are assigned to Plant Anatomy and Tissue Microscopy in ZZ101?");self.assertIn("6 hours",a)
    def test_exact_or_original_page_evidence(self):
        doc=self.doc
        a,e,r=doc.resolve("State the scheme and credits of ZZ101");src=verified_sources(doc,e)[0]
        self.assertEqual(src["citation_kind"],"exact_layout_span")
        src=verified_sources(doc,[Evidence(2,"noncontiguous artificial span","test")])[0]
        self.assertEqual(src["quote"],"");self.assertEqual(src["citation_kind"],"original_page_snapshot")
        self.assertIn("BOTANY RESEARCH",src["passage"])
    def test_catalog_conflict(self):
        a,e,r=self.doc.resolve("What is the L-T-P of ZZ102 on the course page and elective list?");self.assertIn("1-0-2",a);self.assertIn("1-0-0",a);self.assertIn("inconsistent",a)
if __name__=="__main__":unittest.main()
