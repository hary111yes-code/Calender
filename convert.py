#!/usr/bin/env python3
"""Convert public CHILLYPAA Google Calendar ICS to RSS 2.0. Stdlib only."""
import urllib.request, re, sys
from datetime import datetime, timedelta, date
from zoneinfo import ZoneInfo
from xml.sax.saxutils import escape
from email.utils import format_datetime

ICS="https://calendar.google.com/calendar/ical/e1c26c18cab37c7ff5dee96df154bdf08abc63e1699bbab2883b4dc744518b07%40group.calendar.google.com/public/basic.ics"
PARTIFUL="https://partiful.com/co/Bfr1TslK1z1i3tkdvkws"
TZ=ZoneInfo("America/Chicago")

def unfold(t): return re.sub(r"\r?\n[ \t]","",t)
def parse_dt(v):
    v=v.strip()
    if re.fullmatch(r"\d{8}",v): return datetime.strptime(v,"%Y%m%d").replace(tzinfo=TZ)
    if v.endswith("Z"): return datetime.strptime(v,"%Y%m%dT%H%M%SZ").replace(tzinfo=ZoneInfo("UTC")).astimezone(TZ)
    return datetime.strptime(v,"%Y%m%dT%H%M%S").replace(tzinfo=TZ)

def main(out="feed.xml"):
    req=urllib.request.Request(ICS,headers={"User-Agent":"CHILLYPAA calendar feed"})
    text=urllib.request.urlopen(req,timeout=30).read().decode("utf-8","replace")
    now=datetime.now(TZ); horizon=now+timedelta(days=183)
    items=[]
    for block in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT",unfold(text),re.S):
        e={}
        for line in block.strip().splitlines():
            if ":" not in line: continue
            k,val=line.split(":",1); k=k.split(";")[0].strip().upper()
            e[k]=val.strip().replace("\\,",",").replace("\\n"," ").replace("\\;",";")
        if "DTSTART" not in e or "SUMMARY" not in e: continue
        start=parse_dt(e["DTSTART"]); dates=[]
        rrule=e.get("RRULE","")
        if rrule:
            p=dict(x.split("=",1) for x in rrule.split(";") if "=" in x)
            interval=int(p.get("INTERVAL","1")); freq=p.get("FREQ","")
            step=timedelta(weeks=interval) if freq=="WEEKLY" else timedelta(days=interval) if freq=="DAILY" else None
            if step:
                d=start
                while d<=horizon:
                    if d>=now-timedelta(days=1): dates.append(d)
                    d+=step
        elif now-timedelta(days=1)<=start<=horizon:
            dates=[start]
        for d in dates:
            title=f"{e['SUMMARY']}, {d.strftime('%a %b %d')} at {d.strftime('%I:%M %p').lstrip('0')}"
            loc=e.get("LOCATION","")
            desc=f"{e.get('DESCRIPTION','')} Location: {loc}. RSVP and reminders on Partiful.".strip()
            guid=f"chillypaa-{e.get('UID','event')}-{d.strftime('%Y%m%dT%H%M')}"
            items.append((d,title,desc,guid))
    items.sort(key=lambda x:x[0])
    parts=['<?xml version="1.0" encoding="UTF-8"?>','<rss version="2.0"><channel>',
      '<title>CHILLYPAA Events Calendar</title>',f'<link>{PARTIFUL}</link>',
      '<description>The Chicago Bid for ICYPAA. Fellowship, connection, service, and recovery in Chicago.</description>',
      '<language>en-us</language>',f'<lastBuildDate>{format_datetime(now)}</lastBuildDate>']
    for d,title,desc,guid in items[:30]:
        parts += ['<item>',f'<title>{escape(title)}</title>',f'<link>{PARTIFUL}</link>',
          f'<description>{escape(desc)}</description>',f'<pubDate>{format_datetime(d)}</pubDate>',
          f'<guid isPermaLink="false">{escape(guid)}</guid>','</item>']
    parts += ['</channel></rss>']
    open(out,"w",encoding="utf-8").write("\n".join(parts)+"\n")
    print(f"wrote {out} with {len(items[:30])} items")
if __name__=="__main__":
    main(sys.argv[1] if len(sys.argv)>1 else "feed.xml")
