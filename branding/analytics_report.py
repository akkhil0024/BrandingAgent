import datetime as dt
from collections import defaultdict
def native_rows(w):
    aliases={"impressions":"impressions","engagements":"engagements","new followers":"new_followers","total followers":"followers"}
    for sheet in w:
        if sheet.title.strip().lower() not in ("engagement","followers"):continue
        headers=None
        last_day=None
        total=None
        for row in sheet.values:
            if sheet.title.strip().lower()=="followers" and str(row[0] or "").strip().lower()=="total followers" and len(row)>1:
                total=row[1]
                continue
            if headers is None:
                h=[str(x or "").strip().lower() for x in row]
                if "date" in h and any(x in aliases for x in h):headers=h
                continue
            r=dict(zip(headers,row))
            if not r.get("date"):continue
            day=r["date"]
            if isinstance(day,str):
                try:day=dt.date.fromisoformat(day)
                except ValueError:day=dt.datetime.strptime(day,"%m/%d/%Y").date()
            last_day=max(last_day,day.date() if isinstance(day,dt.datetime) else day) if last_day else (day.date() if isinstance(day,dt.datetime) else day)
            for key,metric in aliases.items():
                if r.get(key) is not None:yield {"date":day,"metric":metric,"value":r[key]}
        if total is not None and last_day is not None:
            yield {"date":last_day,"metric":"followers","value":total}
def report(rows):
    periods={}
    for day,metric,value in sorted(rows):
        for grain,key in (("week",(day-dt.timedelta(days=day.weekday())).isoformat()),("month",day.strftime("%Y-%m"))):
            p=periods.setdefault((grain,key),{})
            if metric=="followers":
                p.setdefault("first_followers",int(value));p["followers"]=int(value)
            else:p[metric]=p.get(metric,0)+int(value)
    result=[]
    for (grain,key),p in sorted(periods.items()):
        p["engagement_rate"]=100*p["engagements"]/p["impressions"] if p.get("impressions") and "engagements" in p else None
        first=p.get("first_followers")
        p["follower_growth_pct"]=100*(p["followers"]-first)/first if first else None
        result.append({"grain":grain,"period":key,**p})
    return result
def local_recommendations(periods):
    weeks=[p for p in periods if p["grain"]=="week"]
    if len(weeks)<2:return ["Collect at least two weeks of comparable data."]
    a,b=weeks[-2:]
    if a.get("engagement_rate") is None or b.get("engagement_rate") is None:return ["Collect both impressions and engagements."]
    return ["Experiment with a different content format and compare engagement rates." if b["engagement_rate"]<a["engagement_rate"] else "Repeat a comparable content experiment; observed change does not establish causality.","Check coverage before comparing partial weeks."]
