"use strict";
const sourceList=document.getElementById("sources"),folio=document.getElementById("folio");
const paper=folio.querySelector(".paper"),image=paper.querySelector("img"),caption=folio.querySelector(".folio-note");
const archive=document.querySelector(".archive");
function showPage(page){
  if(!Number.isInteger(page)||page<1||page>107)return;
  paper.href="/curriculum.pdf#page="+page;
  paper.setAttribute("aria-label","Open original PDF page "+page+" in new tab to zoom");
  image.src="/page-image/"+page+".png";
  image.alt="Physical PDF page "+page+" of the official SVNIT B.Tech AI curriculum";
  caption.textContent="PDF page "+page+" · Open to zoom";
}
image.addEventListener("error",()=>{image.hidden=true;caption.textContent="Page preview unavailable — open the original PDF";});
image.addEventListener("load",()=>{image.hidden=false;});
const observer=new MutationObserver(()=>{
  const sources=sourceList.querySelectorAll(".source");
    folio.hidden=false;
    if(sources.length){
      archive.insertBefore(sourceList,folio);
      const first=sources[0].querySelector(".source-link");
      const page=Number(new URL(first.href).hash.replace("#page=",""));
      showPage(page);
      for(const article of sources){
        const sourceLink=article.querySelector(".source-link");
        if(!sourceLink)continue;
        const pageNumber=Number(new URL(sourceLink.href).hash.replace("#page=",""));
        const button=document.createElement("button");
        button.type="button";button.className="preview-page";button.textContent="Preview page "+pageNumber;
        button.addEventListener("click",()=>showPage(pageNumber));
        article.append(button);
      }
    }else{
      archive.insertBefore(folio,sourceList);showPage(1);
    }
});
observer.observe(sourceList,{childList:true});

// V6: omit duplicate visual copy while retaining accessible names and meaningful states.
{
  document.querySelector(".heading p").textContent="Ask a question. Follow the evidence.";
  document.querySelector(".answer.placeholder").textContent="Your answer will appear here.";
  document.querySelector(".source-title > span").textContent="SVNIT SURAT · 2024–25";
  document.querySelector(".caution").textContent="Verify the quoted source.";
  const select=document.getElementById("variant");
  const simplify=()=>{if(select.options[0].textContent!=="Hybrid")select.options[0].textContent="Hybrid";if(select.options[1].textContent!=="Original retrieval")select.options[1].textContent="Original retrieval";};
  new MutationObserver(simplify).observe(select,{childList:true,subtree:true});simplify();
}
