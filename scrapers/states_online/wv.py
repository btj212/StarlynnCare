"""probe"""
import json
AGENCY = "WV-OHFLAC"
MIN_GAP_S = 2.5
SEARCH = "https://ohflac.wvdhhr.org/Apps/Lookup/FacilitySearch"
COLUMNS = ("DT_RowId Name LegalName Admin StateKey Status OpenedDate ClosedDate ContactInformation Street Street2 City State ZIP County PhoneNumberExport FAXNumberExport FacType SubType Abbreviation LicenseType Number EffectiveDate ExpiresDate LicensedBedCount CertifiedBedCount CurrentSSIBedCount Medicare Medicaid SSI Licensure Longitude Latitude Funding TotalBeds Code").split()


def roster(source):
    for code in ("W7*", "W8*", "W2*", "W3*"):
        data = {"draw": "1", "start": "0", "length": "-1", "order[0][column]": "1", "order[0][dir]": "asc",
                "search[value]": "", "search[regex]": "false", "FedCode": code, "NameFilter": "",
                "CountyFilter": "All Counties", "LegalNameFilter": "", "StatusFilter": "active", "ContactFilter": "",
                "WithinDistance": "9999", "ZIPFilter": "", "PaymentFilter": "medicare,medicaid,ssi,private",
                "BedsFilter": ",", "LicenseFilter": "", "ApprovedAMAPs": "0"}
        for n, name in enumerate(COLUMNS):
            data[f"columns[{n}][data]"] = name
            data[f"columns[{n}][name]"] = ""
            data[f"columns[{n}][searchable]"] = "true"
            data[f"columns[{n}][orderable]"] = "true"
            data[f"columns[{n}][search][value]"] = ""
            data[f"columns[{n}][search][regex]"] = "false"
        try:
            text = source.text(SEARCH, method="POST", data=data, use_cache=False)
        except Exception as exc:
            print("PROBE", code, exc)
            continue
        d = json.loads(text)["data"]
        for h in d:
            print("PROBE", code, h["DT_RowId"], h["Name"], h["City"], h["SubType"], h["LicensedBedCount"], h["TotalBeds"], h["LicenseType"], h["ExpiresDate"], h["Status"], h["Licensure"], h["Latitude"])
    return []
