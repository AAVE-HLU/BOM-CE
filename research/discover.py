"""Research candidate discovery. Public metadata only; no AI claims or delivery."""
import json
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

UA = {"User-Agent": "PharmaResearchPrototype/0.1 (public research discovery)"}
def get(url, params):
    request = urllib.request.Request(url + "?" + urllib.parse.urlencode(params, doseq=True), headers=UA)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)

def discover():
    cutoff = (datetime.now(timezone.utc) - timedelta(days=30)).date().isoformat()
    query = '("artificial intelligence" OR "large language model" OR "AI agent") AND (patient education OR medical information OR pharmaceutical marketing OR medical legal regulatory)'
    found = []
    errors = []
    try:
        data = get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi", {"db":"pubmed","term":query,"datetype":"pdat","reldate":"30","retmode":"json","retmax":"20"})
        ids = data["esearchresult"]["idlist"]
        if ids:
            details = get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi", {"db":"pubmed","id":",".join(ids),"retmode":"json"})
            for ident in ids:
                item = details["result"][ident]
                found.append({"source":"PubMed","kind":"research record","title":item.get("title",""),"date":item.get("pubdate",""),"url":"https://pubmed.ncbi.nlm.nih.gov/"+ident+"/"})
    except Exception as exc:
        errors.append("PubMed: " + type(exc).__name__)
    try:
        data = get("https://www.federalregister.gov/api/v1/documents.json", {"conditions[agencies][]":"food-and-drug-administration","conditions[term]":"artificial intelligence","conditions[publication_date][gte]":cutoff,"order":"newest","per_page":"20"})
        for item in data.get("results",[]):
            found.append({"source":"Federal Register / FDA","kind":"regulatory document","title":item.get("title",""),"date":item.get("publication_date",""),"url":item.get("html_url","")})
    except Exception as exc:
        errors.append("Federal Register: " + type(exc).__name__)
    try:
        data = get("https://api.crossref.org/works", {"query":"artificial intelligence pharmaceutical medical information content review","filter":"from-pub-date:"+cutoff,"rows":"20","sort":"published","order":"desc"})
        for item in data.get("message",{}).get("items",[]):
            title=item.get("title",[""])
            found.append({"source":"Crossref","kind":"research metadata","title":title[0] if title else "","date":str(item.get("published",{}).get("date-parts",[[]])[0]),"url":item.get("URL","")})
    except Exception as exc:
        errors.append("Crossref: " + type(exc).__name__)
    return {"generated_at":datetime.now(timezone.utc).isoformat(),"note":"Unreviewed search candidates; relevance and claims are not verified.","candidates":found,"errors":errors}

if __name__ == "__main__":
    result=discover()
    with open("research-candidates.json","w",encoding="utf-8") as handle:
        json.dump(result,handle,ensure_ascii=False,indent=2)
    print("Candidate counts:", len(result["candidates"]), "source errors:",len(result["errors"]))
    for error in result["errors"]: print(error)
    if not result["candidates"]: raise SystemExit(1)
