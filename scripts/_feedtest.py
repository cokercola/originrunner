import requests, feedparser, urllib.robotparser as rp
from urllib.parse import urlparse
UA="OriginRunnerNews/1.0 (+https://originrunner.com/about.html)"
C="""https://runblogrun.com/feed
https://www.irunfar.com/feed
https://www.letsrun.com/feed/
https://runningmagazine.ca/feed/
https://worldathletics.org/rss
https://www.usatf.org/rss
https://www.usatf.org/news/rss
https://www.runnersworld.com/rss/all.xml/
https://www.outsideonline.com/running/feed/
https://run.outsideonline.com/feed/
https://trailrunnermag.com/feed/
https://trailrunner.com/feed
https://ultrarunning.com/feed
https://www.athleticsweekly.com/feed/
https://athleticsweekly.com/feed/
https://citiusmag.com/feed
https://citiusmag.com/rss
https://www.podiumrunner.com/feed/
https://marathonhandbook.com/feed/
https://www.theguardian.com/lifeandstyle/running/rss
https://www.theguardian.com/sport/athletics/rss
https://feeds.bbci.co.uk/sport/athletics/rss.xml
https://believeintherun.com/feed/
https://www.believeintherun.com/feed/
https://www.roadtrailrun.com/feeds/posts/default?alt=rss
https://www.milesplit.com/rss
https://www.trackandfieldnews.com/feed/
https://trackandfieldnews.com/feed/
https://dyestat.com/rss
https://www.baa.org/rss.xml
https://www.nyrr.org/rss
https://www.rrca.org/feed/
https://therunningchannel.com/feed/
https://www.runnersworld.com/uk/rss/all.xml/
https://fasterskier.com/feed/
https://www.sciencedaily.com/rss/health_medicine/fitness.xml""".split()
for u in C:
    try:
        p=urlparse(u); r=requests.get(f"{p.scheme}://{p.netloc}/robots.txt",headers={"User-Agent":UA},timeout=15)
        q=rp.RobotFileParser(); q.parse(r.text.splitlines() if r.ok else [])
        ok=q.can_fetch(UA,u)
        if not ok: print("FT|",u,"| robots disallow"); continue
        r=requests.get(u,headers={"User-Agent":UA},timeout=20); f=feedparser.parse(r.content)
        print("FT|",u,"|",r.status_code,"|",len(f.entries),"|robots",("ok"),)
        for e in f.entries[:4]: print("FT|    ",(e.get("published") or e.get("updated") or "?")[:25],"|",e.get("title","")[:85],"|",e.get("link","")[:60])
    except Exception as x: print("FT|",u,"| ERR",type(x).__name__)
