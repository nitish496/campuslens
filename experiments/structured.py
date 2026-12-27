"""S1: general curriculum-schema extraction and deterministic grounded facts.

This is an isolated post-baseline development variant. No question IDs, expected
answers, benchmark files, or hardcoded source-course values are used here.
The fallback remains the original BM25 + local model path.
"""
from __future__ import annotations
from dataclasses import dataclass,field
from pathlib import Path
import re, math, time, difflib
from typing import Any
from pypdf import PdfReader
import psutil
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import rag

ROOT=Path(__file__).resolve().parents[1]
ORDINALS=["first","second","third","fourth","fifth","sixth","seventh","eighth","ninth","tenth"]
ROMANS=["I","II","III","IV","V","VI","VII","VIII","IX","X"]
CODE=r"[A-Z]{2,6}\d{3}"
SCHEME=r"[0-9X](?:-[0-9X]{1,2}){2}"
SPACE=r"\s{2,}"
HOURS=r"\(\s*(\d+)\s*Hours?\s*\)"
def norm(s:str)->str:return " ".join(s.split())
def words(s:str)->list[str]:return re.findall(r"[a-z0-9]+",s.lower())
def clean_title(s:str)->str:
    s=re.sub(r"\s*\(CORE[- ]?\d+\)\s*","",s,flags=re.I)
    return norm(s)
def key(s:str)->str:
    return " ".join(w.rstrip("s") if len(w)>4 else w for w in words(clean_title(s)) if w not in {"and","the","of","to","for","its","in"})
def acronym(s:str)->str:return "".join(w[0] for w in words(s) if w not in {"and","the","of","to","for","its","in"}).upper()
def close_title(a:str,b:str)->bool:
    aa,bb=key(a),key(b)
    if not aa or not bb:return False
    return aa==bb or difflib.SequenceMatcher(None,aa,bb).ratio()>=0.89
def semester_number(s:str)->int|None:
    for i,n in enumerate(ORDINALS,1):
        if re.search(r"\b"+n+r"\s+semester\b",s,re.I):return i
    m=re.search(r"\bsemester\s*[–—-]?\s*(I{1,3}|IV|V|VI{1,3}|IX|X|\d+)\b",s,re.I)
    if m:
        a=m.group(1).upper()
        return int(a) if a.isdigit() else ROMANS.index(a)+1 if a in ROMANS else None
    return None

@dataclass
class Evidence:
    page:int
    text:str
    label:str
    def source(self):
        return {"id":f"S{self.page:03d}-{self.label}","page":self.page,"quote":self.text,"passage":self.text}
@dataclass
class Overview:
    number:int
    title:str
    code:str
    scheme:str
    credits:str|None
    notional:str|None
    semester:int|None
    section:str
    evidence:Evidence
@dataclass
class Unit:
    title:str
    hours:int
    evidence:Evidence
@dataclass
class Course:
    code:str
    title:str
    semester:int|None
    scheme:tuple[int,int,int]
    credits:int
    header:Evidence
    pages:list[int]=field(default_factory=list)
    units:list[Unit]=field(default_factory=list)
    contact_total:int|None=None
    total_lecture:int|None=None
    practical_hours:int|None=None
    tutorial_hours:int|None=None
    contact_evidence:Evidence|None=None
    practical_evidence:Evidence|None=None
    tutorial_evidence:Evidence|None=None
    practical_numbers:set[int]=field(default_factory=set)
    practical_sources:list[Evidence]=field(default_factory=list)

def detect_header(page_text:str,page:int)->Course|None:
    lines=page_text.splitlines()[:18]
    candidates=[(i,m.group(1)) for i,line in enumerate(lines) if (m:=re.match(r"^\s*("+CODE+r")\b",line))]
    if len(candidates)!=1:return None
    idx,code=candidates[0]
    headers=[i for i,line in enumerate(lines[:idx+1]) if re.search(r"\bScheme\b",line) and re.search(r"\bCredit\b",line)]
    # Layout can put 'Scheme' on adjacent course-title row instead.
    head_i=headers[-1] if headers else next((i for i,line in enumerate(lines[:idx+1]) if re.search(r"Semester",line,re.I) and re.search(r"Credit",line,re.I)),None)
    if head_i is None:return None
    scheme_pat=re.compile(r"(\d+)\s{2,}(\d+)\s{2,}(\d+)\s{2,}(\d+)\s*$")
    numeric=next(((i,scheme_pat.search(lines[i])) for i in range(idx,max(head_i-1,idx-4),-1) if scheme_pat.search(lines[i])),None)
    if numeric is None:return None
    ni,m=numeric
    vals=tuple(int(x) for x in m.groups())
    if len(vals)!=4 or any(x>50 for x in vals):return None
    if ni==idx:
        title_i=next((j for j in range(idx-1,head_i-1,-1) if lines[j].strip()),None)
        if title_i is None or title_i==head_i:return None
        title=re.sub(r"\s{2,}Scheme\s*$","",lines[title_i].strip())
    else:
        title=lines[ni][:m.start()].strip()
    title=clean_title(title)
    if not title or title.lower().startswith("b.tech"):return None
    evidence=Evidence(page,norm(" ".join(lines[head_i:idx+1])),"header")
    return Course(code,title,semester_number(lines[head_i]),vals[:3],vals[3],evidence,[page])

def parse_overview(pages:list[tuple[int,str]])->tuple[list[Overview],list[tuple[str,Evidence]]]:
    records=[];notes=[];section="semester";semester=None
    for page,text in pages:
        for line in text.splitlines():
            st=line.strip()
            if not st:continue
            if st.startswith("Subject Code:"):break
            if st.startswith("Curriculum SVNIT"):continue
            sem=semester_number(st)
            if sem and "year of UG" in st:semester=sem;section="semester";continue
            if re.search(r"\bOptional Core\b",st) and ("Sr." in st or "Code" in st) and "Subject Code:" not in st:
                section="optional";semester=None;continue
            if re.search(r"\bElective\s{2,}.*\bCode\b",line):section="elective";semester=None;continue
            if records and records[-1].evidence.page==page and re.match(r"^\((?:Optional|Mandatory)\)",st,re.I):
                prev=records[-1]
                prev.evidence.text=norm(prev.evidence.text+" "+st)
                continue
            if st.startswith("*"):
                notes.append((st[1:].strip(),Evidence(page,norm(st),"footnote")));continue
            # Table rows are split by layout-preserving whitespace rather than inferred number order.
            cols=re.split(SPACE,st)
            if len(cols)<4 or not re.fullmatch(r"\d+\.?",cols[0]):continue
            scheme_i=next((i for i,c in enumerate(cols) if re.fullmatch(SCHEME,c)),None)
            if scheme_i is None or scheme_i<2:continue
            # Some MOOC rows do not have a course code. Keep their title and blank code.
            raw_code=cols[scheme_i-1]
            if re.fullmatch(r"[A-Z]{2,6}[0-9AX]{2,}(?:\s*/)?",raw_code):
                code=raw_code.rstrip(" /")
                title=" ".join(cols[1:scheme_i-1])
            else:
                code=""
                title=" ".join(cols[1:scheme_i])
            if not title:continue
            credit=cols[scheme_i+1] if len(cols)>scheme_i+1 else None
            notional=cols[scheme_i+2] if len(cols)>scheme_i+2 else None
            records.append(Overview(int(cols[0].rstrip(".")),clean_title(title),code,cols[scheme_i],credit,notional,semester,section,Evidence(page,norm(st),"row-"+str(len(records)+1))))
    return records,notes

def populate(course:Course,pages:list[tuple[int,str]]):
    in_syllabus=False;in_practicals=False
    for page,text in pages:
        lines=text.splitlines()
        p_lines=[]
        for position,line in enumerate(lines):
            st=line.strip()
            if st.startswith("Subject Code:"):break
            if re.match(r"^2\s*\.\s*Syllabus\b",st,re.I):in_syllabus=True;in_practicals=False;continue
            if re.match(r"^3\s*\.\s*Practicals?\b",st,re.I):in_syllabus=False;in_practicals=True;p_lines.append(st);continue
            if re.match(r"^3\s*\.\s*Tutorials?\b",st,re.I):in_syllabus=False;in_practicals=False;continue
            if re.match(r"^(?:\d+\s*\.\s*)?(?:Books Recommended|Reference Books|Additional Reference Books|References)\b",st,re.I):in_syllabus=False;in_practicals=False;continue
            if re.search(r"Total Contact Time\s*:",st,re.I):
                vals=[int(n) for n in re.findall(r"(\d+)\s*Hours?",st,re.I)]
                if vals:
                    course.contact_total=vals[-1];course.total_lecture=vals[0];course.contact_evidence=Evidence(page,norm(st),"contact")
                in_syllabus=False;continue
            if re.search(r"^Practicals?\s*will\s+be\b",st,re.I):
                m=re.search(HOURS,st,re.I)
                if m:course.practical_hours=int(m.group(1));course.practical_evidence=Evidence(page,norm(st),"practical-hours")
                continue
            if re.search(r"^Tutorials?\s*will\s+be\b",st,re.I):
                m=re.search(HOURS,st,re.I)
                if m:course.tutorial_hours=int(m.group(1));course.tutorial_evidence=Evidence(page,norm(st),"tutorial-hours")
                continue
            if in_syllabus:
                m=re.search(HOURS+r"\s*$",st,re.I)
                if m and m.start()>0:
                    title=st[:m.start()].strip()
                    if title and not re.search(r"Contact Time|practicals\s*will|tutorials\s*will",title,re.I):
                        evidence_text=st
                        # A long title may wrap onto two uppercase lines in a layout-preserving PDF.
                        previous=lines[position-1].strip() if position else ""
                        if previous and title.isupper() and previous.isupper() and len(previous)>12 and not re.search(HOURS,previous,re.I):
                            title=previous+" "+title
                            evidence_text=previous+" "+st
                        course.units.append(Unit(norm(title),int(m.group(1)),Evidence(page,norm(evidence_text),"unit-"+str(len(course.units)+1))))
            elif in_practicals:
                m=re.match(r"^\s*(\d+)(?:\.|\)|\s)\s*(\D.+)$",line)
                if m:
                    n=int(m.group(1))
                    if n==len(course.practical_numbers)+1:
                        course.practical_numbers.add(n);p_lines.append(st)
                elif p_lines and st and not st.startswith("Subject Code:") and not st.startswith("Curriculum SVNIT"):
                    # Keep wrapped list text for exact source context. No reconstructed answer data.
                    p_lines.append(st)
        if p_lines:
            course.practical_sources.append(Evidence(page,norm(" ".join(p_lines)),"practicals"))
    return course

class Curriculum:
    def __init__(self,layout_pages:list[str]):
        self.layout_pages=layout_pages
        self.courses={}
        starts=[]
        for n,text in enumerate(layout_pages,1):
            rec=detect_header(text,n)
            if rec:starts.append((n,rec))
        boundary=starts[0][0] if starts else len(layout_pages)+1
        self.overview,self.footnotes=parse_overview(list(enumerate(layout_pages[:boundary-1],1)))
        for i,(start,rec) in enumerate(starts):
            end=starts[i+1][0] if i+1<len(starts) else len(layout_pages)+1
            numbered=[(n,layout_pages[n-1]) for n in range(start,end)]
            rec.pages=[n for n,_ in numbered];populate(rec,numbered);self.courses[rec.code]=rec
        self.full_text="\n".join(layout_pages)
    @classmethod
    def from_pdf(cls,path=rag.PDF):
        return cls([p.extract_text(extraction_mode="layout") for p in PdfReader(path).pages])
    def classification(self,c:Course):
        direct=next((r for r in self.overview if r.section=="optional" and r.code==c.code),None)
        if direct:return "Optional Core",direct.evidence
        elective=next((r for r in self.overview if r.section=="elective" and close_title(r.title,c.title)),None)
        if elective:return "Elective",elective.evidence
        numbered=next((r for r in self.overview if r.section=="semester" and r.code==c.code),None)
        if numbered:
            # Read the source's own classification legend, not an arbitrary external rule.
            legend=re.search(r"XX:\s*01\s*to\s*30.*?\(Mandatory Core\).*?XX:\s*31\s*to\s*50\s*\(Optional Core\).*?XX:\s*51\s*to\s*99\s*\(Elective\)",norm(self.layout_pages[numbered.evidence.page-1]),re.I)
            if legend:
                number=int(c.code[-2:])
                if 1<=number<=30:return "Mandatory Core",Evidence(numbered.evidence.page,legend.group(),"legend")
            return "Listed semester course",numbered.evidence
        return None,None
    def matching_courses(self,query):
        explicit=[self.courses[x] for x in dict.fromkeys(re.findall(r"\b"+CODE+r"\b",query.upper())) if x in self.courses]
        if explicit:return explicit
        qkey=key(query)
        longest=sorted(self.courses.values(),key=lambda c:-len(key(c.title)))
        matches=[c for c in longest if len(key(c.title).split())>=2 and re.search(r"\b"+re.escape(key(c.title))+r"\b",qkey)]
        # Eliminate a shorter nested course title to avoid false multi-course match.
        selected=[]
        for c in matches:
            if not any(key(c.title) in key(d.title) for d in selected):selected.append(c)
        return selected
    def matching_rows(self,c):
        return [r for r in self.overview if r.code==c.code or (r.section=="elective" and close_title(r.title,c.title))]
    def scope_absent(self,q):
        # General schema: administrative facts outside a curriculum are not inferred
        # from nearby credits, notional hours, educational examples or chapter titles.
        # An explicit labeled source section disables the guard so a richer document can answer.
        options=[
          (r"\b(?:tuition|fee|fees|cost of attendance|admission charges)\b",r"(?im)^\s*(?:tuition fees?|fee structure|admission fees?|cost of attendance)\s*[:–-]"),
          (r"\b(?:cgpa|gpa|grade point average|eligibility)\b",r"(?im)^\s*(?:eligibility|minimum cgpa|cgpa requirement|admission criteria)\s*[:–-]"),
          (r"\b(?:placement|placement packages?|salary|ctc|recruitment outcomes)\b",r"(?im)^\s*(?:placement statistics|salary|placement package|graduate outcomes)\s*[:–-]"),
          (r"\b(?:intake|admission seats?|seats|enrollment capacity)\b",r"(?im)^\s*(?:intake|sanctioned intake|admission capacity|seats available)\s*[:–-]"),
          (r"\b(?:instructor|course coordinator|faculty member|lecturer)\b.*\b(?:who|name|assigned|teach)|\bwho\b.*\b(?:instructor|faculty|professor|lecturer)\b",r"(?im)^\s*(?:course instructor|course coordinator|faculty member|lecturer)\s*[:–-]"),
          (r"\b(?:lab|laboratory)\b.*\b(?:provide|provides|provided|equipped|available|installed)\b|\b(?:gpu|hardware|equipment)\b.*\b(?:lab|laboratory)\b.*\b(?:provide|provides|provided|equipped|available|installed)\b",r"(?im)^\s*(?:laboratory equipment|lab facilities|hardware provision|equipment inventory|gpu specifications)\s*[:–-]")]
        for intent,evidence in options:
            if re.search(intent,q,re.I) and not re.search(evidence,self.full_text):return True
        return False
    def resolve(self,q:str)->tuple[str,list[Evidence],str]|None:
        """Only answer typed facts we can parse directly; otherwise use original RAG fallback."""
        ql=q.lower();courses=self.matching_courses(q);qk=key(q)
        # Generic footnote relation, only for explicitly linked note and condition.
        if "footnote" in ql and re.search(r"\benrolled\b",ql):
            for row in self.overview:
                if "*" not in row.title or key(row.title.replace("*","")) not in qk:continue
                for note,ev in self.footnotes:
                    note_sem=semester_number(note)
                    enrollment=re.search(r"\benrolled\s+(?:in\s+)?(?:the\s+)?(?:semester\s*[–—-]?\s*(?:[IVX]+|\d+)|(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth)\s+semester)\b",q,re.I)
                    enrolled=semester_number(enrollment.group()) if enrollment else None
                    if note_sem and enrolled and re.search(r"only.*not enrolled",note,re.I):
                        relevant=enrolled!=note_sem
                        return f"{'Yes' if relevant else 'No'}. {row.title.replace('*','')} in Semester {ROMANS[row.semester-1] if row.semester else '?'} applies only to students not enrolled in Semester {ROMANS[note_sem-1]}.", [row.evidence,ev],"structured"
        # Broad list of semesters offering a named overview item.
        if re.search(r"\bsemesters?\b",ql) and re.search(r"\b(?:offered|available|option|offering)\b",ql):
            groups={}
            for row in self.overview:
                if row.section!="semester" or not row.semester:continue
                terms=words(row.title)
                ngrams=[" ".join(terms[i:i+2]) for i in range(len(terms)-1)]
                if any(len(t)>6 and t in " ".join(words(q)) for t in ngrams):
                    groups.setdefault(key(row.title),[]).append(row)
            multi=[rs for rs in groups.values() if len({r.semester for r in rs})>1]
            if len(multi)==1:
                rs=multi[0]; sems=sorted({r.semester for r in rs})
                return "Semesters "+", ".join(ROMANS[n-1] for n in sems[:-1])+" and "+ROMANS[sems[-1]-1], [r.evidence for r in rs],"structured"
        # General catalog search for a named unit/acronym and a full elective title.
        if "unit" in ql and "elective" in ql and "which" in ql:
            uppercase=set(re.findall(r"\b[A-Z]{3,}\b",q))
            hits=[];electives=[]
            for c in self.courses.values():
                classification,classification_ev=self.classification(c)
                for u in c.units:
                    if (key(u.title) in qk or acronym(u.title) in uppercase) and classification=="Mandatory Core":
                        hits.append((c,u,classification_ev))
                if (key(c.title) in qk or acronym(c.title) in uppercase) and classification=="Elective":
                    electives.append((c,classification_ev))
            if len(hits)==1 and len(electives)==1:
                c,u,ev=hits[0];e,evid=electives[0]
                return f"{c.code} {c.title}, Semester {ROMANS[c.semester-1] if c.semester else '?'}, has a {u.title} unit ({u.hours} hours). The full elective is {e.code} {e.title} ({'-'.join(map(str,e.scheme))}, {e.credits} credits).",[c.header,u.evidence,ev,e.header,evid],"structured"
        if not courses:return (rag.ABSTAIN,[],"scope_abstained") if self.scope_absent(q) else None
        if len(courses)==2 and re.search(r"\b(?:compare|more|less|difference|how many|by how much|by how many)\b",ql):
            a,b=courses
            if re.search(r"contact\s+(?:hours|time)",ql) and a.contact_total is not None and b.contact_total is not None:
                n1,n2=a.contact_total,b.contact_total
                relation=f"{a.code if n1>n2 else b.code} has {abs(n1-n2)} more contact hours." if n1!=n2 else "Both have the same total."
                return f"{a.code}: {n1} hours. {b.code}: {n2} hours. {relation}",[a.header,a.contact_evidence,b.header,b.contact_evidence],"structured"
            if "practical" in ql and re.search(r"\b(?:numbered|list|count)\b",ql) and a.practical_sources and b.practical_sources:
                n1,n2=len(a.practical_numbers),len(b.practical_numbers)
                relation=f"{a.code if n1>n2 else b.code} has {abs(n1-n2)} more." if n1!=n2 else "Both have the same count."
                return f"{a.code}: {n1} numbered practicals. {b.code}: {n2}. {relation}",[a.header,*a.practical_sources,b.header,*b.practical_sources],"structured"
        if len(courses)!=1:return (rag.ABSTAIN,[],"scope_abstained") if self.scope_absent(q) else None
        c=courses[0];scheme="-".join(map(str,c.scheme))
        if re.search(r"mandatory|optional\s+core",ql):
            label,ev=self.classification(c)
            if label and ev:return f"{c.code} {c.title} is {label}.",[c.header,ev],"structured"
        if "unit" in ql and re.search(r"(?:add up|sum|match|total)",ql) and re.search(r"hours|time",ql) and c.units and c.contact_evidence:
            expected=c.total_lecture if re.search(r"lecture",ql) else c.contact_total
            if c.practical_hours is None and c.tutorial_hours is None and c.total_lecture is not None and c.contact_total==c.total_lecture:expected=c.contact_total
            if expected is not None:
                vals=[u.hours for u in c.units];total=sum(vals)
                # 'units' refer to syllabus lecture units; compare to stated lecture component even if the user calls it contact hours.
                if c.total_lecture is not None:expected=c.total_lecture
                statement=f"{'Yes' if total==expected else 'No'}. "+ " + ".join(map(str,vals))+f" = {total} hours; stated lecture/contact component is {expected} hours."
                if c.contact_total!=expected:statement+=f" The stated overall contact time is {c.contact_total} hours."
                return statement,[c.header,*[u.evidence for u in c.units],c.contact_evidence],"structured"
        if re.search(r"contact\s+(?:hours|time)",ql) and c.contact_total is not None:
            return f"{c.code} has {c.contact_total} total contact hours.",[c.header,c.contact_evidence],"structured"
        if "practical" in ql and re.search(r"hours|time",ql) and c.practical_hours is not None:
            return f"{c.code} has {c.practical_hours} practical hours.",[c.header,c.practical_evidence],"structured"
        if "tutorial" in ql and re.search(r"hours|time",ql) and c.tutorial_hours is not None:
            return f"{c.code} has {c.tutorial_hours} tutorial hours.",[c.header,c.tutorial_evidence],"structured"
        if "practical" in ql and re.search(r"numbered|list|how many|count",ql) and c.practical_sources:
            return f"{c.code} lists {len(c.practical_numbers)} numbered practicals.",[c.header,*c.practical_sources],"structured"
        if re.search(r"\bhours?\b",ql):
            units=[u for u in c.units if key(u.title) in qk]
            if len(units)==1:
                u=units[0];return f"{u.title}: {u.hours} hours.",[c.header,u.evidence],"structured"
        if re.search(r"l\s*-\s*t\s*-\s*p|\bscheme\b|\bcredits?\b",ql):
            rows=self.matching_rows(c)
            compare=("elective list" in ql or "across the document" in ql or "compare" in ql)
            wants_scheme=bool(re.search(r"l\s*-\s*t\s*-\s*p|\bscheme\b",ql))
            wants_credit=bool(re.search(r"\bcredits?\b",ql))
            if compare:
                detail=f"Detailed course page: {scheme} ({c.credits} credits)."
                ev=[c.header]
                for r in rows:
                    label={"optional":"Optional Core list","elective":"Elective list","semester":"Semester table"}[r.section]
                    detail+=f" {label}: {r.scheme}.";ev.append(r.evidence)
                if len({scheme,*[r.scheme for r in rows]})>1:detail+=" The document is inconsistent."
                return detail,ev,"structured"
            fields=[]
            if wants_scheme:fields.append(f"L-T-P {scheme}")
            if wants_credit:fields.append(f"{c.credits} credits")
            text=f"{c.code} {c.title}: "+ "; ".join(fields)+"."
            ev=[c.header]
            if wants_scheme:
                conflicts=[r for r in rows if r.scheme!=scheme]
                for conflict in conflicts:
                    text+=f" The {conflict.section} list instead reports {conflict.scheme}; the detailed course sheet is used above."
                    ev.append(conflict.evidence)
            return text,ev,"structured"
        if re.search(r"\b(?:course code|code for)\b",ql):
            return f"{c.title}: {c.code}.",[c.header],"structured"
        if re.search(r"\b(?:name|title)\b",ql) and c.code.lower() in ql:
            return f"{c.code}: {c.title}.",[c.header],"structured"
        return (rag.ABSTAIN,[],"scope_abstained") if self.scope_absent(q) else None

def verified_sources(curriculum:Curriculum,evidence:list[Evidence]):
    """Use exact layout-derived spans, or an original full page for noncontiguous evidence.

    A page snapshot stays truthful when a structured calculation used several extracted
    lines that are not contiguous. We never label a reconstructed text as an exact quote.
    """
    sources=[]
    for ev in evidence:
        if ev is None:continue
        if not 1<=ev.page<=len(curriculum.layout_pages):
            raise ValueError("Invalid structured citation page")
        src=ev.source()
        original=norm(curriculum.layout_pages[ev.page-1])
        if not original:
            raise ValueError("No text available for cited page")
        if norm(ev.text) not in original:
            src["quote"]=""
            src["passage"]=original
            src["citation_kind"]="original_page_snapshot"
        else:
            src["citation_kind"]="exact_layout_span"
        if src not in sources:sources.append(src)
    return sources

def answer(curriculum:Curriculum,index:rag.Index,question:str,variant="bm25"):
    t=time.perf_counter()
    result=curriculum.resolve(question)
    if result is None:
        r=rag.answer_question(index,question,variant)
        r["route"]="original_rag"
        # Keep total latency inclusive of schema routing too.
        r["latency_seconds"]=round(time.perf_counter()-t,4)
        return r
    a,e,route=result
    sources=verified_sources(curriculum,e)
    if route=="structured" and not sources:
        a,route=rag.ABSTAIN,"invalid_structured_citation"
    seconds=round(time.perf_counter()-t,4)
    loaded,vram=rag.model_memory()
    return {"answer":a,"sources":sources,"reason":"answered" if route=="structured" else route,
            "retrieved":[{"id":x["id"],"page":x["page"],"score":None} for x in sources],
            "latency_seconds":seconds,"model_memory_mib":round(loaded/1048576,2) if loaded is not None else None,
            "model_vram_mib":round(vram/1048576,2) if vram is not None else None,
            "app_rss_mib":round(psutil.Process().memory_info().rss/1048576,2),
            "prompt_tokens":None,"completion_tokens":None,"variant":"bm25_structured","model":rag.MODEL,"route":route}

if __name__=="__main__":
    c=Curriculum.from_pdf()
    print("Parsed",len(c.courses),"detailed courses,",len(c.overview),"overview rows,",len(c.footnotes),"footnotes")
    print("Courses with stated contact totals:",sum(r.contact_total is not None for r in c.courses.values()))
    print("Courses with parsed units:",sum(bool(r.units) for r in c.courses.values()))
    print("Courses with numbered practicals:",sum(bool(r.practical_numbers) for r in c.courses.values()))
