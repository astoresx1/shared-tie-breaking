"""Optional PDF postprocessing for readers without built-in Adobe GB1 lookup.
After XeLaTeX or Tectonic, run with Python, pypdf and pdfminer.six.
Only font dictionaries lacking a ToUnicode entry are updated.
"""
from pathlib import Path
from pypdf import PdfReader,PdfWriter
from pypdf.generic import DecodedStreamObject,NameObject
from pdfminer.cmapdb import CMapDB
root=Path(__file__).resolve().parent
writer=PdfWriter(clone_from=root/"thesis.pdf")
mapping=CMapDB.get_unicode_map("Adobe-GB1").cid2unichr
pairs=[f"<{k:04X}> <{v.encode('utf-16be').hex().upper()}>"
       for k,v in sorted(mapping.items()) if 0<=k<=65535 and v]
lines=["/CIDInit /ProcSet findresource begin","12 dict begin","begincmap",
       "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def",
       "/CMapName /GB1Unicode def","/CMapType 2 def","1 begincodespacerange",
       "<0000> <FFFF>","endcodespacerange"]
for i in range(0,len(pairs),100):
    chunk=pairs[i:i+100]
    lines+=[f"{len(chunk)} beginbfchar",*chunk,"endbfchar"]
lines+=["endcmap","CMapName currentdict /CMap defineresource pop","end","end",""]
stream=DecodedStreamObject()
stream.set_data("\n".join(lines).encode("ascii"))
ref=writer._add_object(stream.flate_encode())
for page in writer.pages:
    for f in page["/Resources"]["/Font"].values():
        font=f.get_object()
        if "/ToUnicode" in font or "/DescendantFonts" not in font: continue
        info=font["/DescendantFonts"][0].get_object()["/CIDSystemInfo"]
        if info["/Ordering"]=="GB1" and font["/Encoding"]=="/Identity-H":
            font[NameObject("/ToUnicode")]=ref
writer.write(root/"thesis-searchable.pdf")
doc=PdfReader(root/"thesis-searchable.pdf")
print("Page count",len(doc.pages),"links",sum(len(p["/Annots"]) if "/Annots" in p else 0 for p in doc.pages))
for i in [0,1,3,14]:
    print(doc.pages[i].extract_text()[:90])
assert "召回率" in doc.pages[0].extract_text()
