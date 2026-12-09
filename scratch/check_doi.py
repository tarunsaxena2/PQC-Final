import sys, json, urllib.request
for doi in sys.argv[1:]:
    req = urllib.request.Request(f"https://api.crossref.org/works/{doi}",
                                 headers={"User-Agent": "pqc-ref-check (student project)"})
    try:
        m = json.load(urllib.request.urlopen(req, timeout=20))["message"]
        authors = "; ".join(f"{a.get('family','?')}" for a in m.get("author", []))
        print(f"{doi}\n  title : {m['title'][0]}\n  authors: {authors}\n  year  : {m['issued']['date-parts'][0][0]}")
    except Exception as e:
        print(f"{doi}\n  LOOKUP FAILED: {e}")
