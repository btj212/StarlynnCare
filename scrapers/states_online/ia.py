"""Iowa: first look at the search results."""
import base64, lzma, re, sys
from state_source import SourceError
AGENCY = "IA-DIAL"
MIN_GAP_S = 2.5
SITE = "https://dia-hfd.iowa.gov"
def show(tag, body):
    data = base64.b64encode(lzma.compress(body)).decode()
    for i in range(0, len(data), 3000):
        print(f"SAMPLE {tag} {data[i:i+3000]}")
def roster(source):
    page = source.text(SITE + "/", use_cache=False)
    form = page[page.index('id="entitysearch"'):]
    token = re.search(r'__RequestVerificationToken" type="hidden" value="([^"]+)"', form).group(1)
    for kind in ("22", "28"):
        show("s" + kind, source.fetch(SITE + "/Home/EntityPublicAdvancedSearch", method="POST", data={
            "TypeVals": kind, "StatusVals": "153", "__RequestVerificationToken": token}))
    data = {"draw": "1", "start": "0", "length": "100", "Search.EntityTypeIds": "28", "search[value]": "", "search[regex]": "false"}
    show("report", source.fetch(SITE + "/Report/PublicEntityReportAjax", method="POST", data=data))
    raise SourceError("first look only")
def read_home(source, home):
    return home
