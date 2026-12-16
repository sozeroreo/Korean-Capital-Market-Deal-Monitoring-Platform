import os

import json

import time

import urllib.request

import urllib.parse

from datetime import datetime, timedelta, timezone

API_KEY = os.environ["DART_API_KEY"]

BASE = "https://opendart.fss.or.kr/api/"

now = datetime.now(timezone(timedelta(hours=9)))

start = (now - timedelta(days=30)).strftime("%Y%m%d")

end = now.strftime("%Y%m%d")

def dart(api, **params):

    params["crtfc_key"] = API_KEY

    url = BASE + api + ".json?" + urllib.parse.urlencode(params)

    with urllib.request.urlopen(url, timeout=30) as response:

        result = json.load(response)

    status = result.get("status")

    if status not in ("000", "013"):

        raise RuntimeError(

            f"DART error: {status} {result.get('message')}"

        )

    time.sleep(0.2)

    return result

# 1. 최근 30일 공시 목록 수집

companies = set()

page = 1

while True:

    result = dart(

        "list",

        bgn_de=start,

        end_de=end,

        pblntf_ty="B",

        page_count=100,

        page_no=page

    )

    for item in result.get("list", []):

        if "전환사채권발행결정" in item["report_nm"].replace(" ", ""):

            companies.add(item["corp_code"])

    if page >= result.get("total_page", 0):

        break

    page += 1

# 2. 기업별 CB 발행조건 수집

deals = {}

for corp_code in sorted(companies):

    result = dart(

        "cvbdIsDecsn",

        corp_code=corp_code,

        bgn_de=start,

        end_de=end

    )

    for item in result.get("list", []):

        receipt = item["rcept_no"]

        deals[receipt] = {

            "company": item.get("corp_name"),

            "type": "CB",

            "round": item.get("bd_tm"),

            "amount": item.get("bd_fta"),

            "coupon": item.get("bd_intr_ex"),

            "ytm": item.get("bd_intr_sf"),

            "conversion_price": item.get("cv_prc"),

            "maturity": item.get("bd_mtd"),

            "method": item.get("bdis_mthn"),

            "receipt": receipt,

            "url": "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=" + receipt

        }

# 3. 웹사이트에서 사용할 데이터 저장

rows = sorted(

    deals.values(),

    key=lambda x: x["receipt"],

    reverse=True

)

os.makedirs("site", exist_ok=True)

with open("site/deals.json", "w", encoding="utf-8") as f:

    json.dump({

        "updated": now.strftime("%Y-%m-%d %H:%M KST"),

        "deals": rows

    }, f, ensure_ascii=False, indent=2)

print(f"총 {len(rows)}건 수집 완료")
